
import requests
import pandas as pd
import numpy as np

GECKO_API = "https://api.geckoterminal.com/api/v2"
TIMEOUT = 30
HEADERS = {"Accept": "application/json;version=20230203"}

OHLCV_COLUMNS = [
    "timestamp", "open", "high", "low", "close", "volume"
]


def empty_ohlcv(error):
    df = pd.DataFrame(columns=OHLCV_COLUMNS)
    df.attrs["error"] = error
    return df


def get_ohlcv(
    pair_address,
    token_address=None,
    timeframe="minute",
    aggregate=1,
    limit=100
):
    """Obtém candles históricos. Não executa transações."""

    if not pair_address:
        return empty_ohlcv("Pool / Pair address em falta.")

    allowed = {
        "minute": [1, 5, 15],
        "hour": [1, 4, 12],
        "day": [1]
    }

    if timeframe not in allowed or aggregate not in allowed[timeframe]:
        return empty_ohlcv("Timeframe ou aggregate inválido.")

    url = (
        f"{GECKO_API}/networks/solana/"
        f"pools/{pair_address}/ohlcv/{timeframe}"
    )

    params = {
        "aggregate": aggregate,
        "limit": min(max(int(limit), 1), 1000),
        "currency": "usd",
        "token": token_address if token_address else "base"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=TIMEOUT
        )

        if response.status_code == 429:
            return empty_ohlcv(
                "Limite de pedidos da GeckoTerminal atingido "
                "(HTTP 429). Aguarda antes de repetir."
            )

        response.raise_for_status()
        payload = response.json()

        candles = (
            payload.get("data", {})
            .get("attributes", {})
            .get("ohlcv_list", [])
        )

        if not candles:
            return empty_ohlcv(
                "A GeckoTerminal não devolveu candles para este pool/token."
            )

        df = pd.DataFrame(candles, columns=OHLCV_COLUMNS)

        for column in OHLCV_COLUMNS:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna(subset=OHLCV_COLUMNS)

        df = df[
            (df["open"] > 0)
            & (df["high"] > 0)
            & (df["low"] > 0)
            & (df["close"] > 0)
            & (df["volume"] >= 0)
        ]

        df = (
            df.sort_values("timestamp")
            .drop_duplicates("timestamp")
            .reset_index(drop=True)
        )

        if df.empty:
            return empty_ohlcv("Não existem candles válidos.")

        return df

    except requests.HTTPError as error:
        status = (
            error.response.status_code
            if error.response is not None
            else "UNKNOWN"
        )
        return empty_ohlcv(
            f"Erro HTTP {status} da GeckoTerminal."
        )

    except requests.Timeout:
        return empty_ohlcv(
            "A GeckoTerminal demorou demasiado tempo a responder."
        )

    except requests.RequestException as error:
        return empty_ohlcv(
            f"Erro de ligação à GeckoTerminal: {error}"
        )

    except (ValueError, TypeError, KeyError) as error:
        return empty_ohlcv(
            f"Erro ao interpretar os candles: {error}"
        )


def calculate_indicators(df):
    """Calcula EMA, RSI, MACD e momentum."""

    if df is None or len(df) < 35:
        return None

    result = df.copy()
    close = result["close"]

    result["EMA_9"] = close.ewm(
        span=9,
        adjust=False
    ).mean()

    result["EMA_21"] = close.ewm(
        span=21,
        adjust=False
    ).mean()

    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    avg_gain = gains.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    avg_loss = losses.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)

    result["RSI_14"] = 100 - (100 / (1 + rs))

    result.loc[
        (avg_loss == 0) & (avg_gain > 0),
        "RSI_14"
    ] = 100

    result.loc[
        (avg_gain == 0) & (avg_loss > 0),
        "RSI_14"
    ] = 0

    result.loc[
        (avg_gain == 0) & (avg_loss == 0),
        "RSI_14"
    ] = 50

    ema12 = close.ewm(
        span=12,
        adjust=False
    ).mean()

    ema26 = close.ewm(
        span=26,
        adjust=False
    ).mean()

    result["MACD"] = ema12 - ema26

    result["MACD_SIGNAL"] = result["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    result["MACD_HIST"] = (
        result["MACD"] - result["MACD_SIGNAL"]
    )

    result["MOMENTUM_5"] = (
        close.pct_change(periods=5) * 100
    )

    return result


def analyse_charts(
    pair_address,
    token_address=None,
    candles=None,
    indicator_data=None
):
    """
    Analisa candles e indicadores.

    Se candles ou indicator_data forem fornecidos,
    reutiliza esses dados e não faz novo pedido à API.
    """

    def insufficient(reason, candle_count=0):
        return {
            "decision": "INSUFFICIENT DATA",
            "approved": False,
            "reason": reason,
            "score": 0,
            "candles": candle_count,
            "indicators": {},
            "warnings": []
        }

    if not pair_address:
        return insufficient("Pool / Pair address em falta.")

    if not token_address:
        return insufficient("Token Mint Address em falta.")

    # Só consulta a API se os candles não tiverem sido fornecidos.
    if candles is None:
        candles = get_ohlcv(
            pair_address=pair_address,
            token_address=token_address,
            timeframe="minute",
            aggregate=1,
            limit=100
        )

    if candles is None or candles.empty:
        reason = (
            candles.attrs.get("error", "Sem candles disponíveis.")
            if candles is not None
            else "Sem candles disponíveis."
        )
        return insufficient(reason)

    if len(candles) < 35:
        return insufficient(
            f"Foram recebidos apenas {len(candles)} candles; "
            "são necessários pelo menos 35.",
            len(candles)
        )

    # Reutiliza os indicadores se já tiverem sido calculados.
    if indicator_data is not None:
        result = indicator_data
    else:
        result = calculate_indicators(candles)

    if result is None or result.empty:
        return insufficient(
            "Não foi possível calcular os indicadores.",
            len(candles)
        )

    required = [
        "RSI_14",
        "EMA_9",
        "EMA_21",
        "MACD",
        "MACD_SIGNAL",
        "MACD_HIST",
        "MOMENTUM_5"
    ]

    if any(column not in result.columns for column in required):
        return insufficient(
            "Faltam colunas necessárias aos indicadores.",
            len(candles)
        )

    latest = result.iloc[-1]

    if latest[required].isna().any():
        return insufficient(
            "Um ou mais indicadores não têm dados suficientes.",
            len(candles)
        )

    rsi = float(latest["RSI_14"])
    ema9 = float(latest["EMA_9"])
    ema21 = float(latest["EMA_21"])
    macd = float(latest["MACD"])
    macd_signal = float(latest["MACD_SIGNAL"])
    macd_hist = float(latest["MACD_HIST"])
    momentum = float(latest["MOMENTUM_5"])

    values = [
        rsi, ema9, ema21, macd,
        macd_signal, macd_hist, momentum
    ]

    if not np.isfinite(values).all():
        return insufficient(
            "Foram calculados valores inválidos.",
            len(candles)
        )

    score = 0
    warnings = []

    if ema9 > ema21:
        score += 25
    else:
        warnings.append("EMA 9 abaixo da EMA 21.")

    if macd > macd_signal:
        score += 25
    else:
        warnings.append("MACD abaixo da linha de sinal.")

    if 50 <= rsi <= 70:
        score += 25
    elif rsi > 80:
        warnings.append("RSI muito elevado; possível sobrecompra.")
    elif rsi < 30:
        warnings.append("RSI muito baixo; possível sobrevenda.")
    else:
        warnings.append("RSI sem confirmação de força compradora.")

    if momentum > 0:
        score += 25
    else:
        warnings.append("Momentum negativo.")

    if macd_hist < 0:
        warnings.append("Histograma MACD negativo.")

    approved = (
        score >= 75
        and 50 <= rsi <= 70
        and momentum > 0
    )

    return {
        "decision": (
            "BULLISH SETUP — TECHNICAL PASS"
            if approved
            else "NO TECHNICAL APPROVAL"
        ),
        "approved": approved,
        "reason": (
            "Critérios técnicos preliminares satisfeitos."
            if approved
            else "Os critérios técnicos não foram satisfeitos."
        ),
        "score": score,
        "candles": len(result),
        "indicators": {
            "RSI_14": round(rsi, 2),
            "EMA_9": ema9,
            "EMA_21": ema21,
            "MACD": macd,
            "MACD_SIGNAL": macd_signal,
            "MACD_HIST": macd_hist,
            "MOMENTUM_5_PERCENT": round(momentum, 2)
        },
        "warnings": warnings
    }

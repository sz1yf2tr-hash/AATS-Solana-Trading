
import requests
import pandas as pd
import numpy as np

GECKO_API = "https://api.geckoterminal.com/api/v2"
TIMEOUT = 30
HEADERS = {"Accept": "application/json;version=20230203"}


def get_ohlcv(
    pair_address,
    token_address=None,
    timeframe="minute",
    aggregate=1,
    limit=100
):
    """Fetch historical OHLCV candles for the selected token in a pool."""

    if not pair_address:
        empty = pd.DataFrame()
        empty.attrs["error"] = "Pool / Pair address em falta."
        return empty

    allowed = {
        "minute": [1, 5, 15],
        "hour": [1, 4, 12],
        "day": [1]
    }

    if timeframe not in allowed or aggregate not in allowed[timeframe]:
        empty = pd.DataFrame()
        empty.attrs["error"] = "Timeframe ou aggregate inválido."
        return empty

    url = (
        f"{GECKO_API}/networks/solana/"
        f"pools/{pair_address}/ohlcv/{timeframe}"
    )

    params = {
        "aggregate": aggregate,
        "limit": min(max(int(limit), 1), 1000),
        "currency": "usd"
    }

    if token_address:
        params["token"] = token_address
    else:
        params["token"] = "base"

    try:
        response = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=TIMEOUT
        )
        response.raise_for_status()
        payload = response.json()

        candles = (
            payload.get("data", {})
            .get("attributes", {})
            .get("ohlcv_list", [])
        )

        if not candles:
            empty = pd.DataFrame()
            empty.attrs["error"] = (
                "A GeckoTerminal não devolveu candles para este pool/token."
            )
            return empty

        df = pd.DataFrame(
            candles,
            columns=[
                "timestamp", "open", "high",
                "low", "close", "volume"
            ]
        )

        for column in [
            "timestamp", "open", "high",
            "low", "close", "volume"
        ]:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna(
            subset=[
                "timestamp", "open", "high",
                "low", "close", "volume"
            ]
        )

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

        return df

    except requests.HTTPError as error:
        status = (
            error.response.status_code
            if error.response is not None else "UNKNOWN"
        )

        message = f"Erro HTTP {status} da GeckoTerminal: {error}"

        if status == 429:
            message = (
                "Limite de pedidos da GeckoTerminal atingido (HTTP 429). "
                "Aguarda antes de repetir."
            )

        empty = pd.DataFrame()
        empty.attrs["error"] = message
        return empty

    except requests.RequestException as error:
        empty = pd.DataFrame()
        empty.attrs["error"] = (
            f"Erro de ligação à GeckoTerminal: {error}"
        )
        return empty

    except (ValueError, TypeError, KeyError) as error:
        empty = pd.DataFrame()
        empty.attrs["error"] = (
            f"Erro ao interpretar OHLCV: {error}"
        )
        return empty


def calculate_indicators(df):
    """Calculate EMA, RSI, MACD and momentum."""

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

    result["RSI_14"] = 100 - (
        100 / (1 + rs)
    )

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


def analyse_charts(pair_address, token_address=None):
    """
    Analyse technical indicators for a Solana token.
    Read-only: never executes trades.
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
        return insufficient(
            "Pool / Pair address em falta."
        )

    if not token_address:
        return insufficient(
            "Token Mint Address em falta."
        )

    # UPDATED: candles of 1 minute instead of 5 minutes.
    df = get_ohlcv(
        pair_address=pair_address,
        token_address=token_address,
        timeframe="minute",
        aggregate=1,
        limit=100
    )

    if df.empty:
        return insufficient(
            df.attrs.get(
                "error",
                "Não foram recebidos candles históricos."
            )
        )

    if len(df) < 35:
        return insufficient(
            f"Foram recebidos apenas {len(df)} candles; "
            "são necessários pelo menos 35.",
            len(df)
        )

    result = calculate_indicators(df)

    if result is None:
        return insufficient(
            "Não foi possível calcular os indicadores.",
            len(df)
        )

    latest = result.iloc[-1]

    required = [
        "RSI_14",
        "EMA_9",
        "EMA_21",
        "MACD",
        "MACD_SIGNAL",
        "MACD_HIST",
        "MOMENTUM_5"
    ]

    if latest[required].isna().any():
        return insufficient(
            "Um ou mais indicadores não têm dados suficientes.",
            len(df)
        )

    rsi = float(latest["RSI_14"])
    ema9 = float(latest["EMA_9"])
    ema21 = float(latest["EMA_21"])
    macd = float(latest["MACD"])
    macd_signal = float(latest["MACD_SIGNAL"])
    macd_hist = float(latest["MACD_HIST"])
    momentum = float(latest["MOMENTUM_5"])

    values = [
        rsi,
        ema9,
        ema21,
        macd,
        macd_signal,
        macd_hist,
        momentum
    ]

    if not np.isfinite(values).all():
        return insufficient(
            "Foram calculados valores inválidos.",
            len(df)
        )

    score = 0
    warnings = []

    if ema9 > ema21:
        score += 25
    else:
        warnings.append(
            "EMA 9 abaixo da EMA 21."
        )

    if macd > macd_signal:
        score += 25
    else:
        warnings.append(
            "MACD abaixo da linha de sinal."
        )

    if 50 <= rsi <= 70:
        score += 25
    elif rsi > 80:
        warnings.append(
            "RSI muito elevado; possível sobrecompra."
        )
    elif rsi < 30:
        warnings.append(
            "RSI muito baixo; possível sobrevenda."
        )
    else:
        warnings.append(
            "RSI sem confirmação de força compradora."
        )

    if momentum > 0:
        score += 25
    else:
        warnings.append(
            "Momentum negativo."
        )

    if macd_hist < 0:
        warnings.append(
            "Histograma MACD negativo."
        )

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


import requests
import pandas as pd
import numpy as np

GECKO_API = "https://api.geckoterminal.com/api/v2"
TIMEOUT = 30
HEADERS = {"Accept": "application/json;version=20230203"}

CANDLE_LIMIT = 250
MIN_CANDLES = 35


def empty_result(error):
    df = pd.DataFrame()
    df.attrs["error"] = error
    return df


def get_pool_tokens(pair_address):
    """Identifica qual dos ativos do par é o token selecionado."""

    url = f"{GECKO_API}/networks/solana/pools/{pair_address}"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    attributes = response.json().get("data", {}).get("attributes", {})

    return (
        attributes.get("base_token_address"),
        attributes.get("quote_token_address")
    )


def get_ohlcv(
    pair_address,
    token_address=None,
    timeframe="minute",
    aggregate=1,
    limit=CANDLE_LIMIT
):
    """Obtém candles históricos do token correto dentro do par."""

    if not pair_address:
        return empty_result("Endereço do pool em falta.")

    allowed = {
        "minute": [1, 5, 15],
        "hour": [1, 4, 12],
        "day": [1]
    }

    if timeframe not in allowed or aggregate not in allowed[timeframe]:
        return empty_result("Timeframe ou aggregate inválido.")

    try:
        base_address, quote_address = get_pool_tokens(pair_address)

        if not base_address or not quote_address:
            return empty_result(
                "Não foi possível identificar os tokens do pool."
            )

        if token_address == base_address:
            token_side = "base"
        elif token_address == quote_address:
            token_side = "quote"
        else:
            return empty_result(
                "O Mint Address selecionado não pertence a este pool."
            )

        url = (
            f"{GECKO_API}/networks/solana/"
            f"pools/{pair_address}/ohlcv/{timeframe}"
        )

        params = {
            "aggregate": aggregate,
            "limit": min(max(int(limit), 1), 1000),
            "currency": "usd",
            "token": token_side
        }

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
            return empty_result(
                "A GeckoTerminal não devolveu candles para este pool."
            )

        df = pd.DataFrame(
            candles,
            columns=[
                "timestamp", "open", "high",
                "low", "close", "volume"
            ]
        )

        for column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna()

        df = df[
            (df["timestamp"] > 0)
            & (df["open"] > 0)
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
            return empty_result("Os candles recebidos são inválidos.")

        return df

    except requests.HTTPError as error:
        status = (
            error.response.status_code
            if error.response is not None else "UNKNOWN"
        )

        if status == 429:
            message = (
                "Limite de pedidos da GeckoTerminal atingido. "
                "Aguarda antes de repetir."
            )
        else:
            message = f"Erro HTTP {status}: {error}"

        return empty_result(message)

    except requests.RequestException as error:
        return empty_result(f"Erro de ligação: {error}")

    except (ValueError, TypeError, KeyError) as error:
        return empty_result(f"Erro ao interpretar dados: {error}")


def calculate_indicators(df):
    """Calcula EMA, RSI, MACD e momentum."""

    if df is None or len(df) < MIN_CANDLES:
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

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    result["MACD"] = ema12 - ema26

    result["MACD_SIGNAL"] = result["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    result["MACD_HIST"] = (
        result["MACD"] - result["MACD_SIGNAL"]
    )

    result["MOMENTUM_5"] = close.pct_change(5) * 100

    return result


def analyse_charts(pair_address, token_address=None):
    """
    Análise técnica read-only.
    Não executa compras nem vendas.
    """

    def insufficient(reason, candle_count=0, timeframe=None):
        return {
            "decision": "INSUFFICIENT DATA",
            "approved": False,
            "reason": reason,
            "score": 0,
            "candles": candle_count,
            "timeframe": timeframe,
            "indicators": {},
            "warnings": [],
            "chart_data": []
        }

    if not pair_address:
        return insufficient("Pool / Pair Address em falta.")

    if not token_address:
        return insufficient("Token Mint Address em falta.")

    # Tenta diferentes intervalos e escolhe o que devolve
    # mais candles válidos.
    intervals = [
        ("minute", 1),
        ("minute", 5),
        ("minute", 15),
        ("hour", 1)
    ]

    best_df = None
    best_timeframe = None
    best_count = 0
    errors = []

    for timeframe, aggregate in intervals:
        df = get_ohlcv(
            pair_address=pair_address,
            token_address=token_address,
            timeframe=timeframe,
            aggregate=aggregate,
            limit=CANDLE_LIMIT
        )

        if df.empty:
            errors.append(df.attrs.get("error", "Sem dados"))
            continue

        if len(df) > best_count:
            best_df = df
            best_count = len(df)
            best_timeframe = f"{aggregate} {timeframe}"

        if len(df) >= CANDLE_LIMIT:
            break

    if best_df is None:
        reason = errors[-1] if errors else "Não foram recebidos candles."
        return insufficient(reason)

    if best_count < MIN_CANDLES:
        return insufficient(
            (
                f"Foram recebidos apenas {best_count} candles. "
                f"São necessários pelo menos {MIN_CANDLES}."
            ),
            best_count,
            best_timeframe
        )

    result = calculate_indicators(best_df)

    if result is None:
        return insufficient(
            "Não foi possível calcular os indicadores.",
            best_count,
            best_timeframe
        )

    latest = result.iloc[-1]

    required = [
        "RSI_14", "EMA_9", "EMA_21",
        "MACD", "MACD_SIGNAL", "MACD_HIST", "MOMENTUM_5"
    ]

    if latest[required].isna().any():
        return insufficient(
            "Os indicadores ainda não têm dados suficientes.",
            best_count,
            best_timeframe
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
            best_count,
            best_timeframe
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

    # Dados para o gráfico de velas no Streamlit.
    chart_columns = [
        "timestamp", "open", "high", "low", "close",
        "EMA_9", "EMA_21", "RSI_14"
    ]

    chart_df = result[chart_columns].replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna(subset=["timestamp", "open", "high", "low", "close"])

    chart_data = chart_df.to_dict(orient="records")

    return {
        "decision": (
            "BULLISH SETUP — TECHNICAL PASS"
            if approved else "NO TECHNICAL APPROVAL"
        ),
        "approved": approved,
        "reason": (
            "Critérios técnicos preliminares satisfeitos."
            if approved
            else "Os critérios técnicos não foram satisfeitos."
        ),
        "score": score,
        "candles": len(result),
        "timeframe": best_timeframe,
        "indicators": {
            "RSI_14": round(rsi, 2),
            "EMA_9": ema9,
            "EMA_21": ema21,
            "MACD": macd,
            "MACD_SIGNAL": macd_signal,
            "MACD_HIST": macd_hist,
            "MOMENTUM_5_PERCENT": round(momentum, 2)
        },
        "warnings": warnings,
        "chart_data": chart_data
    }

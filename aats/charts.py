
import requests
import pandas as pd
import numpy as np

GECKO_API = "https://api.geckoterminal.com/api/v2"
TIMEOUT = 30

HEADERS = {
    "Accept": "application/json;version=20230203"
}


# ==========================================
# GET OHLCV DATA
# ==========================================

def get_ohlcv(
    pair_address,
    token_address=None,
    timeframe="minute",
    aggregate=5,
    limit=100
):
    """
    Retrieve historical OHLCV candles from GeckoTerminal.

    token_address identifies the exact token whose price
    should be analysed, whether it is base or quote.
    """

    if not pair_address:
        return pd.DataFrame()

    if timeframe not in ["minute", "hour", "day"]:
        return pd.DataFrame()

    valid_aggregates = {
        "minute": [1, 5, 15],
        "hour": [1, 4, 12],
        "day": [1]
    }

    if aggregate not in valid_aggregates[timeframe]:
        return pd.DataFrame()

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
                "GeckoTerminal não devolveu candles para este par."
            )
            return empty

        df = pd.DataFrame(
            candles,
            columns=[
                "timestamp",
                "open",
                "high",
                "low",
                "close",
                "volume"
            ]
        )

        numeric_columns = [
            "timestamp",
            "open",
            "high",
            "low",
            "close",
            "volume"
        ]

        for column in numeric_columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna(subset=numeric_columns)

        df = df[
            (df["open"] > 0)
            & (df["high"] > 0)
            & (df["low"] > 0)
            & (df["close"] > 0)
            & (df["volume"] >= 0)
        ]

        df = df.sort_values("timestamp")
        df = df.drop_duplicates("timestamp")

        df = df.reset_index(drop=True)

        return df

    except requests.HTTPError as error:

        status = (
            error.response.status_code
            if error.response is not None
            else "UNKNOWN"
        )

        message = f"HTTP {status}: {error}"

        if status == 429:
            message = (
                "Limite de pedidos GeckoTerminal atingido. "
                "Aguarda antes de tentar novamente."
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
            f"Erro ao interpretar os dados OHLCV: {error}"
        )

        return empty


# ==========================================
# TECHNICAL INDICATORS
# ==========================================

def calculate_indicators(df):

    if df is None or len(df) < 35:
        return None

    result = df.copy()

    close = result["close"]

    # EMA 9
    result["EMA_9"] = close.ewm(
        span=9,
        adjust=False
    ).mean()

    # EMA 21
    result["EMA_21"] = close.ewm(
        span=21,
        adjust=False
    ).mean()

    # RSI 14
    delta = close.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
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

    # MACD
    ema_12 = close.ewm(
        span=12,
        adjust=False
    ).mean()

    ema_26 = close.ewm(
        span=26,
        adjust=False
    ).mean()

    result["MACD"] = ema_12 - ema_26

    result["MACD_SIGNAL"] = result["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    result["MACD_HIST"] = (
        result["MACD"] - result["MACD_SIGNAL"]
    )

    # Momentum over 5 candles
    result["MOMENTUM_5"] = (
        close.pct_change(periods=5) * 100
    )

    return result


# ==========================================
# CHARTS AGENT
# ==========================================

def analyse_charts(
    pair_address,
    token_address=None
):
    """
    Main AATS technical analysis agent.

    Returns indicators, score, warnings and decision.
    Does not execute trades.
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
        return insufficient("Pool address missing.")

    if not token_address:
        return insufficient(
            "Token mint address missing. "
            "Cannot identify the correct token in the pool."
        )

    # Retrieve exact token price candles
    df = get_ohlcv(
        pair_address=pair_address,
        token_address=token_address,
        timeframe="minute",
        aggregate=5,
        limit=100
    )

    if df.empty:

        reason = df.attrs.get(
            "error",
            "No historical candles available."
        )

        return insufficient(reason)

    if len(df) < 35:

        return insufficient(
            f"Only {len(df)} candles received. "
            "At least 35 are required.",
            len(df)
        )

    result = calculate_indicators(df)

    if result is None:
        return insufficient(
            "Unable to calculate technical indicators.",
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
            "Some technical indicators are unavailable.",
            len(df)
        )

    # Extract values
    rsi = float(latest["RSI_14"])
    ema_9 = float(latest["EMA_9"])
    ema_21 = float(latest["EMA_21"])

    macd = float(latest["MACD"])
    signal = float(latest["MACD_SIGNAL"])
    histogram = float(latest["MACD_HIST"])

    momentum = float(latest["MOMENTUM_5"])

    if not all(np.isfinite([
        rsi,
        ema_9,
        ema_21,
        macd,
        signal,
        histogram,
        momentum
    ])):

        return insufficient(
            "Non-finite indicator values.",
            len(df)
        )

    # ======================================
    # TECHNICAL SCORING
    # ======================================

    score = 0
    warnings = []

    # Trend: EMA
    if ema_9 > ema_21:
        score += 25
    else:
        warnings.append(
            "EMA 9 below EMA 21: bearish trend."
        )

    # MACD
    if macd > signal:
        score += 25
    else:
        warnings.append(
            "MACD below signal line."
        )

    # RSI
    if 50 <= rsi <= 70:
        score += 25

    elif rsi > 80:
        warnings.append(
            "RSI extremely overbought."
        )

    elif rsi < 30:
        warnings.append(
            "RSI extremely oversold."
        )

    else:
        warnings.append(
            "RSI momentum is weak."
        )

    # Momentum
    if momentum > 0:
        score += 25
    else:
        warnings.append(
            "Negative price momentum."
        )

    if histogram < 0:
        warnings.append(
            "MACD histogram is negative."
        )

    # ======================================
    # FINAL DECISION
    # ======================================

    approved = (
        score >= 75
        and 50 <= rsi <= 70
        and momentum > 0
    )

    if approved:

        decision = "BULLISH SETUP — TECHNICAL PASS"

    else:

        decision = "NO TECHNICAL APPROVAL"

    return {
        "decision": decision,
        "approved": approved,
        "reason": (
            "Technical conditions passed."
            if approved
            else "Technical conditions not satisfied."
        ),
        "score": score,
        "candles": len(result),
        "indicators": {
            "RSI_14": round(rsi, 2),
            "EMA_9": ema_9,
            "EMA_21": ema_21,
            "MACD": macd,
            "MACD_SIGNAL": signal,
            "MACD_HIST": histogram,
            "MOMENTUM_5_PERCENT": round(momentum, 2)
        },
        "warnings": warnings
    }

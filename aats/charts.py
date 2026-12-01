
import requests
import pandas as pd
import numpy as np

GECKO_API = "https://api.geckoterminal.com/api/v2"


def get_ohlcv(pair_address, timeframe="minute", aggregate=5):
    """
    Retrieve historical OHLCV candles from GeckoTerminal.
    Uses the selected Solana liquidity pool.
    """

    if not pair_address:
        return pd.DataFrame()

    url = (
        f"{GECKO_API}/networks/solana/"
        f"pools/{pair_address}/ohlcv/{timeframe}"
    )

    params = {
        "aggregate": aggregate,
        "limit": 100,
        "currency": "usd",
        "token": "base"
    }

    headers = {
        "Accept": "application/json"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()
        payload = response.json()

        candles = (
            payload.get("data", {})
            .get("attributes", {})
            .get("ohlcv_list", [])
        )

        if not candles:
            return pd.DataFrame()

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

        df = df.sort_values("timestamp")
        df = df.drop_duplicates("timestamp")

        numeric_columns = [
            "open", "high", "low", "close", "volume"
        ]

        for column in numeric_columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna(
            subset=["open", "high", "low", "close", "volume"]
        )

        return df.reset_index(drop=True)

    except (
        requests.RequestException,
        ValueError,
        TypeError
    ) as error:

        print(f"CHARTS DATA ERROR: {error}")
        return pd.DataFrame()


def calculate_indicators(df):
    """Calculate RSI, EMA, MACD and momentum."""

    if df is None or len(df) < 35:
        return None

    result = df.copy()

    close = result["close"]

    # EMA
    result["EMA_9"] = close.ewm(
        span=9,
        adjust=False
    ).mean()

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

    result["RSI_14"] = 100 - (100 / (1 + rs))

    result.loc[
        (avg_loss == 0) & (avg_gain > 0),
        "RSI_14"
    ] = 100

    result.loc[
        (avg_loss == 0) & (avg_gain == 0),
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

    # Price momentum over 5 candles
    result["MOMENTUM_5"] = (
        close.pct_change(periods=5) * 100
    )

    return result


def analyse_charts(pair_address):
    """
    Main CHARTS agent.
    Returns indicators, warnings and a technical decision.
    """

    df = get_ohlcv(pair_address)

    if df.empty:
        return {
            "decision": "INSUFFICIENT DATA",
            "approved": False,
            "reason": "No OHLCV candles available",
            "indicators": {},
            "warnings": []
        }

    result = calculate_indicators(df)

    if result is None:
        return {
            "decision": "INSUFFICIENT DATA",
            "approved": False,
            "reason": "At least 35 candles are required",
            "indicators": {},
            "warnings": []
        }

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
        return {
            "decision": "INSUFFICIENT DATA",
            "approved": False,
            "reason": "Technical indicators contain missing values",
            "indicators": {},
            "warnings": []
        }

    rsi = float(latest["RSI_14"])
    ema_9 = float(latest["EMA_9"])
    ema_21 = float(latest["EMA_21"])
    macd = float(latest["MACD"])
    signal = float(latest["MACD_SIGNAL"])
    histogram = float(latest["MACD_HIST"])
    momentum = float(latest["MOMENTUM_5"])

    warnings = []
    score = 0

    # Trend
    if ema_9 > ema_21:
        score += 25
    else:
        warnings.append("EMA 9 below EMA 21")

    # MACD
    if macd > signal:
        score += 25
    else:
        warnings.append("MACD below signal line")

    # RSI
    if 50 <= rsi <= 70:
        score += 25
    elif rsi > 80:
        warnings.append("RSI extremely overbought")
    elif rsi < 30:
        warnings.append("RSI extremely oversold")
    else:
        warnings.append("RSI momentum is weak")

    # Momentum
    if momentum > 0:
        score += 25
    else:
        warnings.append("Negative price momentum")

    if histogram < 0:
        warnings.append("MACD histogram is negative")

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

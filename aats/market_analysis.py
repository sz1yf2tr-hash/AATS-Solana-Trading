
import pandas as pd
import numpy as np


def analyse_market(df):
    """Calculate market indicators and preliminary AATS scores."""

    if df is None or df.empty:
        return pd.DataFrame()

    result = df.copy()

    numeric_columns = [
        "Price_USD",
        "Liquidity_USD",
        "Market_Cap_USD",
        "Volume_24h_USD",
        "Buys_24h",
        "Sells_24h"
    ]

    for col in numeric_columns:
        if col not in result.columns:
            result[col] = np.nan

        result[col] = pd.to_numeric(
            result[col], errors="coerce"
        )

    total_trades = result["Buys_24h"] + result["Sells_24h"]

    result["Buy_Pressure"] = (
        result["Buys_24h"] /
        total_trades.replace(0, np.nan)
    )

    result["Volume_Liquidity_Ratio"] = (
        result["Volume_24h_USD"] /
        result["Liquidity_USD"].replace(0, np.nan)
    )

    result["Liquidity_Score"] = (
        result["Liquidity_USD"].ge(3000).fillna(False) * 25
    )

    result["Market_Cap_Score"] = (
        result["Market_Cap_USD"].gt(0).fillna(False)
        & result["Market_Cap_USD"].le(3000000).fillna(False)
    ) * 20

    result["Volume_Score"] = (
        result["Volume_Liquidity_Ratio"].ge(1).fillna(False) * 20
    )

    result["Buy_Score"] = (
        result["Buy_Pressure"].ge(0.55).fillna(False) * 20
    )

    result["Activity_Score"] = (
        total_trades.ge(20).fillna(False) * 15
    )

    score_columns = [
        "Liquidity_Score",
        "Market_Cap_Score",
        "Volume_Score",
        "Buy_Score",
        "Activity_Score"
    ]

    result["AATS_SCORE"] = result[score_columns].sum(axis=1)

    result["DATA_VALID"] = (
        result["Price_USD"].gt(0)
        & result["Liquidity_USD"].notna()
        & result["Market_Cap_USD"].notna()
        & result["Volume_24h_USD"].notna()
        & result["Buys_24h"].notna()
        & result["Sells_24h"].notna()
    )

    result["STATUS"] = "REJECT"

    result.loc[
        result["DATA_VALID"] & result["AATS_SCORE"].ge(70),
        "STATUS"
    ] = "WATCHLIST"

    result.loc[
        ~result["DATA_VALID"],
        "STATUS"
    ] = "INSUFFICIENT DATA"

    return result.sort_values(
        "AATS_SCORE",
        ascending=False
    )

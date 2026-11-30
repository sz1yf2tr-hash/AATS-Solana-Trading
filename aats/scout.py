
import requests
import pandas as pd
from datetime import datetime, timezone

DEX_API = "https://api.dexscreener.com"


def scout_solana():
    """Discover recently listed Solana token profiles."""
    url = f"{DEX_API}/token-profiles/latest/v1"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()

        tokens = response.json()

        return [
            token for token in tokens
            if token.get("chainId") == "solana"
            and token.get("tokenAddress")
        ]

    except requests.RequestException as error:
        print(f"SCOUT ERROR: {error}")
        return []


def get_market_data(tokens):
    """Retrieve market data for discovered Solana tokens."""
    addresses = list(dict.fromkeys(
        token["tokenAddress"]
        for token in tokens
        if token.get("tokenAddress")
    ))[:30]

    if not addresses:
        return pd.DataFrame()

    url = f"{DEX_API}/tokens/v1/solana/{','.join(addresses)}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        pairs = response.json()

        results = []

        for address in addresses:
            matching = [
                pair for pair in pairs
                if address.lower() in [
                    pair.get("baseToken", {}).get("address", "").lower(),
                    pair.get("quoteToken", {}).get("address", "").lower()
                ]
            ]

            if not matching:
                continue

            best = max(
                matching,
                key=lambda pair: (
                    (pair.get("liquidity") or {}).get("usd") or 0
                )
            )

            base = best.get("baseToken", {})
            quote = best.get("quoteToken", {})

            token = (
                base if base.get("address", "").lower() == address.lower()
                else quote
            )

            results.append({
                "Name": token.get("name"),
                "Symbol": token.get("symbol"),
                "Address": address,
                "Price_USD": best.get("priceUsd"),
                "Liquidity_USD": (best.get("liquidity") or {}).get("usd"),
                "Market_Cap_USD": best.get("marketCap"),
                "FDV_USD": best.get("fdv"),
                "Volume_24h_USD": (best.get("volume") or {}).get("h24"),
                "Buys_24h": (best.get("txns") or {}).get("h24", {}).get("buys"),
                "Sells_24h": (best.get("txns") or {}).get("h24", {}).get("sells"),
                "Pair_Age": best.get("pairCreatedAt"),
                "DEX": best.get("dexId")
            })

        return pd.DataFrame(results)

    except requests.RequestException as error:
        print(f"MARKET DATA ERROR: {error}")
        return pd.DataFrame()


def run_scout():
    tokens = scout_solana()
    market_df = get_market_data(tokens)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tokens_discovered": len(tokens),
        "market_data": market_df
    }

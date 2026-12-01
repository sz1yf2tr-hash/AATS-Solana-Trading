
import requests
import pandas as pd
from datetime import datetime, timezone

DEX_API = "https://api.dexscreener.com"
TIMEOUT = 30


def scout_solana():
    """Discover recently listed Solana token profiles."""

    url = f"{DEX_API}/token-profiles/latest/v1"

    try:
        response = requests.get(url, timeout=TIMEOUT)
        response.raise_for_status()

        tokens = response.json()

        return [
            token for token in tokens
            if token.get("chainId") == "solana"
            and token.get("tokenAddress")
        ]

    except (requests.RequestException, ValueError) as error:
        print(f"SCOUT ERROR: {error}")
        return []


def get_market_data(tokens):
    """Retrieve market data and pool addresses."""

    addresses = list(dict.fromkeys(
        token["tokenAddress"]
        for token in tokens
        if token.get("tokenAddress")
    ))[:30]

    if not addresses:
        return pd.DataFrame()

    url = (
        f"{DEX_API}/tokens/v1/solana/"
        f"{','.join(addresses)}"
    )

    try:
        response = requests.get(url, timeout=TIMEOUT)
        response.raise_for_status()

        pairs = response.json()

        if not isinstance(pairs, list):
            return pd.DataFrame()

        results = []

        for address in addresses:

            matching = [
                pair for pair in pairs
                if address.lower() in [
                    pair.get("baseToken", {}).get(
                        "address", ""
                    ).lower(),
                    pair.get("quoteToken", {}).get(
                        "address", ""
                    ).lower()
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
                base
                if base.get("address", "").lower() == address.lower()
                else quote
            )

            transactions = best.get("txns") or {}
            daily_transactions = transactions.get("h24") or {}

            volume = best.get("volume") or {}
            liquidity = best.get("liquidity") or {}

            results.append({
                "Name": token.get("name"),
                "Symbol": token.get("symbol"),

                # Token address
                "Address": address,

                # Pool address — required by CHARTS
                "Pair_Address": best.get("pairAddress"),

                "Price_USD": best.get("priceUsd"),
                "Liquidity_USD": liquidity.get("usd"),
                "Market_Cap_USD": best.get("marketCap"),
                "FDV_USD": best.get("fdv"),
                "Volume_24h_USD": volume.get("h24"),

                "Buys_24h": daily_transactions.get("buys"),
                "Sells_24h": daily_transactions.get("sells"),

                "Pair_Age": best.get("pairCreatedAt"),
                "DEX": best.get("dexId")
            })

        return pd.DataFrame(results)

    except (requests.RequestException, ValueError) as error:
        print(f"MARKET DATA ERROR: {error}")
        return pd.DataFrame()


def run_scout():
    """Run the complete SCOUT discovery process."""

    tokens = scout_solana()
    market_df = get_market_data(tokens)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tokens_discovered": len(tokens),
        "market_data": market_df
    }

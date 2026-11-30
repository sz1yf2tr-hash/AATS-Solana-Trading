
import requests
from decimal import Decimal


def rpc_call(rpc_url, method, params):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params
    }

    response = requests.post(
        rpc_url,
        json=payload,
        timeout=30
    )
    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise RuntimeError(data["error"])

    return data["result"]


def analyse_holders(rpc_url, mint_address):
    """
    Analyse the 20 largest token accounts.
    Results are partial, not a complete holder audit.
    """

    supply_data = rpc_call(
        rpc_url,
        "getTokenSupply",
        [mint_address]
    )

    supply = Decimal(
        supply_data["value"]["amount"]
    )

    decimals = int(
        supply_data["value"]["decimals"]
    )

    if supply <= 0:
        raise ValueError("Invalid token supply")

    largest_data = rpc_call(
        rpc_url,
        "getTokenLargestAccounts",
        [mint_address]
    )

    accounts = largest_data["value"]

    if not accounts:
        raise ValueError("No token accounts found")

    addresses = [
        account["address"] for account in accounts
    ]

    owners_data = rpc_call(
        rpc_url,
        "getMultipleAccounts",
        [
            addresses,
            {"encoding": "jsonParsed"}
        ]
    )

    owner_balances = {}

    for account in owners_data["value"]:

        if account is None:
            continue

        try:
            info = account["data"]["parsed"]["info"]

            owner = info["owner"]

            raw_amount = Decimal(
                info["tokenAmount"]["amount"]
            )

            owner_balances[owner] = (
                owner_balances.get(owner, Decimal(0))
                + raw_amount
            )

        except (KeyError, TypeError, ValueError):
            continue

    ranked = sorted(
        owner_balances.values(),
        reverse=True
    )

    top5 = sum(ranked[:5], Decimal(0))
    top10 = sum(ranked[:10], Decimal(0))

    return {
        "top5_holder_pct": float(top5 / supply * 100),
        "top10_holder_pct": float(top10 / supply * 100),
        "wallets_identified": len(owner_balances),
        "accounts_requested": len(accounts),
        "decimals": decimals,
        "audit_status": "PARTIAL_TOP20_ONLY",
        "complete_holder_audit": False
    }

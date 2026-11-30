
import requests


TOKEN_PROGRAMS = {
    "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA": "SPL_TOKEN",
    "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb": "TOKEN_2022"
}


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


def inspect_token_security(rpc_url, mint_address):
    """
    Read-only inspection of mint authorities and Token-2022
    extensions. Missing or unsupported data is never treated
    as proof that a token is safe.
    """

    result = {
        "mint_address": mint_address,
        "program": None,
        "mint_authority": None,
        "freeze_authority": None,
        "mint_authority_revoked": None,
        "freeze_authority_revoked": None,
        "extensions": None,
        "extensions_verified": False,
        "security_status": "INCOMPLETE"
    }

    try:
        account = rpc_call(
            rpc_url,
            "getAccountInfo",
            [mint_address, {"encoding": "jsonParsed"}]
        ).get("value")

        if account is None:
            result["security_status"] = "ACCOUNT_NOT_FOUND"
            return result

        owner_program = account.get("owner")
        result["program"] = TOKEN_PROGRAMS.get(
            owner_program, "UNKNOWN"
        )

        parsed = account.get("data", {}).get("parsed")

        if not isinstance(parsed, dict):
            result["security_status"] = "PARSING_UNAVAILABLE"
            return result

        info = parsed.get("info")

        if not isinstance(info, dict):
            result["security_status"] = "MINT_INFO_UNAVAILABLE"
            return result

        if "mintAuthority" not in info or "freezeAuthority" not in info:
            result["security_status"] = "AUTHORITY_DATA_INCOMPLETE"
            return result

        mint_authority = info["mintAuthority"]
        freeze_authority = info["freezeAuthority"]

        result["mint_authority"] = mint_authority
        result["freeze_authority"] = freeze_authority

        result["mint_authority_revoked"] = (
            mint_authority is None
        )

        result["freeze_authority_revoked"] = (
            freeze_authority is None
        )

        # For Token-2022, extensions must be explicitly returned.
        if result["program"] == "TOKEN_2022":
            extensions = info.get("extensions")

            if not isinstance(extensions, list):
                result["security_status"] = "EXTENSIONS_UNVERIFIED"
                return result

            result["extensions"] = [
                item.get("extension")
                for item in extensions
                if isinstance(item, dict)
            ]

            result["extensions_verified"] = True

        elif result["program"] == "SPL_TOKEN":
            result["extensions"] = []
            result["extensions_verified"] = True

        else:
            result["security_status"] = "UNKNOWN_TOKEN_PROGRAM"
            return result

        result["security_status"] = "DATA_RETRIEVED"
        return result

    except (requests.RequestException, RuntimeError, ValueError, TypeError) as error:
        result["security_status"] = "RPC_ERROR"
        result["error"] = str(error)
        return result

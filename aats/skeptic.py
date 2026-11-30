
from dataclasses import dataclass, field


@dataclass
class SkepticReport:
    decision: str
    veto: bool
    critical_risks: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    missing_data: list = field(default_factory=list)


def skeptic_agent(token_data: dict) -> SkepticReport:

    critical = []
    warnings = []
    missing = []

    # 1. Liquidity
    liquidity = token_data.get("liquidity_usd")

    if liquidity is None:
        missing.append("Liquidity data unavailable")
    elif liquidity < 5000:
        critical.append("Liquidity below $5,000")

    # 2. Holder concentration
    top5 = token_data.get("top5_holder_pct")

    if top5 is None:
        missing.append("Top 5 concentration unavailable")
    elif not 0 <= top5 <= 100:
        critical.append("Invalid holder concentration")
    elif top5 >= 30:
        critical.append("Top 5 concentration is too high")

    # 3. Mint authority
    mint_revoked = token_data.get("mint_authority_revoked")

    if mint_revoked is None:
        missing.append("Mint authority not verified")
    elif mint_revoked is not True:
        critical.append("Mint authority is active")

    # 4. Freeze authority
    freeze_revoked = token_data.get("freeze_authority_revoked")

    if freeze_revoked is None:
        missing.append("Freeze authority not verified")
    elif freeze_revoked is not True:
        critical.append("Freeze authority is active")

    # 5. Token extensions
    extensions_verified = token_data.get("extensions_verified")

    if extensions_verified is not True:
        missing.append("Token extensions not verified")
    else:
        extensions = token_data.get("extensions")

        if not isinstance(extensions, list):
            missing.append("Extension list unavailable")
        else:
            risky = {
                "permanentDelegate",
                "transferHook",
                "transferFeeConfig",
                "defaultAccountState",
                "nonTransferable"
            }

            detected = risky.intersection(extensions)

            for extension in sorted(detected):
                critical.append(
                    f"Risk-related extension detected: {extension}"
                )

    # 6. Volume / liquidity
    ratio = token_data.get("volume_liquidity_ratio")

    if ratio is None:
        missing.append("Volume/liquidity ratio unavailable")
    elif ratio < 0:
        critical.append("Invalid volume/liquidity ratio")
    elif ratio > 20:
        warnings.append("Unusually high volume relative to liquidity")

    # 7. Final decision — fail closed
    veto = bool(critical or missing)

    if critical:
        decision = "VETO"
    elif missing:
        decision = "BLOCKED — INSUFFICIENT DATA"
    elif warnings:
        decision = "REVIEW REQUIRED"
    else:
        decision = "PASS — NO BLOCKING RISKS FOUND"

    return SkepticReport(
        decision=decision,
        veto=veto,
        critical_risks=critical,
        warnings=warnings,
        missing_data=missing
    )

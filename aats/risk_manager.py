
import math

# AATS PAPER TRADING LIMITS — EUR

INITIAL_CAPITAL_EUR = 100.00
MAX_TRADE_EUR = 10.00
MAX_DAILY_LOSS_EUR = 3.00
MAX_OPEN_POSITIONS = 3
MAX_TOTAL_EXPOSURE_EUR = 30.00


def risk_manager(
    skeptic_report,
    trade_amount,
    daily_loss,
    open_positions,
    total_exposure,
    available_balance
):
    """
    Independent risk controls.
    Paper Trading only. No blockchain transactions.
    """

    blockers = []

    # 1. SKEPTIC must explicitly approve
    if skeptic_report is None:
        blockers.append("SKEPTIC REPORT MISSING")
    elif getattr(skeptic_report, "veto", None) is not False:
        blockers.append("SKEPTIC VETO OR INVALID REPORT")

    # 2. Validate numerical inputs
    values = {
        "trade_amount": trade_amount,
        "daily_loss": daily_loss,
        "open_positions": open_positions,
        "total_exposure": total_exposure,
        "available_balance": available_balance
    }

    clean = {}

    for name, value in values.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            blockers.append(f"INVALID {name.upper()}")
            continue

        if not math.isfinite(number):
            blockers.append(f"NON-FINITE {name.upper()}")
            continue

        if number < 0:
            blockers.append(f"NEGATIVE {name.upper()}")
            continue

        clean[name] = number

    if blockers:
        return {
            "approved": False,
            "decision": "REJECT",
            "blockers": blockers
        }

    # 3. Trade size
    if clean["trade_amount"] <= 0:
        blockers.append("TRADE AMOUNT MUST BE POSITIVE")

    elif clean["trade_amount"] > MAX_TRADE_EUR:
        blockers.append("TRADE EXCEEDS €10 LIMIT")

    # 4. Daily loss
    if clean["daily_loss"] >= MAX_DAILY_LOSS_EUR:
        blockers.append("DAILY LOSS LIMIT REACHED")

    # 5. Open positions
    if clean["open_positions"] >= MAX_OPEN_POSITIONS:
        blockers.append("MAXIMUM OPEN POSITIONS REACHED")

    elif not clean["open_positions"].is_integer():
        blockers.append("INVALID OPEN POSITION COUNT")

    # 6. Total exposure
    if (
        clean["total_exposure"] + clean["trade_amount"]
        > MAX_TOTAL_EXPOSURE_EUR
    ):
        blockers.append("TOTAL EXPOSURE LIMIT EXCEEDED")

    # 7. Available virtual balance
    if clean["trade_amount"] > clean["available_balance"]:
        blockers.append("INSUFFICIENT VIRTUAL BALANCE")

    # 8. Final decision
    approved = len(blockers) == 0

    return {
        "approved": approved,
        "decision": (
            "APPROVED_FOR_PAPER_TRADING"
            if approved else "REJECT"
        ),
        "blockers": blockers,
        "trade_amount_eur": clean["trade_amount"],
        "remaining_balance_eur": (
            clean["available_balance"] - clean["trade_amount"]
            if approved else clean["available_balance"]
        )
    }

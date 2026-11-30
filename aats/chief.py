
def chief_decision(
    scout_approved,
    charts_approved,
    news_approved,
    sentiment_approved,
    skeptic_report
):
    """
    Central decision coordinator.
    SKEPTIC has absolute veto authority.
    No blockchain transactions are executed here.
    """

    # 1. SKEPTIC must provide a valid report
    if skeptic_report is None:
        return {
            "decision": "REJECT",
            "reason": "SKEPTIC REPORT MISSING"
        }

    if not hasattr(skeptic_report, "veto"):
        return {
            "decision": "REJECT",
            "reason": "INVALID SKEPTIC REPORT"
        }

    if skeptic_report.veto is not False:
        return {
            "decision": "REJECT",
            "reason": "SKEPTIC VETO OR UNCERTAIN STATUS"
        }

    # 2. All agents must explicitly approve
    agents = {
        "SCOUT": scout_approved,
        "CHARTS": charts_approved,
        "NEWS": news_approved,
        "SENTIMENT": sentiment_approved
    }

    rejected = [
        name for name, approval in agents.items()
        if approval is not True
    ]

    if rejected:
        return {
            "decision": "REJECT",
            "reason": "AGENT DISAGREEMENT",
            "rejected_agents": rejected
        }

    # 3. Approval is only for further risk review
    return {
        "decision": "APPROVED_FOR_RISK_REVIEW",
        "reason": "ALL AGENTS APPROVED",
        "rejected_agents": []
    }

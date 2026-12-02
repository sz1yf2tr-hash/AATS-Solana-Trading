"""Validate a complete token-account snapshot against mint supply.
Provider must independently guarantee same-slot completeness; no live provider included.
"""
from collections import defaultdict

def audit_snapshot(accounts, supply, *, complete=False):
    invalid = {'complete_holder_audit': False, 'audit_status':'INCOMPLETE'}
    if complete is not True or type(supply) is not int or supply <= 0:
        return invalid
    owners = defaultdict(int)
    seen = set()
    try:
        for account in accounts:
            address, owner, amount = (account[k] for k in ('address','owner','amount'))
            if not isinstance(address,str) or not address or address in seen or not isinstance(owner,str) or not owner or type(amount) is not int or amount < 0:
                return invalid
            seen.add(address)
            owners[owner] += amount
    except (TypeError, KeyError):
        return invalid
    if sum(owners.values()) != supply:
        return invalid
    ranked = sorted(owners.values(), reverse=True)
    return {'complete_holder_audit':True,'audit_status':'SUPPLY_RECONCILED','top5_holder_pct':100*sum(ranked[:5])/supply,'top10_holder_pct':100*sum(ranked[:10])/supply}

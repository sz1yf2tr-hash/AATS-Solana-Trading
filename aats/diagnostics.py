"""Fail-closed diagnostics for existing agent reports."""
import math

def holder_gate(report):
    try:
        top5=float(report['top5_holder_pct'])
        top10=float(report['top10_holder_pct'])
        return (report.get('complete_holder_audit') is True and
                math.isfinite(top5) and math.isfinite(top10) and
                0 <= top5 < 30 and top5 <= top10 <= 100)
    except (KeyError, TypeError, ValueError):
        return False

def security_gate(report):
    return (report.get('security_status') == 'DATA_RETRIEVED' and
            report.get('program') in ('SPL_TOKEN','TOKEN_2022') and
            all(report.get(k) is True for k in ('mint_authority_revoked','freeze_authority_revoked','extensions_verified')) and
            _extensions_allowed(report))


def _extensions_allowed(report):
    extensions = report.get('extensions')
    if not isinstance(extensions, list) or not all(isinstance(x,str) for x in extensions):
        return False
    allowed = {'metadataPointer','tokenMetadata'} if report.get('program') == 'TOKEN_2022' else set()
    return len(set(extensions)) == len(extensions) and set(extensions) <= allowed

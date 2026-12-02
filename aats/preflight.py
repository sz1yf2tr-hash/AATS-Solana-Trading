"""Read-only deployment checks. Never prints credentials."""
import argparse
import importlib.util
import json
import os
from .price_feed import get_quote

MODULES = ('scout','market_analysis','charts','security','news','skeptic','chief','risk_manager')

def check(live=False):
    report = {}
    for name in ('streamlit','pandas','numpy','requests','plotly', *('aats.'+m for m in MODULES)):
        report[name] = 'OK' if importlib.util.find_spec(name) else 'MISSING'
    report['HELIUS_RPC_URL'] = 'CONFIGURED' if os.getenv('HELIUS_RPC_URL') else 'MISSING (environment)'
    report['AATS_SENTIMENT_FILE'] = 'CONFIGURED' if os.getenv('AATS_SENTIMENT_FILE') else 'MISSING'
    if live:
        try:
            get_quote('So11111111111111111111111111111111111111112')
            report['market_quote'] = 'OK'
        except Exception as exc:
            report['market_quote'] = 'FAILED: '+type(exc).__name__
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    result = check(args.live)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(any(v.startswith(('MISSING','FAILED')) for v in result.values())))

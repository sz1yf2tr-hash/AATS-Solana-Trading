"""Explicit read-only integration probes. AI probe may incur API charges."""
import argparse
import json
import os
from .price_feed import get_quote
from .live_evidence import full_holder_report, file_sentiment_provider
from .sentiment import analyse_sentiment
from .ai_strategist import assess


def validate(mint, program, ai=False):
    report = {}
    def probe(name, fn):
        try:
            report[name] = fn()
        except Exception as exc:
            report[name] = {'status':'FAILED','error_type':type(exc).__name__}
    probe('market', lambda: {'status':'OK','quote':get_quote(mint)})
    url = os.getenv('HELIUS_RPC_URL')
    def holders():
        result = full_holder_report(url,mint,program)
        return {'status':'OK' if result.get('complete_holder_audit') is True else 'INCOMPLETE', 'audit':result}
    if url: probe('holders',holders)
    else: report['holders'] = {'status':'NOT_CONFIGURED'}
    path = os.getenv('AATS_SENTIMENT_FILE')
    if path:
        probe('sentiment',lambda: {'status':'OPERATOR_EVIDENCE_ONLY','analysis':analyse_sentiment(file_sentiment_provider(path)(mint))})
    else: report['sentiment'] = {'status':'NOT_CONFIGURED'}
    if ai and os.getenv('OPENAI_API_KEY') and os.getenv('OPENAI_MODEL'):
        flags = dict.fromkeys(('scout','charts','security','holders','news','sentiment','chief','risk'),True)
        flags['skeptic_veto'] = False
        def ai_probe():
            result = assess(flags,os.environ['OPENAI_API_KEY'],os.environ['OPENAI_MODEL'])
            return {'status':'FAILED' if result['reason']=='AI_UNAVAILABLE_OR_INVALID' else 'RESPONSE_RECEIVED','synthetic_flags':True,'approved':result['approved']}
        probe('ai',ai_probe)
    else: report['ai'] = {'status':'NOT_RUN'}
    return report

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mint',required=True)
    p.add_argument('--program',choices=['SPL_TOKEN','TOKEN_2022'],default='SPL_TOKEN')
    p.add_argument('--ai',action='store_true')
    a=p.parse_args()
    result=validate(a.mint,a.program,a.ai)
    print(json.dumps(result,indent=2))
    raise SystemExit(int(any(v['status'] not in ('OK','RESPONSE_RECEIVED') for v in result.values())))

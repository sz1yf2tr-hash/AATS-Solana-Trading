"""Read-only evidence adapters. No fabricated approvals."""
import json
from pathlib import Path
import requests
from .holder_audit import audit_snapshot


def rpc(url, method, params):
    response = requests.post(url, json={'jsonrpc':'2.0','id':1,'method':method,'params':params}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    if 'error' in payload:
        raise ValueError('RPC rejected request')
    return payload['result']


def _single_holder_report(url, mint, program, call=rpc):
    invalid = {'complete_holder_audit':False,'audit_status':'INCOMPLETE'}
    programs = {'SPL_TOKEN':'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA','TOKEN_2022':'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'}
    if program not in programs:
        return invalid
    try:
        supply = call(url,'getTokenSupply',[mint,{'commitment':'finalized'}])
        slot = supply['context']['slot']
        accounts = call(url,'getProgramAccounts',[programs[program],{'encoding':'jsonParsed','commitment':'finalized','withContext':True,'minContextSlot':slot,'filters':[{'memcmp':{'offset':0,'bytes':mint}}]}])
        if accounts['context']['slot'] != slot:
            return invalid
        rows = []
        for item in accounts['value']:
            info = item['account']['data']['parsed']['info']
            if info['mint'] != mint:
                return invalid
            rows.append({'address':item['pubkey'],'owner':info['owner'],'amount':int(info['tokenAmount']['amount'])})
        return audit_snapshot(rows,int(supply['value']['amount']),complete=True)
    except Exception:
        return invalid


def file_sentiment_provider(path):
    """Trusted operator-supplied evidence, not an independent sentiment service."""
    def provide(mint):
        try:
            data = json.loads(Path(path).read_text(encoding='utf-8'))
            rows = data.get(mint, [])
            return rows if isinstance(rows,list) else []
        except (OSError, ValueError, AttributeError):
            return []
    return provide


def full_holder_report(url, mint, program, call=rpc):
    # Retry boundedly; never relax same-slot or supply reconciliation.
    for _ in range(3):
        result = _single_holder_report(url, mint, program, call)
        if result.get('complete_holder_audit') is True:
            return result
    return result

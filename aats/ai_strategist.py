"""Optional, fail-closed advisory gate. Never sends orders or secrets."""
import json
import requests


def assess(flags, api_key, model, post=requests.post):
    if not api_key or not model:
        return {'approved': False, 'reason': 'AI_NOT_CONFIGURED'}
    # Only boolean agent outcomes leave the application.
    safe = {k: v for k,v in flags.items() if k in ('scout','charts','security','holders','news','sentiment','chief','risk','skeptic_veto') and type(v) is bool}
    required = ('scout','charts','security','holders','news','sentiment','chief','risk')
    if not all(safe.get(k) is True for k in required) or safe.get('skeptic_veto') is not False:
        return {'approved':False,'reason':'AGENT_GATE_REJECTED'}
    try:
        response = post('https://api.openai.com/v1/chat/completions', headers={'Authorization': 'Bearer '+api_key}, json={'model':model,'messages':[{'role':'system','content':'Review paper trading agent flags. Return JSON with approved (boolean) and reason (string). Reject uncertainty. Never override a failed agent or skeptic veto.'},{'role':'user','content':json.dumps(safe)}], 'response_format':{'type':'json_object'}}, timeout=20)
        response.raise_for_status()
        result=json.loads(response.json()['choices'][0]['message']['content'])
        if type(result.get('approved')) is not bool or not isinstance(result.get('reason'),str):
            raise ValueError('Invalid response')
        return {'approved':result['approved'] is True,'reason':result['reason'][:500]}
    except Exception:
        return {'approved':False,'reason':'AI_UNAVAILABLE_OR_INVALID'}

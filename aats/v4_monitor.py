import math
from .advanced import liquidity_monitor, manipulation_detector, performance

def market_diagnostics(previous, current):
    rows=[]
    for mint, item in current.items():
        old=previous.get(mint,{})
        same=old.get('pair')==item.get('pair') and bool(item.get('pair'))
        rows.append({'mint':mint,'liquidity':liquidity_monitor(item.get('liquidity'),old.get('liquidity') if same else None),'volume':manipulation_detector(item.get('volume24h'),item.get('liquidity'))})
    return rows

def summarize_cycles(cycles, snapshot):
    return {'cycles':len(cycles),'errors':sum(c.get('status')!='OK' for c in cycles),'buys':sum(e.get('action')=='BUY' for c in cycles for e in c.get('report',{}).get('entries',[])), 'performance':performance(snapshot)}

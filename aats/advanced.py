"""Experimental diagnostics; never substitutes for mandatory agent approval."""
import math

def number(x):
    try:
        x=float(x)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError):
        return None

def liquidity_monitor(current, previous=None):
    c,p=number(current),number(previous)
    if c is None or c<0: return {'status':'INSUFFICIENT_DATA'}
    drop=(1-c/p) if p is not None and p>0 else None
    return {'status':'WARNING' if c<3000 or (drop is not None and drop>=.30) else 'NO_FLAG', 'drop_fraction':drop}

def manipulation_detector(volume, liquidity):
    v,l=number(volume),number(liquidity)
    if v is None or l is None or v<0 or l<=0: return {'status':'INSUFFICIENT_DATA'}
    return {'status':'WARNING' if v/l>50 else 'NO_FLAG','volume_liquidity_ratio':v/l}

def whale_tracker(previous, current):
    if not previous or not current or set(previous)!=set(current): return {'status':'INSUFFICIENT_DATA'}
    changes={}
    for wallet in previous:
        a,b=number(previous[wallet]),number(current[wallet])
        if a is None or b is None or min(a,b)<0: return {'status':'INSUFFICIENT_DATA'}
        changes[wallet]=b-a
    return {'status':'OBSERVED','balance_changes':changes}

def smart_money(closed_pnl):
    values=[number(x) for x in closed_pnl]
    if len(values)<20 or None in values: return {'status':'INSUFFICIENT_DATA'}
    return {'status':'OBSERVED','sample':len(values),'net_pnl':sum(values),'win_rate':sum(x>0 for x in values)/len(values)}

def performance(snapshot):
    pnl=[t['pnl'] for t in snapshot['history'] if t['side']=='SELL']
    return {'closed_trades':len(pnl),'realized_pnl':sum(pnl),'win_rate':sum(x>0 for x in pnl)/len(pnl) if pnl else None}

def supervisor(report):
    if not isinstance(report,dict): return {'status':'UNKNOWN'}
    return {'status':'REVIEW','report_keys':list(report)}

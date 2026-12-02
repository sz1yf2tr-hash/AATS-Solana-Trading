from collections import defaultdict

def whale_activity(transactions, mint):
    """Observed net token balance changes, not verified buys or sells."""
    totals=defaultdict(int); seen=set(); skipped=0
    for tx in transactions:
        try:
            sig=tx['transaction']['signatures'][0]; meta=tx['meta']
            if sig in seen or meta['err'] is not None: continue
            changes=defaultdict(int)
            for field,sign in [('preTokenBalances',-1),('postTokenBalances',1)]:
                for b in meta[field]:
                    if b['mint']==mint:
                        owner=b['owner']; amount=int(b['uiTokenAmount']['amount'])
                        if not owner or amount<0: raise ValueError()
                        changes[owner]+=sign*amount
            seen.add(sig)
            for owner,delta in changes.items(): totals[owner]+=delta
        except (KeyError,TypeError,ValueError,IndexError): skipped+=1
    return {'status':'OBSERVED_ONLY' if seen else 'INSUFFICIENT','transactions':len(seen),'skipped':skipped,'largest_net_changes':[{'owner':o,'raw_delta':v} for o,v in sorted(totals.items(),key=lambda x:abs(x[1]),reverse=True)[:5] if v], 'approved':False}

def social_metadata(pair,mint):
    if pair.get('baseToken',{}).get('address')!=mint or pair.get('chainId')!='solana': return {'status':'IDENTITY_MISMATCH','approved':False}
    info=pair.get('info') or {}
    return {'status':'LINKS_ONLY','social_links':len([x for x in info.get('socials',[]) if isinstance(x,dict) and x.get('url')]),'approved':False}

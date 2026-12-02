"""Single paper-only cycle. Providers are injected; no background process or real orders."""
import time
from .strategy import monitor_positions
from .price_feed import positive

REQUIRED = ('scout', 'charts', 'security', 'holders', 'news', 'sentiment', 'chief', 'risk')

def run_cycle(engine, discover, audit, quote_provider, amount=5, max_candidates=10):
    amount = positive(amount)
    if amount > 10:
        raise ValueError('Trade exceeds limit')
    exits = monitor_positions(engine, quote_provider)
    report = {'exits': exits, 'entries': []}
    if engine.snapshot()['account']['halted'] or any(x['action']=='ERROR' for x in exits):
        return report
    seen = {p['mint'] for p in engine.snapshot()['positions']} | {p['mint'] for p in exits}
    for mint in list(discover())[:max_candidates]:
        if mint in seen:
            continue
        seen.add(mint)
        if len(engine.snapshot()['positions']) >= 3:
            break
        try:
            verdict = audit(mint)
            if not all(verdict.get(k) is True for k in REQUIRED) or verdict.get('skeptic_veto') is not False:
                report['entries'].append(dict(mint=mint, action='REJECT', reason='Agent gate: '+', '.join([k for k in REQUIRED if verdict.get(k) is not True]+(['skeptic'] if verdict.get('skeptic_veto') is not False else []))))
                continue
            quote = quote_provider(mint)
            if quote['mint'] != mint or not 0 <= time.time()-float(quote['received_at']) <= 60 or positive(quote['liquidity_usd']) < 3000:
                raise ValueError('Invalid quote')
            engine.buy(mint, quote['price_eur'], amount, approved=True)
            report['entries'].append(dict(mint=mint, action='BUY'))
        except Exception as exc:
            report['entries'].append(dict(mint=mint, action='REJECT', reason=type(exc).__name__))
    return report

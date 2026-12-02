"""Experimental exit rules based on estimated net liquidation P/L."""
import time
from .price_feed import positive


def evaluate(position, quote, now=None):
    now = time.time() if now is None else now
    if quote['mint'] != position['mint'] or not 0 <= now-float(quote['received_at']) <= 60:
        raise ValueError('Mismatched or expired quote')
    price = positive(quote['price_eur'])
    net = positive(position['quantity'])*price*.995*.997
    cost = positive(position['cost'])
    pnl = net-cost
    pct = 100*pnl/cost
    action = 'SELL' if pct <= -8 or pct >= 15 else 'HOLD'
    return dict(action=action, pnl_eur=pnl, pnl_pct=pct, net_value=net)


def monitor_positions(engine, quote_provider):
    results = []
    for position in engine.snapshot()['positions']:
        mint = position['mint']
        try:
            quote = quote_provider(mint)
            result = evaluate(position, quote)
            if result['action'] == 'SELL':
                result['realized_pnl'] = engine.sell(mint, quote['price_eur'])
            results.append(dict(mint=mint, **result))
        except Exception as exc:
            results.append(dict(mint=mint, action='ERROR', reason=str(exc)))
    return results

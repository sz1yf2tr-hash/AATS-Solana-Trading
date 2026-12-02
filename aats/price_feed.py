"""Read-only market quotes; no order endpoints."""
import json, math, time
from urllib.request import urlopen
from urllib.parse import quote
from datetime import date


def fetch_json(url):
    with urlopen(url, timeout=12) as response:
        return json.load(response)


def positive(value):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError('Invalid market value')
    return value


def eur_rate(fetch=fetch_json):
    data = fetch('https://api.frankfurter.dev/v1/latest?base=USD&symbols=EUR')
    age = (date.today() - date.fromisoformat(data['date'])).days
    if not 0 <= age <= 7:
        raise ValueError('Stale FX rate')
    return positive(data['rates']['EUR'])


def get_quote(mint, fetch=fetch_json, rate=None):
    if not isinstance(mint, str) or not mint.strip():
        raise ValueError('Missing mint')
    pairs = fetch('https://api.dexscreener.com/token-pairs/v1/solana/' + quote(mint, safe=''))
    valid = []
    for p in pairs:
        if p.get('chainId') != 'solana' or (p.get('baseToken') or {}).get('address') != mint:
            continue
        try:
            liquidity = positive((p.get('liquidity') or {}).get('usd'))
            price = positive(p.get('priceUsd'))
        except (ValueError, TypeError):
            continue
        if liquidity >= 3000:
            valid.append((liquidity, price, p.get('pairAddress')))
    if not valid:
        raise ValueError('No eligible market quote')
    liquidity, price, pair = max(valid, key=lambda x: x[0])
    rate = eur_rate(fetch) if rate is None else positive(rate)
    return dict(mint=mint, price_eur=positive(price*rate), liquidity_usd=liquidity, pair=pair, received_at=time.time())

"""Deterministic offline scenario, never connected to live market data."""
import time
from .engine import run_cycle, REQUIRED
from .paper_trading import PaperEngine

DEMO_MINT = 'DEMO-NOT-A-SOLANA-TOKEN'

def run_demo(path):
    ledger = PaperEngine(path)
    if ledger.snapshot()['history']:
        raise ValueError('Demo requires a fresh dedicated database')
    def audit(mint):
        return dict.fromkeys(REQUIRED, True) | {'skeptic_veto': False}
    def quote(price):
        return lambda mint: dict(mint=mint, price_eur=price, liquidity_usd=10000, received_at=time.time())
    entry = run_cycle(ledger, lambda: [DEMO_MINT], audit, quote(1))
    exit_report = run_cycle(ledger, lambda: [], audit, quote(1.25))
    return {'mode':'SYNTHETIC DEMO', 'entry':entry, 'exit':exit_report, 'portfolio':ledger.snapshot()}

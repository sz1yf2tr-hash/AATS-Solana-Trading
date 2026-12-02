import unittest, tempfile, time
from pathlib import Path
from aats.price_feed import get_quote
from aats.strategy import evaluate, monitor_positions
from aats.paper_trading import PaperEngine

class MarketTests(unittest.TestCase):
    def test_quote(self):
        def fetch(url):
            return [dict(chainId='solana',baseToken={'address':'A'},liquidity={'usd':4000},priceUsd='2',pairAddress='P'),dict(chainId='solana',baseToken={'address':'B'},liquidity={'usd':9000},priceUsd='99')]
        self.assertAlmostEqual(get_quote('A',fetch,rate=.9)['price_eur'],1.8)
        with self.assertRaises(ValueError): get_quote('C',fetch,rate=.9)
    def test_exit(self):
        p=dict(mint='A',quantity=10,cost=10)
        for price,action in [(1,'HOLD'),(.8,'SELL'),(1.3,'SELL')]:
            self.assertEqual(evaluate(p,dict(mint='A',price_eur=price,received_at=100),now=100)['action'],action)
        with self.assertRaises(ValueError): evaluate(p,dict(mint='A',price_eur=1,received_at=0),now=100)
    def test_monitor(self):
        with tempfile.TemporaryDirectory() as d:
            e=PaperEngine(str(Path(d)/'db')); e.buy('A',1,10,approved=True)
            self.assertEqual(monitor_positions(e,lambda m: dict(mint=m,price_eur=.8,received_at=time.time()))[0]['action'],'SELL')
            self.assertFalse(e.snapshot()['positions'])

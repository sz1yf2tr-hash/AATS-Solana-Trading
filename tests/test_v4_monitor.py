import unittest
from aats.v4_monitor import market_diagnostics, summarize_cycles
class MonitorTests(unittest.TestCase):
    def test_drop(self):
        r=market_diagnostics({'m':{'pair':'p','liquidity':10000}},{'m':{'pair':'p','liquidity':6000,'volume24h':1000}})[0]
        self.assertEqual(r['liquidity']['status'],'WARNING')
    def test_pair_change(self):
        r=market_diagnostics({'m':{'pair':'a','liquidity':10000}},{'m':{'pair':'b','liquidity':6000}})[0]
        self.assertIsNone(r['liquidity']['drop_fraction'])
    def test_empty(self):
        self.assertEqual(summarize_cycles([],{'history':[]})['buys'],0)
    def test_missing(self):
        self.assertEqual(market_diagnostics({}, {'m':{}})[0]['volume']['status'],'INSUFFICIENT_DATA')

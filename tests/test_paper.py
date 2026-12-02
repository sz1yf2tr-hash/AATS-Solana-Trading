import unittest,tempfile
from pathlib import Path
from aats.paper_trading import PaperEngine
class TestPaper(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=str(Path(self.tmp.name)/'ledger.db'); self.e=PaperEngine(self.path)
    def test_roundtrip(self):
        self.e.buy('A',1,10,approved=True); self.assertEqual(self.e.snapshot()['account']['cash'],90)
        pnl=self.e.sell('A',1); self.assertLess(pnl,0); self.assertAlmostEqual(self.e.snapshot()['account']['cash'],100+pnl)
    def test_persistence(self):
        self.e.buy('A',1,5,approved=True); self.assertEqual(PaperEngine(self.path).snapshot()['account']['cash'],95)
    def test_limits(self):
        for a in [0,-1,11,float('nan')]:
            with self.assertRaises(ValueError): self.e.buy('A',1,a,approved=True)
        for m in 'ABC': self.e.buy(m,1,10,approved=True)
        with self.assertRaises(ValueError): self.e.buy('D',1,1,approved=True)
    def test_gate_duplicate_halt(self):
        with self.assertRaises(ValueError): self.e.buy('A',1,5)
        self.e.buy('A',1,5,approved=True)
        with self.assertRaises(ValueError): self.e.buy('A',1,5,approved=True)
        self.e.halt()
        with self.assertRaises(ValueError): self.e.buy('B',1,5,approved=True)
        self.e.sell('A',1)
    def test_daily_loss(self):
        self.e.buy('A',1,10,approved=True); self.e.sell('A',.5)
        with self.assertRaises(ValueError): self.e.buy('B',1,5,approved=True)

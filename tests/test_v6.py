import unittest,tempfile
from pathlib import Path
from aats.paper_trading import PaperEngine
from aats.v6_persistence import checkpoint,restore,record_cycle,cycle_count
class Persistence(unittest.TestCase):
    def test_restore(self):
        with tempfile.TemporaryDirectory() as d:
            a,b,c=[Path(d)/x for x in ('a','b','c')]; e=PaperEngine(a); e.buy('test',1,5,approved=True); e.halt(); record_cycle(a,{'status':'OK'}); checkpoint(a,b); self.assertTrue(restore(b,c)); self.assertEqual(e.snapshot(),PaperEngine(c).snapshot()); self.assertEqual(cycle_count(c),1)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a'; PaperEngine(a)
            with self.assertRaises(ValueError): restore(a,a)
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(restore(Path(d)/'a',Path(d)/'b'))

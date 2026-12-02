import unittest, tempfile, sqlite3, json
from pathlib import Path
from aats.v6_persistence import record_cycle, checkpoint, restore, cycle_count
from aats.paper_trading import PaperEngine
class V7(unittest.TestCase):
    def test_nonfinite_log(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'db'; PaperEngine(db); record_cycle(db, {'diagnostics':[float('nan'),float('inf')]})
            with sqlite3.connect(db) as c: self.assertEqual(json.loads(c.execute('select result from cycle_log').fetchone()[0]), {'diagnostics':[None,None]})
    def test_six_checkpoints(self):
        with tempfile.TemporaryDirectory() as d:
            a,b,c=[Path(d)/x for x in ('a','b','c')]; e=PaperEngine(a); e.buy('synthetic',1,5,approved=True)
            for i in range(6): record_cycle(a,{'cycle':i}); checkpoint(a,b)
            restore(b,c); self.assertEqual(cycle_count(c),6); self.assertEqual(e.snapshot(),PaperEngine(c).snapshot())

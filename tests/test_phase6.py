import tempfile, unittest
from pathlib import Path
from aats.demo import run_demo
from aats.holder_audit import audit_snapshot
from aats.diagnostics import holder_gate

class Phase6(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as d:
            r=run_demo(str(Path(d)/'demo.db'))
            self.assertEqual(r['entry']['entries'][0]['action'],'BUY')
            self.assertEqual(len(r['portfolio']['positions']),0)
            self.assertGreater(r['portfolio']['account']['cash'],100)
    def test_complete(self):
        a=[dict(address=str(i),owner=str(i),amount=1) for i in range(20)]
        self.assertTrue(holder_gate(audit_snapshot(a,20,complete=True)))
    def test_missing(self):
        self.assertFalse(holder_gate(audit_snapshot([],20,complete=True)))
    def test_duplicate(self):
        a=dict(address='a',owner='b',amount=1)
        self.assertFalse(holder_gate(audit_snapshot([a,a],2,complete=True)))
    def test_owner_aggregation(self):
        a=[dict(address=str(i),owner='same',amount=1) for i in range(20)]
        self.assertFalse(holder_gate(audit_snapshot(a,20,complete=True)))

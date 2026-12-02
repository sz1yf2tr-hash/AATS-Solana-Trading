import unittest
from aats.diagnostics import holder_gate, security_gate

class DiagnosticsTests(unittest.TestCase):
    def test_partial(self):
        self.assertFalse(holder_gate(dict(top5_holder_pct=10,top10_holder_pct=20,complete_holder_audit=False)))
    def test_complete(self):
        self.assertTrue(holder_gate(dict(top5_holder_pct=10,top10_holder_pct=20,complete_holder_audit=True)))
    def test_concentration(self):
        self.assertFalse(holder_gate(dict(top5_holder_pct=30,top10_holder_pct=40,complete_holder_audit=True)))
    def test_nan(self):
        self.assertFalse(holder_gate(dict(top5_holder_pct=float('nan'),top10_holder_pct=40,complete_holder_audit=True)))
    def test_security(self):
        r=dict(security_status='DATA_RETRIEVED',program='SPL_TOKEN',mint_authority_revoked=True,freeze_authority_revoked=True,extensions_verified=True,extensions=[])
        self.assertTrue(security_gate(r))
        r['extensions']=['unknown']
        self.assertFalse(security_gate(r))

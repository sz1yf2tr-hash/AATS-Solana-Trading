import unittest
from aats.ai_strategist import assess
class AI(unittest.TestCase):
    def test_missing(self):
        self.assertFalse(assess({},'', '')['approved'])
    def test_error(self):
        def fail(*a,**k): raise RuntimeError()
        self.assertFalse(assess({},'test','model',fail)['approved'])
    def test_response(self):
        class R:
            def raise_for_status(self): pass
            def json(self): return {'choices':[{'message':{'content':'{"approved":true,"reason":"ok"}'}}]}
        def post(*a,**k):
            self.assertNotIn('secret',str(k['json']))
            return R()
        self.assertTrue(assess(dict.fromkeys(('scout','charts','security','holders','news','sentiment','chief','risk'),True) | {'skeptic_veto':False,'secret':'hidden'},'test','model',post)['approved'])

    def test_incomplete_gate(self):
        def post(*a,**k): self.fail('Must not call AI')
        self.assertEqual(assess({'scout':True},'test','model',post)['reason'],'AGENT_GATE_REJECTED')

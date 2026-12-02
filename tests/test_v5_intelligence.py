import unittest
from aats.v5_intelligence import whale_activity,social_metadata
class V5(unittest.TestCase):
    def test_empty(self): self.assertEqual(whale_activity([], 'm')['status'],'INSUFFICIENT')
    def test_delta(self):
        def b(a): return {'mint':'m','owner':'o','uiTokenAmount':{'amount':str(a)}}
        tx={'transaction':{'signatures':['s']},'meta':{'err':None,'preTokenBalances':[b(3)],'postTokenBalances':[b(8)]}}
        r=whale_activity([tx,tx],'m'); self.assertEqual(r['transactions'],1); self.assertEqual(r['largest_net_changes'][0]['raw_delta'],5); self.assertFalse(r['approved'])
    def test_bad(self): self.assertEqual(whale_activity([{}],'m')['skipped'],1)
    def test_social(self): self.assertFalse(social_metadata({'chainId':'solana','baseToken':{'address':'m'},'info':{'socials':[{'url':'x'}]}},'m')['approved'])

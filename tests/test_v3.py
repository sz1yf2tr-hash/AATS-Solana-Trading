import unittest
from aats.diagnostics import security_gate
from aats.live_evidence import full_holder_report
class V3Tests(unittest.TestCase):
    def test_extensions(self):
        r=dict(security_status='DATA_RETRIEVED',program='TOKEN_2022',mint_authority_revoked=True,freeze_authority_revoked=True,extensions_verified=True,extensions=['metadataPointer','tokenMetadata'])
        self.assertTrue(security_gate(r))
        r['extensions'].append('transferHook')
        self.assertFalse(security_gate(r))
    def test_retry(self):
        count=[0]
        def call(url,method,params):
            if method=='getTokenSupply':
                count[0]+=1
                return {'context':{'slot':10},'value':{'amount':'100'}}
            return {'context':{'slot':11 if count[0]==1 else 10},'value':[{'pubkey':'a','account':{'data':{'parsed':{'info':{'mint':'m','owner':'o','tokenAmount':{'amount':'100'}}}}}}]}
        self.assertTrue(full_holder_report('rpc','m','SPL_TOKEN',call)['complete_holder_audit'])
        self.assertEqual(count[0],2)

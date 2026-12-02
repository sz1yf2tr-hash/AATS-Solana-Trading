import unittest
import tempfile
from pathlib import Path
from aats.live_evidence import full_holder_report, file_sentiment_provider

class EvidenceTests(unittest.TestCase):
    def test_reconciled(self):
        def call(url, method, params):
            if method == 'getTokenSupply':
                return {'context':{'slot':10},'value':{'amount':'100'}}
            return {'context':{'slot':10},'value':[{'pubkey':'a','account':{'data':{'parsed':{'info':{'mint':'m','owner':'o','tokenAmount':{'amount':'100'}}}}}}]}
        result=full_holder_report('rpc','m','SPL_TOKEN',call)
        self.assertTrue(result['complete_holder_audit'])
        self.assertEqual(result['top5_holder_pct'],100)
    def test_slot_mismatch(self):
        def call(url,method,params):
            return {'context':{'slot':10 if method=='getTokenSupply' else 11},'value':{'amount':'100'}}
        self.assertFalse(full_holder_report('rpc','m','SPL_TOKEN',call)['complete_holder_audit'])
    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(file_sentiment_provider(Path(d)/'missing.json')('m'),[])

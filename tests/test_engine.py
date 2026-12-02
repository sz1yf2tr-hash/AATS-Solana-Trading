import tempfile, time, unittest
from pathlib import Path
from aats.paper_trading import PaperEngine
from aats.engine import run_cycle, REQUIRED
from aats.sentiment import analyse_sentiment

class CycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.engine=PaperEngine(str(Path(self.tmp.name)/'paper.db'))
    def tearDown(self): self.tmp.cleanup()
    def quote(self,m): return dict(mint=m,price_eur=1,liquidity_usd=5000,received_at=time.time())
    def audit(self,m): return dict.fromkeys(REQUIRED,True)|{'skeptic_veto':False}
    def test_buy(self):
        r=run_cycle(self.engine,lambda:['a','a'],self.audit,self.quote)
        self.assertEqual(len(r['entries']),1)
        self.assertEqual(self.engine.snapshot()['account']['cash'],95)
    def test_missing_agent(self):
        r=run_cycle(self.engine,lambda:['a'],lambda m:{},self.quote)
        self.assertEqual(r['entries'][0]['action'],'REJECT')
    def test_halt(self):
        self.engine.halt()
        self.assertEqual(run_cycle(self.engine,lambda:['a'],self.audit,self.quote)['entries'],[])
    def test_sentiment_missing(self): self.assertFalse(analyse_sentiment()['approved'])
    def test_sentiment_valid(self):
        self.assertTrue(analyse_sentiment([dict(source=s,score=.5,timestamp=time.time()) for s in 'abc'])['approved'])

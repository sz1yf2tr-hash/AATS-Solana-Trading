import json
import tempfile
import threading
import unittest
from pathlib import Path
from aats.worker import run_worker

class WorkerTests(unittest.TestCase):
    def test_success(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'status.json'
            self.assertTrue(run_worker(lambda: {'entries':[]}, threading.Event(), p, once=True))
            self.assertEqual(json.loads(p.read_text())['state'],'OK')
    def test_failure_redacted(self):
        def fail(): raise RuntimeError('secret')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'status.json'
            self.assertFalse(run_worker(fail, threading.Event(), p, once=True))
            self.assertNotIn('secret',p.read_text())
    def test_stop(self):
        stop=threading.Event(); stop.set()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'status.json'
            self.assertTrue(run_worker(lambda: self.fail(), stop, p))
            self.assertFalse(p.exists())
    def test_interval(self):
        with self.assertRaises(ValueError): run_worker(lambda: {}, threading.Event(), 'unused', 0)

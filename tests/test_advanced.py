import unittest
from aats.advanced import *
class AdvancedTests(unittest.TestCase):
    def test_liquidity(self): self.assertEqual(liquidity_monitor(6000,10000)['status'],'WARNING')
    def test_manipulation(self): self.assertEqual(manipulation_detector(1000000,10000)['status'],'WARNING')
    def test_missing(self): self.assertEqual(manipulation_detector(10,0)['status'],'INSUFFICIENT_DATA')
    def test_whales(self): self.assertEqual(whale_tracker({'a':10},{'a':5})['balance_changes']['a'],-5)
    def test_smart(self): self.assertEqual(smart_money([1]*19)['status'],'INSUFFICIENT_DATA')
    def test_performance(self): self.assertEqual(performance({'history':[]})['win_rate'],None)
    def test_supervisor(self): self.assertEqual(supervisor(None)['status'],'UNKNOWN')

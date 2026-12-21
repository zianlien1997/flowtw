import unittest,pandas as pd
from pipeline.benchmark import normalize
from pipeline.backtest import evaluate
import test_finance
class Benchmark(unittest.TestCase):
 def test_official_validation(self):
  r={'Date':'1151218','OpeningIndex':'100','HighestIndex':'110','LowestIndex':'90','ClosingIndex':'105'}
  self.assertEqual(normalize([r])[0]['close'],105)
  with self.assertRaises(ValueError):normalize([r,r])
 def test_excess_and_unknown_flag(self):
  d=test_finance.Finance().frame();s=pd.DataFrame([{'date':'2026-01-01','code':'1234'}]);b=pd.DataFrame([{'date':x,'open':100,'close':110} for x in d.date]);r=evaluate(d,s,horizons=(1,),benchmark=b);self.assertLess(r['excess_mean'],-.1)
  d['tradable']=d.tradable.astype(object);d.loc[d.date=='2026-01-02','tradable']=None;self.assertEqual(evaluate(d,s,horizons=(1,))['samples'],0)
 def test_nan_cost(self):
  with self.assertRaises(ValueError):evaluate(test_finance.Finance().frame(),pd.DataFrame(),fee=float('nan'))

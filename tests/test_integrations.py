import unittest
import pandas as pd
from pipeline.industry import aggregate
from pipeline.core import enrich
import test_finance
class Integrations(unittest.TestCase):
 def test_industry(self):
  r=aggregate(enrich(test_finance.Finance().frame()));self.assertEqual(r.iloc[-1].five,200);self.assertEqual(r.iloc[-1].covered_stocks,1);self.assertEqual(r.iloc[-1].concentration,1)
 def test_missing_industry(self):
  d=test_finance.Finance().frame();d.net=None;r=aggregate(enrich(d));self.assertTrue(pd.isna(r.iloc[-1].net_amount));self.assertTrue(pd.isna(r.iloc[-1].five))
 def test_backtest_statistics(self):
  from pipeline.backtest import evaluate
  d=test_finance.Finance().frame();r=evaluate(d,pd.DataFrame([{'date':'2026-01-01','code':'1234','score':75}]),horizons=(5,));self.assertEqual(r['score_bands'][0]['count'],1);self.assertLessEqual(r['event_drawdown_mean'],0)
 def test_invalid_backtest_inputs(self):
  from pipeline.backtest import evaluate
  d=test_finance.Finance().frame();s=pd.DataFrame([{'date':'2026-01-01','code':'1234'}])
  with self.assertRaises(ValueError):evaluate(d,s,horizons=(0,))
  with self.assertRaises(ValueError):evaluate(pd.concat([d,d]),s)

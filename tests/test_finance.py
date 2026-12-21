import unittest
import pandas as pd
from pipeline.core import ratio,enrich,score,WEIGHTS
from pipeline.backtest import evaluate
from pipeline.update import date,normalize
class Finance(unittest.TestCase):
 def frame(self,n=26):
  return pd.DataFrame([dict(date=f'2026-01-{i:02}',code='1234',industry_code='01',close=10,open=10,high=11,low=9,volume=100,turnover=1000,shares=1000,foreign=2,trust=3,dealer=-1,net=4,tradable=True,action_verified=True) for i in range(1,n+1)])
 def test_units(self):
  r=enrich(self.frame());self.assertEqual(r.iloc[-1].net_amount,40);self.assertEqual(r.iloc[-1].five,200);self.assertEqual(r.iloc[-1].volume_factor,1)
 def test_zero(self):self.assertIsNone(ratio(1,0));self.assertIsNone(ratio(None,2))
 def test_missing_day(self):
  d=self.frame();other=d.copy();other.code='5678';d=d[d.date!='2026-01-24'];r=enrich(pd.concat([d,other]));self.assertTrue(pd.isna(r[(r.code=='1234')&(r.date=='2026-01-26')].iloc[0].five))
 def test_scores(self):
  d=enrich(self.frame());r=score(d.tail(1));self.assertTrue(0<=r.iloc[0].score<=100)
  self.assertTrue(pd.isna(score(d.head(1)).iloc[0].score))
  with self.assertRaises(ValueError):score(d,{k:0 for k in WEIGHTS})
 def test_no_lookahead(self):
  d=self.frame();s=pd.DataFrame([{'date':'2026-01-01','code':'1234'}]);r=evaluate(d,s,horizons=(1,));self.assertEqual(r['samples'],1);self.assertLess(r['by_horizon'][0]['mean'],0)
  d.loc[d.date=='2026-01-02','action_verified']=False;self.assertEqual(evaluate(d,s,horizons=(1,))['samples'],0)
 def test_insufficient_future(self):
  self.assertEqual(evaluate(self.frame(),pd.DataFrame([{'date':'2026-01-26','code':'1234'}]))['samples'],0)
 def test_date(self):self.assertEqual(date('1151218'),'2026-12-18')
 def test_reject_empty(self):
  with self.assertRaises((ValueError,KeyError)):normalize({'listed_companies':[],'listed_quotes':[],'otc_companies':[],'otc_quotes':[],'otc_flow':[]})
if __name__=='__main__':unittest.main()

class WalkForward(unittest.TestCase):
 def test_fold_alignment(self):
  from pipeline.backtest import walk_forward
  d=Finance().frame();s=pd.DataFrame([{'date':x,'code':'1234'} for x in d.date]);r=walk_forward(d,s,train_days=10,test_days=5,horizons=(1,))
  self.assertTrue(all(f['train_end']<f['test_start']<=f['test_end'] for f in r['folds']))

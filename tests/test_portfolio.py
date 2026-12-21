import unittest,pandas as pd
from pipeline.portfolio import simulate
from pipeline.batch import signals_for,run_batch
from pipeline.core import enrich
import test_finance
class Portfolio(unittest.TestCase):
 def prices(self):return test_finance.Finance().frame(8)
 def signals(self):return pd.DataFrame([{'date':'2026-01-01','code':'1234','priority':1}])
 def test_next_day_cost_and_cash(self):
  r=simulate(self.prices(),self.signals());self.assertEqual(r['trades'][0]['date'],'2026-01-02');self.assertTrue(all(x['cash']>=-1e-8 for x in r['curve']));self.assertLess(r['total_return'],0);self.assertLess(r['max_drawdown'],0)
 def test_missing_flags_reject(self):
  d=self.prices();d['action_verified']=False;self.assertEqual(simulate(d,self.signals())['status'],'資料不足')
 def test_nontradable_no_fill(self):
  d=self.prices();d['tradable']=False;self.assertEqual(simulate(d,self.signals())['trades'],[])
 def test_no_future_signal(self):
  d=self.prices();s=self.signals();s['date']='2026-01-08';self.assertEqual(simulate(d,s)['trades'],[])
 def test_missing_held_price_reject(self):
  d=self.prices();other=d.copy();other.code='5678';d=d[d.date!='2026-01-03'];r=simulate(pd.concat([d,other]),self.signals());self.assertEqual(r['status'],'資料不足')
 def test_batch_factor_and_refusal(self):
  d=enrich(self.prices());s=signals_for(d,'intensity');self.assertEqual(len(s),8);d['action_verified']=False;r=run_batch(d,train_days=3,test_days=2);self.assertEqual(len(r['strategies']),10);self.assertEqual(r['strategies']['intensity']['portfolio']['status'],'資料不足')
 def test_no_future_changes_prior_curve(self):
  d=self.prices();s=self.signals();a=simulate(d,s);d.loc[d.date=='2026-01-08','close']=1000;b=simulate(d,s);self.assertEqual(a['curve'][:6],b['curve'][:6])
 def test_batch_portfolio_oos(self):
  d=enrich(self.prices());r=run_batch(d,train_days=3,test_days=2)
  self.assertTrue(all(x['train_end']<x['test_start']<=x['test_end'] for x in r['strategies']['intensity']['portfolio_walk_forward']))
 def test_portfolio_drawdown_exact(self):
  d=self.prices().iloc[:3].copy();d.loc[d.date=='2026-01-03','close']=5;s=pd.DataFrame([{'date':'2026-01-01','code':'1234','priority':1},{'date':'2026-01-02','code':'1234','priority':1}]);r=simulate(d,s,initial=1000,fee=0,tax=0,slippage=0,lot=1);self.assertEqual(r['max_drawdown'],-.5);self.assertEqual(r['total_return'],-.5)

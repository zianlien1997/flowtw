import unittest
import pandas as pd
from pipeline.flows import calculate,market_days

def frame(n=6):
    return pd.DataFrame([dict(date=day.date().isoformat(),code='1234',name='測試公司',market='上櫃',close=10,volume=100,turnover=1000*(i+1),foreign=2,trust=3,dealer=-1,net=4) for i,day in enumerate(pd.bdate_range('2026-01-01',periods=n))])

class Flows(unittest.TestCase):
    def test_daily_units_and_no_double_count(self):
        row=calculate(frame()).iloc[0]
        self.assertEqual(row.average,10)
        self.assertEqual(row.foreign_amount,20)
        self.assertEqual(row.trust_amount,30)
        self.assertEqual(row.dealer_amount,-10)
        self.assertEqual(row.net_amount,40)
    def test_five_sum_uses_each_daily_average(self):
        result=calculate(frame())
        self.assertEqual(result.iloc[-1].foreign_five,400)
        self.assertEqual(result.iloc[-1].net_five,800)
        self.assertTrue(result.iloc[:4].net_five.isna().all())
    def test_missing_market_day_is_not_last_five_records(self):
        a=frame();b=frame();b.code='5678'
        a=a.drop(index=2)
        row=calculate(pd.concat([a,b])).query("code=='1234'").iloc[-1]
        self.assertTrue(pd.isna(row.foreign_five))
    def test_missing_investor_does_not_erase_other_investor(self):
        d=frame();d.loc[2,'foreign']=None;r=calculate(d).iloc[-1]
        self.assertTrue(pd.isna(r.foreign_five))
        self.assertEqual(r.trust_five,600)
        self.assertTrue(pd.isna(r.net_five))
    def test_zero_volume_not_zero_flow(self):
        d=frame();d.loc[0,'volume']=0;r=calculate(d).iloc[0]
        self.assertTrue(pd.isna(r.average));self.assertTrue(pd.isna(r.net_amount))
    def test_zero_flow_is_valid_and_not_missing(self):
        d=frame();d[['foreign','trust','dealer','net']]=0;r=calculate(d).iloc[-1]
        self.assertEqual(r.foreign_five,0);self.assertEqual(r.net_amount,0)
    def test_future_data_cannot_change_previous_amounts(self):
        d=frame();a=calculate(d).iloc[4];d.loc[5,'turnover']=999999;b=calculate(d).iloc[4]
        self.assertEqual(a.net_five,b.net_five)
    def test_listed_missing_not_zero(self):
        d=frame();d[['foreign','trust','dealer','net']]=None;r=calculate(d).iloc[-1]
        self.assertTrue(pd.isna(r.net_amount));self.assertTrue(pd.isna(r.net_five))
    def test_day_missing_for_whole_market_blocks_five_sum(self):
        d=frame(6).drop(index=2);r=calculate(d).iloc[-1]
        self.assertTrue(pd.isna(r.net_five));self.assertEqual(r.net_amount,240)
    def test_official_closure_is_not_a_gap(self):
        d=frame(6).drop(index=2);r=calculate(d,{'2026-01-05':'休市'}).iloc[-1]
        self.assertEqual(r.net_five,40+80+160+200+240)
    def test_window_skips_weekends_and_closures_but_keeps_traded_days(self):
        self.assertEqual(market_days('2026-12-23','2026-12-28',closed={'2026-12-25'}),['2026-12-23','2026-12-24','2026-12-28'])
        self.assertEqual(market_days('2026-12-25','2026-12-26',known=['2026-12-26'],closed={'2026-12-25'}),['2026-12-26'])

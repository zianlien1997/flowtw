import unittest
import pandas as pd
from pipeline.flows import calculate
from pipeline.recover import FLOW_KEYS,build
from pipeline.validation import validate_history
from test_flows import frame
def quote(code='3105',close='105',change='5.00 ',day='1151223'):return {'Date':day,'SecuritiesCompanyCode':code,'CompanyName':'測試','Close':close,'Change':change}
def flow(code='3105',values=('1,000','-200','50','850'),day='1151222'):return {'Date':day,'SecuritiesCompanyCode':code,**dict(zip(FLOW_KEYS.values(),values))}
MASTER=[{'SecuritiesCompanyCode':c,'SecuritiesIndustryCode':'01','IssueShares':'1'} for c in ('3105','3106','3107')]
class Recover(unittest.TestCase):
    def test_previous_close_is_derived_and_marked(self):
        d=build('2026-12-22',[quote()],MASTER,[flow()],min_rows=1);r=d.iloc[0]
        self.assertEqual((r.date,r.close,r.price_estimate,r.net),('2026-12-22',100,100,850));self.assertTrue(pd.isna(r.volume))
        validate_history(d);self.assertEqual(calculate(d).iloc[0].net_amount,85000)
    def test_ex_dividend_untraded_and_no_flow_are_not_guessed(self):
        quotes=[quote(),quote('3106',change='除息 '),quote('3107',close=' ---',change='--- '),quote('9999')]
        self.assertEqual(list(build('2026-12-22',quotes,MASTER,[flow(),flow('3106'),flow('3107')],min_rows=1).code),['3105'])
    def test_wrong_dates_and_totals_rejected(self):
        for quotes,flows in [([quote(day='1151224')],[flow()]),([quote()],[flow(day='1151221')]),([quote()],[flow(values=('1','1','1','9'))])]:
            with self.assertRaises(ValueError):build('2026-12-22',quotes,MASTER,flows,min_rows=1)
        self.assertEqual(len(build('2026-12-24',[quote(day='1151228')],MASTER,[flow(day='1151224')],{'2026-12-25'},1)),1)
    def test_estimate_does_not_replace_real_average(self):
        d=frame(5);d['price_estimate']=float('nan');self.assertEqual(calculate(d).iloc[-1].net_five,600)
        d.loc[1,'price_estimate']=20
        with self.assertRaises(ValueError):validate_history(d)
        d=d.astype({'volume':float,'turnover':float});d.loc[1,['volume','turnover']]=float('nan');validate_history(d)
        self.assertEqual(calculate(d).iloc[-1].net_five,600)

import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
from pipeline.validation import guard_date,validate_history
from pipeline.update import date,normalize
from test_flows import frame
def raw_market():
    day=datetime.now(ZoneInfo('Asia/Taipei')).strftime('%Y%m%d')
    listed=[str(c) for c in range(1101,2001)];otc=[str(c) for c in range(3001,3701)]
    return {
        'listed_companies':[{'公司代號':c,'產業別':'01'} for c in listed],
        'listed_quotes':[dict(Date=day,Code=c,Name='測試',OpeningPrice='99',HighestPrice='101',LowestPrice='98',ClosingPrice='100',TradeVolume='1000',TradeValue='100000') for c in listed],
        'otc_companies':[{'SecuritiesCompanyCode':c,'SecuritiesIndustryCode':'01'} for c in otc],
        'otc_quotes':[dict(Date=day,SecuritiesCompanyCode=c,CompanyName='測試',Open='99',High='101',Low='98',Close='100',TradingShares='1000',TransactionAmount='100000') for c in otc],
        'otc_flow':[{'Date':day,'SecuritiesCompanyCode':c,'ForeignInvestorsInclude MainlandAreaInvestors-Difference':'10','SecuritiesInvestmentTrustCompanies-Difference':'5','Dealers-Difference':'-3','TotalDifference':'12'} for c in otc]}
LISTED=['OpeningPrice','HighestPrice','LowestPrice','ClosingPrice','TradeVolume','TradeValue']
OTC=['Open','High','Low','Close','TradingShares','TransactionAmount']
class Validation(unittest.TestCase):
    def test_date_regression(self):
        with self.assertRaises(ValueError):guard_date('2026-12-17','2026-12-18')
        guard_date('2026-12-18','2026-12-18')
    def test_duplicate_history_rejected(self):
        d=frame();validate_history(d)
        with self.assertRaises(ValueError):validate_history(pd.concat([d,d]))
    def test_negative_and_infinite_rejected(self):
        for value in [-1,float('inf'),float('nan')]:
            d=frame();d['turnover']=d.turnover.astype(float);d.loc[0,'turnover']=value
            with self.assertRaises(ValueError):validate_history(d)
    def test_roc_date(self):self.assertEqual(date('1151218'),'2026-12-18')
    def test_empty_source_rejected(self):
        with self.assertRaises((ValueError,KeyError)):normalize({'listed_companies':[],'listed_quotes':[],'otc_companies':[],'otc_quotes':[],'otc_flow':[]})
    def test_fully_blank_quote_is_skipped_without_filling_zero(self):
        raw=raw_market();raw['listed_quotes'][0].update(dict.fromkeys(LISTED,''));raw['otc_quotes'][0].update(dict.fromkeys(OTC,' '))
        d=normalize(raw)
        self.assertEqual(len(d),1598);self.assertFalse({'1101','3001'}&set(d.code));self.assertTrue((d.volume>0).all())
    def test_partial_missing_or_malformed_quote_is_rejected(self):
        broken=[{'TradeVolume':''},{'TradeValue':''},{'TradeVolume':'','TradeValue':''},{'TradeVolume':'-1'},{'TradeVolume':'abc'},dict.fromkeys(LISTED,None)]
        for change in broken:
            with self.subTest(change=change):
                raw=raw_market();raw['listed_quotes'][0].update(change)
                with self.assertRaisesRegex(ValueError,'單位或數值錯誤'):normalize(raw)
    def test_mostly_blank_market_is_still_incomplete(self):
        raw=raw_market()
        for r in raw['listed_quotes'][:500]:r.update(dict.fromkeys(LISTED,''))
        with self.assertRaisesRegex(ValueError,'資料不完整'):normalize(raw)

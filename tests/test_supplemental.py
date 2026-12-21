import unittest
from pipeline.supplemental import margin,actions
class Supplemental(unittest.TestCase):
 def test_margin_ratio_not_fake_shares(self):
  r={'SecuritiesCompanyCode':'1234','Date':'1151218','MarginPurchaseBalance':'120','MarginPurchaseBalancePreviousDay':'100','ShortSaleBalance':'0','ShortSaleBalancePreviousDay':'0'}
  out=margin([r],'2026-12-18',{'1234'})['1234'];self.assertEqual(out['margin_change_ratio'],.2);self.assertIsNone(out['margin_shares']);self.assertIsNone(out['short_change_ratio'])
  with self.assertRaises(ValueError):margin([r],'2026-12-17',{'1234'})
 def test_action_filter(self):
  r={'SecuritiesCompanyCode':'1234','CompanyName':'測試','ExRrightsExDividendDate':'1151218','ExRrightsExDividend':'除息','CashDividend':'2'}
  self.assertEqual(actions([r],{'1234'})[0]['cash_dividend'],2);self.assertEqual(actions([r],{'5678'}),[])
 def test_listed_filename_date(self):
  from pipeline.supplemental import listed_margin
  text='股票代號,融資今日餘額,融資前日餘額,融券今日餘額,融券前日餘額\n1234,110,100,0,0\n'
  r=listed_margin(text,'attachment; filename="MI_MARGN_MS_20261218.csv"','2026-12-18',{'1234'});self.assertEqual(r['1234']['margin_change_ratio'],.1)
  with self.assertRaises(ValueError):listed_margin(text,'','2026-12-18',{'1234'})
  with self.assertRaises(ValueError):listed_margin(text,'MI_MARGN_MS_20261217.csv','2026-12-18',{'1234'})
 def test_listed_blank_not_zero(self):
  from pipeline.supplemental import listed_margin
  text='股票代號,融資今日餘額,融資前日餘額,融券今日餘額,融券前日餘額\n1234,110,100,,20\n'
  r=listed_margin(text,'MI_MARGN_MS_20261218.csv','2026-12-18',{'1234'})['1234'];self.assertEqual(r['margin_change_ratio'],.1);self.assertIsNone(r['short_change_ratio'])

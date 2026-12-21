import unittest
import pandas as pd
from pipeline.validation import guard_date,validate_history
from pipeline.update import date,normalize
from test_flows import frame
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

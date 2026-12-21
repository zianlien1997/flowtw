import unittest
import pandas as pd
from pipeline.validation import guard_date,validate_history
import test_finance
class Validation(unittest.TestCase):
 def test_date_regression(self):
  with self.assertRaises(ValueError):guard_date('2026-12-17','2026-12-18')
  guard_date('2026-12-18','2026-12-18')
 def test_archive_rejects_invalid(self):
  d=test_finance.Finance().frame();d['market']='上市';validate_history(d)
  with self.assertRaises(ValueError):validate_history(pd.concat([d,d]))
  d.loc[0,'turnover']=-1
  with self.assertRaises(ValueError):validate_history(d)

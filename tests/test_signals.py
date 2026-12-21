import json,unittest
import pandas as pd
from pipeline.signals import detect
class Signals(unittest.TestCase):
 def test_conditions_and_json(self):
  r=dict(code='1234',five=100,persistence=.8,return5=.02,intensity=.3,volume_factor=2,turnover=1e8,sell_days=0,previous_intensity=.1)
  s=detect(pd.DataFrame([r]));self.assertTrue(s[0]['accumulation']);self.assertFalse(s[0]['distribution']);json.dumps(s,allow_nan=False)
 def test_negative_volume_direction(self):
  from pipeline.core import enrich
  from test_finance import Finance
  d=Finance().frame();d.net=-4;d.loc[d.index[-1],'turnover']=2000
  self.assertLess(enrich(d).iloc[-1].volume_signal,0)

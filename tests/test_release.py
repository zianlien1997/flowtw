import copy,json,unittest
from pipeline.flows import calculate
from pipeline.release import validate_payload
from test_flows import frame

def payload():
    d=frame(5);return dict(schema_version=2,date=d.iloc[-1].date,version='abcdef123456',history_days=5,five_dates=list(d.date),five_missing=[],rows=json.loads(calculate(d).tail(1).to_json(orient='records')))
class Release(unittest.TestCase):
    def test_complete_payload(self):self.assertEqual(validate_payload(payload(),1)['stocks'],1)
    def test_empty_rejected(self):
        d=payload();d['rows']=[]
        with self.assertRaises(ValueError):validate_payload(d,1)
    def test_incomplete_five_rejected(self):
        d=payload();d['history_days']=1;d['five_dates']=[d['date']]
        with self.assertRaises(ValueError):validate_payload(d,1)
        d=payload();d['five_missing']=d['five_dates'][1:2]
        with self.assertRaisesRegex(ValueError,'不足五日'):validate_payload(d,1)
        for key in ('foreign','trust','dealer','net'):d['rows'][0][key+'_five']=None
        self.assertEqual(validate_payload(d,1)['stocks'],1)
    def test_invalid_total_rejected(self):
        d=payload();d['rows'][0]['net_amount']=999
        with self.assertRaises(ValueError):validate_payload(d,1)
    def test_missing_columns_rejected(self):
        d=payload();del d['rows'][0]['foreign_five']
        with self.assertRaises(ValueError):validate_payload(d,1)
    def test_mismatched_date_and_duplicate_rejected(self):
        d=payload();d['rows'][0]['date']='2026-01-01'
        with self.assertRaises(ValueError):validate_payload(d,1)
        d=payload();d['rows']*=2
        with self.assertRaises(ValueError):validate_payload(d,1)
    def test_missing_investor_does_not_allow_total(self):
        d=payload();d['rows'][0]['foreign_amount']=None
        with self.assertRaises(ValueError):validate_payload(d,1)

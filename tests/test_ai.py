import unittest,tempfile
from pathlib import Path
from pipeline.ai import generate,validate
class AI(unittest.TestCase):
 def env(self):return {'AI_ENABLED':'true','CF_FREE_PLAN_CONFIRMED':'true','CF_ACCOUNT_ID':'a'*32,'CF_AI_TOKEN':'isolated','AI_NEURON_BUDGET':'30'}
 def test_disabled(self):
  with tempfile.TemporaryDirectory() as p:
   r=generate('2026-12-18','v','金額10元',Path(p)/'s.json',{},lambda *a:self.fail('不應呼叫'));self.assertEqual(r['method'],'規則式')
 def test_cache_daily_and_revision(self):
  calls=[]
  with tempfile.TemporaryDirectory() as p:
   path=Path(p)/'s.json';call=lambda *a:calls.append(1) or '估算10元，資料有限。'
   r=generate('2026-12-18','v','金額10元',path,self.env(),call,utc_day='2026-12-20');self.assertEqual(r['method'],'Workers AI')
   self.assertEqual(generate('2026-12-18','v','金額10元',path,self.env(),call),r)
   generate('2026-12-18','v2','金額10元',path,self.env(),call);self.assertEqual(len(calls),1)
 def test_validation_and_failed_attempt(self):
  with self.assertRaises(ValueError):validate('金額99元','金額10元')
  with self.assertRaises(ValueError):validate('金額九億元','金額10元')
  with tempfile.TemporaryDirectory() as p:
   path=Path(p)/'s.json';calls=[];call=lambda *a:calls.append(1) or '99元'
   self.assertEqual(generate('d','v','10元',path,self.env(),call)['method'],'規則式');generate('d','v2','10元',path,self.env(),call);self.assertEqual(len(calls),1)
 def test_budget_and_size(self):
  with tempfile.TemporaryDirectory() as p:
   e=self.env();e['AI_NEURON_BUDGET']='0';call=lambda *a:self.fail('不應呼叫')
   self.assertEqual(generate('d','v','10元',Path(p)/'s.json',e,call)['method'],'規則式')
   e=self.env();self.assertEqual(generate('d','v','字'*2000,Path(p)/'s.json',e,call)['method'],'規則式')
 def test_units_and_shared_utc_limit(self):
  with self.assertRaises(ValueError):validate('10億元','10元')
  with tempfile.TemporaryDirectory() as p:
   path=Path(p)/'s.json';calls=[];call=lambda *a:calls.append(1) or '10元'
   generate('day1','v','10元',path,self.env(),call,utc_day='same');generate('day2','v','10元',path,self.env(),call,utc_day='same');self.assertEqual(len(calls),1)
 def test_corrupt_ledger_no_call(self):
  with tempfile.TemporaryDirectory() as p:
   path=Path(p)/'s.json';path.write_text('broken');r=generate('d','v','10元',path,self.env(),lambda *a:self.fail('不應呼叫'));self.assertEqual(r['method'],'規則式')
 def test_reservation_push_failure(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as p:
   env=self.env();env['AI_PERSIST_GIT']='true'
   with patch('subprocess.run',side_effect=OSError('mocked failure')):
    r=generate('d','v','10元',Path(p)/'s.json',env,lambda *a:self.fail('不應呼叫'));self.assertIn('持久化',r['reason'])
 def test_corrupt_cached_number_falls_back(self):
  import json
  with tempfile.TemporaryDirectory() as p:
   path=Path(p)/'s.json';path.write_text(json.dumps({'attempts':{},'utc':{},'cache':{'d:v':{'text':'99元','method':'Workers AI','reason':'tampered'}}}));r=generate('d','v','10元',path,{},lambda *a:self.fail('不應呼叫'));self.assertEqual(r['text'],'10元');self.assertEqual(r['method'],'規則式')

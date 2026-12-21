import unittest,tempfile
from pathlib import Path
from pipeline.calendar import calendar
from pipeline.backfill import inspect
class Tools(unittest.TestCase):
 def test_calendar_unknown_not_closed(self):
  r=calendar('2026-12-18','2026-12-20',{'2026-12-18'});self.assertEqual(r[0]['status'],'observed_trading');self.assertEqual(r[-1]['status'],'unknown')
 def test_closure_and_range(self):
  self.assertEqual(calendar('2026-01-01','2026-01-01',set(),{'2026-01-01':'休市'})[0]['status'],'official_closed')
  with self.assertRaises(ValueError):calendar('2026-02-01','2026-01-01',set())
 def test_backfill_no_network(self):
  with tempfile.TemporaryDirectory() as p:self.assertEqual(inspect(Path(p)),[])

 def test_report_archive_replaces_same_date(self):
  import json
  from pipeline.update import save_report
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'reports.json'
   sample={'method':'規則式','text':'原文','reason':'未啟用AI'}
   save_report(path,'2026-12-18','a',sample)
   save_report(path,'2026-12-21','b',sample)
   save_report(path,'2026-12-18','c',{**sample,'text':'修正文'})
   rows=json.loads(path.read_text())
   self.assertEqual([r['date'] for r in rows],['2026-12-21','2026-12-18'])
   self.assertEqual(rows[1]['text'],'修正文')

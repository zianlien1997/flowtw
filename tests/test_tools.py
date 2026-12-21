import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from pipeline.backfill import inspect
from pipeline import update
from pipeline.release import validate_payload
from test_flows import frame
class Tools(unittest.TestCase):
    def test_no_history_is_not_downloaded(self):
        with tempfile.TemporaryDirectory() as tmp:self.assertEqual(inspect(Path(tmp)),[])
    def test_download_failure_preserves_last_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'public/data';out.mkdir(parents=True);previous=out/'latest.json';previous.write_text('{"last":"successful"}')
            with patch.object(update,'ROOT',root),patch.object(update,'fetch',side_effect=OSError('isolated transport')):
                with self.assertRaises(OSError):update.run()
            self.assertEqual(previous.read_text(),'{"last":"successful"}')
    def test_rebuild_same_snapshot_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'data/history';archive.mkdir(parents=True);d=frame(1);day=d.iloc[0].date;d.to_parquet(archive/(day+'.parquet'),index=False)
            with patch.object(update,'ROOT',root),patch.object(update,'validate_payload',side_effect=lambda p:validate_payload(p,1)):
                update.run(offline=True);first=json.loads((root/'public/data/latest.json').read_text());update.run(offline=True);second=json.loads((root/'public/data/latest.json').read_text())
            self.assertEqual(second['history_days'],1);self.assertEqual(first['version'],second['version']);self.assertEqual(len(list(archive.glob('*.parquet'))),1);self.assertEqual(second['rows'][0]['foreign_amount'],20);self.assertIsNone(second['rows'][0]['foreign_five'])

    def test_five_day_output_activates_only_when_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'data/history';archive.mkdir(parents=True);d=frame(5)
            for _,row in d.iloc[:4].iterrows():
                d[d.date==row.date].to_parquet(archive/(row.date+'.parquet'),index=False)
            with patch.object(update,'ROOT',root),patch.object(update,'validate_payload',side_effect=lambda p:validate_payload(p,1)):
                update.run(offline=True);four=json.loads((root/'public/data/latest.json').read_text())
                self.assertEqual(four['history_days'],4)
                self.assertTrue(all(four['rows'][0][i+'_five'] is None for i in ['foreign','trust','dealer','net']))
                fifth=d.iloc[-1].date;d.tail(1).to_parquet(archive/(fifth+'.parquet'),index=False)
                update.run(offline=True);five=json.loads((root/'public/data/latest.json').read_text())
                self.assertEqual(five['history_days'],5);self.assertEqual(five['rows'][0]['foreign_five'],300)
                corrected=d.tail(1).copy();corrected['foreign']=None;corrected['net']=None
                corrected.to_parquet(archive/(fifth+'.parquet'),index=False)
                update.run(offline=True);missing=json.loads((root/'public/data/latest.json').read_text())
                self.assertIsNone(missing['rows'][0]['foreign_five']);self.assertIsNone(missing['rows'][0]['net_five'])
                self.assertEqual(missing['rows'][0]['trust_five'],450)

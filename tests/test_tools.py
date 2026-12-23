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

    def test_closures_accumulate_and_survive_calendar_failure(self):
        body=json.dumps([{'Date':'1160101','Name':'開國紀念日'},{'Date':'1160104','Name':'國曆新年開始交易日'}]).encode()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'data/market_closures.json';path.parent.mkdir();path.write_text('{"2026-12-25":"行憲紀念日"}')
            with patch.object(update,'ROOT',root):
                with patch.object(update,'download',return_value=body):self.assertEqual(list(update.closures(refresh=True)),['2026-12-25','2027-01-01'])
                with patch.object(update,'download',side_effect=TimeoutError('isolated')):self.assertEqual(len(update.closures(refresh=True)),2)
                self.assertEqual(len(update.closures()),2)
    def test_transient_failure_retries_with_backoff(self):
        url='https://example.org/isolated-test'
        with patch.object(update,'download',side_effect=[TimeoutError('isolated'),TimeoutError('isolated'),b'[{"checked":true}]']),patch.object(update.time,'sleep') as sleep:
            self.assertEqual(update.fetch(url),[{'checked':True}]);self.assertEqual([c.args[0] for c in sleep.call_args_list],[15,45])
    def test_persistent_failure_identifies_official_source(self):
        url='https://example.org/isolated-test'
        with patch.object(update,'download',side_effect=TimeoutError('isolated')),patch.object(update.time,'sleep'):
            with self.assertRaisesRegex(RuntimeError,'isolated-test.*TimeoutError'):update.fetch(url)
    def test_api_timeout_uses_csv_with_verified_units(self):
        body=('資料日期,代號,名稱,收盤,開盤,最高,最低,成交股數,成交金額\n'
              '1151221,3105,測試,100,99,101,98,"1,000","100,000"\n').encode('utf-8-sig')
        with patch.object(update,'download',side_effect=[TimeoutError('isolated'),body]) as get:
            rows=update.fetch(update.SOURCES['otc_quotes'],expected_day='2026-12-21')
            self.assertEqual(get.call_args_list[1].args[0],update.QUOTE_CSV)
            self.assertEqual(update.number(rows[0]['TradingShares']),1000)
            self.assertEqual(update.number(rows[0]['TransactionAmount']),100000)
    def test_stale_api_uses_current_csv_and_invalid_csv_is_rejected(self):
        stale=b'[{"Date":"1151218"}]'
        body='資料日期,代號,名稱,收盤,開盤,最高,最低,成交股數,成交金額\n1151221,3105,測試,100,99,101,98,1000,100000\n'.encode()
        with patch.object(update,'download',side_effect=[stale,body]):
            self.assertEqual(update.fetch(update.SOURCES['otc_quotes'],'2026-12-21')[0]['Date'],'1151221')
        with self.assertRaises(ValueError):update.decode_source(b'<html>not data</html>',True)
    def test_all_stale_sources_fail_without_relabeling_dates(self):
        with patch.object(update,'download',return_value=b'[{"Date":"1151218"}]'),patch.object(update.time,'sleep'):
            with self.assertRaisesRegex(RuntimeError,'來源尚未更新'):update.fetch('https://example.org/isolated-test','2026-12-21')
    def test_transport_has_total_timeout_and_tls_validation(self):
        from subprocess import CompletedProcess
        with patch.object(update.subprocess,'run',return_value=CompletedProcess([],0,stdout=b'[]')) as run:
            update.download('https://example.org/isolated-test')
            cmd=run.call_args.args[0]
            self.assertIn('--max-time',cmd);self.assertNotIn('--insecure',cmd)
            self.assertEqual(run.call_args.kwargs['timeout'],50)
    def test_listed_csv_maps_official_units_and_date(self):
        body='日期,證券代號,證券名稱,收盤價,開盤價,最高價,最低價,成交股數,成交金額\n1151221,2330,測試,100,99,101,98,1000,100000\n'.encode()
        with patch.object(update,'download',return_value=body) as get:
            rows=update.fetch(update.SOURCES['listed_quotes'])
            self.assertEqual(get.call_args.args[0],update.LISTED_CSV)
            self.assertEqual(rows[0]['Date'],'1151221');self.assertEqual(rows[0]['Code'],'2330')
            self.assertEqual(update.number(rows[0]['TradeValue'])/update.number(rows[0]['TradeVolume']),100)
    def test_flow_csv_uses_totals_without_double_counting(self):
        body='資料日期,代號,名稱,外資及陸資買賣超股數,投信買賣超股數,自營商買賣超股數,三大法人買賣超股數合計\n1151221,3105,測試,1000,-200,50,850\n'.encode()
        with patch.object(update,'download',side_effect=[TimeoutError('isolated'),body]):
            row=update.fetch(update.SOURCES['otc_flow'],'2026-12-21')[0]
            self.assertEqual(row['ForeignInvestorsInclude MainlandAreaInvestors-Difference'],'1000')
            self.assertEqual(row['Dealers-Difference'],'50');self.assertEqual(row['TotalDifference'],'850')

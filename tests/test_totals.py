import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from pipeline import update
from pipeline.release import validate_payload
from test_flows import frame
from test_release import payload

DAY='2026-12-23'
def rows(**changes):
    values={'外資及陸資合計':(100,150,-50),'　外資自營商':(0,0,0),'投信':(30,10,20),'自營商合計':(20,25,-5),'三大法人合計*':(150,185,-35)}|changes
    return [{'Date':'1151223','Investor':k,'PurchaseAmount':str(b),'SaleAmount':str(s),'Net':str(n)} for k,(b,s,n) in values.items()]
def published(day):
    t=update.market_totals(rows(),DAY);t['date']=day;return t
class Totals(unittest.TestCase):
    def test_official_amounts_are_mapped(self):
        t=update.market_totals(rows(),DAY)
        self.assertEqual(t['foreign'],{'buy':100,'sell':150,'net':-50});self.assertEqual(t['net'],{'buy':150,'sell':185,'net':-35})
    def test_foreign_dealer_may_be_excluded_from_official_total(self):
        extra=rows(**{'外資及陸資合計':(105,152,-47),'　外資自營商':(5,2,3)})
        self.assertEqual(update.market_totals(extra,DAY)['net']['net'],-35)
    def test_wrong_date_total_or_missing_investor_rejected(self):
        with self.assertRaisesRegex(ValueError,'日期'):update.market_totals(rows(),'2026-12-22')
        with self.assertRaisesRegex(ValueError,'合計'):update.market_totals(rows(**{'三大法人合計*':(160,185,-25)}),DAY)
        with self.assertRaisesRegex(ValueError,'數值'):update.market_totals(rows(投信=(30,10,30)),DAY)
        with self.assertRaises(KeyError):update.market_totals([r for r in rows() if r['Investor']!='投信'],DAY)
    def test_csv_fallback(self):
        body='資料日期,單位名稱,買進金額,賣出金額,買賣超\n"1151223","投信","30","10","20"\n'.encode()
        with patch.object(update,'download',side_effect=[TimeoutError('isolated'),body]) as get:
            row=update.fetch(update.SOURCES_OPTIONAL['otc_totals'],DAY)[0]
        self.assertEqual(get.call_args.args[0],update.TOTAL_CSV);self.assertEqual(row['PurchaseAmount'],'30')
    def test_failure_keeps_same_day_only(self):
        with patch.object(update,'fetch',side_effect=RuntimeError('isolated')):
            self.assertEqual(update.load_totals(DAY,{'market_totals':published(DAY)},False)['date'],DAY)
            self.assertIsNone(update.load_totals(DAY,{'market_totals':published('2026-12-22')},False))
            self.assertIsNone(update.load_totals(DAY,{},False))
    def test_rebuild_keeps_totals_and_late_totals_change_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'data/history';archive.mkdir(parents=True);d=frame(1);day=d.iloc[0].date;d.to_parquet(archive/(day+'.parquet'),index=False)
            out=root/'public/data/latest.json';read=lambda:json.loads(out.read_text())
            with patch.object(update,'ROOT',root),patch.object(update,'validate_payload',side_effect=lambda p:validate_payload(p,1)):
                update.run(offline=True);before=read();self.assertIsNone(before['market_totals'])
                out.write_text(json.dumps({**before,'market_totals':published(day)}))
                update.run(offline=True);added=read();update.run(offline=True);again=read()
            self.assertEqual(added['market_totals'],published(day));self.assertNotEqual(before['version'],added['version']);self.assertEqual(added['version'],again['version'])
    def test_listed_requires_same_day_source_and_consistent_sum(self):
        good=payload();good['listed_totals']={**published(good['date']),'market':'上市','source_name':'測試','source_url':'https://example.org/'};validate_payload(good,1)
        for change in (lambda t:t.update(date='2020-01-01'),lambda t:t.update(source_url=''),lambda t:t.update(market='上櫃'),lambda t:t.update(trust={'buy':50,'sell':10,'net':40})):
            bad=copy.deepcopy(good);change(bad['listed_totals'])
            with self.assertRaises(ValueError):validate_payload(bad,1)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data').mkdir()
            with patch.object(update,'ROOT',root):
                self.assertIsNone(update.load_listed(DAY))
                (root/'data/listed_totals.json').write_text(json.dumps({'date':DAY}))
                self.assertEqual(update.load_listed(DAY),{'date':DAY});self.assertIsNone(update.load_listed('2026-12-24'))
    def test_release_rejects_bad_totals(self):
        good=payload();good['market_totals']=published(good['date']);validate_payload(good,1)
        for change in (lambda t:t.update(date='2020-01-01'),lambda t:t['trust'].update(net=None),lambda t:t['net'].update(buy=1),lambda t:t.pop('dealer')):
            bad=copy.deepcopy(good);change(bad['market_totals'])
            with self.assertRaises(ValueError):validate_payload(bad,1)

"""僅使用政府開放資料對應端點；原子發布與最後成功版本保護。"""
import argparse,json,time,urllib.request,os,tempfile,hashlib
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
from pipeline.core import enrich,score
from pipeline.signals import detect
from pipeline.report import report
from pipeline.industry import aggregate
from pipeline.calendar import calendar,official_events
from pipeline.supplemental import margin,actions,fetch_listed_margin
from pipeline.benchmark import normalize as benchmark_normalize
from pipeline.validation import validate_history,guard_date
from pipeline.batch import run_batch
from pipeline.ai import generate as ai_generate
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'listed_quotes':'https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL',
 'listed_companies':'https://openapi.twse.com.tw/v1/opendata/t187ap03_L',
 'otc_quotes':'https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes',
 'otc_companies':'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O',
 'otc_flow':'https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading'}
def fetch(url):
    for n in range(3):
        try:
            with urllib.request.urlopen(url,timeout=30) as r:x=json.load(r)
            if not isinstance(x,list) or not x:raise ValueError('空來源')
            return x
        except Exception:
            if n==2:raise
            time.sleep(n+1)
def number(v):
    try:
        x=float(str(v).replace(',',''));return x if pd.notna(x) and abs(x)!=float('inf') else None
    except (ValueError,TypeError):return None
def date(v):
    s=str(v).replace('/','').replace('-','')
    if len(s)==7:s=str(int(s[:3])+1911)+s[3:]
    return datetime.strptime(s,'%Y%m%d').date().isoformat()
def normalize(raw):
    rows=[]
    for market in ['listed','otc']:
        master={str(r.get('公司代號',r.get('SecuritiesCompanyCode'))):{**r,'產業別':r.get('產業別',r.get('SecuritiesIndustryCode')),'已發行普通股數或TDR原股發行股數':r.get('已發行普通股數或TDR原股發行股數',r.get('IssueShares'))} for r in raw[market+'_companies']}
        flows={r['SecuritiesCompanyCode']:r for r in raw['otc_flow']} if market=='otc' else {}
        for r in raw[market+'_quotes']:
            code=r.get('Code',r.get('SecuritiesCompanyCode'))
            # 公司主檔交集 + 四位數公司代號；排除TDR產業91及特殊商品
            if code not in master or len(code)!=4 or not code.isdigit() or code.startswith('0') or master[code].get('產業別')=='91':continue
            m=master[code];otc=market=='otc';f=flows.get(code)
            row=dict(code=code,name=r.get('Name',r.get('CompanyName')),market='上櫃' if otc else '上市',date=date(r['Date']),industry_code=m['產業別'],shares=number(m.get('已發行普通股數或TDR原股發行股數')),foreign=None,trust=None,dealer=None,net=None)
            for k,a,b in [('open','OpeningPrice','Open'),('high','HighestPrice','High'),('low','LowestPrice','Low'),('close','ClosingPrice','Close'),('volume','TradeVolume','TradingShares'),('turnover','TradeValue','TransactionAmount')]:row[k]=number(r.get(b if otc else a))
            if row['volume'] is None or row['turnover'] is None or min(row['volume'],row['turnover'])<0:raise ValueError('單位或數值錯誤')
            if all(row[k] is not None for k in ['open','high','low','close']) and not (row['low']<=min(row['open'],row['close'])<=max(row['open'],row['close'])<=row['high']):raise ValueError('OHLC錯誤')
            if f:
                if date(f['Date'])!=row['date']:raise ValueError('法人日期不符')
                keys={'foreign':'ForeignInvestorsInclude MainlandAreaInvestors-Difference','trust':'SecuritiesInvestmentTrustCompanies-Difference','dealer':'Dealers-Difference','net':'TotalDifference'}
                for k,v in keys.items():row[k]=number(f.get(v))
                if any(row[k] is None for k in keys) or abs(row['foreign']+row['trust']+row['dealer']-row['net'])>1:raise ValueError('法人合計不符')
            rows.append(row)
    d=pd.DataFrame(rows)
    if d.duplicated(['date','code']).any() or len(d)<1500 or d.groupby('market').size().min()<500:raise ValueError('資料不完整')
    if d.date.nunique()!=1:raise ValueError('跨市場日期不一致')
    now=datetime.now(ZoneInfo('Asia/Taipei')).date();latest=datetime.fromisoformat(d.date.iloc[0]).date()
    if latest>now or (now-latest).days>10:raise ValueError('來源日期異常')
    return d

def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf-8');tmp.replace(path)
def records(d):return json.loads(d.to_json(orient='records',force_ascii=False))
def save_report(path,day,version,result):
    existing=json.loads(path.read_text()) if path.exists() else []
    entry=dict(date=day,version=version,method=result['method'],text=result['text'],reason=result['reason'])
    # 同日更正替換，不因訪客瀏覽或離線重建額外呼叫AI。
    atomic(path,sorted([r for r in existing if r['date']!=day]+[entry],key=lambda r:r['date'],reverse=True))

def run(offline=False):
    if offline:
        files=sorted((ROOT/'data/history').glob('*.parquet'))
        if not files:raise ValueError('無合法歷史快照')
        d=pd.read_parquet(files[-1])
    else:
        raw={k:fetch(v) for k,v in SOURCES.items()};d=normalize(raw)
    day=d.date.iloc[0]
    previous_path=ROOT/'public/data/latest.json'
    guard_date(day,json.loads(previous_path.read_text()).get('date') if previous_path.exists() else None)
    if not offline:
        try:
            index=benchmark_normalize(fetch('https://openapi.twse.com.tw/v1/indicesReport/MI_5MINS_HIST'))
            atomic(ROOT/'public/data/benchmark.json',{'source':'https://data.gov.tw/dataset/11755','rows':index,'scope':'最新月份加權價格指數，非全報酬指數'})
        except Exception:print('指數暫不可用，保留最後成功版本')
    official_path=ROOT/'public/data/official-calendar.json'
    if not offline:
        try:atomic(official_path,official_events(fetch('https://openapi.twse.com.tw/v1/holidaySchedule/holidaySchedule')))
        except Exception:print('官方行事曆暫不可用，保留舊版；交易日仍以行情日期核驗')
    if not offline:
        codes=set(d.code);supplemental_errors=[]
        for kind,url in [('margin','https://www.tpex.org.tw/openapi/v1/tpex_mainboard_margin_balance'),('actions','https://www.tpex.org.tw/openapi/v1/tpex_exright_prepost')]:
            try:
                raw=fetch(url)
                if kind=='margin':
                    mapped=margin(raw,day,codes)
                    for col in ['margin_change_ratio','short_change_ratio']:
                        d[col]=d.code.map({k:v[col] for k,v in mapped.items()})
                else:atomic(ROOT/'public/data/actions.json',{'checked':datetime.now(ZoneInfo('Asia/Taipei')).isoformat(),'rows':actions(raw,codes)})
            except Exception as exc:supplemental_errors.append(kind+':'+type(exc).__name__)
        try:
            mapped=fetch_listed_margin(day,set(d.loc[d.market=='上市','code']))
            for col in ['margin_change_ratio','short_change_ratio']:
                for idx,r in d[d.market=='上市'].iterrows():
                    d.loc[idx,col]=mapped.get(r.code,{}).get(col)
        except Exception as exc:supplemental_errors.append('listed_margin:'+type(exc).__name__)
        if supplemental_errors:print('補充來源停用：'+','.join(supplemental_errors))
    archive=ROOT/'data/history';archive.mkdir(parents=True,exist_ok=True)
    files=sorted(archive.glob('*.parquet'));past=[pd.read_parquet(p) for p in files if p.stem!=day]
    history=pd.concat(past+[d],ignore_index=True);validate_history(history);e=enrich(history);latest=score(e[e.date==day])
    industry_history=aggregate(e);sectors=industry_history[industry_history.date==day]
    out=ROOT/'public/data';version=hashlib.sha256((history.sort_values(['date','code']).to_json()+'model-v2').encode()).hexdigest()[:12]
    atomic(out/'backtest'/f'{version}.json',run_batch(e))
    atomic(out/'calendar.json',calendar(history.date.min(),datetime.now(ZoneInfo('Asia/Taipei')).date().isoformat(),set(history.date)))
    atomic(out/'industry'/f'{version}.json',records(industry_history))
    for code,g in e.groupby('code'):atomic(out/'stocks'/version/f'{code}.json',records(g.tail(120)))
    # 所有驗證與計算通過後才替換歷史及索引
    temp=archive/(day+'.tmp');d.to_parquet(temp,index=False);temp.replace(archive/(day+'.parquet'))
    summary=report(day,latest,sectors)
    ai=ai_generate(day,version,summary,ROOT/'data/ai-state.json',env={} if offline else None)
    save_report(out/'reports.json',day,version,ai)
    atomic(out/'latest.json',dict(date=day,updated=datetime.now(ZoneInfo('Asia/Taipei')).isoformat(),version=version,history_days=history.date.nunique(),signals=detect(latest),rows=records(latest),sectors=records(sectors),report=ai['text'],report_method=ai['method'],report_reason=ai['reason'],backtest={'status':'尚未驗證','samples':0}))
    atomic(out/'health.json',{'status':'ok','checked':datetime.now(ZoneInfo('Asia/Taipei')).isoformat()})
    print(f'發布成功：{day}，{len(d)}檔，{history.date.nunique()}交易日')
if __name__=='__main__':
    try:run()
    except Exception as exc:
        atomic(ROOT/'public/data/health.json',{'status':'資料更新失敗，保留最後成功版本','error':type(exc).__name__,'checked':datetime.now(ZoneInfo('Asia/Taipei')).isoformat()});raise

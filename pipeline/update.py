"""官方每日行情與法人股數 → 法人買賣超排行榜。沒有評分、回測、報告或AI。"""
import json,time,urllib.request,hashlib
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
from pipeline.flows import calculate
from pipeline.validation import validate_history,guard_date
from pipeline.release import validate_payload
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
            print(f'下載官方來源：{url}，嘗試 {n+1}/3',flush=True)
            with urllib.request.urlopen(url,timeout=30) as r:x=json.load(r)
            if not isinstance(x,list) or not x:raise ValueError('空來源')
            return x
        except Exception as exc:
            if n==2:raise RuntimeError(f'官方來源下載失敗：{url}（{type(exc).__name__} {getattr(exc,"code","")}）') from exc
            time.sleep((15,45)[n])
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
def run(offline=False):
    archive=ROOT/'data/history'
    files=sorted(archive.glob('*.parquet'))
    if offline:
        if not files:raise ValueError('無合法歷史快照')
        d=pd.read_parquet(files[-1])
    else:
        d=normalize({key:fetch(url) for key,url in SOURCES.items()})
    day=d.date.iloc[0]
    out=ROOT/'public/data';previous=out/'latest.json'
    guard_date(day,json.loads(previous.read_text()).get('date') if previous.exists() else None)
    past=[pd.read_parquet(p) for p in files if p.stem!=day]
    history=pd.concat(past+[d],ignore_index=True)
    validate_history(history)
    enriched=calculate(history);latest=enriched[enriched.date==day]
    dates=sorted(history.date.unique())
    payload=dict(schema_version=2,date=day,updated=datetime.now(ZoneInfo('Asia/Taipei')).isoformat(),
        version=hashlib.sha256((history.sort_values(['date','code']).to_json()+'flows-v1').encode()).hexdigest()[:12],
        history_days=len(dates),five_dates=dates[-5:],rows=records(latest))
    validate_payload(payload)
    archive.mkdir(parents=True,exist_ok=True)
    temp=archive/(day+'.tmp');d.to_parquet(temp,index=False);temp.replace(archive/(day+'.parquet'))
    atomic(previous,payload)
    atomic(out/'health.json',{'status':'ok','checked':datetime.now(ZoneInfo('Asia/Taipei')).isoformat()})
    print(f'發布成功：{day}，{len(d)}檔，{len(dates)}交易日')

if __name__=='__main__':
    try:run()
    except Exception as exc:
        atomic(ROOT/'public/data/health.json',{'status':'資料更新失敗，保留最後成功版本','error':type(exc).__name__,'checked':datetime.now(ZoneInfo('Asia/Taipei')).isoformat()})
        raise

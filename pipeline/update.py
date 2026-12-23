"""官方每日行情與法人股數 → 法人買賣超排行榜。沒有評分、回測、報告或AI。"""
import json,time,hashlib,csv,io,subprocess
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import pandas as pd
from pipeline.flows import calculate,market_days
from pipeline.validation import validate_history,guard_date
from pipeline.release import validate_payload
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'listed_quotes':'https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL',
 'listed_companies':'https://openapi.twse.com.tw/v1/opendata/t187ap03_L',
 'otc_quotes':'https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes',
 'otc_companies':'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O',
 'otc_flow':'https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading'}
# 11370政府開放資料集正式CSV入口；與OpenAPI同授權，欄位為股/新台幣元。
QUOTE_CSV='https://www.tpex.org.tw/web/stock/aftertrading/DAILY_CLOSE_quotes/stk_quote_result.php?l=zh-tw&o=data'
QUOTE_COLUMNS=dict(zip(
    ['資料日期','代號','名稱','收盤','開盤','最高','最低','成交股數','成交金額'],
    ['Date','SecuritiesCompanyCode','CompanyName','Close','Open','High','Low','TradingShares','TransactionAmount']))
LISTED_CSV='https://www.twse.com.tw/exchangeReport/STOCK_DAY_ALL?response=open_data'
LISTED_COLUMNS=dict(zip(
    ['日期','證券代號','證券名稱','收盤價','開盤價','最高價','最低價','成交股數','成交金額'],
    ['Date','Code','Name','ClosingPrice','OpeningPrice','HighestPrice','LowestPrice','TradeVolume','TradeValue']))
FLOW_CSV='https://www.tpex.org.tw/web/stock/3insti/DAILY_TradE/3itrade_hedge_result.php?l=zh-tw&se=EW&t=D&o=data'
FLOW_COLUMNS=dict(zip(
    ['資料日期','代號','名稱','外資及陸資買賣超股數','投信買賣超股數','自營商買賣超股數','三大法人買賣超股數合計'],
    ['Date','SecuritiesCompanyCode','CompanyName','ForeignInvestorsInclude MainlandAreaInvestors-Difference',
     'SecuritiesInvestmentTrustCompanies-Difference','Dealers-Difference','TotalDifference']))
# 11743上櫃三大法人買賣金額彙總表；官方實際成交金額（新台幣元），非估算。
SOURCES_OPTIONAL={'otc_totals':'https://www.tpex.org.tw/openapi/v1/tpex_3insti_summary'}
TOTAL_CSV='https://www.tpex.org.tw/web/stock/3insti/3insti_SUMMARY/3itrdsum_result.php?l=zh-tw&t=D&o=data'
TOTAL_COLUMNS=dict(zip(
    ['資料日期','單位名稱','買進金額','賣出金額','買賣超'],
    ['Date','Investor','PurchaseAmount','SaleAmount','Net']))
TOTAL_NAMES={'foreign':'外資及陸資合計','trust':'投信','dealer':'自營商合計','net':'三大法人合計'}
HOLIDAYS='https://openapi.twse.com.tw/v1/holidaySchedule/holidaySchedule'
FETCH_AUDIT={}


def download(url):
    # curl的max-time限制整個請求，避免urllib逐次讀取逾時累積成長時間卡住。
    result=subprocess.run(['curl','--fail','--silent','--show-error','--location',
        '--proto','=https','--proto-redir','=https','--max-redirs','3',
        '--connect-timeout','10','--max-time','45','--max-filesize','20000000',
        '--user-agent','FlowTW/1.0 (public open-data rankings)',url],
        capture_output=True,timeout=50,check=True)
    return result.stdout

def decode_source(body,csv_format=False):
    if csv_format:
        columns=QUOTE_COLUMNS if csv_format is True else csv_format
        reader=csv.DictReader(io.StringIO(body.decode('utf-8-sig')))
        if not set(columns).issubset(reader.fieldnames or []):raise ValueError('CSV欄位不符')
        x=[{target:r[source] for source,target in columns.items()} for r in reader]
    else:x=json.loads(body)
    if not isinstance(x,list) or not x or not all(isinstance(r,dict) for r in x):raise ValueError('空來源或格式錯誤')
    return x

def fetch(url,expected_day=None):
    candidates=[(url,False)]
    if url==SOURCES['otc_quotes']:candidates.append((QUOTE_CSV,QUOTE_COLUMNS))
    if url==SOURCES['otc_flow']:candidates.append((FLOW_CSV,FLOW_COLUMNS))
    if url==SOURCES_OPTIONAL['otc_totals']:candidates.append((TOTAL_CSV,TOTAL_COLUMNS))
    # 證交所OpenAPI實測仍停12/18，正式CSV已12/21；優先直接CSV。
    if url==SOURCES['listed_quotes']:candidates=[(LISTED_CSV,LISTED_COLUMNS),(url,False)]
    errors=[]
    for n in range(3):
        for candidate,csv_format in candidates:
            try:
                print(f'下載官方來源：{candidate}，嘗試 {n+1}/3',flush=True)
                body=download(candidate);x=decode_source(body,csv_format)
                if expected_day and {date(r['Date']) for r in x}!={expected_day}:raise ValueError('來源尚未更新或跨日')
                FETCH_AUDIT[url]={'url':candidate,'sha256':hashlib.sha256(body).hexdigest(),'rows':len(x)}
                return x
            except Exception as exc:
                detail=(exc.stderr.decode('utf-8','replace')[:180] if isinstance(exc,subprocess.CalledProcessError) else str(exc)[:180])
                errors.append(f'{candidate}: {type(exc).__name__} {detail}')
                print(f'來源失敗，切換備援或重試：{errors[-1]}',flush=True)
        if n<2:time.sleep((15,45)[n])
    raise RuntimeError('官方來源下載失敗：'+'; '.join(errors[-len(candidates):]))
def number(v):
    try:
        x=float(str(v).replace(',',''));return x if pd.notna(x) and abs(x)!=float('inf') else None
    except (ValueError,TypeError):return None
def date(v):
    s=str(v).replace('/','').replace('-','')
    if len(s)==7:s=str(int(s[:3])+1911)+s[3:]
    return datetime.strptime(s,'%Y%m%d').date().isoformat()
PRICE_FIELDS=[('open','OpeningPrice','Open'),('high','HighestPrice','High'),('low','LowestPrice','Low'),('close','ClosingPrice','Close'),('volume','TradeVolume','TradingShares'),('turnover','TradeValue','TransactionAmount')]
def untraded(r,otc):
    # 官方以六個行情欄位全部空白表示當日無成交；欄位不存在或只有部分空白仍視為格式錯誤。
    values=[r.get(b if otc else a) for _,a,b in PRICE_FIELDS]
    return all(isinstance(v,str) and not v.strip() for v in values)
def normalize(raw):
    rows=[];skipped=[]
    for market in ['listed','otc']:
        master={str(r.get('公司代號',r.get('SecuritiesCompanyCode'))):{**r,'產業別':r.get('產業別',r.get('SecuritiesIndustryCode')),'已發行普通股數或TDR原股發行股數':r.get('已發行普通股數或TDR原股發行股數',r.get('IssueShares'))} for r in raw[market+'_companies']}
        flows={r['SecuritiesCompanyCode']:r for r in raw['otc_flow']} if market=='otc' else {}
        for r in raw[market+'_quotes']:
            code=r.get('Code',r.get('SecuritiesCompanyCode'))
            # 公司主檔交集 + 四位數公司代號；排除TDR產業91及特殊商品
            if code not in master or len(code)!=4 or not code.isdigit() or code.startswith('0') or master[code].get('產業別')=='91':continue
            m=master[code];otc=market=='otc';f=flows.get(code)
            if untraded(r,otc):
                skipped.append(f"{code} {r.get('Name',r.get('CompanyName'))}");continue
            row=dict(code=code,name=r.get('Name',r.get('CompanyName')),market='上櫃' if otc else '上市',date=date(r['Date']),industry_code=m['產業別'],shares=number(m.get('已發行普通股數或TDR原股發行股數')),foreign=None,trust=None,dealer=None,net=None)
            for k,a,b in PRICE_FIELDS:row[k]=number(r.get(b if otc else a))
            if row['volume'] is None or row['turnover'] is None or min(row['volume'],row['turnover'])<0:raise ValueError('單位或數值錯誤')
            if all(row[k] is not None for k in ['open','high','low','close']) and not (row['low']<=min(row['open'],row['close'])<=max(row['open'],row['close'])<=row['high']):raise ValueError('OHLC錯誤')
            if f:
                if date(f['Date'])!=row['date']:raise ValueError('法人日期不符')
                keys={'foreign':'ForeignInvestorsInclude MainlandAreaInvestors-Difference','trust':'SecuritiesInvestmentTrustCompanies-Difference','dealer':'Dealers-Difference','net':'TotalDifference'}
                for k,v in keys.items():row[k]=number(f.get(v))
                if any(row[k] is None for k in keys) or abs(row['foreign']+row['trust']+row['dealer']-row['net'])>1:raise ValueError('法人合計不符')
            rows.append(row)
    if skipped:print(f'當日行情空白，略過{len(skipped)}檔：'+'、'.join(skipped[:20])+('…' if len(skipped)>20 else ''),flush=True)
    d=pd.DataFrame(rows)
    if d.duplicated(['date','code']).any() or len(d)<1500 or d.groupby('market').size().min()<500:raise ValueError('資料不完整')
    if d.date.nunique()!=1:raise ValueError('跨市場日期不一致')
    if len(d[(d.market=='上櫃')&d.net.notna()])<500:raise ValueError('上櫃法人覆蓋不完整')
    now=datetime.now(ZoneInfo('Asia/Taipei')).date();latest=datetime.fromisoformat(d.date.iloc[0]).date()
    if latest>now or (now-latest).days>10:raise ValueError('來源日期異常')
    return d

def market_totals(rows,day):
    """官方彙總 → 各法人買進、賣出、買賣超總額；名稱、日期或合計不符即拒收。"""
    if {date(r['Date']) for r in rows}!={day}:raise ValueError('法人總額日期不符')
    named={str(r['Investor']).strip().rstrip('*'):r for r in rows}
    def values(name):
        v=[number(named[name][k]) for k in ('PurchaseAmount','SaleAmount','Net')]
        if any(x is None for x in v) or min(v[:2])<0 or abs(v[0]-v[1]-v[2])>1:raise ValueError('法人總額數值不符')
        return v
    totals={k:values(name) for k,name in TOTAL_NAMES.items()}
    # 官方合計可能不重複計入外資自營商（已列於自營商），兩種加總方式擇一相符即可。
    parts=[sum(totals[k][i] for k in ('foreign','trust','dealer')) for i in range(3)]
    overlap=values('外資自營商') if '外資自營商' in named else [0,0,0]
    if not any(all(abs(p-n*o-t)<=1 for p,o,t in zip(parts,overlap,totals['net'])) for n in (0,1)):raise ValueError('法人總額合計不符')
    return {'date':day,'market':'上櫃',**{k:dict(zip(('buy','sell','net'),v)) for k,v in totals.items()}}
def load_totals(day,previous,offline):
    """總額為附加資訊：取得失敗時沿用同日已發布的數字，否則留空，不影響排行更新。"""
    if not offline:
        try:return market_totals(fetch(SOURCES_OPTIONAL['otc_totals'],expected_day=day),day)
        except Exception as exc:
            FETCH_AUDIT.pop(SOURCES_OPTIONAL['otc_totals'],None)
            print(f'法人總額暫缺，不影響排行：{type(exc).__name__} {str(exc)[:180]}',flush=True)
    saved=previous.get('market_totals')
    return saved if saved and saved.get('date')==day else None
def load_listed(day):
    """上市總額沒有開放資料來源，由人工逐日填入並附出處；檔案不存在或日期不是當日就不顯示。"""
    path=ROOT/'data/listed_totals.json'
    if not path.exists():return None
    saved=json.loads(path.read_text(encoding='utf-8'))
    return saved if saved.get('date')==day else None
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf-8');tmp.replace(path)
def closures(refresh=False):
    """休市日（日期→原因）。官方日曆只提供單一年度，故累積保存；颱風等臨時休市可手動加入此檔。"""
    path=ROOT/'data/market_closures.json'
    known=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if refresh:
        try:official={date(r['Date']):r['Name'] for r in decode_source(download(HOLIDAYS)) if '交易日' not in r['Name']}
        except Exception as exc:
            print(f'休市日曆更新失敗，沿用已保存日曆：{type(exc).__name__}',flush=True);return known
        merged=dict(sorted({**known,**official}.items()))
        if merged!=known:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(merged,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
        known=merged
    return known
def records(d):return json.loads(d.to_json(orient='records',force_ascii=False))
def run(offline=False):
    archive=ROOT/'data/history'
    files=sorted(archive.glob('*.parquet'))
    if offline:
        if not files:raise ValueError('無合法歷史快照')
        d=pd.read_parquet(files[-1])
    else:
        FETCH_AUDIT.clear()
        raw={'listed_quotes':fetch(SOURCES['listed_quotes'])}
        days={date(r['Date']) for r in raw['listed_quotes']}
        if len(days)!=1:raise ValueError('上市來源跨日')
        expected=days.pop()
        for key,url in SOURCES.items():
            if key!='listed_quotes':raw[key]=fetch(url,expected_day=expected if key in ('otc_quotes','otc_flow') else None)
        d=normalize(raw)
    day=d.date.iloc[0]
    out=ROOT/'public/data';previous=out/'latest.json'
    published=json.loads(previous.read_text()) if previous.exists() else {}
    guard_date(day,published.get('date'))
    past=[pd.read_parquet(p) for p in files if p.stem!=day]
    history=pd.concat(past+[d],ignore_index=True)
    validate_history(history)
    closed=closures(refresh=not offline)
    enriched=calculate(history,closed);latest=enriched[enriched.date==day]
    dates=sorted(history.date.unique())
    start=(datetime.fromisoformat(day)-timedelta(days=40)).date().isoformat()
    window=market_days(start,day,dates,closed)[-5:];missing=[x for x in window if x not in dates]
    estimated=sorted(set(history.date[history.price_estimate.notna()])&set(window)) if 'price_estimate' in history else []
    totals=load_totals(day,published,offline);listed=load_listed(day)
    payload=dict(schema_version=2,date=day,updated=datetime.now(ZoneInfo('Asia/Taipei')).isoformat(),
        version=hashlib.sha256((history.sort_values(['date','code']).to_json()+'flows-v2'+','.join(window)+''.join(json.dumps(x,sort_keys=True) for x in (totals,listed) if x)).encode()).hexdigest()[:12],
        history_days=len(dates),five_dates=window,five_missing=missing,five_estimated=estimated,market_totals=totals,listed_totals=listed,rows=records(latest),sources=dict(FETCH_AUDIT))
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

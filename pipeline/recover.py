"""補回剛漏抓的前一個交易日：官方法人股數＋次日行情反推的收盤價。

授權的行情資料只有最新一天，因此只能在下一個交易日的行情仍為最新時執行；
結果沒有成交股數與金額，改以收盤價估算，並以price_estimate欄位明確標記。
"""
import argparse
import pandas as pd
from pipeline.update import FLOW_COLUMNS,FLOW_CSV,ROOT,SOURCES,closures,date,decode_source,download,fetch,number
from pipeline.flows import market_days

FLOW_KEYS={'foreign':'ForeignInvestorsInclude MainlandAreaInvestors-Difference','trust':'SecuritiesInvestmentTrustCompanies-Difference','dealer':'Dealers-Difference','net':'TotalDifference'}
def build(day,quotes,companies,flows,closed=(),min_rows=500):
    days={date(r['Date']) for r in quotes}
    if len(days)!=1 or market_days(day,max(days),closed=closed)!=[day,max(days)]:raise ValueError('行情不是漏抓日的下一個交易日，無法反推收盤價')
    if {date(r['Date']) for r in flows}!={day}:raise ValueError('法人日期不符')
    master={str(r['SecuritiesCompanyCode']):r for r in companies};flow={r['SecuritiesCompanyCode']:r for r in flows};rows=[]
    for r in quotes:
        code=r['SecuritiesCompanyCode'];f=flow.get(code)
        if code not in master or len(code)!=4 or not code.isdigit() or code.startswith('0') or master[code].get('SecuritiesIndustryCode')=='91' or not f:continue
        # 除權息或無成交時漲跌不是數字，不能反推前一日收盤，略過而不猜測。
        close,change=number(r['Close']),number(r['Change'])
        if close is None or change is None or close-change<=0:continue
        values={k:number(f.get(v)) for k,v in FLOW_KEYS.items()}
        if any(v is None for v in values.values()) or abs(values['foreign']+values['trust']+values['dealer']-values['net'])>1:raise ValueError('法人合計不符')
        price=round(close-change,2)
        rows.append(dict(code=code,name=r['CompanyName'],market='上櫃',date=day,industry_code=master[code].get('SecuritiesIndustryCode'),shares=number(master[code].get('IssueShares')),
            open=None,high=None,low=None,close=price,volume=None,turnover=None,price_estimate=price,**values))
    d=pd.DataFrame(rows)
    if len(d)<min_rows or d.duplicated('code').any():raise ValueError('資料不完整')
    for key in ('open','high','low','volume','turnover'):d[key]=d[key].astype(float)
    return d

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('day');day=p.parse_args().day
    target=ROOT/'data/history'/(day+'.parquet')
    if target.exists():raise SystemExit('該日已有快照，不覆蓋')
    y,m,d=day.split('-')
    flows=decode_source(download(f'{FLOW_CSV}&d={int(y)-1911}/{m}/{d}'),FLOW_COLUMNS)
    result=build(day,fetch(SOURCES['otc_quotes']),fetch(SOURCES['otc_companies']),flows,closures())
    result.to_parquet(target,index=False);print(f'已補回 {day}：{len(result)}檔，以收盤價估算')

"""授權已核對的補充資料；未明示單位者只產生無量綱變化率。"""
import math

def margin(rows,day,codes):
    from pipeline.update import date,number
    result={}
    for r in rows:
        code=r['SecuritiesCompanyCode']
        if code not in codes:continue
        if date(r['Date'])!=day:raise ValueError('融資券日期不符')
        item={'margin_shares':None,'short_shares':None,'margin_unit_status':'官方規格未明示單位，股數暫缺'}
        for name,current,previous in [('margin','MarginPurchaseBalance','MarginPurchaseBalancePreviousDay'),('short','ShortSaleBalance','ShortSaleBalancePreviousDay')]:
            now=number(r[current]);prev=number(r[previous])
            if now is None or prev is None or now<0 or prev<0:raise ValueError('融資券餘額不合法')
            item[name+'_change_ratio']=(now-prev)/prev if prev>0 else None
        result[code]=item
    return result

def actions(rows,codes):
    from pipeline.update import date,number
    result=[]
    for r in rows:
        if r['SecuritiesCompanyCode'] not in codes:continue
        result.append({'code':r['SecuritiesCompanyCode'],'name':r['CompanyName'],'date':date(r['ExRrightsExDividendDate']),'kind':r['ExRrightsExDividend'],'cash_dividend':number(r['CashDividend']),'status':'官方預告，非完整公司行動或還原價格依據'})
    return result

def listed_margin(text,disposition,day,codes):
    import csv,io,re
    from pipeline.update import number
    match=re.search(r'MI_MARGN_[A-Z]+_(\d{8})\.csv',disposition)
    if not match:raise ValueError('缺官方檔名日期')
    from datetime import datetime
    actual=datetime.strptime(match.group(1),'%Y%m%d').date().isoformat()
    if actual!=day:raise ValueError('上市融資券日期不符')
    out={}
    for r in csv.DictReader(io.StringIO(text.lstrip('\ufeff'))):
        code=r['股票代號']
        if code not in codes:continue
        item={'margin_source_date':actual}
        for name,prefix in [('margin','融資'),('short','融券')]:
            now=number(r[prefix+'今日餘額']);prev=number(r[prefix+'前日餘額'])
            if now is None or prev is None:
                item[name+'_change_ratio']=None;continue
            if min(now,prev)<0:raise ValueError('上市餘額不合法')
            item[name+'_change_ratio']=(now-prev)/prev if prev else None
        out[code]=item
    if not out:raise ValueError('上市信用資料空白')
    return out

def fetch_listed_margin(day,codes):
    import urllib.request
    url='https://www.twse.com.tw/exchangeReport/MI_MARGN?response=open_data&selectType=ALL'
    with urllib.request.urlopen(url,timeout=30) as response:
        return listed_margin(response.read().decode('utf-8-sig'),response.headers.get('Content-Disposition',''),day,codes)

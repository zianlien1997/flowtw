"""已驗證行情觀測交易日，不以平日推定開市。官方休市表未核准時回傳未知。"""
from datetime import date,timedelta

def calendar(start,end,observed,closures=None):
    first=date.fromisoformat(start);last=date.fromisoformat(end)
    if last<first:raise ValueError('日期區間反向')
    closures=closures or {};result=[]
    while first<=last:
        key=first.isoformat()
        status='observed_trading' if key in observed else 'official_closed' if key in closures else 'unknown'
        result.append({'date':key,'status':status,'reason':closures.get(key),'source':'validated_quotes' if key in observed else 'official_calendar' if key in closures else None});first+=timedelta(days=1)
    return result

def official_events(rows):
    from pipeline.update import date as parse_date
    import re
    # 保留官方原文，不根據名稱推定每個日期是否休市（說明可能包含其他日期）。
    return [{'date':parse_date(r['Date']),'name':r['Name'],'description':re.sub('<[^>]+>',' ',r['Description']),'status':'official_event','source':'https://data.gov.tw/dataset/11761'} for r in rows]

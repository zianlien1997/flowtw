"""11755僅最新月份官方加權價格指數；不代表全報酬或上櫃指數。"""
def normalize(rows):
    from pipeline.update import date,number
    out=[];seen=set()
    for r in rows:
        day=date(r['Date']);values={k:number(r[v]) for k,v in [('open','OpeningIndex'),('high','HighestIndex'),('low','LowestIndex'),('close','ClosingIndex')]}
        if day in seen or any(v is None or v<=0 for v in values.values()):raise ValueError('指數日期或數值不合法')
        if not values['low']<=min(values['open'],values['close'])<=max(values['open'],values['close'])<=values['high']:raise ValueError('指數OHLC錯誤')
        seen.add(day);out.append({'date':day,**values})
    if not out:raise ValueError('指數空白')
    return sorted(out,key=lambda r:r['date'])

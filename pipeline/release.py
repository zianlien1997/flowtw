"""部署前拒絕空行情、錯誤日期、缺欄位或不一致法人合計。"""
import json,math,re
from pathlib import Path
from datetime import date

INVESTORS=('foreign','trust','dealer','net')
def validate_payload(data,min_rows=1500):
    rows=data.get('rows',[])
    if data.get('schema_version')!=2 or len(rows)<min_rows:raise ValueError('行情為空、不完整或版本錯誤')
    day=data['date'];date.fromisoformat(day)
    if data.get('history_days',0)<1 or not re.fullmatch('[0-9a-f]{12}',data.get('version','')):raise ValueError('歷史或版本錯誤')
    window=data.get('five_dates',[]);missing=data.get('five_missing')
    if len(window)!=5 or window!=sorted(set(window)) or window[-1]!=day:raise ValueError('五日視窗錯誤')
    if not isinstance(missing,list) or not set(missing)<set(window) or day in missing or len(window)-len(missing)>data['history_days']:raise ValueError('五日缺漏日期錯誤')
    estimated=data.get('five_estimated',[])
    if not isinstance(estimated,list) or not set(estimated)<=set(window)-set(missing)-{day}:raise ValueError('估算日期錯誤')
    for key,market in (('market_totals','上櫃'),('listed_totals','上市')):
        totals=data.get(key)
        if totals is None:continue
        if totals.get('date')!=day or totals.get('market')!=market:raise ValueError('法人總額日期或市場錯誤')
        if market=='上市' and not (totals.get('source_name') and str(totals.get('source_url','')).startswith('https://')):raise ValueError('上市總額缺少出處')
        for investor in INVESTORS:
            v=[totals.get(investor,{}).get(k) for k in ('buy','sell','net')]
            if not all(isinstance(x,(float,int)) and math.isfinite(x) for x in v) or min(v[:2])<0 or abs(v[0]-v[1]-v[2])>1:raise ValueError('法人總額錯誤')
        # 上市依官方說明，外資為不含外資自營商的金額，三者加總即為合計。
        if market=='上市' and any(abs(sum(totals[i][k] for i in INVESTORS[:3])-totals['net'][k])>1 for k in ('buy','sell','net')):raise ValueError('上市總額合計不符')
    codes=set()
    for row in rows:
        code=row.get('code','')
        if not re.fullmatch('[1-9][0-9]{3}',code) or code in codes or row.get('date')!=day:raise ValueError('代號、主鍵或日期錯誤')
        codes.add(code)
        if row.get('market') not in ('上市','上櫃') or not row.get('name'):raise ValueError('市場或名稱缺失')
        for key in ('volume','turnover'):
            value=row.get(key)
            if not isinstance(value,(float,int)) or not math.isfinite(value) or value<0:raise ValueError('行情單位或數值錯誤')
        for suffix in ('_amount','_five'):
            values=[]
            for investor in INVESTORS:
                key=investor+suffix
                if key not in row:raise ValueError('法人欄位缺失')
                value=row[key]
                if value is not None and (not isinstance(value,(float,int)) or not math.isfinite(value)):raise ValueError('法人數值錯誤')
                if suffix=='_five' and missing and value is not None:raise ValueError('不足五日不可發布累計')
                values.append(value)
            if values[-1] is not None and (any(v is None for v in values[:3]) or not math.isclose(sum(values[:3]),values[-1],abs_tol=.01,rel_tol=1e-9)):raise ValueError('法人合計不符')
    return {'date':day,'stocks':len(rows),'history_days':data['history_days']}

def validate_release(root):
    folder=Path(root)/'public/data'
    result=validate_payload(json.loads((folder/'latest.json').read_text()))
    if json.loads((folder/'health.json').read_text()).get('status')!='ok':raise ValueError('更新狀態異常，保留線上版本')
    return result

if __name__=='__main__':print(validate_release(Path(__file__).resolve().parents[1]))

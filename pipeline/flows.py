"""法人每日估算金額及最近五個全市場交易日累計；缺值不補零。"""
import pandas as pd

INVESTORS=('foreign','trust','dealer','net')

def market_days(start,end,known=(),closed=()):
    # 平日扣除官方休市日，再併入實際有行情的日期；據此辨識漏抓的交易日。
    weekdays={d.date().isoformat() for d in pd.bdate_range(start,end)}
    return sorted((weekdays-set(closed))|{d for d in known if start<=d<=end})

def calculate(history,closed=()):
    d=history.sort_values(['code','date']).reset_index(drop=True).copy()
    dates=market_days(d.date.min(),d.date.max(),d.date.unique(),closed)
    for col in ('volume','turnover','foreign','trust','dealer'):
        d[col]=pd.to_numeric(d[col],errors='coerce')
    d['average']=d.turnover/d.volume.where(d.volume>0)
    # 補回的日期沒有成交量值，只在這種情況改用收盤價估算。
    if 'price_estimate' in d:d['average']=d.average.where(d.volume.notna(),d.price_estimate)
    for investor in INVESTORS[:3]:
        d[investor+'_amount']=d[investor]*d.average
    # 合計只加總外資、投信、自營商一次；不重複加官方總計。
    d['net_amount']=d[[i+'_amount' for i in INVESTORS[:3]]].sum(axis=1,min_count=3)
    for investor in INVESTORS:
        d[investor+'_five']=float('nan')
    for _,g in d.groupby('code'):
        aligned=g.set_index('date').reindex(dates)
        for investor in INVESTORS:
            sums=aligned[investor+'_amount'].rolling(5,min_periods=5).sum()
            d.loc[g.index,investor+'_five']=g.date.map(sums).to_numpy()
    fields=['date','code','name','market','close','volume','turnover','average',
            *[i+s for i in INVESTORS for s in ('_amount','_five')]]
    return d[fields]

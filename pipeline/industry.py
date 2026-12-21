"""依當日官方分類聚合，未知法人不混入分母。"""
import pandas as pd

def aggregate(history):
    rows=[];dates=sorted(history.date.unique())
    for (day,industry),g in history.groupby(['date','industry_code']):
        valid=g[g.net_amount.notna()];total=g.turnover.sum();market=history[history.date==day].turnover.sum()
        amounts=valid.net_amount.abs();gross=amounts.sum();cap=valid.cap.sum(min_count=1)
        rows.append(dict(date=day,industry_code=industry,stocks=len(g),covered_stocks=len(valid),turnover=total,turnover_share=total/market if market>0 else None,net_amount=valid.net_amount.sum() if len(valid) else None,capital_intensity=valid.net_amount.sum()/cap if pd.notna(cap) and cap>0 else None,buy_ratio=(valid.net_amount>0).mean() if len(valid) else None,concentration=((amounts/gross)**2).sum() if gross>0 else None,representatives=valid.nlargest(3,'net_amount').code.tolist()))
    d=pd.DataFrame(rows);d['rank']=d.groupby('date').capital_intensity.rank(ascending=False,method='min');d['five']=float('nan');d['rank_change']=float('nan');d['share_change']=float('nan')
    for _,g in d.groupby('industry_code'):
        for idx,r in g.iterrows():
            p=dates.index(r.date);window=dates[max(0,p-4):p+1];h=g[g.date.isin(window)]
            if len(window)==5 and len(h)==5 and h.net_amount.notna().all():d.loc[idx,'five']=h.net_amount.sum()
            if p:
                prev=g[g.date==dates[p-1]]
                if len(prev):
                    d.loc[idx,'rank_change']=prev.iloc[0]['rank']-r['rank'];d.loc[idx,'share_change']=r.turnover_share-prev.iloc[0].turnover_share
    return d.sort_values(['date','industry_code'])

"""金融公式；缺失不填零，歷史窗口以全市場交易日對齊。"""
import math
import pandas as pd
WEIGHTS = dict(intensity=25, persistence=20, capitalization=15, volume=10, divergence=15, industry=10, relative=5)
def ratio(a,b):
    return a/b if pd.notna(a) and pd.notna(b) and b>0 else None

def enrich(df):
    d=df.sort_values(['code','date']).reset_index(drop=True).copy()
    for col in ['close','open','high','low','volume','turnover','shares','foreign','trust','dealer','net']:
        if col in d:d[col]=pd.to_numeric(d[col],errors='coerce')
    dates=sorted(d.date.unique())
    d['average']=[ratio(a,b) for a,b in zip(d.turnover,d.volume)]
    for f in ['foreign','trust','dealer','net']:
        d[f+'_amount']=d[f]*d.average
    d['cap']=d.close*d.shares
    d['intensity']=d.net_amount/d.turnover.replace(0,float('nan'))
    d['capitalization']=d.net_amount/d.cap.replace(0,float('nan'))
    for c in ['five','persistence','volume_factor','return5','relative','industry','divergence','volume_signal','sell_days','previous_intensity','buy_streak','return1']:
        d[c]=float('nan')
    for _,g in d.groupby('code'):
        streak=0;previous_position=-2
        for idx,r in g.iterrows():
            p=dates.index(r.date)
            streak=(streak+1 if p==previous_position+1 else 1) if pd.notna(r.net) and r.net>0 else 0
            d.loc[idx,'buy_streak']=streak if pd.notna(r.net) else float('nan');previous_position=p
            prior=g[g.date==dates[p-1]] if p else g.iloc[:0]
            if len(prior):
                d.loc[idx,'previous_intensity']=prior.iloc[0].intensity
                if prior.iloc[0].close>0:d.loc[idx,'return1']=r.close/prior.iloc[0].close-1
            window=dates[max(0,p-4):p+1]
            h=g[g.date.isin(window)]
            if len(window)==5 and len(h)==5 and h.net_amount.notna().all():
                d.loc[idx,'sell_days']=(h.net<0).sum();d.loc[idx,'five']=h.net_amount.sum();d.loc[idx,'persistence']=(h.net>0).sum()/5
            prev=g[g.date.isin(dates[max(0,p-20):p])]
            if len(prev)==20:
                d.loc[idx,'volume_factor']=ratio(r.turnover,prev.turnover.mean())
            if p>=5:
                base=g[g.date==dates[p-5]]
                if len(base) and base.iloc[0].close>0:d.loc[idx,'return5']=r.close/base.iloc[0].close-1
    for date,g in d.groupby('date'):
        # 同範圍等權普通股報酬代理，非官方大盤指數
        d.loc[g.index,'relative']=g.return5-g.return5.mean()
        sectors={k:ratio(x.net_amount.sum(min_count=1),x.loc[x.net_amount.notna(),'cap'].sum(min_count=1)) for k,x in g.groupby('industry_code')}
        d.loc[g.index,'industry']=pd.to_numeric(g.industry_code.map(sectors),errors='coerce')
    d['divergence']=d.intensity-d.return5
    d['volume_signal']=(d.volume_factor-1)*d.intensity.apply(lambda x: 1 if x>0 else -1 if x<0 else 0)
    return d

def score(rows,weights=None):
    w=weights or WEIGHTS
    if set(w)!=set(WEIGHTS) or any(not math.isfinite(v) or v<0 for v in w.values()) or sum(w.values())<=0:raise ValueError('權重不合法')
    cols={'intensity':'intensity','persistence':'persistence','capitalization':'capitalization','volume':'volume_signal','divergence':'divergence','industry':'industry','relative':'relative'}
    d=rows.copy();parts=[]
    valid=d[list(cols.values())].notna().all(axis=1)
    for k,c in cols.items():
        # 僅完整因子樣本參與排名；同值採平均名次
        ranks=d.loc[valid,c].rank(method='average',pct=True)*100
        d['contribution_'+k]=ranks*w[k]/sum(w.values());parts.append('contribution_'+k)
    d['score']=d[parts].sum(axis=1,min_count=len(parts))
    return d

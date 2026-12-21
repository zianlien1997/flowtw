"""預先固定規則，不用未來績效選權重；正式資料不足時拒絕績效。"""
import argparse,json
import pandas as pd
from pipeline.core import score
from pipeline.signals import detect
from pipeline.backtest import evaluate,walk_forward
from pipeline.portfolio import simulate
FACTORS=['intensity','persistence','capitalization','volume_signal','divergence','industry','relative']
def signals_for(history,kind,top_n=10):
    result=[]
    for day,g in history.groupby('date'):
        if kind=='strength':d=score(g);metric='score'
        elif kind in FACTORS:d=g;metric=kind
        else:
            flags=detect(g);codes={s['code'] for s in flags if s['accumulation' if kind=='accumulation' else 'distribution']};d=g[g.code.isin(codes)];metric='intensity'
        selected=d.dropna(subset=[metric]).sort_values([metric,'code'],ascending=[kind=='distribution',True]).head(top_n)
        result.extend({'date':day,'code':r.code,'priority':float(r[metric]),'score':r.get('score')} for _,r in selected.iterrows())
    return pd.DataFrame(result,columns=['date','code','priority','score'])
def run_batch(history,benchmark=None,train_days=252,test_days=63):
    if train_days<1 or test_days<1:raise ValueError('窗口必須為正整數')
    outcomes={}
    for kind in ['strength','accumulation','distribution']+FACTORS:
        signals=signals_for(history,kind)
        # 撤出為離場警訊研究，非可放空策略
        dates=sorted(history.date.unique());portfolio_folds=[]
        if kind!='distribution':
            for start in range(train_days,len(dates),test_days):
                window=dates[start:start+test_days]
                portfolio_folds.append({'train_end':dates[start-1],'test_start':window[0],'test_end':window[-1],'result':simulate(history[history.date.isin(window)],signals[signals.date.isin(window)])})
        outcomes[kind]={'portfolio_walk_forward':portfolio_folds,'events':evaluate(history,signals,benchmark=benchmark),'walk_forward':walk_forward(history,signals,train_days,test_days),'portfolio':None if kind=='distribution' else simulate(history,signals),'interpretation':'撤出後標的報酬觀察，非放空收益' if kind=='distribution' else '固定規則等權多頭'}
    return {'status':'研究用引擎輸出，須另驗證證券池完整性','strategies':outcomes}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('history');p.add_argument('--output',required=True);a=p.parse_args()
    from pipeline.core import enrich
    from pipeline.update import atomic
    from pathlib import Path
    atomic(Path(a.output),run_batch(enrich(pd.read_parquet(a.history))))

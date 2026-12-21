"""訊號日後下一交易日開盤進場；不跨缺日、不默認可成交。"""
import pandas as pd
import math

def evaluate(prices,signals,horizons=(1,5,10,20),fee=.001425,tax=.003,slippage=.001,benchmark=None):
    if any(not math.isfinite(x) or x<0 or x>=1 for x in [fee,tax,slippage]):raise ValueError('成本不得為負')
    if any(not isinstance(h,int) or h<1 for h in horizons):raise ValueError('持有期必須為正整數')
    if prices.duplicated(['date','code']).any():raise ValueError('重複價格')
    dates=sorted(prices.date.unique());results=[]
    for s in signals.to_dict('records'):
        if s['date'] not in dates:continue
        i=dates.index(s['date']);g=prices[prices.code==s['code']].set_index('date')
        for h in horizons:
            if i+h>=len(dates):continue
            entry=dates[i+1];exit=dates[i+h]
            window=dates[i+1:i+h+1]
            if any(t not in g.index for t in window):continue
            p=g.loc[window]
            # 必須明確具備公司行動驗證、成交及未鎖漲跌停旗標
            if not {'action_verified','tradable'}.issubset(p.columns):continue
            if not p.action_verified.map(lambda v:isinstance(v,(bool,type(pd.Series([True]).iloc[0]))) and bool(v)).all() or not p.tradable.map(lambda v:isinstance(v,(bool,type(pd.Series([True]).iloc[0]))) and bool(v)).all():continue
            if p[['open','close','low','high']].isna().any().any():continue
            buy=p.iloc[0].open; sell=p.iloc[-1].close
            if pd.isna(buy) or pd.isna(sell) or buy<=0 or sell<=0:continue
            cost=buy*(1+slippage)*(1+fee)
            net=sell*(1-slippage)*(1-fee-tax)/cost-1
            path=p.low/cost-1
            equity=pd.concat([pd.Series([cost]),p.close.reset_index(drop=True)])
            drawdown=(equity/equity.cummax()-1).min()
            excess=None
            if benchmark is not None:
                b=benchmark.set_index('date')
                if not b.index.is_unique:raise ValueError('重複指數日期')
                if entry in b.index and exit in b.index and b.loc[entry,'open']>0:
                    excess=net-(b.loc[exit,'close']/b.loc[entry,'open']-1)
            results.append(dict(excess_return=excess,date=s['date'],code=s['code'],horizon=h,net_return=net,adverse_excursion=float(path.min()),max_drawdown=float(drawdown),score=s.get('score')))
    r=pd.DataFrame(results)
    bins=[]
    if not r.empty and r.score.notna().any():
        r['score_band']=pd.cut(r.score,[-.001,20,40,60,80,100],labels=['0–20','20–40','40–60','60–80','80–100'])
        bins=r.groupby(['horizon','score_band'],observed=True).net_return.agg(['count','mean','median']).reset_index().to_dict('records')
    return {'excess_mean':None if r.empty or r.excess_return.notna().sum()==0 else float(r.excess_return.mean()),'score_bands':bins,'event_drawdown_mean':None if r.empty else float(r.max_drawdown.mean()),'status':'尚未驗證' if r.empty else '研究用樣本事件統計（非投資組合績效）','samples':len(r),'by_horizon':[] if r.empty else r.groupby('horizon').net_return.agg(['count','mean','median',lambda x:(x>0).mean()]).reset_index().rename(columns={'<lambda_0>':'win_rate'}).to_dict('records')}

def walk_forward(prices,signals,train_days=252,test_days=63,horizons=(1,5,10,20),**costs):
    """固定策略、不調參；訓練窗只界定樣本外區間，禁止事後選最佳權重。"""
    if train_days<1 or test_days<1:raise ValueError('窗口必須為正整數')
    dates=sorted(prices.date.unique());folds=[]
    for start in range(train_days,len(dates),test_days):
        test=dates[start:start+test_days]
        if not test:continue
        # 每折只容許折內完成的持有期，避免後續折洩漏
        s=signals[signals.date.isin(test)]
        p=prices[prices.date<=test[-1]]
        folds.append(dict(train_start=dates[max(0,start-train_days)],train_end=dates[start-1],test_start=test[0],test_end=test[-1],result=evaluate(p,s,horizons,**costs)))
    return {'method':'固定策略滾動樣本外事件測試','folds':folds,'limitations':['未自動調參','需完整歷史證券池及公司行動驗證','事件重疊不可當作獨立投資組合','未提供投資組合最大回撤或官方指數超額報酬']}

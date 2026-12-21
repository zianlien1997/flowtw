"""等權、現金制、不融資、不放空；盤後目標在次日開盤換倉。"""
import math
import numpy as np
import pandas as pd

def simulate(prices,signals,initial=1_000_000,fee=.001425,tax=.003,slippage=.001,top_n=10,lot=1000):
    if initial<=0 or not math.isfinite(initial) or top_n<1 or lot<1:raise ValueError('資金或持倉參數錯誤')
    if any(not math.isfinite(v) or v<0 or v>=1 for v in [fee,tax,slippage]):raise ValueError('成本錯誤')
    if prices.duplicated(['date','code']).any() or signals.duplicated(['date','code']).any():raise ValueError('重複主鍵')
    needed={'date','code','open','close','tradable','action_verified'}
    if not needed.issubset(prices):return {'status':'資料不足','reason':'缺成交或公司行動旗標','curve':[],'trades':[]}
    def confirmed(v):return isinstance(v,(bool,np.bool_)) and bool(v)
    # 缺公司行動不得偷偷略過或當成未發生；全段拒算
    if not prices.action_verified.map(confirmed).all():return {'status':'資料不足','reason':'公司行動未完整驗證','curve':[],'trades':[]}
    dates=sorted(prices.date.unique());cash=float(initial);holdings={};curve=[];trades=[];skips=[]
    for i,day in enumerate(dates):
        p=prices[prices.date==day].set_index('code')
        if any(c not in p.index or not math.isfinite(p.loc[c,'close']) or p.loc[c,'close']<=0 for c in holdings):return {'status':'資料不足','reason':'持倉缺估值，不能用最後價掩蓋退市','curve':[],'trades':trades}
        if i:
            s=signals[signals.date==dates[i-1]].sort_values(['priority','code'],ascending=[False,True]) if 'priority' in signals else signals[signals.date==dates[i-1]].sort_values('code')
            target=list(s.code.head(top_n));equity=cash+sum(q*p.loc[c,'open'] for c,q in holdings.items())
            tradable=lambda c:c in p.index and confirmed(p.loc[c,'tradable']) and pd.notna(p.loc[c,'open']) and math.isfinite(p.loc[c,'open']) and p.loc[c,'open']>0
            if not math.isfinite(equity):return {'status':'資料不足','reason':'開盤估值缺失','curve':[],'trades':trades}
            budgets=equity/max(len(target),1)
            desired={c:math.floor(budgets/(p.loc[c,'open']*(1+slippage)*(1+fee))/lot)*lot for c in target if tradable(c)}
            # 先賣再買；不可成交持倉保留，未成交買單不重新分配
            for c,q in list(holdings.items()):
                amount=max(0,q-desired.get(c,0))
                if amount and tradable(c):
                    value=amount*p.loc[c,'open']*(1-slippage)*(1-fee-tax);cash+=value;holdings[c]-=amount;trades.append({'date':day,'code':c,'side':'sell','shares':amount,'cash':value})
                    if holdings[c]==0:del holdings[c]
                elif amount:skips.append({'date':day,'code':c,'reason':'賣出不可成交'})
            for c in target:
                if not tradable(c):skips.append({'date':day,'code':c,'reason':'買入不可成交'});continue
                unit=p.loc[c,'open']*(1+slippage)*(1+fee);amount=min(max(0,desired[c]-holdings.get(c,0)),math.floor(max(cash,0)/unit/lot)*lot)
                if amount:cash-=amount*unit;holdings[c]=holdings.get(c,0)+amount;trades.append({'date':day,'code':c,'side':'buy','shares':amount,'cash':-amount*unit})
        equity=cash+sum(q*p.loc[c,'close'] for c,q in holdings.items());curve.append({'date':day,'equity':equity,'cash':cash,'positions':len(holdings)})
    values=pd.Series([initial]+[r['equity'] for r in curve]);drawdown=float((values/values.cummax()-1).min())
    return {'status':'研究用模擬（期末持倉按收盤估值、未強制清算）','curve':curve,'trades':trades,'skips':skips,'total_return':float(values.iloc[-1]/initial-1),'max_drawdown':drawdown,'initial':initial}

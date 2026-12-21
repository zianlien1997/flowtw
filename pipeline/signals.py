"""透明、可調研究門檻，不推論主力意圖。"""
def detect(frame,min_turnover=10_000_000,max_return=.05,min_days=3,top_percentile=.8,exit_volume=1.5):
    d=frame.copy();rank=d.intensity.rank(pct=True)
    output=[]
    for idx,r in d.iterrows():
        buy={'五日淨買超為正':r.five>0,'至少三日買超':r.persistence*5>=min_days,'五日漲幅不超過門檻':r.return5<=max_return,'買超強度前段':rank.loc[idx]>=top_percentile,'成交高於20日均值':r.volume_factor>1,'流動性充足':r.turnover>=min_turnover}
        # 撤出採可驗算定義：五日負值、至少三日負值、五日報酬>=0、放量>=1.5、今日成交比低於前一日
        sell={'五日淨賣超':r.five<0,'至少三日賣超':r.get('sell_days',float('nan'))>=min_days,'價格維持上漲':r.return5>=0,'成交異常放大':r.volume_factor>=exit_volume,'賣超強度增加':r.intensity<r.get('previous_intensity',float('nan')),'流動性充足':r.turnover>=min_turnover}
        buy={k:bool(v) for k,v in buy.items()};sell={k:bool(v) for k,v in sell.items()}
        output.append({'code':r.code,'buy_conditions':buy,'sell_conditions':sell,'accumulation':all(buy.values()),'distribution':all(sell.values())})
    return output

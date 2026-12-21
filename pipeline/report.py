"""所有數字直接取自已驗證統計，無訪客端AI呼叫。"""
def report(day,rows,sectors):
    usable=rows[rows.net_amount.notna()]
    if usable.empty:return f'{day}：無可用法人樣本，無法判定資金方向。'
    top=usable.nlargest(5,'net_amount');bottom=usable.nsmallest(5,'net_amount');s=sectors.dropna(subset=['net_amount'])
    names=lambda d:'、'.join(f'{r.code} {r["name"]}（估算{r.net_amount/1e8:.2f}億元）' for _,r in d.iterrows())
    strong=s.nlargest(3,'net_amount');weak=s.nsmallest(3,'net_amount')
    return f'{day}｜規則式研究摘要。法人資料有效樣本{len(usable)}檔，合計估算淨買超{usable.net_amount.sum()/1e8:.2f}億元。買超前列：{names(top[top.net_amount>0])}。賣超前列：{names(bottom[bottom.net_amount<0])}。產業代碼強勢：'+ '、'.join(str(x) for x in strong.industry_code)+'；弱勢：'+'、'.join(str(x) for x in weak.industry_code)+f'。僅上櫃具法人資料，並非全市場淨流入；五日金額有效{int(rows.five.notna().sum())}檔，完整評分有效{int(rows.score.notna().sum())}檔，缺值不補零。'

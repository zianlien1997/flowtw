> 最新產品範圍：當日與近5日買賣排行。近5日以官方休市日曆對齊交易日，缺任一天即停用。

# 架構
- React、TypeScript、Vite及Tailwind：單頁買進／賣出排行榜、法人及市場篩選、各榜前50名、深色模式。
- src/flows.ts：缺值安全的顯示值與排序；src/main.tsx：介面。
- pipeline/update.py：官方五個核心來源及一個附加來源（法人總額）adapter、日期/分類/單位檢查、增量Parquet、原子JSON發布。
- pipeline/flows.py：每日成交均價、三法人估算金額及全市場對齊五日累計。
- pipeline/validation.py、pipeline/release.py：主鍵、有限數值、交易日、法人合計、schema與發布檢查。
- pipeline/recover.py：手動補回剛漏抓的一個交易日，須在次一交易日行情仍為最新時執行；以收盤價估算並標記price_estimate。
- pipeline/live.py：排程執行時比對公開站版本，資料未變即略過提交與部署。
- data/market_closures.json：累積的官方休市日，每次更新併入最新日曆；臨時休市可手動加入。
- pipeline/backfill.py：只重建合法既有快照，無未知授權歷史下載。
- data/history：真實原始Parquet；public/data/latest.json與health.json：唯一網站資料輸入。
- .github/workflows/update.yml：平日台灣16:10、17:17、19:30、21:56（互為備援）更新、測試、build與Pages；deploy.yml可用既有快照重新部署。
- 已移除評分、訊號、回測、報告、AI、產業分析、融資券及圖表模組與舊JSON；沒有通知、訂閱或常駐後端。

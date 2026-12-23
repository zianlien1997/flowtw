> 最新產品範圍：只保留當日買賣排行。前端只讀取當日*_amount欄位，沒有期間切換、五日對照或累積提示；既有後端快照與相容輸出不受本輪介面精簡影響。

# 架構
- React、TypeScript、Vite及Tailwind：單頁買進／賣出排行榜、法人及市場篩選、各榜前50名、深色模式。
- src/flows.ts：缺值安全的顯示值與排序；src/main.tsx：介面。
- pipeline/update.py：既有官方五個來源adapter、日期/分類/單位檢查、增量Parquet、原子JSON發布。
- pipeline/flows.py：每日成交均價、三法人估算金額及全市場對齊五日累計。
- pipeline/validation.py、pipeline/release.py：主鍵、有限數值、交易日、法人合計、schema與發布檢查。
- pipeline/live.py：排程執行時比對公開站版本，資料未變即略過提交與部署。
- pipeline/backfill.py：只重建合法既有快照，無未知授權歷史下載。
- data/history：真實原始Parquet；public/data/latest.json與health.json：唯一網站資料輸入。
- .github/workflows/update.yml：平日台灣18:17、19:30、20:43、21:56（互為備援）更新、測試、build與Pages；deploy.yml可用既有快照重新部署。
- 已移除評分、訊號、回測、報告、AI、產業分析、融資券及圖表模組與舊JSON；沒有通知、訂閱或常駐後端。

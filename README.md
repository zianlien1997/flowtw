# FlowTW

台股法人買進、賣出排行榜：https://zianlien1997.github.io/flowtw/

只呈現當日的外資、投信、自營商及合計估算淨買賣超，可切換法人與市場。各法人的買進榜與賣出榜各保留前50名；無分頁。沒有評分、回測、研究報告、AI、通知、會員或訂閱。

金額＝官方法人買賣超股數 × 當日成交均價。缺值不補零。上市法人資料尚未確認可公開再利用來源，明確標示缺失。公司主檔保守交集並非完整證券種類對照。

資料管線：`.venv/bin/python -m pipeline.update`；離線重建：`.venv/bin/python -m pipeline.backfill --rebuild`。
本機：`npm ci`、`npm run dev`。建置：`npm run build`。
測試：`.venv/bin/python -m unittest discover -s tests`、`npm run test:browser`。
公開站測試：`PLAYWRIGHT_BASE_URL=https://zianlien1997.github.io/flowtw/ npm run test:browser`。

GitHub Actions於平日台灣18:17、19:30、20:43、21:56更新，互為備援；資料與公開站相同時不重複部署，失敗不部署。同流程及既有schedule執行均有成功紀錄；2026-12-22一次性測試未觸發，不能保證準點。GitHub公開儲存庫與Pages，無付費服務；目前成本0元。
詳見DATA_SOURCES.md、MODEL.md、DEPLOYMENT.md及TEST_RESULTS.md。

依最新需求，產品只保留當日排行；已移除五日頁籤、對照欄與累積提示，不再進行五日歷史補齊工作。既有原始快照保留作資料稽核。

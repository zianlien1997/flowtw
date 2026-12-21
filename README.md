# FlowTW

台股法人買進、賣出排行榜：https://zianlien1997.github.io/flowtw/

只呈現當日與近5個市場交易日的外資、投信、自營商及合計估算淨買賣超，可依法人、市場與公司搜尋。各法人、各期間的買進榜與賣出榜各保留前50名；搜尋限前50名，無分頁。沒有評分、回測、研究報告、AI、通知、會員或訂閱。

金額＝官方法人買賣超股數 × 當日成交均價；五日金額逐日估算再加總。缺任一天不計算，不用零替代缺值。上市法人資料尚未確認可公開再利用來源，明確標示缺失。公司主檔保守交集並非完整證券種類對照。

資料管線：`.venv/bin/python -m pipeline.update`；離線重建：`.venv/bin/python -m pipeline.backfill --rebuild`。
本機：`npm ci`、`npm run dev`。建置：`npm run build`。
測試：`.venv/bin/python -m unittest discover -s tests`、`npm run test:browser`。
公開站測試：`PLAYWRIGHT_BASE_URL=https://zianlien1997.github.io/flowtw/ npm run test:browser`。

平日台灣19:30由GitHub Actions更新，失敗不部署。GitHub公開儲存庫與Pages，無付費服務；目前成本0元。
詳見DATA_SOURCES.md、MODEL.md、DEPLOYMENT.md及TEST_RESULTS.md。

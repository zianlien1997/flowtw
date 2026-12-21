# FlowTW
繁體中文台股盤後研究網站，真實資料由臺灣證券交易所及證券櫃檯買賣中心政府開放資料產生。

npm ci && npm run dev；npm run build 產出dist。Python資料更新：.venv/bin/python -m pipeline.update。
已完成管線、Parquet、真實排行與圖表、七因子與訊號引擎、嚴格事件回測與固定策略walk-forward、規則報告及GitHub排程部署設定。
現有1日真實歷史，不發布不足窗口評分或未驗證績效。上市法人未確認授權，不抓取或補零。

文件：STATUS.md、ARCHITECTURE.md、DATA_SOURCES.md、MODEL.md、DEPLOYMENT.md。
網站：https://zianlien1997.github.io/flowtw/
儲存庫：https://github.com/zianlien1997/flowtw
已完成首次GitHub Pages部署與線上資料/熱力圖確認；GitHub測試47項Python、18項桌面手機及build通過。已啟用服務費用0元；資料限制見DEPLOYMENT.md。

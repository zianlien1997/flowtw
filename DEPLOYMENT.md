# GitHub Pages 部署
網站：https://zianlien1997.github.io/flowtw/
公開儲存庫：https://github.com/zianlien1997/flowtw
Pages來源為GitHub Actions；HTTPS已啟用，無自訂網域費用。
首次部署成功：https://github.com/zianlien1997/flowtw/actions/runs/50716005760
GitHub Ubuntu runner完成47項Python、18項桌面手機測試與正式build；公開站資料與熱力圖已確認。
平日台灣20:30排程已設定；每日更新手動端對端驗證成功：https://github.com/zianlien1997/flowtw/actions/runs/50716230543 。已確認官方下載、計算、47項Python測試、18項瀏覽器測試、歷史保存與再次部署。排程可能延遲，尚未觀察第一次定時觸發。

網站與更新無需API金鑰。公開儲存庫使用標準GitHub-hosted runner與Pages，依免費方案限制營運，未啟用付費服務。
完全不提供通知、推播或訂閱功能。Workers AI已整合且預設停用，規則式報告已可用。不得傳送測試訊息。

本機：python3 -m venv .venv；.venv/bin/pip install -r requirements.txt；.venv/bin/python -m pipeline.update；npm ci；npm run build。
驗證：.venv/bin/python -m unittest discover -s tests；npx playwright install chromium；npm run test:browser。

已知限制：上市個股法人開放再利用未確認；歷史僅自合法日快照累積，現1日。不得宣稱完整5日排行、已驗證策略或三年績效。融資券、官方指數、公司行動與下市股票完整歷史尚缺來源；完整回測績效與超額報酬受此阻擋。
行情以來源Date判斷交易日，休市可能重取相同快照但不重複累加；未整合獨立官方行事曆。失敗工作流程停止部署，線上最後版本保留；health診斷供本機查閱。更正資料版本保留舊個股檔，索引最後發布，避免讀取半更新的個股資料。

## 合法快照補資料工具
`.venv/bin/python -m pipeline.backfill --start 2026-01-01 --end 2026-12-31` 檢查指定範圍現存Parquet；`--rebuild`重算全部現有快照並發布（日期參數只限制檢查清單，不限制發布窗口）。此命令離線，不下載缺失歷史、不更改來源日期。若資料不存在，需等待每日累積或取得可再利用的正式資料；不得用此工具偽造交易日。

## 可選Workers AI（預設停用）
已完成adapter。未設金鑰時規則摘要照常，訪客不呼叫AI。Secrets：CF_ACCOUNT_ID、CF_AI_TOKEN（Workers AI權限）；Variables：AI_ENABLED=true、CF_FREE_PLAN_CONFIRMED=true、AI_NEURON_BUDGET=30。必須自行核對帳戶為Workers Free且沒有付費/預付AI Gateway路由，再啟用確認旗標。程式不替帳戶升級，固定使用@cf/meta/llama-3.2-3b-instruct；不接受任意模型或Gateway以免選到付費模型。
官方查證：https://developers.cloudflare.com/workers-ai/platform/pricing/ ：Free每日10000 neurons，UTC零時重設；付費帳戶可能產生超額費用，因此本程式只在明確確認免費方案時啟用。本地每次上限100 neurons、保守預估23，預算不足即停用；此預算不是帳戶共享額度監控，其他應用消耗由服務端免費上限處理，HTTP失敗立即fallback。
每交易日與UTC日均至多一次嘗試，逾時或數值驗證失敗也不重試；同日期版本快取。data/ai-state.json不含金鑰；GitHub工作流程在呼叫前先提交推送預算預留，推送失敗不呼叫，避免工作中斷重跑造成第二次。勿刪除預留帳本。AI輸出上限500tokens且接收文字UTF8<=500bytes；輸入包含提示詞UTF8<=1500bytes，作保守token上界，太長直接規則fallback。不承諾AI能正確解讀，仍標示生成方式。
無實際Cloudflare帳戶呼叫測試；所有AI測試使用替身，沒有花費或額外外部推論。

## 本次部署防護
兩個部署入口共用Pages併發群組，皆先執行離線發布資料檢查及桌面/手機測試；更新入口另執行Python測試。沒有任何通知、推播或訂閱模組。
每日報告保存於public/data/reports.json；同日更正替換，訪客僅讀取靜態快取。

初始化經GitHub連線與已登入瀏覽器完成，未建立個人Token。終端機可讀取公開remote，但尚無終端機推送憑證；未將GitHub連線視為CLI憑證。

公開站另完成18項桌面手機測試，包含Pages子路徑、圖表、搜尋、設定與報告。可用`PLAYWRIGHT_BASE_URL=https://zianlien1997.github.io/flowtw/ npm run test:browser`重驗；遠端等待15秒，本機5秒。一次性初始化工作流程已移除。

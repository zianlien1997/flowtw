# 免費部署

網站：https://zianlien1997.github.io/flowtw/
公開儲存庫：https://github.com/zianlien1997/flowtw

GitHub Pages來源為Actions，使用標準ubuntu-latest runner、公開儲存庫與預設HTTPS網域。未啟用付費方案或服務，實際成本0元。網站與每日更新不需要自設API金鑰。

更新流程於平日台灣時間19:30（UTC11:30）執行；下載官方資料、驗證、增量保存Parquet、計算法人每日與五日估算、Python/發布檢查、build、桌面手機測試，全部通過才部署。GitHub排程可能延遲，且尚未觀察首次定時觸發；原版每日更新流程已手動端對端驗證。

deploy.yml可手動重建現存合法快照並部署，亦執行Python與瀏覽器測試。兩入口共用pages併發群組。失敗保留線上最後成功版本，不以空資料覆蓋。

精簡版已移除所有評分、回測、報告、AI及Cloudflare環境變數；既有Cloudflare設定即使存在也不再被程式讀取。沒有通知、推播、訂閱功能。

初始化與推送使用GitHub連線；終端機可fetch公開remote，但沒有CLI推送憑證，未建立個人Token。秘密只能存GitHub Secrets，不貼到對話或前端。

資料限制：上市法人開放再利用授權未確認，維持缺值；現存行情只有1日，近5日累計尚缺；普通股用主檔交集保守排除ETF、TDR與其他商品，完整證券種類對照仍有限制。官方來源及已確認範圍見DATA_SOURCES.md。

精簡版部署成功：https://github.com/zianlien1997/flowtw/actions/runs/50717870475 。GitHub執行23項Python、18項桌面手機與build通過，公開站排行及五日不足揭露已確認。

公開站另完成18項桌面手機回歸，全部通過；目前資料為2026-12-18、1991檔、歷史1日，未產生不存在的五日數值。

## 19:30排程與前50名驗證
GitHub main已設定UTC11:30（台灣19:30）平日執行，工作流程state=active。完整更新實測：https://github.com/zianlien1997/flowtw/actions/runs/50753842271 成功；26項Python、18項桌面手機、下載/歷史保存/build/部署均通過。首輪官方HTTP525曾使更新停止，保留舊版；現採15秒及45秒退避再試，重測上櫃法人於第2次恢復。沒有停用TLS驗證或使用代理。尚未觀察第一次19:30定時觸發，不承諾GitHub精準準點。
各法人/各期間/買賣方向各榜只顯示前50名，無分頁；原始Parquet與完整計算輸入保留，避免破壞每日重排行及五日累計。滿5日完整資料即由每日管線產生五日金額，既有近5日頁籤自動呈現，不需管理者手動啟用；缺任一天不計算。

瀏覽器回饋修正部署：https://github.com/zianlien1997/flowtw/actions/runs/50757068154 成功。26項Python、20項桌面手機及build通過。公開站已核驗整塊缺失公司清單刪除，當日50筆可用；五日不足或所選市場/法人無完整五日資料時停用，簡短說明原因，完整後自動開放。

移除公司搜尋部署：https://github.com/zianlien1997/flowtw/actions/runs/50817012732 成功，26項Python、20項桌面手機及build通過。公開站搜尋框0、當日50筆可用。歷史補齊未完成，授權與完整性查證見DATA_SOURCES.md；不把本輪搜尋移除部署稱為完成五日回補。

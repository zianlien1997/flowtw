# 免費部署

網站：https://zianlien1997.github.io/flowtw/
公開儲存庫：https://github.com/zianlien1997/flowtw

GitHub Pages來源為Actions，使用標準ubuntu-latest runner、公開儲存庫與預設HTTPS網域。未啟用付費方案或服務，實際成本0元。網站與每日更新不需要自設API金鑰。

更新流程於平日台灣時間20:30（UTC12:30）執行；下載官方資料、驗證、增量保存Parquet、計算法人每日與五日估算、Python/發布檢查、build、桌面手機測試，全部通過才部署。GitHub排程可能延遲，且尚未觀察首次定時觸發；原版每日更新流程已手動端對端驗證。

deploy.yml可手動重建現存合法快照並部署，亦執行Python與瀏覽器測試。兩入口共用pages併發群組。失敗保留線上最後成功版本，不以空資料覆蓋。

精簡版已移除所有評分、回測、報告、AI及Cloudflare環境變數；既有Cloudflare設定即使存在也不再被程式讀取。沒有通知、推播、訂閱功能。

初始化與推送使用GitHub連線；終端機可fetch公開remote，但沒有CLI推送憑證，未建立個人Token。秘密只能存GitHub Secrets，不貼到對話或前端。

資料限制：上市法人開放再利用授權未確認，維持缺值；現存行情只有1日，近5日累計尚缺；普通股用主檔交集保守排除ETF、TDR與其他商品，完整證券種類對照仍有限制。官方來源及已確認範圍見DATA_SOURCES.md。

精簡版部署成功：https://github.com/zianlien1997/flowtw/actions/runs/50717870475 。GitHub執行23項Python、18項桌面手機與build通過，公開站排行及五日不足揭露已確認。

公開站另完成18項桌面手機回歸，全部通過；目前資料為2026-12-18、1991檔、歷史1日，未產生不存在的五日數值。

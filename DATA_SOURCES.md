# 資料來源
查證日期：2026-12-20。
- https://data.gov.tw/dataset/11549 ：上市個股日成交資訊，日期、代號、名稱、OHLC、成交股數（股）、金額（新台幣元）、價差、筆數。每日，政府資料開放授權條款第1版。
- https://data.gov.tw/dataset/11856 ：上櫃三大法人，日期、代號、各類法人買賣股數及合計（股）。每日，同上授權。
## 已啟用來源（2026-12-20核對）
|資料集|實際JSON端點|用途與限制|
|---|---|---|
|11549|https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL|上市每日OHLC、股、元；最新日|
|18419|https://openapi.twse.com.tw/v1/opendata/t187ap03_L|上市公司代號、產業代碼、普通股數|
|11370|https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes|上櫃每日OHLC、股、元；最新日|
|25036|https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O|上櫃公司代號、產業代碼、普通股數|
|11856|https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading|上櫃法人股數；外資採含外資自營商總計，不重複加總子類|

以上政府資料集皆標示政府資料開放授權條款第1版；https://data.gov.tw/license 允許重製、散布、公開傳輸與改作，須標示來源。公開介面來源頁及本文件提供來源標示。自行累積合法開放快照為歷史，不從未確認授權的歷史端點補抓。
https://data.gov.tw/suggests/136936 官方回覆說明歷史查詢另行販售，但每日開放資料自行累積依上述授權。
上市個股法人未確認開放授權，不抓取T86。上櫃融資券已接無量綱變化率，股數待確認（詳下節）。資料日期由來源Date判斷，不將抓取日冒充交易日。上櫃無法人紀錄保留缺值，不假設為零。
普通股採公司主檔交集、四位公司代號、排除0開頭及產業91（TDR）；因未取得完整證券種類欄位，極少數非典型公司代號保守排除。股票數以同日收盤乘普通股數估算市值，非官方市值。

11761官方開休市資料：https://data.gov.tw/dataset/11761 ，政府資料開放授權第1版、每年、最新版本；端點 https://openapi.twse.com.tw/v1/holidaySchedule/holidaySchedule 。Name/Date（民國年月日）/Weekday/Description；2026-12-20取得29筆2027年事件。描述可能含多個日期，保留原文，未覆蓋年度或未列日期不得推斷開市。原始事件可保存及公開，標示來源；非逐日完整交易日曆。

## 補充來源查證（2026-12-20）
- 上櫃信用交易 https://data.gov.tw/dataset/11387 ：政府開放授權第1版、每日最新日；實際端點 https://www.tpex.org.tw/openapi/v1/tpex_mainboard_margin_balance 。Date、公司代號、前/當日融資券餘額。官方OpenAPI schema未明示股數單位，故只發布同單位餘額變化率 `(當日−前日)/前日`，零分母null；不發布未確認股數、不認作散戶交易。日期不符停用該來源，核心行情照常。
- 上櫃公司行動預告 https://data.gov.tw/dataset/11634 ：政府開放授權第1版、每日；端點 https://www.tpex.org.tw/openapi/v1/tpex_exright_prepost 。除權息日、代號、類型、現金股利（每股新台幣元）；只保留主檔普通股。可保存/衍生/公開並標示來源。此表含近期預告，不是完整歷史，未涵蓋減資/分割/所有更正，不能因此將action_verified設true。
- 上市融資券 https://data.gov.tw/dataset/11680 ：授權開放但日期問題須處理；官方2026-07-22回覆以檔名產製日期辨識，不能將下載日或行情日冒充信用交易日。尚未接入無獨立日期的JSON資料。
- 上市法人 https://data.gov.tw/dataset/11856 的2022-04-29官方回覆說明上市法人資料販售；另 https://data.gov.tw/suggests/136987 開放建議未提供可用免費授權證據，故T86保持停用。並非宣稱不存在其他合法來源。
- 歷史行情 https://data.gov.tw/suggests/136936 ：2025-01-24官方回覆歷史另行販售，2025-02-13說明每日開放資料自行累積依政府開放授權。未找到可確認完整三年個股/下市/公司行動免費再散布來源，不抓第三方或把網站可查詢視為再利用許可。

## 日期/單位再查核（2026-12-20）
上市11680實際CSV端點 `https://www.twse.com.tw/exchangeReport/MI_MARGN?response=open_data&selectType=ALL` 回應Content-Disposition為 `attachment; filename="MI_MARGN_MS_20261218.csv"`，1321筆含ETF的原始列。已啟用主檔交集adapter，僅發布普通股無量綱變化率，檔名無日期/日期不符/空資料均拒收；不拿HTTP Date當交易日。前日餘額可能經更正，變化率以同份官方報表當/前日欄位計算。
上櫃官方「新版收市後交易資訊格式說明」S23/STKDMARGIN.TXT載明融資券餘額單位為仟股：https://www.tpex.org.tw/storage/regular_system/新版收市後交易資訊格式說明(V1.33版).pdf?t=20251127 （頁碼38）。此為EDIS格式，尚未確認與OpenAPI輸出單位直接對應；不以其他資料產品規格替代當前端點單位證據。故股數仍null，無量綱率可安全計算。並非尚未查到任何單位說明，而是跨產品映射未確認。

## 官方基準與最終查證
新增11755：https://data.gov.tw/dataset/11755 ，政府資料開放授權第1版；實際端點 https://openapi.twse.com.tw/v1/indicesReport/MI_5MINS_HIST 。Date/OpeningIndex/HighestIndex/LowestIndex/ClosingIndex，單位為指數點，每日更新、只提供最新月份。2026-12-20取得14個交易日；可保存與公開（需標示證交所來源），不將當月份擴大稱三年歷史。不把價格指數當全報酬或上櫃基準。
再查核11549官方2025-09-17回覆：可用自動程式下載；2015資料不在該開放資料授權範圍。136936官方歷史販售/每日快照自行累積說明仍為主要歷史授權邊界。136987建議頁未提供可直接適用T86的授權文字。未找到證明EDIS仟股規格等同OpenAPI輸出單位的官方對照表；不以第三方程式的÷1000推斷作為官方證據。

本輪官方再查證仍未新增能直接證明OpenAPI與EDIS單位相等、或允許上市T86免費再散布的證據。搜尋到第三方處理程式/文件僅供定位，未作授權或官方單位證據。資料集網頁回應區在不同抓取方式下可能未完整呈現，既有官方回覆摘要保留為先前查證紀錄，不將本輪未顯示回覆誤認為撤銷授權。

最終來源再查核：本輪未找到直接官方OpenAPI/CSV股數單位對照、T86免費再利用授權或完整歷史免費公開再散布許可。一般歷史查詢指引及第三方網站付費使用說明不作為新增授權。維持已確認每日快照與當月基準範圍，不反覆擴大推定。

## 本次來源確認
重新開啟11549及11856官方資料集，皆仍標示每日、免費、政府資料開放授權條款第1版。實際線上管線取得2026-12-18、1991檔，交易日期不改寫；未新增T86或歷史再利用授權推定。

# 第三十四輪 D 線診斷：新真樣本 16 支（繁中 P-Code 仍未取得）＋CRLF 損壞/.engine 未知殼偵測

日期：2027-01-01。主程式本體 `work/vb6_tool.py` 未改；
修復只在副本 `reports/round34_d_work/vb6_tool.py`
（100,210 → 100,250 行，SHA-256
`a15c1f86adf2b9c35b3626b6d19d101eb736215c1abc0c6d3a160a8f19c2a8cf`），
patch `reports/round34_d.patch`（65 行，a/b 路徑 `-p1`，
SHA-256 `4bc2dd88c67dd74187541a22aeb4710b2639ea7abbc880dbf3052e678faf0176`，
對基線副本實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行、不打包進交付；競品/惡意/
外洩原始碼 repo 只見搜尋結果、未下載未看核心。

## 結論

- 新真樣本 **16 支**（與既有 287 支/285 唯一雜湊無重複），
  清單/來源/雜湊見 `samples/SAMPLES_R34.md`，樣本
  `samples/r34_*`。附 GT 量化 7 支＋無 GT/靜態 9 支。
  探測規模：GitHub repo 搜尋 15＋語言/中文查詢 7、
  code search 14、候選 33 repo 下載探測、網路搜尋 3。
- 量化（R21 final full＋R25-M1，approx 不算 correct，
  基線分開報）：baseline **5696/32/0、den=5728、
  99.44%**；patched **5696/32/0、den=5728、99.44%**
  （逐支全等，診斷修復不影響 GT 集）。fail 本來就 0。
  與既有 258 支 97.27% 分開報、不混算；Diesel 分母
  z_order_pairs 佔 2699/4207 明標。
- **繁中 P-Code 仍未取得**（查證見 SAMPLES_R34.md）。
  替代：繁中 Native OCX 1（vbalSGrid6，1028/vb6cht，
  無 GT）、英文 P-Code OCX 1（cPopMenu6，無 GT）、
  繁中 GT 但加殼 1（AD_netadmin，Native）、簡中
  Native GT 1、西文 Native GT 2。

## 1. 新樣本組成

- 附 GT 7：Bin_To_VB V1/V2＋tini（Gagniuc）、
  Vb6Tkinter Setup（簡中）、Diesel Volume Control
  （yere，4 表單/258 控件）、GSZAU＋AOSetup
  （GS-Zone-AO，西文）。5 支 den 內 fail 0，
  Diesel/GSZAU conservative approx 0。
- 靜態 9：SearchProvider、vbalSGrid6/cPopMenu6/
  vbalCmdBar6/CCRSlider OCX、AD_netadmin（加殼）、
  Mirage 三支（CRLF 損壞）。

## 2. 修復一：CRLF 換行轉換損壞偵測（通用規則）

- 根因：MirageSource-5 二進位經 Git autocrlf 類轉換，
  全檔 LF 被擴成 CRLF（DataEditor 21、AutoIndent 33、
  FmodWrap 62，lone LF 皆 0；Client.exe 18094/0 未收）。
  VBHeader 自 runtime_revision（值 10=0x0A）起欄位
  位移 1 byte，ProjectInfo/GUITable VA 全錯位，
  `_vb_header_plausible` 失敗，舊版只報「找不到
  VBHeader」，使用者無從分辨來源損壞與解析缺陷。
- 證據：三支真樣本欄位逐 byte 對照正常樣本
  （r32_calculadora）；既有 287 支無一符合
  「CRLF>=8 且 lone LF=0」型態，誤判 0。
- 修法：新增 `detect_crlf_corruption`；`analyze_vb6`
  找不到表頭且符合型態且含 VB5! 時，明標損壞原因與
  取得原始二進位建議。逐一刪 CR 實測會破壞 PE 表頭
  （PE 簽名遺失），故只偵測不假裝修復；原檔亦無法
  執行，屬來源損壞。

## 3. 修復二：.engine+.adata 未知殼提示（僅偵測）

- 根因：AD_netadmin.exe（繁中 GT、Native）區段
  .text（熵 8.0）/.data/.rsrc/.engine/.adata，入口在
  .engine，舊版只報找不到表頭；`.adata` 已有
  ASPack/Armadillo 歧義簽名，`.engine` 無簽名。
- 修法：找不到表頭且兩區段同現時明標「疑似未知殼/
  保護器（殼種未證實，僅偵測）」；`detect_packers`
  區段簽名表加 `.engine` 未知殼（不指名 Safengine
  等未證實殼種，網路查證 .sedata 才是 Safengine）。

## 4. approx 殘餘（未修，誠實列出）

- aosetup 27（font/class 外觀候選）、vb6tk_setup
  font 3、bintovb_v1/v2 font 各 1：量測口徑保守計
  approx，非解析錯誤，無證據轉 correct，不灌分。

## 5. 未解

- 繁中 P-Code 仍未取得（累計查證見 SAMPLES_R31/R32/
  R34.md）；繁中 Native 已有 den=1265 GT＋本輪
  vbalSGrid6 無 GT 靜態。
- AD_netadmin 殼種未證實、未解包；Mirage CRLF 損壞
  不可修復（需原始二進位）；GS Cliente.exe 7.6MB
  靜態探測逾時未完、>3MB 不進分母。
- cPopMenu6/vbalSGrid6/CCRSlider 無 ctl GT，
  正確率未量化。

## Tests

- 新增 `tests/test_round34_d.py` 21 項（script-style，
  預設指 D 線副本，`VB6_TOOL` 可改指整合版）：CRLF
  偵測/訊息/負例 10、.engine 訊息/簽名 2、繁中/
  P-Code OCX 2、GT 表單 6、簡中 LangID 1。
  實跑 **21/21 PASS**。
- 量化腳本 `reports/round34_d_work/quantify_r34.py`，
  baseline/patched JSON 存 work 目錄；搜尋/探測/安裝
  腳本 `search_r34.py`/`probe_r34.py`/`static_probe.py`/
  `static_probe2.py`/`install_r34.py`，記錄
  `search_r34.json`/`probe_r34.json`/
  `installed_r34.json`/`inventory_hashes.json`。

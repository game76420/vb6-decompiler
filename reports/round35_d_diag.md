# 第三十五輪 D 線診斷：新真樣本 19 支（繁中 P-Code 仍未取得）＋大/小表單 Client 尺寸與置中文字裁切修復

日期：2027-01-01。主程式本體 `work/vb6_tool.py` 未改
（101,890 行，SHA-256
`d8e529ea97f1a7ba61eb731a12f26008ca678dc28254cece0f10dda107a25016`）；
修復只在副本 `reports/round35_d_work/vb6_tool.py`
（101,953 行，SHA-256
`fc014896c1890ddf66fdf338965a9421fffea9324bfdefac2fd1c9456c940086`），
patch `reports/round35_d.patch`（130 行，a/b 路徑 `-p1`，
SHA-256
`f2b062ed9ba30232a1071fc0c9f5bf28c4caf81063b3f50a4d73ace280d33170`，
對基線副本實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行、不打包進交付；競品/惡意/
外洩原始碼 repo 只見搜尋結果、未下載未看核心。

## 結論

- 新真樣本 **19 支**（與既有 299 支唯一雜湊無重複），
  清單/來源/雜湊/授權見 `samples/SAMPLES_R35.md`，樣本
  `samples/r35_*`。附 GT 量化 8 支＋無 GT/靜態 11 支。
  探測規模：GitHub repo 搜尋 20＋code search 14、
  候選 32 repo 下載探測、網路搜尋 2、Archive.org 2 查、
  vbAccelerator 官方 zip 3 連結（皆 404）。
- 量化（R21 final full＋R25-M1，approx 不算 correct，
  基線分開報）：baseline **26029/148/1、den=26178、
  99.43%**；patched **26030/149/0、den=26179、99.43%**。
  與既有 258 支 97.27% 分開報、不混算；分母含
  z_order_pairs 8,485/26,179（32%）明標。
  分母 +1 為修復後多計 font 1 項（見下），非口徑變更。
- **繁中 P-Code 仍未取得**（查證見 SAMPLES_R35.md：
  注音/倉頡/繁簡/進銷存等新查詢皆 0、Archive.org 僅書籍、
  vbAccelerator zip 已 404）。VB4/VB5 本輪亦無新樣本。
  替代：簡中 Native GT 1＋OCX GT 1＋靜態 1、德文
  P-Code DLL 1（vbWidgets）、西文 OCX 1、英文 GT 6。

## 1. 新樣本組成

- 附 GT 8：CBM Transfer V1/V2（sjgray，11/10 表單）、
  Myanmar Astro Horo（4 表單/744 控件）、ChessBrainVB、
  clswindow（簡中）、Earth/Panzer-Battery（yere）、
  SBrowser OCX（簡中，.ctl GT、分母 0 明標）。
- 靜態 11：recorder、vbWidgets（德文 P-Code）/
  RC6Widgets、LaVolpe/DataInter（西文）/MBPrgBar/
  DigitBox OCX、ApplyCRC32、VbCodeLines、UMMM、
  lookhandle（簡中）。

## 2. 修復一：大/小表單 Client 尺寸被合理性上限/下限拒絕

- 根因：結構 tag 0x35 掃描（兩處）限定
  `400<=cw<=16000、300<=ch<=12000`，且兩處
  `already_good` 同上限。r35_cbm_v2 frmViewer GT
  Client 20730x12405、frmMain 18630x14505 皆超限，
  0x35 結構（位元組實查 `35 3c000000 c2010000
  f9500000 75300000`）被拒，落回啟發式掃描誤值
  10240x8192 / 4096x8192；frmMenu GT 8100x195
  高低於下限 300，解析為 0x0。
- 證據：GT .frm ClientWidth/Height 逐表單對照；
  修後 cbm_v2 十表單尺寸全與 GT 相符。既有樣本
  抽查：r34_diesel、r32_calculadora 表單尺寸/控件數
  與基線全等；r34_aosetup PBarY UC 由誤值
  4800x3600 變 GT 真值 615x615（.ctl Client 615x615，
  ch 下限放寬的額外收益）。
- 修法（通用規則、非樣本模板）：0x35 結構掃描改
  `400<=cw<=40000、60<=ch<=30000`（W/H-only 後備與
  啟發式掃描上限不動，控制誤判面）；`already_good`
  上限同步放寬；0x35 結構命中標記 `_header_client`
  權威，啟發式不得覆寫（小高表單 h<600 亦受保護）。

## 3. 修復二：置中文字中心在容器外整段丟棄

- 根因：`ClipCanvasProxy.create_text` 置中錨
  `x<=clip[0] or x>=clip[2]` 直接 dropped。
  cmdAddComment(3) Caption `=C=` 父 Frame frML
  （60,4200,11100,11025），按鈕右緣超出 Frame，
  文字中心超出裁切右緣約 1px、左半仍可見，
  舊版整段不畫（baseline 唯一 fail）。
- 修法：中心在外但字串一側在容器內時，依字體度量
  算可見寬，硬裁切畫可見前綴（右溢）/後綴（左溢）、
  tag 標 clipped；完全在外仍丟棄。量測口徑
  CommandButton 前綴計 approx（非 correct，不灌分）：
  caption_text fail 1→approx 1，fail 歸零。

## 4. approx 殘餘（未修，誠實列出）

- approx 149 主因 font 136（字體外觀候選，cbm/myanmar
  Segoe UI/緬文字體度量）、container_clipping 7、
  class_appearance 4、caption_text 2。無證據轉
  correct，不灌分。

## 5. 未解

- 繁中 P-Code 仍未取得（累計查證見 SAMPLES_R31/R32/
  R34/R35.md）；VB4/VB5 本輪無新樣本（vbAccelerator
  官方 zip 404、binary-lens 無 VB 二進位）。
- r35_sbrowser .ctl GT 量測分母 0（UserControl 本體
  無子控件，量測口徑不計），正確率未量化。
- recorder/vbWidgets/OCX 群無 GT，正確率未量化；
  ao-cliente zip 373MB 未探測完。

## Tests

- 新增 `tests/test_round35_d.py` 12 項（script-style，
  預設指 D 線副本，`VB6_TOOL` 可改指整合版）：大/小
  表單 Client 尺寸 4、置中文字裁切前/後綴與完全在外
  3、簡中/P-Code/西文靜態 5。實跑 **12/12 PASS**。
- 量化腳本 `reports/round35_d_work/quantify_r35.py`，
  baseline/patched JSON 存 work 目錄；搜尋/探測/安裝
  腳本 `search_r35.py`/`probe_r35.py`/`static_probe.py`/
  `install_r35.py`，記錄 `search_r35.json`/
  `probe_r35.json`/`static_probe.json`/
  `installed_r35.json`/`inventory_hashes.json`。
- 既有抽查：r34_diesel、r32_calculadora 表單尺寸與
  基線全等；r34_aosetup PBarY 615x615 與 GT 相符
  （基線誤值 4800x3600）。全 258 支回歸由整合線跑。

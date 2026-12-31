# 第二十八輪 D 線診斷：新樣本 19 支（含德文 P-Code）＋假 Max=22514 移除＋named-bag 證據 kind

日期：2026-12-31。主程式本體 `work/vb6_tool.py` 未改
（84,983 行，SHA-256 `e6ad916e…5a85`，與
`round28_baseline/` 全等）；修復只在副本
`reports/round28_d_work/vb6_tool.py`（85,042 行，SHA-256
`4505bd6fcee4b8afae04699b67645dba9b2da233e8226c26344cb0db1a9b05c2`），
patch `reports/round28_d.patch`（105 行，SHA-256
`9e6be76f5a730edb9415af3e88bac3f3b8c3a6771896154218ca4837f25d9bc7`，
對基線副本 `patch -p1` 實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行；不下載破解/付費軟體本體；
競品 repo（Semi-VB-Decompiler、HexIDE corpus 等）只見搜尋
結果、未看核心、未取樣本。

## 結論

- 新真樣本 **19 支**（全附原始碼 GT；VB6 Native 18＋
  P-Code 1，LangID 0x409×11／0x407×8／0xC0A×1，與既有
  174 支全雜湊無重複），清單/來源/雜湊/授權見
  `samples/SAMPLES_R28.md`。分母與既有集合分開報。
- 量化（R21 final full＋R25-M1，approx/candidate 不算
  correct）：before（基線）**2680/47/0、den=2727、98.28%**；
  full（副本）**2680/47/0、98.28%**，逐支逐項相同。
  baseline 即 fail 0，本線修復不改變量化分數（approx
  維持 approx，不灌 correct），改善在屬性正確性
  （假 Max 移除）與預覽繪製（證據 kind），明標不宣稱
  % 提升。曾試 imagelist iconbox 判定使 font 分母虛增
  den+2／correct+2，已撤回不灌分（見 §2）。
- 繁中 P-Code、FlatScrollBar、MonthView 新編譯樣本
  **仍未取得**（查證過程見 SAMPLES_R28.md；PSC
  MonthView/FlatScrollBar GT 候選 11 包全原始碼-only）。

## 1. 新樣本與量化

來源：EduardoVB（ProjectExaminer/MoveControls/
SetDefaultFont/DrawingControls/RegCleanOCX）、
TimoKunze ExplorerTreeView（OCX＋7 支範例，TechDemo
為 P-Code）、mesutakcan superText、RizkyKhapidsyah
SK-Hyperlink、yereverluvinunclebert GDID-Tester＋
CCRSlider。探測下載 115 包，納入有 exe/ocx/dll＋GT
配對 19 支；原始碼-only、VB.NET 誤標、模組-only、
雜湊重複者未納入（明列於 SAMPLES_R28.md）。

逐支 baseline（conservative）：projectexaminer
549/2/0、hyperlink_ocx 14/0/0、hyperlink_sample
8/2/0、gdidtester 193/1/0、ccrslider 177/0/0、
movecontrols 80/2/0、setdefaultfont 35/0/0、drwctrl
18/0/0、regcleanocx 41/0/0、extvw_ocx 732/5/0、
extvw_browse 51/2/0、extvw_customicons 8/3/0、
extvw_dragdrop 32/3/0、extvw_managefav 46/2/0、
extvw_techdemo（P-Code）344/6/0、extvw_techdemo2
129/4/0、extvw_test 26/3/0、supertext_ocx 137/0/0、
supertext_test 60/12/0。den=2727。

approx 47 殘餘：未知 OCX 佔位框 25（ExplorerTreeView
10、superText 10、vbalImageList 3、vbcHyperlink 2）、
已知 OCX 近似繪製 11（TreeView 6、UpDown 2、SSTab/
Slider/ListView 各 1）、font 有字體無文字指令 13、
ListBox 清單捲動截斷 4。fail 0；佔位框根因可修
（§2 證據 kind 繪製，量測仍 approx），其餘為靜態上限。

## 2. OCX 內部：假 Max 移除＋證據 kind（通用，非樣本模板）

1. **假 Max=22514（通用根因）**：structured 啟發式掃描
   把 named-bag 內部 bytes（`0B F2 57`，`_extentx` 條目
   的名稱雜湊區）誤讀為 ScrollBar Max，經 TLV 白名單
   複製進正式控件，遍布 Label/CommandButton/OCX
   （r28 共 27 控件，GT 皆無 Max 屬性；.frm 匯出會寫出
   假 `Max = 22514`）。修法三層：TLV 合併清除清單加
   max/min（真值由 TLV 條目/OCX blob 重新寫入）；
   白名單複製守衛——named-bag 控件不複製 structured
   max/min/value（屬性袋為權威）、其餘僅範圍類控件或
   min/max/value 成對證據才複製。修後 r28 僅剩真值
   UpDown Max=0×2（GT 全等）。
   既有語料掃描（samples 含 93B2 簽名 25 支，實跑 7 支
   後因大樣本逾時中止、明標未跑完）：Sovereign/Othello/
   wbloggar/CoolBar×2/SerialConsole/borg 假 max 大量
   移除，真值保留（CCRSlider Max=220/100、FlatScrollBar
   Max=32767 皆留存）；ComboBox max=8 一例未動
   （來源未查、明標）。
2. **named-bag 證據 kind 繪製**：`_r28_evidence_kind`
   只看屬性鍵證據、非類別名：indent+itemheight+
   tree/file/folder 屬性→treeview（ExplorerTreeView
   10 例）、url+text→label（vbcHyperlink 2 例）、
   labelposition+labelvisible→edit（superText 9 例；
   superText3 無 labelposition 不判定、維持佔位）。
   繪製層 kind=other 且有 evidence_kind 者以該 kind
   繪製；class_appearance 量測口徑不變，仍 approx。
   imagelist 型（colourdepth+size）試判定 iconbox 使
   font 分母虛增（den 2727→2729、correct +2 為縮寫
   文字指令假象），已撤回。

量化影響：before/full 逐支相同（2680/47/0），OCX
內部口徑不因此宣稱提升；改善為屬性值正確
（假 Max 不再污染 extra/.frm 匯出）與未知 OCX
預覽由佔位框變 treeview/label/edit 外觀。

## 3. 字體度量：新 charset 證據，無可修根因（明標）

- charset 162（土耳其）11 例（superText 10＋Label1）：
  解析 name/size/weight/charset 與 GT 全等
  （MS Sans Serif 8.25、Verdana 12 粗體、Arial 12 粗體）。
- charset 2（Symbol）2 例：Wingdings 3 12pt 解析全等。
- Segoe UI 7.8（lblStatus）解析全等。
- approx font 13 筆皆控件無文字、量測無指令可驗，
  非解析錯誤，不硬湊轉正。字體 MAE 口徑本線未重跑，
  不宣稱改善。

## Tests

- 新增 `tests/test_round28_d.py` 11 項（副本執行）：
  證據 kind 三組＋無證據不判定（含 imagelist 不判定）、
  真樣本假 Max 移除（named-bag＋內建類）、真 Max
  保留（UpDown）、evidence_kind 真樣本、字體 charset
  GT、P-Code TechDemo（is_native=False、LangID 0x407）、
  treeview 證據繪製有/無對照（fake canvas）。
  全 11 項實跑全過（非繪製 9 項 43s＋繪製 2 項 194s，
  ast.parse 全檔在本機較慢；test_all.log/test_draw2.log）。
- 量化腳本 `round28_d_work/quantify_r28.py`（沿用
  round27_d_work/quantify_r27.py 口徑與 harness），
  baseline/patched JSON 存 work 目錄。

## 交付檔

- `reports/round28_d.patch`（105 行，對 round28_baseline，
  路徑 a/vb6_tool.py b/vb6_tool.py）
- `reports/round28_d_diag.md`（本檔）
- `tests/test_round28_d.py`（11 項）
- `samples/SAMPLES_R28.md`＋`samples/r28_*.exe|ocx|dll`
  （19 支）＋`samples/r28_*_source/`（GT）
- `reports/round28_d_work/`（副本、量化 JSON、搜尋/探測
  紀錄 search*.json/dl_meta.json/probe.json、安裝腳本、
  scan_corpus.log）

整合提示：quantify_r28.py SPECS 已指向 samples/，
整合者把 r28new19 併入全量集合時分母 +2727；
新樣本與既有集合分開報 before/full 皆 2680/47/0。
假 Max 修復影響既有語料 extra（大量假 max 移除），
整合量化若有 max 相關項目需留意分母/判定變化。

## 未解

- 繁中 P-Code、FlatScrollBar、MonthView 新編譯樣本
  未取得（PSC 僅原始碼 GT；旗標順序/Appearance/
  StartOfWeek、FlatScrollBar Orientation/Arrows 分離
  維持 candidate/未定位）。
- superText3 無 labelposition 鍵，證據不足維持佔位框；
  vbalImageList 設計期外觀維持佔位（iconbox 判定會
  虛增 font 分母，不做）。
- ComboBox max=8（wbloggar cboImage）來源未查；
  既有語料掃描未跑完（7/25 支，大樣本逾時）。
- 字體 MAE 未重跑；Windows 真機/GUI、付費版未實測。

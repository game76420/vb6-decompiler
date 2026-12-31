# 第二十七輪 D 線診斷：新樣本 22 支＋named-bag VT_CY/DATE/重複鍵＋grid 證據繪製

日期：2026-12-31。主程式本體 `work/vb6_tool.py` 未改
（80,705 行，SHA-256 `0fca67ff…8aaf`，與
`round27_baseline/` 全等）；修復只在副本
`reports/round27_d_work/vb6_tool.py`（80,756 行，SHA-256
`212681d4f05c70d1b8276f998f60ff7ff9f5654fa17a008184be0eb4918a2b2a`），
patch `reports/round27_d.patch`（101 行，SHA-256
`de0579db7115114b38cd4dee3b63d974951efa8594c8d66c5fe49337c4fe9377`，
對基線副本 `patch -p1` 實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行；不下載破解/付費軟體本體；
競品 repo（Semi-VB-Decompiler 等）只見搜尋結果、未看核心。

## 結論

- 新真樣本 **22 支**（全附原始碼 GT、VB6 Native、LangID
  0x409、與既有 152 支全雜湊無重複），清單/來源/雜湊/
  授權見 `samples/SAMPLES_R27.md`。分母與既有集合分開報。
- 量化（R21 final full＋R25-M1，approx/candidate 不算
  correct）：before（基線）**610/13/0、den=623、97.91%**；
  full（副本）**610/13/0、97.91%**，逐支逐項相同。
  baseline 即 fail 0，本線修復不改變量化分數（approx
  維持 approx，不灌 correct），改善在屬性解碼完整性與
  預覽繪製（見下），明標不宣稱 % 提升。
- 繁中 P-Code、FlatScrollBar、MonthView 新編譯樣本
  **仍未取得**（查證過程見 SAMPLES_R27.md；MonthView
  找到 PSC 原始碼 GT 1 例但無編譯檔）。

## 1. 新樣本與量化

來源：PeterSwinkels 未用 VB6 repo（194 支清單比對已用
23 支）、RizkyKhapidsyah 控件範例、yereverluvinunclebert。
探測下載 51 包，納入有 exe+GT 配對 22 支；原始碼-only、
無 GT 的 aUfo*.ocx/GridAdv.ocx、模組-only 冗餘支未納入
（明列於 SAMPLES_R27.md）。

逐支 baseline（conservative）：blocks 12/0/0、brainfuck
34/1/0、console 0/0/0、figures 10/0/0、guidpath 28/2/0、
hoofdsteden 59/3/0、klachten 49/0/0、sludge_editor
192/2/0、textbin 14/1/0、winprops 45/1/0、shapes3d
19/0/0、restart 0/0/0、listview 4/1/0、progressbar
10/0/0、fontlist 11/0/0、richprint 11/0/0、advgrid
31/1/0、namedpipe 0/0/0、sludge_scale 0/0/0、
sludge_viewer 66/1/0、iconextractor 11/0/0、imagemonitor
4/0/0。den=0 四支（模組-only 2、空控件表單 2）不灌分母。

approx 13 殘餘：font 有字體無文字指令 10（空 TextBox/
Label/ListBox，字型解析值與 GT 核對見 §3）、OCX
class_appearance 3（ListView、MSFlexGrid、AdvanceGrid；
CommonDialog/ProgressBar 經 classifier 轉正不在殘餘）。
fail 0，逐項查根因即 approx 三類，無 fail 可修；
AdvanceGrid 佔位框根因可修（§2），其餘為靜態上限。

## 2. OCX 內部：named-bag 通用修法（3 項，非樣本模板）

r27_advgrid（AdvGrid.AdvanceGrid，GridAdv.ocx demo）
暴露三個通用根因，皆在 VB UserControl 命名屬性袋
（93 B2）路徑，影響所有同格式第三方 OCX/UC：

1. **VT_CY(6)/VT_DATE(7) 未解碼**：兩支解析器
   （`_ocx_named_bag`、`_r11_parse_named_bag_v2`）舊版
   回 `{"_vt":7,"_raw":...}`、vt6 落入 raw。GT 證據：
   FontSize/HeadFontSize=8.25 以 CY 82500 存、
   EDate=44990 以 DATE double 存。修法：CY=int64/10000、
   DATE=double 天數，另補 VT_UI1(17)/VT_UI2(18)。
   修後 fontsize/headfontsize=8.25、edate=44990.0 GT 全等。
2. **重複鍵不同型別被覆蓋**：GT 同時有 FontName 字串
   與 BeginProperty FontName 字型物件，舊版後寫覆蓋、
   字型物件遺失。修法：同名不同型別保留於
   `<name>__dup` 清單（寫入序），同型別維持後寫覆蓋
   （既有行為不變）。修後 fontname__dup=[{MS Sans
   Serif, 8.25, 400}] 完整保留。
3. **grid 欄位證據未用**：props 有 colcount=1、cap0/1、
   alg0/1、frm0/1、wdt0/1、btn0/1（GT 全等），舊版
   繪製 kind=other 佔位框。修法：colcount>=1 且
   capN/wdtN 並存時暴露 `cols`/`grid_columns`
   （caption/width_raw/align/button；WDT 單位未證實
   只留原值不換算），繪製層 kind=other 且有
   grid_columns 者以 grid kind 繪製（表頭列）。
   判定只看屬性證據、非類別名模板；class_appearance
   量測口徑不變，仍 approx。

量化影響：before/full 逐支相同（610/13/0），OCX 內部
84.1% 口徑不因此宣稱提升；改善為屬性值可讀
（fontsize 由 raw dict 變 8.25）、字型物件不遺失、
AdvanceGrid 預覽由佔位框變 grid 表頭（測試以 fake
canvas 驗證表頭列存在、無證據者不畫）。

既有語料影響掃描：samples 頂層含 93B2 簽名 25 支，
其中 22 支以副本實跑（stealthbot/PhotoDemon 大樣本
跳過明標，r27_advgrid 為本輪新樣本）：22 支皆無
__dup/grid_columns/fontsize-float，修法對既有語料
零行為變化（`round27_d_work/scan_corpus.log`）。

## 3. 字體度量：無可修根因（明標）

approx font 10 筆逐筆核對解析值 vs GT：Consolas 12/
14.25、Lucida Console 12、MS Sans Serif 8.25 粗體等
皆全等，approx 純因控件無文字、量測無指令可驗，
非解析錯誤，不硬湊轉正。例外 r27_brainfuck：GT
Fixedsys 7.2/MS Sans 7.8，binary 解析 9.0/8.25，且
ProgramOutputBox 在 binary 無字型記錄（body 17B vs
InputBox 39B）——exe 與 GT 原始碼版本/DPI 換算差異
（7.2=9/1.25、7.8=9.75/1.25 疑 120dpi 寫入），
binary 為準、不以 GT 覆寫。字體 MAE 口徑本線未重跑，
不宣稱改善。

## Tests

- 新增 `tests/test_round27_d.py` 7 項全過（副本執行）：
  CY/DATE/UI 解碼（兩解析器）、重複鍵保留/同型別覆蓋、
  grid_columns 證據與無證據不產生、真樣本 advgrid GT、
  grid 表頭繪製有/無證據對照。
- 回歸（副本，reg/ 模擬 tests+work 結構）：round11＋
  round14_b＋round14_e＋round26_d 共 51 項全過；
  round13_c 16 項全過（函式式 runner）。
- 量化腳本 `round27_d_work/quantify_r27.py`（沿用
  round26_d_work/quantify_r26.py 口徑與 harness），
  baseline/patched JSON 存 work 目錄。

## 交付檔

- `reports/round27_d.patch`（101 行，對 round27_baseline，
  路徑 a/vb6_tool.py b/vb6_tool.py）
- `reports/round27_d_diag.md`（本檔）
- `tests/test_round27_d.py`（7 項）
- `samples/SAMPLES_R27.md`＋`samples/r27_*.exe`（22 支）
  ＋`samples/r27_*_source/`（GT）
- `reports/round27_d_work/`（副本、量化 JSON、搜尋/探測
  紀錄 search*.json/dl*_meta.json/probe.json、安裝腳本）

整合提示：quantify_r27.py SPECS 已指向 samples/，
整合者把 r27new22 併入全量集合時分母 +623
（den=0 四支不增分母）；新樣本與既有 147 支分開報
before/full 皆 610/13/0。

## 未解

- 繁中 P-Code、FlatScrollBar、MonthView 新編譯樣本
  未取得（MonthView 僅原始碼 GT；旗標順序/Appearance/
  StartOfWeek、FlatScrollBar Orientation/Arrows 分離
  維持 candidate/未定位）。
- AdvanceGrid WDT 欄寬單位未證實（1514.835 與 Width
  7215 twips 關係不明，單例不推定）；grid 列高/儲存格
  內容為執行期資料，設計期外觀仍 approx。
- named-bag 其餘 VT 型別（VT_DECIMAL=14、陣列型別
  VT_ARRAY|*）無真樣本證據，維持 raw 明標。
- 字體 MAE 未重跑；brainfuck 字級差異為版本/DPI
  推定，未證實。
- Windows 真機/GUI、付費版未實測；stealthbot/
  PhotoDemon 未納入語料影響掃描。

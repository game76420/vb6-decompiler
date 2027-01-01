# 第三十一輪 B 線診斷：VB4 .bas 模組產出 + OCX ProgID/屬性還原

日期：2026-12-31
工作副本：`reports/round31_b_work/vb6_tool.py`（92,814 → 93,205 行，SHA-256 `11c1dee4312a2336ae4e927f67cdcacab681675ef376b7be4d3ddd112f67e75a`）
基線／主程式：`round31_baseline/vb6_tool.py` 與 `work/vb6_tool.py` 逐位元相同（SHA-256 `6f26114d…7ca`），本線未改主程式。
Patch：`reports/round31_b.patch`（621 行，路徑 `vb6_tool.py`；已驗證可套用於基線且結果與副本逐位元相同）。
測試：`tests/test_round31_b.py`，24/24 PASS（`VB6_TOOL=reports/round31_b_work/vb6_tool.py`）。
樣本只靜態分析，絕不執行。

## 1. OCX ProgID 與屬性袋

### 根因（實質修正）

C 線 `_vb4_parse_body` 未處理 cls255 的 ProgID 前綴。VB4 OCX body 實際格式為
`FF <ProgID len u16> <ProgID> 00 <TLV...>`，舊版把 ProgID 長度低位元組當 tag 解析，
出現 `unknown_tag_0f/0a/2d/36` 等；DSWIN Grid（ProgID 長 11）更被誤解為
Tag/u16str 而 overrun。整合層雖靠 A 線掃描補回 ProgID 類別名，但
`extra["progid"]` 缺失、TLV 屬性（幾何/TabIndex/Visible/Ole blob/Left/Top）全遺失，
icon 型 OCX 座標為 0 或錯誤（FTP 舊值 `(0,800,0,0)`）。

VB4 Ole 條目格式亦異於 VB5/6：`2D 06 00 <len u32> <blob>`（非
`tag "LB" 09 00 <len> <blob>`），blob 後可接 Left(0x39)/Top(0x3A) i32 再以 FF 終止。

修正後 `_vb4_parse_body` 先讀 ProgID entry、專用解析 VB4 Ole 條目、
Left/Top 以 i32 解碼；`_vb4_control_from_rec` 填 `class_name`/`extra["progid"]`、
幾何、TabIndex、Visible、Left/Top，並解析 Ole blob 存入 extra
（`ole_blob`/`vb4_ole`/`extent_x`/`extent_y`/`ocx_version`/`stock_props`/`vb4_props`）。
icon 型 OCX（無 Geometry/TabIndex TLV）標 `no_tab_index`，`.frm` 不再以記錄序假造 TabIndex
（舊版 FTP 誤產 TabIndex=24）。

### Ole blob 格式（GT 證據）

通用頭：CLSID(16) 後分兩型。

- 標準型：`_Version u32@16`、`_ExtentX@20`、`_ExtentY@24`、`_StockProps@28`
  （Grid/MSComm/EZFTP/Threed 證實）。
  - `ComctlLib.Slider` 例外：Extent@22/@26、Stock@30（Atomic 3 實例 GT 全等）。
  - `ComctlLib.ProgressBar` 例外：+28=192 與 GT（無 `_StockProps` 行）不符，
    降為候選不輸出；blob `_Version=65536` 與 GT `327682` 不符，屬版本差，
    輸出 blob 證據值並在此明標，不冒充 GT。
- magic 型：`21 43 34 12 @16`、`08 00 00 00 @20`、`_ExtentX@24`、`_ExtentY@28`，
  無 `_Version`/`_StockProps`（CommonDialog GT、Siemu Slider 證實）。

家族屬性只還原 GT 逐欄對上的欄位，存 `extra["vb4_props"]` 並由 `.frm` 輸出：

- Slider（3 GT）：LargeChange@37、SmallChange@41、Max@45、Min@49（i32）、
  SelStart@54（i16）、TickFrequency@64、Value@68；預設值省略同 GT 慣例
  （LargeChange 預設 5、SmallChange/TickFrequency 預設 1、其餘預設 0）。
- MSGrid.Grid（1 GT，單一樣本明標）：ForeColor@32、BackColor@36、
  Rows@44/Cols@46/FixedRows@48/FixedCols@50/ScrollBars@52（i16）。
- MSComm（1 GT）：尾端 length-prefixed `Settings="9600,n,8,1"`；
  其餘屬性（CommPort/Buffer/Timeout/DTREnable/ParityReplace 等）欄位未定案，不輸出。
- ProgressBar Appearance（GT=1，blob+32=0x0101 兩 byte 皆 1）、
  EZFTP Binary/UseCache（GT 皆 True，blob+41/+42=FF FF 順序未定）：
  只存 `vb4_ole.candidates`，不輸出。
- CommonDialog `FontSize=2.54052e-29`（GT 怪異值）未還原。

`.frm` VB4 OCX 分支只輸出 blob 證據值（`_Version`/`_ExtentX`/`_ExtentY`/
`_StockProps`/`vb4_props`），不再由 twips 換算 Extent、不再猜 `_Version=393216`
（舊版 MSComm/MSComDlg 會誤產 393216，GT 為 65536 或無此行）。
VB5/6 路徑不變（`ex["vb4"]` 閘門）。

### GT 對照數字（8 個 OCX 實例，去重）

| 實例 | ProgID | 幾何/座標 | TabIndex | Visible | _Version | _ExtentX/Y | _StockProps | 家族屬性 |
|---|---|---|---|---|---|---|---|---|
| 3DMaze dlgColor | ✓ | Left300/Top-60 ✓ | 無（GT 無）✓ | — | 無（GT 無）✓ | 677/677 ✓ | 無 ✓ | FontSize 未還原 |
| Atomic QuitSlider | ✓ | (120,2760,1575,375) ✓ | 13 ✓ | — | 65536 ✓ | 2778/661 ✓ | 64 ✓ | 6/6 ✓ |
| Atomic LocalTimeSlider | ✓ | (120,1680,1575,375) ✓ | 10 ✓ | — | 65536 ✓ | 2778/661 ✓ | 64 ✓ | 4/4 ✓ |
| Atomic CommPortSlider | ✓ | (120,720,1215,375) ✓ | 4 ✓ | — | 65536 ✓ | 2143/661 ✓ | 64 ✓ | 5/5 ✓ |
| Atomic Comm | ✓ | Left4800/Top120 ✓ | 無 ✓ | — | 65536 ✓ | 847/847 ✓ | 0 ✓ | Settings ✓，其餘 16 項未還原 |
| EzFTP ProgressBar | ✓ | (1380,4560,4395,195) ✓ | 22 ✓ | False ✓ | 65536 ✗（GT 327682） | 7752/344 ✓ | 不輸出 ✓（GT 無） | Appearance 未還原 |
| EzFTP FTP | ✓ | Left3300/Top2520 ✓ | 無 ✓ | — | 65536 ✓ | 800/800 ✓ | 0 ✓ | Binary/UseCache 未還原 |
| DSWIN Grid1 | ✓ | (120,360,7455,4815) ✓ | 0 ✓ | — | 65536 ✓ | 13150/8493 ✓ | 77 ✓ | 7/7 ✓ |

計數（誠實口徑）：ProgID 8/8；幾何/座標 8/8；TabIndex 有 GT 者 5/5、無 GT 者正確不產 3/3；
Visible 1/1；_ExtentX/Y 8/8；_Version 有 GT 者 6/7（ProgressBar 版本差）；
_StockProps 有 GT 者 6/6；家族屬性已還原 Slider 15/15、Grid 7/7、MSComm Settings 1/17、
ProgressBar Appearance 0/1、EZFTP 0/2、CommonDialog FontSize 0/1。
approx 不算 correct；上表皆為逐值全等才計 ✓。

無 GT 驗證：YahtC OCX 211 支 ProgID 全還原、tlv_partial 0；
12 支 VB4 樣本 OCX 合計 223 支（211+4+2+1+1+1+2+1，含 Submarine 2、Siemu 1），
partial 0（修正前 cls255 全數 partial/遺失）。

### 外部元件表與 .vbp Object=

`parse_vb4_external_components` 以「檔名字串位置-0xA4」回推記錄起點，
讀 +0x00 CLSID（與控件 Ole blob 首 16 bytes 對上）及 +0x18/+0x28/+0x38/+0x48
相鄰 GUID 原始值（語意未定案，不命名）。Atomic 兩筆 CLSID：
COMCTL32 `{373FF7F0-EB8B-11CD-8820-08002B2F4F5A}`、
MSCOMM32 `{648A5600-2C6E-101B-82B6-000000000014}`。

GT `.vbp Object=` 的 TypeLib GUID 不在 exe 位元組中（已逐支搜尋證實：
COMDLG32/COMCTL32/MSCOMM32/EZFTP 皆然），不能由 exe 證據導出。
`.vbp` 只輸出 well-known 對照表有者並屬推定（README 明標）；
本輪新增 COMCTL32/MSCOMM32 對照（GT .vbp 證據，版本 #1.0 為推定，
EzFTP GT 為 #1.2、3DMaze COMDLG32 GT 為 #1.1 而對照表為 #1.2，版本可能不符）。
GRID32/THREED32/EZFTP 無對照或未加入，不假造 Object= 行。
Atomic GT .vbp 另列 exe 未使用的 TABCTL32/RICHTX32/DBLIST32/DBGRID32，
不由 exe 還原（正確不產）。

## 2. .bas 標準模組產出

### 模組物件定位（實質修正）

`ProjectInfo.module_table_va` 逐項為模組描述子 VA；描述子首 dword 指向
thunk/object 表條目（12 bytes，與表單描述子 +0x08 同族）。
新增 `_vb4_module_infos` 解析描述子 VA/thunk 條目 VA/原始 dwords，
存 `result.vb4_modules`；模組 VBObject 填 `object_info_va`=描述子 VA、
`file_offset`=描述子偏移（舊版皆 0）。模組名稱未儲存於 exe（字串池證實：
Module1/DSWIN1/CenterForm 等皆 0 命中），佔位名 ModuleN 明標推定。
描述子後段為全域變數/Type 描述資料，格式未定案，只保存原始 dwords，
不假造 Global/Type/Declare 宣告。

定位結果：Atomic 1（描述子 0x402A54、thunk 0x402A48）、DSWIN 2、YahtC 3、
Siemu 1、Blakes7 1、Puffer 1、Calendar 2、Submarine 1；
3DMaze/EzFTP/EasyC/MillTime 0（與 GT module_count 全等）。

### 一般程序池與歸屬（未解，明標）

`ecx=0x1111` 為一般程序標記：3DMaze 24 支 = GT 表單私有程序 24 支全等、
EzFTP 3 支 = RefreshAll/Local/Remote 全等。但表單私有與標準模組程序同屬此池，
exe 無歸屬證據：一般程序 stub/descriptor VA 無其他引用（全檔 dword 搜尋：
stub 引用 0、descriptor 引用 1 即 stub 本身）、程序名未儲存、
描述子欄位未找到 owner 索引。非一般程序的未引用 stub（ecx 為槽位偏移）
經引用位置查證為 OCX 事件走其他派發表（如 EzFTP FTP 事件、YahtC Threed 事件），
不是模組程序。Atomic CenterForm（模組公開程序）應在一般池 9 支中，
GT 表單私有 9 支 + 模組 1 支 = 10 支而池只有 9 支，另 1 支疑內嵌/省略，未定案。

因此不假造歸屬：`analyze_vb4_into` 存 `result.vb4_general_procs` 未歸屬池；
decompile 產出每個模組 `.bas`（Attribute + 描述子註解骨架），
一般池敘述暫置第一個模組檔並以英文註解明標未歸屬
（產出原始碼註解用 ASCII，避免 ANSI codepage 寫入中文變 `?`），
其餘模組為純骨架。程序名/簽名未儲存，`Sub Proc_<stubVA>()` 佔位推定。
程序體以 stub+7 trampoline 形狀擷取 P-Code（描述子 ProcSize 切邊界，
已實測驗證），VB4 opcode 表反組譯 + 既有敘述還原；
未命名 opcode（VB4_XXXX）以註解保留，不宣稱可編譯或敘述正確率。
事件程序體同步填入 `.frm`（舊版只有 stub 註解）。

### GT 對照數字（.bas）

| 樣本 | GT 模組 | 產出 .bas | GT 模組程序 | 一般池 | 歸屬正確率 |
|---|---|---|---|---|---|
| Atomic | 1（Module1） | 1 | 1（CenterForm） | 9 | 未解（池含表單私有 9 支，無法區分） |
| DSWIN | 2（DSWIN1+MATH，名稱未確認其一） | 2 | 24+7=31 | 2 | 未解（exe 與 GT 原始碼版本差：表單 14 vs 15，池僅 2 支） |
| YahtC | 無 GT（module_count=3） | 3 | 未知 | 29 | 未知 |
| 3DMaze/EzFTP | 0 | 0 | 0 | 24/3（表單私有） | 不產 .bas ✓ |

模組數 GT 對照：有 GT 者 Atomic 1/1、DSWIN 2/2、3DMaze 0/0、EzFTP 0/0。
程序歸屬正確率不宣稱（無證據）；敘述正確率未以 GT 核對，只報覆蓋
（每程序註解含 P-Code bytes/指令數/已命名 opcode 數）。

`.vbp` 新增 `Module=ModuleN; ModuleN.bas` 行（名稱佔位推定）；
README 更新已還原/未還原清單。

## 3. 測試與回歸

- `tests/test_round31_b.py`：24/24 PASS。涵蓋 GT OCX 8 實例逐值、
  外部表 CLSID、模組定位/池計數、decompile .bas/.vbp/.frm、
  YahtC 211 OCX/3 模組/池 29/partial 0、合成 OCX body 邊界
  （ProgID+Geometry+TabIndex+Ole+Left/Top、截斷 partial）、VB6 抽驗。
- `tests/test_round30_a.py`（副本）：17 tests OK。
- `tests/test_round30_c.py`（副本）：34/36 PASS；2 FAIL 為本輪刻意改變的
  舊期望（`frm_stub_note` 要求 "body not recovered"、`readme_honest`
  要求 .bas「未產出」），整合時須更新該二期望，非退步。
- VB6 回歸抽驗 b_Othello.exe：VB6、20 表單，正常。

## 4. 未解事項

1. 一般程序歸屬（表單私有 vs 標準模組）與程序名/簽名：無證據，暫置明標。
2. Global/Type/Declare 宣告：模組描述子全域資料格式未定案。
3. MSComm 多數屬性、ProgressBar Appearance/_Version 版本差、
   EZFTP Binary/UseCache 順序、CommonDialog FontSize：候選或未還原。
4. Threed 家族屬性（Caption/Font 在 blob 內可見字串）無 GT，未還原。
5. .vbp Object= TypeLib GUID/版本不在 exe 內；對照表推定、版本可能不符；
   GRID32/THREED32/EZFTP 未產 Object= 行。
6. DSWIN exe 與 GT 原始碼版本差（表單/程序數不符），模組程序 GT 對照僅計模組數。
7. VB4 16 位元（VB40016/NE）維持只偵測，排後續。
8. 敘述還原正確率未量化（opcode 命名 326/860，推定）；不宣稱可編譯。

## 5. 計數誠實拆分

- 實質修正：OCX body ProgID/Ole 解析、blob 屬性還原、.frm VB4 OCX 分支、
  外部表 CLSID、模組描述子定位、一般程序池、.bas 產出、事件程序體、
  .vbp Module/Object 行、icon OCX TabIndex 假造修正。共 10 項。
- 驗證：GT OCX 8 實例逐值、YahtC 211 OCX partial 0、12 樣本模組/池計數、
  合成 body 邊界、patch 套用逐位元相同、round30_a 回歸。
- 部分完成：.bas 程序歸屬（暫置）、MSComm/ProgressBar/EZFTP/CommonDialog 家族屬性。
- 跳過待證據：Global/Type/Declare、Threed 屬性、TypeLib GUID 導出、程序名/簽名。

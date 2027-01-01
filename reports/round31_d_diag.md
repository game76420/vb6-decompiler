# 第三十一輪 D 線報告：VB4 16 位元（VB40016.DLL / NE）評估推進

日期：2026-12-31。使用者先前指示先做 32 位，16 位只在不影響
主線時推進並明標。本線只改副本
`reports/round31_d_work/vb6_tool.py`，未動 `work/` 主程式；
產出 `reports/round31_d.patch`（667 行，路徑 `vb6_tool.py`，
已驗證套用到 `round31_baseline/vb6_tool.py` 後與副本
SHA-256 逐位元一致：`9998ec33…f4d90`）。

## 結論（程度）

VB4-16 從「只偵測、不解析」推進到：**NE 結構、VB4 header、
GUITable、表單/控件 designer 串流、外部元件、IID 物件名
已解析；P-Code 程序體、事件還原、程序/方法未支援，明標
不假裝。** 6 支真樣本 72 表單、1,483 控件（陣列展開）、
1,209 控件記錄，72/72 表單記錄數與表單袋表頭吻合。
無原始碼 GT，只報結構數字，不報正確率 %。

## 樣本（證據）

6 支真 VB4-16 shareware（NetTimer、DBLock、45S、RoloDial、
CodeDoctor16、Project Analyzer 16），來源 URL、大小、
SHA-256、SZDD 解壓說明見 `samples/SAMPLES_R31D.md`。
只靜態分析、絕不執行；樣本不打包。曾搜尋附 GT 的 VB4-16
樣本，未找到可合法取得者。

共同證據（6/6）：MZ+NE（`e_lfanew=0x600`）、NE module
reference 只有 `VB40016`、入口 stub far call VB40016
ordinal 100 後接指向 VB4 header 的 far pointer、header
簽名 `81 35 54 B6` 唯一、compiler `0x0976`、LanguageID
`0x0409`、header form_count 與 GUI 表筆數/表單袋數全對。

## 結構定案

- **NE 解析**（新增 `parse_ne`/`NEInfo`）：segment 表
  （sector<<shift）、module refs、resident/nonresident
  names、resource 表（含 `_IID_<物件名>`、`TYPELIB`、
  RT_VERSION/ICON）、relocation chain（type2 internal
  segment reference 鏈，far pointer 的 segment 必須靠鏈
  解析）、ordinal imports（type3）。表格越界/截斷回
  None 不崩潰。
- **偵測強化**：`detect_vb4_16bit` 改為 NE 解析成功且
  module reference 含 `VB40016`。舊版全檔字串比對會把
  資源/字串提到 VB40016 的 NE 誤判；真樣本 6/6 皆正式
  匯入。NE 含字串但無 modref → False（有測試）。
- **VB4-16 header**（新增 `analyze_vb4_16`）：入口 far
  ptr 定位 + 簽名驗證（失敗時簽名唯一搜尋備援並明標
  推定）。欄位與 32 位同偏移至 +0x38；少一個保留 u32，
  故字串長 +0x3C、form_count +0x44、external_count
  +0x48、external record size +0x4A、字串 +0x5C；
  指標皆 far ptr（offset + relocation chain segment）。
  SubMain +0x2C：5 支為 0（表單啟動），codead16 非零
  （第 30 輪未取得的 aSubMain 非零實例）。
- **GUITable** 每筆 0x30：UUID@0、index@0x20、f24@0x24
  （語意未解）、dataSize **u16**@0x26、表單 far ptr@0x2C。
  以 far ptr+dataSize 切袋，不掃描 `FF CC`，避免 P-Code
  區假陽性。
- **表單串流與 VB4-32 同格式**，重用 C 線
  `_vb4_parse_stream` 候選掃描+記錄數驗證（A 線
  `parse_vb4_form_bag` 找第一個 `FF 01` 會被屬性 blob
  假陽性誤導，不可用）。外部控件 cls=255 後處理：
  ProgID（`Threed.SSCommand`、`MSComDlg.CommonDialog`、
  VBX 型 `VBX.MhCardDeck` 等）設為 class_name，幾何
  tag3/TabIndex 以 VB4-32 證據掃描補回，Caption 屬性
  格式未定案保持空並標 `caption_unparsed`。
- **外部元件**：記錄內 OCX/VBX 檔名+ProgID 字串對
  （首筆檔名在表+0xA4，與 32 位同），依 external_count
  在表所在 segment 餘段順序掃描；6 支筆數全對
  （COMDLG16/MSCOMM16/GRID16/THREED16/MHTEXT16/
  MSOUTL16）。45s record size +0x4A=`0x00EB`（其餘
  `0x00B0`，含 VBX 元件，語意明標未定案）。
- **物件清單**：表單物件 + `_IID_*` 非表單者（類別/
  模組，種類推定明標，如 45s `RGBCOLOR`、codead16
  30 個 `*OBJ` 等）；`api_imports` 填 VB40016 ordinal
  匯入（6 支合計 920 筆）。
- **接線與標籤**：`analyze_vb6` PE 解析失敗且偵測
  VB4-16 時走 `analyze_vb4_16`；`compile_mode_label`/
  `gui_status_text`/`gui_code_view_availability`（vb
  可用、pcode 不可用明標原因）/`format_report`（新增
  VB4-16 header/NE 區段）/`decompile_to_source`
  （比照 VB4 產 `.vbp`/`.frm`/report/README，README
  明標已還原/未還原）/`generate_vbp_source`
  （`ExeName16=`/`VersionCompatible16=` 為推定明標，
  無 16 位 .vbp GT）皆更新；`VB4_16BIT_MESSAGE` 改
  部分支援說明。`VBAnalysis` 新增 `ne_info`/
  `vb4_16_header` 欄位。

## 附帶修正（共享 C 線函式，證據）

`_vb4_parse_stream` 表單 Caption 解析：name 後 `0x0D`
為 Form cType，有 Caption 接 `00`+len16+字串，無
Caption 直接接幾何 tag `0x05`。舊版只查 `0x0D`，把
幾何誤讀為 Caption 長度跳過前段控件（codead16
`frmTAB2` 18 筆只解 14 筆、Caption 垃圾）。修正後
18/18、Caption 空，72/72 表單記錄吻合；VB4-32 回歸
36/36 未退步。此修正同時惠及 VB4-32 空 Caption 表單。

## 量化（無 GT，結構數字）

| 樣本 | 表單 | 控件（展開） | 記錄 | 外部元件 | 物件 | ordinal 匯入 |
|---|---:|---:|---:|---:|---:|---:|
| nettimer | 2 | 45 | 45 | 1 | 2 | 41 |
| dblock | 3 | 58 | 48 | 1 | 3 | 58 |
| 45s | 13 | 396 | 160 | 4 | 14 | 84 |
| rolodial | 9 | 288 | 288 | 2 | 9 | 111 |
| codead16 | 24 | 297 | 291 | 6 | 54 | 275 |
| pa16 | 21 | 399 | 377 | 2 | 21 | 351 |
| **合計** | **72** | **1,483** | **1,209** | **16** | **103** | **920** |

Before：表單 0、控件 0、僅偵測訊息。After：如上。
控件數含陣列元素逐筆展開（如 ScoreListing 12 記錄→
183 控件），記錄數為去重 cidx 數，兩者分開計不灌水。

## 測試

- 新增 `tests/test_round31_d.py`：**50/50 PASS**
  （`VB6_TOOL=reports/round31_d_work/vb6_tool.py`）。
  覆蓋 NE 解析、偵測真/假、header、表單/控件/記錄數、
  外部元件/ProgID、SubMain 非零、frmTAB2、標籤/報告/
  匯出、合成 NE（正確 modref）、截斷 NE、VB4-32 不誤判。
- 回歸 `tests/test_round30_c.py`：**36/36 PASS**。
- 回歸 `tests/test_round30_a.py`：16/17，唯一失敗
  `test_vb4_16bit_ne_detect_only`——該測試合成 NE 只放
  VB40016 字串、無 modref 表，且斷言「尚未支援」訊息，
  與本線偵測強化/部分支援矛盾。**整合時主線須更新
  此測試**：改用 `test_round31_d.py` 的 `synthetic_ne`
  （建 modref 表）並改斷言部分支援訊息。不要為舊測試
  保留弱偵測。

## 未解（明列，不假裝支援）

1. P-Code 程序體反組譯、事件槽位還原（16 位 opcode/
   事件表未驗證，不套用 32 位表冒充）。
2. 模組/類別的方法名稱與程序（僅 IID 物件名，種類推定）。
3. ProjectInfo +0x08/+0x0A 計數語意與 32 位對不齊，
   原樣保留未定案；form_count 以 header +0x44 為準。
4. GUITable f24、header +0x50/+0x58 far ptr 語意未定案。
5. 外部控件完整屬性（Caption 等）格式未定案；
   external record 步距未定案（以字串對掃描代替）。
6. MDIForm（cType 20）無實例；TYPELIB 資源未解析；
   表單 Icon/Picture .frx blob 未還原。
7. 無繁中 VB4-16 樣本（codepage 固定 cp1252）；
   Windows 真機 GUI 未測。

## 附帶發現：SZDD 解壓 -2 修正

MS SZDD（`45S.EX_`/`rolodial.ex_`）標準 Okumura LZSS
直接套用解出錯字，根因是 match 來源索引須再減 2：
`i=((b0|((b1&0xF0)<<4))-2)&0xFFF`。文字檔驗證全文
正確、長度全吻合；解壓器留存 `samples/_dl_r31d/szdd.py`。
是否整合 SZDD 支援屬主線裁決（可能讓第 30 輪排除的
95jack11 重新可解），D 線未擴大範圍。

## 檔案

- `reports/round31_d.patch`（667 行，驗證可套用）
- `reports/round31_d_work/vb6_tool.py`（工作副本）
- `tests/test_round31_d.py`（50/50）
- `samples/SAMPLES_R31D.md`、`samples/r31d_*.exe`（6 支，
  不打包）、`samples/_dl_r31d/`（下載原始檔與 szdd.py）

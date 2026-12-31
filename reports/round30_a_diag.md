# 第三十輪 A 線 diag：VB4 32 位元（VB40032.DLL/PE）支援

基線 `round30_baseline/vb6_tool.py`
（SHA-256 `dbe8620875cfa5550e4c9d94bff8a057b16e9df6c805a831e82c9d794f394a24`）
→ 副本 `reports/round30_a_work/vb6_tool.py`
（SHA-256 `e631577d2054da2c69160491bde8ce2c0cd364f927f20a6b18508566acbf2d8d`），
patch `reports/round30_a.patch`（+520/-0 行實質，套用驗證逐位元一致）。
樣本清單/來源/雜湊見 `samples/SAMPLES_R30A.md`；只靜態分析、絕不執行。

## 樣本（4 支真 VB4 32 位元，3 支附原始碼 GT）

| 樣本 | 大小 | GT | 表單 | 控件 | 外部元件 |
|---|---|---|---|---|---|
| r30a_3dmaze.exe | 104,960 | 有 | 2 | 32 | 1 |
| r30a_ezftp.exe | 77,312 | 有 | 3 | 42 | 2 |
| r30a_atomic.exe | 26,112 | 有 | 1 (+1 模組) | 21 | 2 |
| r30a_yahtc.exe | 259,072 | 無 | 9 | 284 | 5 |

四支皆 PE32、只匯入 VB40032.DLL（ordinal 匯入）。
95JACK11（SZDD 壓縮未正確解出）與 POSTIT（無 exe）排除，見 SAMPLES_R30A。

## 結構定案（逐欄位多樣本證據；格式知識參照 Semi VB Decompiler
modVB4 型別與 gist vb4-struct，該 repo 無 LICENSE，僅參照知識、
自己寫碼）

### VB4 header（入口 push 目標，0x60 bytes + 連續字串）
- +0x00 簽名 `81 35 54 B6`（4/4 相同，非 ASCII）
- +0x04 u16 compiler version（4/4 = 0x0976，語意推定）
- +0x24 u16 LanguageID（0x0409）
- +0x2C aSubMain（4/4 = 0，由表單啟動；非零實例未取得）
- +0x30 ProjectInfo VA；+0x34/+0x38 內建控件旗標（推定）
- +0x40..+0x46 四個 u16 字串長度（含 NUL），字串自 +0x60 連續：
  ExeName / ProjectTitle / HelpFile / ProjectName（GT 全對）
- +0x48 u16 FormCount；+0x4C u16 ExternalCount；
  +0x4E u16 = 0xB0（4/4，外部元件記錄大小推定）
- +0x50 aGuiTable；+0x54 thunk 表（推定）；+0x58 外部元件表；
  +0x5C ProjectInfo2（= ProjectInfo+0x34，4/4）

### ProjectInfo
- +0x00 LanguageID u32；+0x08 u16 模組/類別數（Atomic GT=1 對上；
  YahtC=3 無 GT）；+0x0A u16 FormCount
- +0x0C 模組描述子指標陣列（無模組時 0）；+0x10 表單描述子陣列
- +0x1C 計數語意未定案（3/4/2/10），原樣保留不解讀
- PI2+0x0C 相對偏移 = 專案名；PI2+0x10 相對偏移 = 專案路徑
  （YahtC `C:\WEP1\YahtC32` 證實；其餘為空/非路徑已過濾）
- 模組/類別名稱未儲存在 exe（字串池無 Module1），物件清單以
  ModuleN 佔位並明標推定，不冒充真名

### GUITable / 表單袋
- GUITable 每筆 0x30：uuid@0、index@0x20、dataSize@0x28、
  aFormPointer@0x2C（+0x24 語意推定，未使用）
- 表單袋：`FF CC <ver u16=0x2D>`、stream size u32@+9、
  name_len u16@+14、name、00、cType（13 Form / 20 MDIForm）
- 表單屬性：Caption tag0 字串、幾何 tag5 + 4×i32
  （ClientLeft/Top/Width/Height，GT 全對）、BorderStyle tag0x22、
  字體條目 [tag][01][charset][00][flags][weight][size=pt×10000]
  [namelen][name]（Atomic System 9.75/700 GT 對上）
- 控件記錄鏈：`FF <關係碼…> <size u32> <cId> [array idx] <name>
  00 <cType> <TLV>`，下一筆在 size_at+size-1 的 FF；關係碼
  1/2/3/5 重用既有建樹（Frame 子控件 parent 正確）
- 控件 TLV 與 VB5/6 同文法，差異：Caption/Text tag=0（VB5 為 1；
  Menu Caption tag=3 同 VB5）、幾何 tag 依類別（Command/TextBox=4、
  Label/Frame/CheckBox/Option/Picture/Combo=5、ScrollBar=2、
  Image/OLE/Data/外部=3、ListBox/Drive/Dir/File/Shape=4）+ 4×i16、
  TabIndex tag 依類別（Command/ListBox=0x11、多數=0x12、
  Combo=0x13、Drive/Dir/File=0x0B、外部=0x0F）
- 外部控件 cType=0xFF 後接 ProgID 字串（ComctlLib.Slider 等）
- 外部元件表：OCX 檔名 + ProgID 字串對依 ExternalCount 順序掃描
  （首筆檔名在表+0xA4；GUID 區未解讀）

## 量化 before/after（同一批樣本、GT 分母明示）

改前（基線）：4 支皆 `runtime=""`、錯誤「找不到 VBHeader
(VB5! 簽名)」、表單 0、控件 0、物件 0。

改後（GT 三支，逐表單以名稱+出現序配對）：
- 控件命中 95/95（Atomic 21 + EzFTP 42 + 3DMaze 32；GT 無多餘）
- 控件類別 95/95
- Caption 62/64 嚴格字面；2 筆差異皆 GT 側問題：
  AboutBox Label3 的 © 在 GT frm 遺失成雙空格（二進位為 ©）、
  Label2 Caption 在 GT 為 `$"AboutBox.frx":965A` 參照
  （二進位含全文）。語意上 64/64，不灌水計入嚴格數。
- 幾何（Left/Top/Width/Height 四值全等）74/74
  （分母 = GT 有完整幾何的控件；Menu 無幾何不計）
- 表單名稱/Caption/Client 幾何 6/6 表單全對
- YahtC（無 GT）：9 表單、284 控件、5 外部元件解析成功，
  不宣稱正確率

## 偵測與邊界
- 匯入 VB40032.DLL → `runtime="VB4"`，analyze 走 VB4 路徑不崩潰，
  報告含 VB4 Header 區；.frm 產生可吃（Atomic 驗證巢狀 Frame）
- VB4 P-Code 反組譯未支援，錯誤訊息明標，不以 VB5/6 opcode 表冒充
- 16 位元：NE + VB40016 字串 → `runtime="VB4-16"` +
  「VB4 16 位元尚未支援，排後續（NE/VB40016 只偵測、不解析）」，
  不假裝解析（合成 NE 測試；真 16 位元樣本未取得）

## 測試
- 新增 `tests/test_round30_a.py` 17 測試全過（偵測、header、
  ProjectInfo、外部元件、表單/控件 GT、合成袋、合成 NE、
  VB5/VB6 真樣本回歸）
- 既有 `tests/test_vb6_tool.py` 17 測試對副本全過
- 既有 `tests/test_round29_d.py` 以 VB6_TOOL=副本 9 測試全過

## 未解 / 推定明標
- VB4 P-Code opcode 表與反組譯、事件/方法還原：未做（下一階段）
- aSubMain 非零實例、類別模組實例、MDIForm 實例：未取得，
  相關路徑為推定
- header +0x54 thunk 表、ProjectInfo +0x1C 計數、GUITable +0x24：
  語意未定案
- 控件屬性只解 Caption/幾何/TabIndex/字體/ProgID；
  其餘 TLV 屬性（顏色、Value、List 等）未逐項對 GT
- 表單 Icon/Picture blob、選單 Shortcut/Checked 等未解
- 真 VB4 16 位元樣本未取得（只有合成 NE 偵測測試）
- EzFTP 原始下載 URL 未記錄（R18 留存檔，雜湊已記錄）

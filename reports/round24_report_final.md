# VB6 反編譯器第二十四輪最終報告

日期：2026-12-31。主程式 `work/vb6_tool.py` 69,051 行，
SHA-256 `fe5fb9d4063539ac2e9b5aa0483dc8c3350e51d5035691e5ed30cf20652e8d75`。
基線第二十三輪 60,058 行（`round23_baseline/`）。
指示：「繼續做這些」——補與競品（VB Decompiler 付費版公開宣稱，
未實測，不宣稱超越）還差的項目。樣本只靜態分析、絕不執行。

## 結論

競品差距 22 項矩陣：**已有 8／部分 11／未做 3 → 已有 10／部分 12／未做 0**
（詳 `round24_gap_matrix.md`）。未做歸零不等於追平：部分項多為子集，
逐項明標。GUI 解讀率量化四模式全等（本輪無 GUI 量測口徑變更，
新功能屬分母外，明標不灌分），fail 全 0：

| 集合 | before | measureonly | drawonly | full |
|---|---|---|---|---|
| 全 102 支 | 96.76% | 96.76% | 96.76% | **96.76%**（112,152/3,752/0） |
| r21 新 11 支 | 98.01% | 98.01% | 98.01% | **98.01%**（6,939/141/0） |
| r23 新 13 支 | 99.21% | 99.21% | 99.21% | **99.21%**（1,883/15/0） |
| 全 115 支 | 96.80% | 96.80% | 96.80% | **96.80%**（114,035/3,767/0） |
| 全 126 支 | 96.87% | 96.87% | 96.87% | **96.87%**（120,974/3,908/0） |

量化明細 `reports/round24_final.json`（baseline 與 work 兩工具各
126 支實跑合併）。approx 不算 correct（保守口徑）。

## A 線：.NET 結構化 C#＋WinForms 基礎

- 結構化 C#：基本塊 CFG＋支配/後支配＋自然迴圈，還原 if/else
  （else-if 攤平）、&&/|| 短路、while、do-while、for 近似、switch、
  try/catch/finally、using 近似、foreach 僅標註；無法結構化退回
  goto 計數。CLI `--dotnet-csharp-structured`／
  `--dotnet-structured-json`；舊 `--dotnet-csharp` 不變。
  GUI .NET 分頁新增「C# 結構化（推定）」「WinForms 控件樹」檢視。
- 真樣本 3 支全量 9,248 方法：完全結構化 8,574（92.7%）；
  goto 殘餘 1,874，較直線版 19,062 減少約 90.2%。
- WinForms：InitializeComponent 符號執行還原控件樹/屬性/事件，
  CLI `--winforms`／`--winforms-json`。合成 fixture 驗證，
  **無真 WinForms exe 樣本明標**；WPF/BAML 僅偵測未還原。
- 未解：async/iterator 狀態機、lambda、foreach 改寫、.resx/
  DataBindings、不可約 CFG 仍 goto（605 方法）。

## B 線：Native Tracing 第一期＋x64 基礎

- 自有 x86-32 解碼+模擬子集（ALU/分支/字串指令/FPU 子集，
  80-bit 以 double 近似明標），暫存器/旗標/合成堆疊/稀疏記憶體；
  外部呼叫全 stub（IAT/thunk/影像外），絕不執行樣本。
  CLI `--native-trace`／`--native-trace-steps`／
  `--native-trace-stub`／`--native-trace-break`／
  `--native-trace-args`；GUI Tracing 分頁 P-Code/Native 切換
  （GUI 未實測明標）。
- 真樣本 Othello 前 20 程序：17 returned、1 fault、2 step_limit，
  總 8,326 步、未支援 0（已執行口徑）。
- x64：PE32+ 解析＋x86-64 解碼子集（REX/RIP 相對/r8–r15），
  CLI `--x64-disasm`；真 x64 原生樣本未測、capstone 路徑未實測、
  x64 不模擬，明標。

## C 線：其他殼自動解包＋字串編輯寫回

- 新增 3 種真自動解包（串接 analyze 流程、狀態明示；公開真
  packed 樣本靜態分析、未執行）：FSG 1.31/1.33/2.0、MEW 11
  雙模式、MPRESS PE32 雙 codec（LZMAT/LZMA），與 golden
  逐位元組對照、IAT 差異揭露。偵測修正 FSG!/MEW/nsp 區段名。
- PECompact/Petite/NSPack/MPRESS PE32+ 維持 detection-only
  並明示原因；重建 PE 供靜態解析、不宣稱可執行。
- 字串編輯寫回：`--string-edit`／`--string-replace`＋
  `--string-out` 必填（拒覆寫原檔），等長/較短補零、較長報錯、
  回讀驗證；GUI 字串分頁編輯列（真機未驗證）。

## D 線：API 原型庫＋雙方案/Fast＋產生混淆器

- API 原型庫 753 支（參數名/型別/回傳/Declare），呼叫行尾
  `[API原型]` 註解，CLI `--api-proto`／`--api-proto-list`；
  未逐支對 MSDN 核對明標。
- 雙方案 `--decompile-scheme stack|nostack`、Fast `--fast`
  （跳過 6 類分析明列，GUI 下拉+勾選）；**Fast 小樣本未穩定
  加速、未宣稱加速證實**。
- 產生混淆器 `--obfuscate-src/--obfuscate-out`：原始碼名稱
  混淆（保留關鍵字/API/控件/事件名）＋字串 XOR/Chr$ 加密，
  附對照表與還原驗證（真樣本 15 檔、48 項通過）；
  **不保證可編譯（無 VB6 編譯器驗證）明標**。

## 測試

全量 743 項（discover 727＋script-style 16），failures 0、
errors 0、skipped 5；本輪新測試 83 項（A17/B24/C25/D17）全過，
整合後以主程式重跑通過。整合衝突 2 hunk（B/D CLI 區塊同錨點）
人工併入，`--help` 新入口齊全。

## 未解

.NET async/lambda/WPF 還原、WinForms 真樣本、Native 完整模擬/
MMX/x64 模擬與真樣本、PECompact/Petite/NSPack 解包、
API 原型逐支核對、Fast 加速證實、混淆器編譯驗證、
繁中 P-Code/FlatScrollBar/MonthView 樣本、pd* 靜態上限、
Windows 真機/付費版未實測，不宣稱超越付費版。

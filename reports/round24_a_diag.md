# VB6 反編譯器第二十四輪 A 線：.NET 結構化 C# + WinForms 還原基礎

日期：2026-12-31。基線 round23（`round23_baseline/vb6_tool.py`
60,058 行，SHA-256 d0d6d1fc…fbca1，與 `work/vb6_tool.py` 一致）。
本線只在 `reports/round24_a_work/vb6_tool.py` 副本開發
（62,773 行，SHA-256 3adb0c3c…870c4，diff 約 +2,723/−8 行），
未改 work/ 本體（雜湊與基線一致，已驗證）。
產出：`reports/round24_a.patch`（124,049 B，已驗證可套用到
基線副本、套用後雜湊與副本一致、py_compile 通過）、
`tests/test_round24_a.py`（17 項全過）、本 diag、
量化腳本與紀錄 `reports/round24_a_work/quantify.py` /
`quantify.log`。樣本只靜態分析、絕不執行；IL/EH 格式依
ECMA-335 公開規格，未拆任何競品核心。

## 做了什麼

### 1. 結構化 C#（`decompile_dotnet_csharp_structured`）

- IL 基本塊 CFG（分支/switch/EH 邊界切塊）＋支配/後支配
  （ipdom，bitmask 迭代）＋自然迴圈偵測（回邊＋支配）。
- 還原：if/else（含 else-if 攤平）、&&/|| 短路合併（推定
  標註）、while、do-while（含表頭自迴圈形狀）、for 近似
  （init/cond/incr 形狀符合時改寫，標「for 近似還原
  （推定）」）、switch（case 分組、default、break 補齊）、
  try/catch/finally（EH 子句分組，巢狀同起點取外層先行；
  catch 變數由 handler 首塊 pop/stloc 例外物件還原；
  fault 以 finally 近似標註、filter 以 when 近似標註並列
  filter 敘述）、using 近似（單一 finally 且僅 null 檢查＋
  Dispose 時改寫，標推定）、foreach 僅偵測標註
  （GetEnumerator/MoveNext/get_Current，迴圈仍以 while
  呈現，不改寫）、async/iterator 狀態機型別標註未還原。
- 跨塊堆疊值以暫存變數傳遞（`stack_XXXX_N`，宣告標推定、
  型別未知 object），ternary/短路/constrained 形狀可還原；
  共用出口（單一 return/throw 塊）複製敘述取代 goto。
- 無法結構化退回 `goto IL_XXXX; /*無法結構化，退回 goto*/`
  ＋標籤並計數；不可達/handler 殘餘區塊明標未結構化並發射，
  不遺漏指令。完全結構化定義：goto 殘餘 0、未結構化區塊 0、
  未還原/堆疊異常 0（無本體方法計入完全結構化，見量化註）。
- 入口：CLI `--dotnet-csharp-structured`（可搭
  `--dotnet-method` / `--dotnet-max-methods`）、
  `--dotnet-structured-json FILE`；舊 `--dotnet-csharp`
  直線偽碼行為不變（測試斷言舊版仍輸出 goto）。
  GUI .NET 分頁檢視新增「C# 結構化（推定）」與
  「WinForms 控件樹」兩選項（源碼接線測試；真機 GUI 未驗證）。

### 2. WinForms 控件樹（`analyze_dotnet_winforms`）

- 符號執行每個 `InitializeComponent` IL：newobj 控件建立
  （欄位/區域變數）、set_Location/Size/ClientSize/Text/Name/
  TabIndex/Anchor/Dock 等屬性 setter（Point/Size 結構化為
  x/y、width/height；bool 依簽章轉換；AnchorStyles/DockStyle/
  FormStartPosition/FormBorderStyle/AutoScaleMode 以公開 API
  常數對照列舉名，未知值保留數值）、add_ 事件接線
  （delegate newobj＋ldftn 還原 handler 名）、
  Controls.Add/AddRange（陣列 stelem 還原）建控件樹、
  其他集合（Items 等）Add/AddRange 記錄、
  SuspendLayout/ResumeLayout/PerformLayout/BeginInit/EndInit
  版面呼叫記錄、ComponentResourceManager.ApplyResources
  僅記錄（.resx 內容未解析）、未加入樹的孤兒控件與未處理
  呼叫逐項列出、InitializeComponent 內分支計數明標
  （符號執行依指令序，分支路徑未分流）。
- 偵測證據：AssemblyRef System.Windows.Forms、TypeRef
  System.Windows.Forms.*、InitializeComponent 方法數、
  Form/UserControl/Control 衍生型別清單。
- 入口：CLI `--winforms`（文字樹）、`--winforms-json [FILE]`
  （給檔另存、不給值印 stdout）；非 .NET 回傳碼 1。
- WPF/BAML：僅偵測（AssemblyRef PresentationFramework 等、
  TypeRef System.Windows.*、ManifestResource .baml/.xaml/
  .g.resources），未還原 XAML/BAML，明標。無 WPF 真樣本，
  以合成 ManifestResource 測試偵測路徑。

## 真樣本量化（round23_b 三支，全量 MethodDef，非抽樣）

| 樣本 | 方法 | 有本體 | 完全結構化 | goto 殘餘 | 基線 goto | 未結構化區塊 | fallback |
|---|---|---|---|---|---|---|---|
| Newtonsoft netstandard2.0 | 4,185 | 4,064 | 3,835（91.6%） | 1,211 | 10,239 | 101 | 96 |
| Newtonsoft net20 | 3,865 | 3,707 | 3,586（92.8%） | 594 | 7,838 | 44 | 86 |
| Serilog netstandard2.0 | 1,198 | 1,098 | 1,153（96.2%） | 69 | 985 | 0 | 36 |
| 合計 | 9,248 | 8,869 | 8,574（92.7%） | 1,874 | 19,062 | 145 | 218 |

口徑誠實揭露：完全結構化率分母為全部方法（含無本體 379 支，
無本體計入完全結構化）；只看有本體方法為
(8,574−379)/8,869 = 92.4%。基線 goto 為舊直線偽碼輸出中
`goto IL_` 出現次數（含條件 goto 與 switch case goto），
結構化 goto 殘餘較基線減少約 90.2%。標籤 1,282 個
（基線 14,122）。結構計數合計：if 10,063、else 7,716、
while 519、do-while 89、for 近似 217、switch 269
（case 2,546）、try 641、catch 190、finally 453
（fault 44）、using 近似 216、foreach 標註 256、
短路合併 806。fallback 218（基線 243，同口徑未還原/
堆疊異常）。三支皆函式庫 DLL：WinForms/WPF 均未偵測
（forms 0），與預期一致；WinForms 還原僅以合成
InitializeComponent fixture 驗證，無真 WinForms exe 樣本。
結構化耗時（本機 CPU 受限，僅供參考）：Newtonsoft
netstandard 約 34 秒、net20 約 40 秒、Serilog 約 4 秒。

## 測試

- 新增 `tests/test_round24_a.py` 17 項全過（合成 fixture：
  if/else、for 近似、while、do-while、switch、巢狀
  try/catch/finally、using 近似、短路 &&、foreach 標註、
  雙入口不可約 goto 殘餘＋標籤、舊直線版不變；
  WinForms 控件樹/屬性/列舉/事件/Add/AddRange/版面/孤兒/
  文字樹/JSON、WPF 合成偵測；真樣本 Newtonsoft＋Serilog
  全量量化斷言；CLI 結構化/WinForms/JSON/非 .NET 回傳碼；
  GUI 接線源碼斷言）。實跑 17 tests OK（約 122 秒，
  主要為真樣本全量）。
- 迴歸：`tests/test_round23_b.py` 合成＋CLI＋GUI 子集
  13 項對副本實跑全過（真樣本子集未重跑，整合階段跑）。
- 未跑全量測試套件（整合階段跑）。

## 未解 / 邊界（誠實明標）

- 結構化非完整 C# 反編譯：async/iterator 狀態機、lambda/
  匿名型別、屬性/事件存取器合併、enum 常數名稱（WinForms
  五種列舉除外）、字串內插、模式比對未還原；foreach 僅
  標註未改寫；for/using/短路為近似推定；不可約 CFG 與
  部分共用區塊仍退回 goto（合計 1,874 處、含 goto 方法
  605 支）；未結構化區塊 145 個（多為 handler/不可達殘餘）。
- 跨塊堆疊暫存型別未知（宣告 object，推定）；堆疊深度
  不一致的合併點可能仍有 `/*stack?*/`（計入 fallback）。
- WinForms：無真樣本驗證；.resx 資源內容、DataBindings、
  設計器序列化（CodeDom）其他形狀、第三方控件屬性語意
  未還原；InitializeComponent 分支路徑未分流（條件建立
  控件會依指令序全收，分支數明標）；列舉對照僅五種。
- WPF/BAML 僅偵測未還原，無真樣本。
- GUI .NET 分頁新檢視未真機驗證；Windows 真機未驗證。
- 混淆組件僅照 metadata/IL 如實輸出，未做反混淆；
  控制流混淆方法預期 goto 殘餘偏高。

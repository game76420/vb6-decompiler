# VB6 反編譯器第二十九輪 A 線：.NET expression tree RuntimeVariables/Dynamic 還原

日期：2026-12-31。基線 round29
（`round29_baseline/vb6_tool.py` 88,814 行，SHA-256
`7774ad8e…a654`，與 `work/vb6_tool.py` 雜湊一致、未改
work/ 本體）。本線在 `reports/round29_a_work/vb6_tool.py`
副本開發（89,292 行，SHA-256 `db65953c…64b9`，diff
+488/−10 行，淨增 +478 行）。產出：
`reports/round29_a.patch`（596 行，路徑
`a/vb6_tool.py`／`b/vb6_tool.py`，已驗證可套用到基線
副本、套用後雜湊與副本一致）、本 diag、測試
`reports/round29_a_work/test_round29_a.py`（整合時由
主線放入 `tests/test_round29_a.py`，8 項全過）、量化
`reports/round29_a_work/quantify.py`／`quantify.json`／
`quantify.log`、套用腳本 `apply_r29a.py`。樣本只靜態
分析、絕不執行；沿用 round27/28 的 5 支真樣本（來源
與雜湊見 round25_a_diag.md），未新抓樣本、未拆競品
核心，付費版未實測，不宣稱超越。

## 做了什麼

延續 round27/28 的 `analyze_dotnet_exprtree` 直線符號
執行，把上一輪計 `unhandled_factory_calls` 的
RuntimeVariables/Dynamic 還原。完整度沿用節點
`complete` 分級：操作數含未知來源（變數集合/binder/
成員名/參數資訊以參數或輔助方法回傳傳入等）計
partial，不宣稱完整還原。

- RuntimeVariables：`Expression.RuntimeVariables`
  params 陣列與 `IEnumerable<ParameterExpression>`
  兩 overload 皆還原變數清單。無 C# 對應語法，以
  推定之 pseudo-C# 呈現並註記型別清單，如
  `/*runtime variables: int x, string y*/ new
  IRuntimeVariables { x, y }`（形式為推定，明標於
  輸出 note）；空清單明標 `(none)`；變數集合以
  變數傳入折疊為 `/*var:vars*/` 計 partial。
  `Expression.Variable` 與 `Parameter` 區分
  （節點 `is_variable`、統計 `variable_sites` 為
  `parameter_sites` 子集）；Block 完整度改含宣告
  變數。附帶 `get_Item`/`set_Item` 還原為索引器
  （`IRuntimeVariables { x }[0]`）。
- Dynamic：`Expression.Dynamic(binder, returnType,
  args)` 與 `Expression.MakeDynamic(delegateType,
  binder, args)` 依 binder 種類還原 dynamic 語法
  （形式為推定，明標於 note）。binder 構成件
  結構化攔截：`Microsoft.CSharp.RuntimeBinder.
  Binder.*`（GetMember/SetMember/InvokeMember/
  Invoke/GetIndex/SetIndex/BinaryOperation/
  UnaryOperation/Convert/IsEvent）與
  `CSharpArgumentInfo.Create`（flags/名稱）；
  flags 以 `|` 組合時常數折疊判讀列舉值。
  還原形式：`((dynamic)d).Foo`、
  `((dynamic)d).Foo = 1`、
  `((dynamic)d).Bar<int>(count: ref n, 3)`（型別
  引數、具名/ref/out 參數）、`((dynamic)d)(1)`、
  `((dynamic)d)[0]`／`[0] = 2`、二元運算（含
  BinaryOperationLogical 的 `&&`/`||`、CheckedContext
  的 `checked(…)`、Power 以 `Math.Pow` 呈現）、
  一元運算（`!`/`-`/`~`/`++`/`--` 前後置/IsTrue/
  IsFalse）、Convert `(int)((dynamic)d).Foo`；巢狀
  dynamic 不重複加 cast。回傳型別非 object/void 與
  MakeDynamic 委派型別以註記保留
  （`/*dynamic type: int*/`／
  `/*dynamic delegate: Func*/`）。IsEvent 無 C#
  對應形式，明標 `/*dynamic IsEvent: Changed*/`
  計 partial；binder 未知（參數傳入/自訂 binder
  類別）、成員名未知、參數資訊數量與引數不符皆
  計 partial，不灌分。
- 統計新增 `variable_sites`、
  `runtime_variables_sites/recovered`、
  `runtime_variable_refs`（變數清單項目數，含未知
  集合佔位 1 項）、`dynamic_sites/recovered`、
  `binder_sites/recovered`、`binder_by_op`、
  `arg_info_sites`（recovered＝節點 complete；
  binder_sites 計所有 `Binder.*` 呼叫點，不限
  Dynamic 內）；文字輸出新增
  RuntimeVariables/Dynamic/Binder 計數行，標題更新
  為第二十九輪 A，JSON 同步。仍未還原者
  （DebugInfo/Increment 系等）維持計
  `unhandled_factory_calls` 明標。

合成範例（fixture 實跑輸出）：
`() => { int x; string y; x = 1; /*runtime variables:
int x, string y*/ new IRuntimeVariables { x, y } }`、
`(d, n) => ((dynamic)d).Bar<int>(count: ref n, 3)`、
`d => { /*dynamic type: bool*/ ((dynamic)d).Foo &&
((dynamic)d).Bar; /*dynamic type: bool*/
!((dynamic)d).Foo; /*dynamic type: int*/
(int)((dynamic)d).Foo }`。

## 真樣本量化（quantify.py 實跑，靜態分析）

| 樣本 | 掃描方法 | 工廠呼叫（未處理） | Lambda（完整/partial） | RuntimeVariables 還原/總數 | Dynamic 還原/總數 | Binder 完整/總數 | Variable |
|---|---|---|---|---|---|---|---|
| MahApps.Metro 2.4.10 net47 | 3,768 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 |
| KeePass 2.57 | 9,325 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 |
| Newtonsoft netstandard2.0 | 4,064 | 72（0） | 7（0/7） | 0/0 | 0/0 | 0/0 | 1 |
| Newtonsoft net20 | 3,707 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 |
| Serilog netstandard2.0 | 1,098 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 |
| 合計 | 21,962 | 72（0） | 7（0/7） | 0/0 | 0/0 | 0/0 | 1 |

誠實分級：5 支真樣本皆無 RuntimeVariables/Dynamic
（及 Binder/CSharpArgumentInfo）呼叫，分母為 0，
**不宣稱真樣本還原率**；本輪還原能力以合成 fixture
驗證（見下）。round27/28 基線數字不變：Newtonsoft
netstandard2.0 工廠 72、未處理 0、Lambda 形式還原
7/7、完整 0/7、partial 7/7（本體依賴 runtime 反射
變數），既有 `Expression.Variable` 1 處；其餘 4 支
零工廠呼叫。本輪新增工廠方法名（MakeDynamic）未使
真樣本工廠總數灌水（72 不變）。

## 測試

- `test_round29_a.py` 8 項全過（124.5 秒，log
  `reports/round29_a_work/test_round29_a.log`）：合成
  fixture 16 方法（RuntimeVariables Block 兩變數/
  IEnumerable/未知 partial/空清單/IRuntimeVariables
  索引器、Dynamic GetMember、InvokeMember 型別引數
  ＋具名 ref、SetMember/SetIndex、BinaryOperation
  邏輯運算/UnaryOperation/Convert、Invoke/GetIndex、
  MakeDynamic、未知 binder/未知成員名/IsEvent/參數
  資訊數量不符 partial、Increment 仍 unhandled），
  統計斷言 RuntimeVariables 5 處完整 4、變數參照 5、
  Variable 3、Dynamic 18 處完整 14（Dynamic 工廠
  17＋MakeDynamic 1，含方法 8 內嵌 GetMember 4 處）、
  Binder 17 處完整 16、CSharpArgumentInfo 22、
  unhandled 1、Lambda 16（完整 9/partial 7）；真樣本
  5 支 RuntimeVariables/Dynamic/Binder 0/0 與
  Newtonsoft 基線不變；CLI 文字/JSON 計數行。載入
  方式同 round28：預設
  `reports/round29_a_work/vb6_tool.py`，整合後以
  `VB6_TOOL=work/vb6_tool.py` 執行。首跑統計期望
  手算漏計內嵌 GetMember 4 處（Dynamic 實 18、
  Binder 實 17、ArgInfo 實 22），已依 fixture 記錄
  數更正期望，未改實作湊數；另修未知變數註記巢狀
  `/*…/*var:…*/*/` 與空清單 `{  }` 呈現。
- 回歸：round27_a 合成 4 項＋CLI 2 項＋GUI 接線
  1 項以 A 線副本執行全過（59.5 秒，log
  `reports/round29_a_work/regression_round27.log`）。
  round28_a 合成 7 項＋CLI 1 項僅 1 項失敗
  （`test_stats_counts` 舊斷言 unhandled=1，實 0，
  因 RuntimeVariables 本輪已還原，屬預期變更；
  log `reports/round29_a_work/regression_round28.log`）。
  **整合者注意**：放入本 patch 後須同步更新
  `tests/test_round28_a.py` 該斷言（unhandled 1→0、
  註解改為 RuntimeVariables 已還原），否則全量測試
  會有此 1 項失敗。

## 未解／邊界（誠實明標）

- 真樣本 RuntimeVariables/Dynamic/Binder 分母為 0，
  還原能力僅合成 fixture 證據，未在真實組件驗證；
  若後續取得含 dynamic expression tree 的真樣本
  （如使用 `Expression.Dynamic` 的 DLR/腳本類
  組件），應再量化還原/總數。
- 呈現形式為推定：RuntimeVariables 的 pseudo-C#
  `new IRuntimeVariables { … }` 非可直接編譯的 C#；
  Dynamic 的 `((dynamic)…)` cast、回傳型別/委派
  型別註記、Power 的 `Math.Pow` 皆為形式推定。
  binder flags 中 UseCompileTimeType/Constant/
  IsStaticType/InvokeSimpleName/ResultDiscarded 等
  無語法對應者未呈現（IsStaticType 靜態成員存取
  形式未特別處理）；Convert 的 ConvertArrayIndex
  旗標未區分呈現。
- 自訂 CallSiteBinder 子類別（非 C# RuntimeBinder）
  語意未知，計 partial 明標；VB late binding
  （Microsoft.VisualBasic.CompilerServices）binder
  未攔截，同計 partial。binder/參數資訊以輔助方法
  回傳集合傳入時計 partial，不跨方法追蹤；分支
  fall-through 近似、未建模指令可能使堆疊失衡
  （pop 以 unknown 明標、計 partial），同 round27。
- 仍未還原：DebugInfo、Increment/Decrement 與
  前後置遞增指定等（計 unhandled 明標）；
  MakeBinary/MakeUnary 的 ExpressionType 對照仍為
  子集。
- GUI 沿用 round27 的 expression tree 檢視（文字
  格式已更新計數行），真機 GUI 未驗證；Windows
  真機未測。
- 競品差距矩陣建議整合者更新（不升「已有」）：
  .NET expression tree 補 RuntimeVariables/Dynamic
  還原（合成驗證、真樣本分母 0），矩陣維持「部分」。

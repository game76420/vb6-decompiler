# VB6 反編譯器第二十八輪 A 線：.NET expression tree Try/Switch/Loop 還原

日期：2026-12-31。基線 round28
（`round28_baseline/vb6_tool.py` 84,983 行，SHA-256
`e6ad916e…5a85`，與 `work/vb6_tool.py` 雜湊一致、未改
work/ 本體）。本線在 `reports/round28_a_work/vb6_tool.py`
副本開發（85,390 行，SHA-256 `be3f0d83…c1d5`，diff
+412/−5 行，淨增 +407 行）。產出：
`reports/round28_a.patch`（476 行，路徑
`a/vb6_tool.py`／`b/vb6_tool.py`，已驗證可套用到基線
副本、套用後雜湊與副本一致）、本 diag、測試
`tests/test_round28_a.py`（與
`reports/round28_a_work/test_round28_a.py` 同內容，
9 項全過）、量化 `reports/round28_a_work/quantify.py`／
`quantify.json`／`quantify.log`。樣本只靜態分析、
絕不執行；沿用 round27 的 5 支真樣本（來源與雜湊見
round25_a_diag.md），未新抓樣本、未拆競品核心，
付費版未實測，不宣稱超越。

## 做了什麼

延續 round27 的 `analyze_dotnet_exprtree` 直線符號執行，
把上一輪計 `unhandled_factory_calls` 的 Try/Switch/Loop
系工廠方法還原為 C# 陳述式形式（形式為推定，明標於
輸出 note 與文字標題）。完整度沿用節點 `complete`
分級：操作數含未知來源（handlers/comparison/label
以參數或輔助方法回傳傳入等）計 partial，不宣稱完整
還原。overload 以參數個數＋簽章參數型別
（`sig_params`，如 `ParameterExpression`／`System.Type`／
`LabelTarget`）判別，不靠猜測節點種類。

- Try 系：`TryCatch`／`TryCatchFinally`／`TryFinally`／
  `TryFault`／`MakeTry`（含結果型別註記
  `/*try type: T*/`、fault 以 `/*fault*/ { … }` 註記
  保留，C# 無 fault 對應形式）、`Catch` 三形態
  （`Catch(Type, body)`、`Catch(ParameterExpression,
  body[, filter])` 還原 `catch (T ex) when (filter)`）、
  `MakeCatchBlock`（variable/filter 為 null 時省略）。
  handlers 為陣列/List 集合節點時逐一展開；以變數
  傳入折疊為 `/*handlers:變數*/` 計 partial。無
  handler/finally/fault 的退化形式明標
  `/*no handlers*/` 計 partial。
- Switch 系：`Switch` 四種 overload（2/3/4/5 參數，
  含 defaultBody、comparison MethodInfo、結果型別；
  comparison/型別以註記保留，已知 ldtoken 方法名
  還原、變數傳入計 partial）、`SwitchCase`（多
  testValues 還原 `case 1: case 2: body; break;`；
  無 testValues 明標 `/*case ?:*/` 計 partial）。
- Loop 系：`Loop(body[, breakLabel[, continueLabel]])`
  還原 `while (true) { body }`，具名 label 以註記
  保留（`/*break label: done*/`）、未知 label 計
  partial；`Label` target 建立（`()`／`(string)`／
  `(Type)`／`(Type, string)`，無名自動編號
  `label1…`、型別保留於 Label 表達式註記）與
  `Label(target[, defaultValue])` 表達式
  （`name: ; /*label type: T, label value: v*/`）；
  `Goto`／`Break`／`Continue`／`Return`（含 value/
  型別註記保留）。附帶還原 Loop/Try 本體常見的
  `IfThen`／`IfThenElse`（`if (…) { … } else { … }`）。
- 統計新增 `try_sites/try_recovered`、
  `switch_sites/switch_recovered`、
  `loop_sites/loop_recovered`、`catch_sites`、
  `switch_case_sites`、`label_target_sites`、
  `goto_sites`（recovered＝節點 complete）；文字輸出
  新增 Try/Switch/Loop 計數行，JSON 同步。仍未還原
  者（RuntimeVariables/DebugInfo/Dynamic/Increment
  系等）維持計 `unhandled_factory_calls` 明標。

合成範例（fixture 實跑輸出）：
`x => try { x = x + 1 } catch (InvalidOperationException)
{ x = 0 } catch (ArgumentException ex) when (x == 0)
{ x = 2 }`、`x => switch (x) { case 1: case 2: 10;
break; case 3: 20; break; default: 0; break; }`、
`x => while (true) /*break label: done*/ { { if (x == 0)
{ break; } else { continue; } ; x = x + 1 } }`。

## 真樣本量化（quantify.py 實跑，靜態分析）

| 樣本 | 掃描方法 | 工廠呼叫（未處理） | Lambda（完整/partial） | Try 還原/總數 | Switch 還原/總數 | Loop 還原/總數 | Catch | SwitchCase | LabelTarget | Goto |
|---|---|---|---|---|---|---|---|---|---|---|
| MahApps.Metro 2.4.10 net47 | 3,768 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 | 0 | 0 | 0 |
| KeePass 2.57 | 9,325 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 | 0 | 0 | 0 |
| Newtonsoft netstandard2.0 | 4,064 | 72（0） | 7（0/7） | 0/0 | 0/0 | 0/0 | 0 | 0 | 0 | 0 |
| Newtonsoft net20 | 3,707 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 | 0 | 0 | 0 |
| Serilog netstandard2.0 | 1,098 | 0（0） | 0（0/0） | 0/0 | 0/0 | 0/0 | 0 | 0 | 0 | 0 |
| 合計 | 21,962 | 72（0） | 7（0/7） | 0/0 | 0/0 | 0/0 | 0 | 0 | 0 | 0 |

誠實分級：5 支真樣本皆無 Try/Switch/Loop（及 Catch/
SwitchCase/Label/Goto）工廠呼叫，分母為 0，
**不宣稱真樣本還原率**；本輪還原能力以合成 fixture
驗證（見下）。round27 基線數字不變：Newtonsoft
netstandard2.0 工廠 72、未處理 0、Lambda 形式還原
7/7、完整 0/7、partial 7/7（本體依賴 runtime 反射
變數）；其餘 4 支零工廠呼叫。本輪新增工廠方法名
（Catch/SwitchCase/Break 等）未使真樣本工廠總數
灌水（72 不變）。

## 測試

- `tests/test_round28_a.py` 9 項全過（101.9 秒，log
  `reports/round28_a_work/test_round28_a.log`）：合成
  fixture 14 方法（TryCatch＋Catch Type/Parameter+
  filter、TryCatchFinally＋MakeCatchBlock、TryFinally、
  TryFault、MakeTry、Switch 3 參數多 testValues、
  Switch 5 參數 comparison 已知、Switch comparison
  變數 partial、SwitchCase 空 testValues partial、
  Loop＋具名/無名 label＋IfThenElse/Break/Continue、
  Label 型別+值/Goto/Return、handlers 變數 partial、
  break label 變數 partial、RuntimeVariables 仍
  unhandled），統計斷言 Try 6 處完整 5、Switch 4 處
  完整 2、Loop 2 處完整 1、Catch 4、SwitchCase 5、
  LabelTarget 3、Goto 1、unhandled 1；真樣本 5 支
  Try/Switch/Loop 0/0 與 Newtonsoft 基線不變；CLI
  文字/JSON 計數行。載入方式同 round27：預設
  `reports/round28_a_work/vb6_tool.py`，整合後以
  `VB6_TOOL=work/vb6_tool.py` 執行。首跑統計期望
  手算錯誤 2 處（Catch 實 4、SwitchCase 實 5），
  已依 fixture 記錄數更正期望，未改實作湊數。
- 回歸：round27_a 合成 4 項＋CLI 2 項＋GUI 接線
  1 項以 A 線副本執行全過（61.2 秒，log
  `reports/round28_a_work/regression_round27.log`）。

## 未解／邊界（誠實明標）

- 真樣本 Try/Switch/Loop 分母為 0，還原能力僅合成
  fixture 證據，未在真實組件驗證；若後續取得含
  控制流 expression tree 的真樣本（如使用
  `Expression.TryCatch` 的 ORM/編譯器類組件），
  應再量化還原/總數。
- 呈現形式為推定之 C# 陳述式形式：expression tree
  的 Try/Switch/Loop 是有值表達式，陳述式呈現不
  保留值語意細節；fault/comparison/結果型別/
  label 值以註記保留資訊，非可直接編譯的 C#。
- 分支 fall-through 近似、未建模指令可能使堆疊
  失衡（pop 以 unknown 明標、計 partial），同
  round27；handlers/cases 以輔助方法回傳集合傳入
  時計 partial，不跨方法追蹤。
- 仍未還原：RuntimeVariables、DebugInfo、Dynamic、
  Increment/Decrement 與前後置遞增指定等（計
  unhandled 明標）；MakeBinary/MakeUnary 的
  ExpressionType 對照仍為子集。
- GUI 沿用 round27 的 expression tree 檢視（文字
  格式已更新計數行），真機 GUI 未驗證；Windows
  真機未測。
- 競品差距矩陣建議整合者更新（不升「已有」）：
  .NET expression tree 補 Try/Switch/Loop 還原
  （合成驗證、真樣本分母 0），矩陣維持「部分」。

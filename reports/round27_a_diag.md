# VB6 反編譯器第二十七輪 A 線：.NET（expression tree／BAML PropertyCustom／靜態資源鍵）

日期：2026-12-31。基線 round27
（`round27_baseline/vb6_tool.py` 80,705 行，SHA-256
`0fca67ff…88aaf`，與 `work/vb6_tool.py` 雜湊一致、未改
work/ 本體）。本線在 `reports/round27_a_work/vb6_tool.py`
副本開發（82,416 行，SHA-256 `20ee78b4…0025b`，diff
+1,735/−24 行，淨增 +1,711 行）。產出：
`reports/round27_a.patch`（1,917 行，路徑
`a/vb6_tool.py`／`b/vb6_tool.py`，已驗證可套用到基線
副本、套用後雜湊與副本一致）、本 diag、測試
`tests/test_round27_a.py`（與
`reports/round27_a_work/test_round27_a.py` 同內容，
12 項全過）、量化 `reports/round27_a_work/quantify.py`／
`quantify.json`／`quantify.log`（修正後重跑，統計不變、
僅型別關鍵字文字更新）。樣本只靜態分析、絕不執行；
沿用 round25/round23 既有真樣本（來源與雜湊見
round25_a_diag.md），未新抓樣本、未拆競品核心，
付費版未實測，不宣稱超越。

## 接手盤點與中斷修復

前一代理因系統重啟中斷，已完成部分（expression tree
還原、BAML PropertyCustom 解碼、系統資源表、CLI/GUI
接線、量化）不重做。接手時 `test_round27_a.log` 有
3 FAIL，逐項查根因修通用邏輯（無樣本硬編碼）：

1. `test_call_property_new_condition`：`Expression.Property`
   以存取子 MethodInfo（`get_Name`）傳入時輸出
   `person.get_Name`。修：Property 工廠方法剝除
   `get_`/`set_` 前綴還原屬性名 → `person.Name`。
2. `test_partial_variable_member`：參數型別輸出 `Object`
   而非 C# 關鍵字 `object`。修：`_r27a_short_type` 對
   System 基本型別（Object/String/Int32/Boolean 等
   15 個）以 C# 關鍵字呈現，僅限 System 命名空間或
   無命名空間的已知名稱，避免誤改使用者同名型別的
   全名形式。
3. `test_baml_custom_and_static`：同一元素重複屬性
   記錄被 dict 靜默覆蓋（Setter 兩筆 `Property`、
   Border 多筆 `Margin` 只剩最後一筆），證據遺失。
   修：`set_attr` 首值入 `attributes`、後續同名值
   保序存 `duplicate_attributes`，XAML 渲染一併輸出
   （來源若真有重複屬性，形式雖不合法，但反編譯
   證據不遺失；MahApps 真樣本量化範例不受影響）。
   另揭露：該測試原期望 `custom_total=10`、
   `static_member_refs=7` 為前代理手算錯誤——fixture
   實有 PropertyCustom 11 筆（Setter 2＋Border 9，
   記錄計數可證）、靜態成員引用 6 筆
   （PropertyWithExtension 靜態 5＋
   OptimizedStaticResource 1）。已依紀錄數更正期望
   （11/10 解碼、6/5 還原），未改實作湊數，測試內
   附註明。

修復後完整測試 12/12 全過（338.7 秒，log
`reports/round27_a_work/test_round27_a.log`）；
round26_a BAML 合成回歸 2 項＋本線合成 6 項以
`VB6_TOOL` 指向 A 線副本執行全過。

## 做了什麼

### 1. expression tree 還原（`analyze_dotnet_exprtree`）

入口 `--dotnet-exprtree`／`--dotnet-exprtree-json [FILE]`
（`-` 輸出 stdout；非 .NET 回傳碼 1），GUI .NET 分頁
新增「expression tree（推定）」檢視（真機 GUI 未驗證，
明標）。直線符號執行追蹤堆疊節點，證實＝IL 呼叫點
parent 為 `System.Linq.Expressions.Expression` 的工廠
方法；還原成 C# lambda 形式，完整度以節點 `complete`
分級：含未知來源（runtime MethodInfo/PropertyInfo
變數、輔助方法回傳、未處理工廠方法）計 partial，
不宣稱完整還原。分支為 fall-through 近似（明標
approx），以 IL 為準。

- 已還原工廠方法：二元運算（Add/Subtract/Multiply/
  Divide/Modulo/移位/比較/Equal/And/Or/AndAlso/OrElse/
  Coalesce/Assign 與複合指定，含 checked 形式）、
  Power（`Math.Pow`）、Negate/UnaryPlus/Not/
  OnesComplement、IsTrue/IsFalse、Parameter/Variable、
  Constant、Lambda（含泛型 `Lambda<T>` delegate 型別、
  非泛型首參數為型別的形態）、Call（instance/靜態/
  名稱字串三形態；方法以變數傳入折疊為
  `instance./*method:變數*/(args)` 計 partial）、
  Property/Field/MakeMemberAccess（成員以變數傳入
  折疊為 `instance./*member:變數*/` 計 partial）、
  Convert/ConvertChecked/TypeAs/Unbox、TypeIs、
  Condition（三元）、New、NewArrayInit/NewArrayBounds、
  MemberInit/ListInit/Bind/ElementInit、Block、Invoke、
  Quote、Default、ArrayIndex/ArrayLength、Index、Empty、
  Throw、MakeBinary/MakeUnary（ExpressionType 列舉值
  對照子集）。`LambdaExpression.Compile` 呼叫點計數。
- 非 lambda 表達式根：方法 `ret` 時堆疊頂為非 lambda
  Expression 節點者另計 `expression_roots`（完整/
  partial 分級），清單截斷 200 筆；lambda 清單截斷
  500 筆（`lambdas_truncated` 明標）。
- 已知但未還原的工廠方法計 `unhandled_factory_calls`
  並明標：TryCatch/TryFinally/TryFault/MakeTry、Switch、
  Loop、Label、Goto、RuntimeVariables、DebugInfo、
  Dynamic、Increment/Decrement 與前後置遞增指定等。

### 2. BAML PropertyCustom 解碼

`parse_baml` 對 PropertyCustom 緊湊值以 serializer
分派解碼（格式依公開 BAML 規格知識：compact double、
path data 操作碼等），解碼文字後附
`/*custom serializer 名稱*/` 註記；未支援 serializer
或格式不符明標未解碼位元組數，不猜。已支援：
DependencyPropertyConverter（known property id 與
0x4000 型別 id＋成員名字串兩形態，還原
`Owner.Property`）、XamlBrushSerializer（ARGB 與
字串形態）、BooleanConverter、EnumConverter（僅值，
成員名未解明標）、StringConverter、
XamlInt32CollectionSerializer（consecutive/byte/ushort/
int 四形態）、XamlPointCollectionSerializer 與
Point3D/Vector3D 同族、XamlPathDataSerializer
（M/L/Q/C/A/Z 與 FillRule F0/F1；stroked/smooth/
filled 旗標迷你語言無對應，未還原）。stats 新增
`custom_total/decoded/undecoded`、`custom_by_serializer`、
`custom_decode_rate`（分母＝PropertyCustom 記錄數）。

### 3. 靜態資源鍵（x:Static）

- 正 id 查 AttributeInfo 成員表，還原
  `OwnerType.Member`；負 id 查系統資源表
  `_R27A_SYSTEM_RESOURCE_TABLE`（225 筆，依 WPF
  SystemResourceKeyID 枚舉順序轉錄名稱與順序，未複製
  程式邏輯：1–30 SystemColors *Brush、31–60 *Color、
  63–92 SystemFonts、95–213 SystemParameters、
  215–231 主題樣式鍵；標記 id 61/62/93/94/214/218/232
  不還原）。錨點以 MahApps 真樣本上下文驗證（如
  `SystemParameters.HorizontalScrollBarButtonWidthKey`
  出現在 RepeatButton Width、`MenuItem.SeparatorStyleKey`
  等）。`StaticExtension`/`TypeExtension` 顯示為
  `x:Static`/`x:Type`；Dynamic/StaticResource 的
  0x2000 靜態成員旗標與 0x4000 型別旗標分別還原為
  `{x:Static …}`／`{x:Type …}`；
  OptimizedStaticResource 同查表。
- 資源本身區塊（id＋232 取負）為舊版公式推定，
  延伸色時代偏移未證實，輸出明標
  `/*資源本身，推定偏移*/` 並另計
  `system_resource_resource_block`，不與證實的
  *Key 還原混計。表外 id 明標 `Member#vid`。
- stats 新增 `static_member_refs/resolved/unresolved`、
  `static_member_resolution_rate`、
  `system_resource_refs/resolved`（分母＝靜態成員
  引用數／其中負 id 數）。

## 真樣本量化（quantify.py 實跑，靜態分析）

### expression tree（5 支真樣本）

| 樣本 | 掃描方法 | 含工廠呼叫方法 | Expressions 相關呼叫 | 工廠呼叫（未處理） | Lambda 建立點（完整/partial） | Parameter | Constant | Call | Compile | 表達式根（完整） |
|---|---|---|---|---|---|---|---|---|---|---|
| MahApps.Metro 2.4.10 net47 | 3,768 | 0 | 0 | 0（0） | 0（0/0） | 0 | 0 | 0 | 0 | 0（0） |
| KeePass 2.57 | 9,325 | 0 | 0 | 0（0） | 0（0/0） | 0 | 0 | 0 | 0 | 0（0） |
| Newtonsoft netstandard2.0 | 4,064 | 18 | 111 | 72（0） | 7（0/7） | 12 | 9 | 8 | 7 | 7（0） |
| Newtonsoft net20 | 3,707 | 0 | 0 | 0（0） | 0（0/0） | 0 | 0 | 0 | 0 | 0（0） |
| Serilog netstandard2.0 | 1,098 | 0 | 0 | 0（0） | 0（0/0） | 0 | 0 | 0 | 0 | 0（0） |

Newtonsoft netstandard2.0 工廠分布：Parameter 11、
Constant 9、Call 8、Convert 7、Lambda 7、Condition 6、
Field 4、Block 4、Assign 3、NewArrayInit 2、New 2、
MakeMemberAccess 2、ArrayIndex/Variable/Unbox/TypeIs/
Equal/Default/Empty 各 1，合計 72、未處理 0。
7 處 lambda 全在
`ExpressionReflectionDelegateFactory`，本體依賴
runtime MethodInfo/PropertyInfo/FieldInfo 變數與
輔助方法（`BuildMethodCall`/`EnsureCastExpression`），
形式還原 7/7、完整還原 0/7、partial 7/7，誠實分級
不灌分。範例：`args => this.BuildMethodCall(method,
object, null, args)`、`(source, value) =>
this.EnsureCastExpression(source,
fieldInfo.DeclaringType, 0)./*member:fieldInfo*/ = …`。
其餘 4 支樣本無 Expression 工廠呼叫（net20 版無
LINQ expression tree，符合預期）。

### BAML PropertyCustom／靜態成員（MahApps.Metro）

BAML 149 文件、記錄 189,638、元素 32,296、屬性
52,230、解析錯誤 0、XAML 85,385 行（與 round26
一致）。PropertyCustom 解碼 5,391/5,391（100%，
分母為該樣本出現的 serializer）：
DependencyPropertyConverter 5,187/5,187、
XamlBrushSerializer 152/152、XamlPathDataSerializer
51/51、XamlPointCollectionSerializer 1/1。靜態成員
還原 270/270（100%）：系統資源鍵 57/57＋
AttributeInfo 靜態成員 213；round26 未解的 57 處
`{x:Static Member#vid}` 全數還原，
`extension_static_unresolved` 57→0。範例：
`<Setter Property="Control.Background /*custom
serializer DependencyPropertyConverter*/"
Value="{DynamicResource
MahApps.Brushes.ThemeForeground}" />`、
`Width="{DynamicResource {x:Static
SystemParameters.HorizontalScrollBarButtonWidthKey}}"`,
`Background="#00FFFFFF /*custom serializer
XamlBrushSerializer*/"`、`Data="F0 M 19.35,11.72 …
/*custom serializer XamlPathDataSerializer*/"`。

## 測試

- `tests/test_round27_a.py` 12 項全過：合成 fixture
  7 方法（`x => x * 2 + 1` 完整還原＋Compile、
  `s => s.Contains("a")`、`person => person.Name`、
  `() => new Person()`、`x => x == 0 ? 1 : 2`、
  MakeBinary＋`Lambda<Func<int, int>>`、變數成員
  partial 分級）、BAML 合成（系統資源表抽查與標記
  id 不還原、x:Static 正/負 id、資源本身推定明標、
  表外 Member#-999、各 serializer 解碼、未支援
  serializer 明標、統計計數）、真樣本 3 項
  （Newtonsoft 工廠 72/未處理 0/lambda 0 完整 7
  partial、其餘 4 支零工廠呼叫、MahApps custom
  5,391/5,391 與靜態 270/270）、CLI（文字/JSON/
  非 .NET 回傳碼 1/help）、GUI 接線源碼斷言。
  載入方式同 round26_a：預設
  `reports/round27_a_work/vb6_tool.py`，整合後以
  `VB6_TOOL=work/vb6_tool.py` 執行。
- 回歸：round26_a BAML 合成 2 項以 A 線副本執行
  全過（重複屬性保留未破壞既有 XAML 輸出）。

## 未解／邊界（誠實明標）

- expression tree：Try/Switch/Loop/Label/Goto/Dynamic
  等工廠方法未還原（計 unhandled）；分支 fall-through
  近似、未建模指令可能使堆疊失衡（pop 以 unknown
  明標、計 partial）；真樣本完整還原 0/7（本體依賴
  runtime 反射變數，形式還原不宣稱語意完整）；
  MakeBinary/MakeUnary 的 ExpressionType 對照為子集，
  表外值計 unhandled。
- PropertyCustom：僅支援上述 serializer 子集，
  其餘（如 ColorConverter 緊湊形態、Thickness/
  GridLength 等 converter）未解碼明標；EnumConverter
  成員名未解；PathData stroked/smooth/filled 旗標
  未還原。MahApps 100% 僅對該樣本出現的 4 種
  serializer，不宣稱通用解碼率。
- 系統資源：資源本身區塊偏移（+232）推定未證實；
  延伸色（InactiveSelectionHighlight/AccentColor 等）
  編碼證據不足，明標未解不猜；表外負 id 明標
  `Member#vid`。
- GUI 新增檢視真機未驗證（僅源碼接線斷言）；
  Windows 真機未測。
- 競品差距矩陣建議整合者更新（不升「已有」）：
  .NET 反編譯補 expression tree 還原（partial 分級）、
  WPF/BAML 補 PropertyCustom 解碼與靜態資源鍵
  （MahApps 樣本內 100%）；serializer 子集與
  系統資源推定區塊仍在，矩陣維持「部分」。

# VB6 反編譯器第二十五輪 A 線：.NET 深度（async/iterator/lambda/foreach/WPF-BAML/真 WinForms）

日期：2026-12-31。基線 round24（`round24_baseline/vb6_tool.py`
69,051 行，SHA-256 fe5fb9d4…8d75，與 `work/vb6_tool.py` 一致）。
本線只在 `reports/round25_a_work/vb6_tool.py` 副本開發
（71,115 行，SHA-256 ede71156…fb89，diff 約 +2,064 行），
未改 work/ 本體（雜湊與基線一致，已驗證）。
產出：`reports/round25_a.patch`（100,266 B，已驗證可套用到
基線副本、套用後雜湊與副本一致、py_compile 通過）、
新增測試 `reports/round25_a_work/test_round25_a.py`（19 項全過，
整合時放入 `tests/`）、本 diag、量化腳本與紀錄
`reports/round25_a_work/quantify.py` / `quantify.json` /
`quantify.log`。樣本只靜態分析、絕不執行；IL/metadata 依
ECMA-335、BAML/.resources 依公開格式規格，未拆任何競品核心，
競品僅學公開宣稱。

## 真樣本來源與雜湊（本輪新抓，存 round25_a_work/samples/）

- KeePass 2.57（開源 WinForms，GPL）：SourceForge
  `KeePass-2.57.zip` 3,222,872 B，SHA-256
  6fa6c3a240a988447151bda939035f55bb97e937b3d9f1f7d46a807154c64e4c；
  解出 `KeePass.exe` 3,308,928 B，SHA-256
  51e1d528bd507ef86d4980fcb553250b655641bfccfadac812835617e2b1d7b3。
- MahApps.Metro 2.4.10（開源 WPF，MIT）：NuGet
  `mahapps.metro.2.4.10.nupkg` 6,723,259 B，SHA-256
  fdfd86126ba6d44d6ce2c5b6e1ae7b11dbf4aeadfcd0c60912698f9fc0828e6e；
  取 `lib/net47/MahApps.Metro.dll` 3,571,048 B，SHA-256
  02006a3c2e834b33f7d60eb73713612095dfc0cef3a8e8eef748d2732567e14c。
- 既有三支函式庫（round23_b_work/samples）：Newtonsoft
  netstandard2.0 / net20、Serilog netstandard2.0。

## 做了什麼

### 1. async/iterator 狀態機還原（`analyze_dotnet_state_machines`）

- CustomAttribute 表解析（HasCustomAttribute/CustomAttributeType
  coded index；Async/IteratorStateMachineAttribute 的
  System.Type 固定參數 SerString 解析），stub 方法識別。
- 狀態機型別識別：`<M>d__N` 與 local function 形狀
  `<<M>g__X|n_m>d`，且須有 `<>1__state` 欄位；分類
  async/iterator/async_iterator/unknown 依 `<>t__builder`
  型別、`<>2__current`、實作介面證據分級列出；hoisted
  locals（`<name>5__N`）、awaiter 欄位（`<>u__N`）、參數欄位
  清單；stub 對應先屬性 type_arg 全名、次 enclosing 型別+
  方法名（推定標註）。
- MoveNext 點位計數：Await*OnCompleted 懸置、get_IsCompleted
  檢查、GetResult、yield（`<>2__current` 賦值）、SetResult/
  SetException、狀態值集合。
- await/yield 偽碼還原（推定，`--dotnet-async` /
  `--dotnet-async-json [FILE]`）：對結構化偽碼改寫——
  IsCompleted if/else 腳手架移除（brace 配對）、GetResult ->
  `await <awaitable>`（含 ConfigureAwait(false/true) 還原）、
  `<>2__current = x` -> `yield return x;`、iterator
  `return false` -> `yield break;`、builder.SetResult/
  SetException -> return/throw、hoisted/參數/`<>4__this`/
  `<>7__wrapN` 改名、狀態/awaiter 賦值等 artifact 行移除計數。
  狀態分派 if/switch 與殘餘 goto 保留並計數，不宣稱完整原始碼。
- 結構化輸出標註：async/iterator stub 方法、lambda 方法、
  狀態機型別註記改指向新入口；統計新增 async_stub_methods、
  iterator_stub_methods、lambda_methods。

### 2. lambda/closure 還原基礎（`analyze_dotnet_lambdas`）

- `<M>b__N` lambda 方法、`<M>g__X|n_m` local function 清單、
  `<>c`/`<>c__DisplayClass*` 型別與捕捉欄位/`<>9__N_M`
  快取 delegate 欄位、全方法 ldftn 建立點掃描、快取欄位引用
  計數；偽碼 `(params) => { ... }`（推定，捕捉欄位
  `this.<field>` 改名標註）。入口 `--dotnet-lambda` /
  `--dotnet-lambda-json [FILE]`。delegate 型別推論未做明標。

### 3. foreach 改寫（`_r25a_foreach_rewrite`）

- 結構化偽碼後處理：`while ((ref)recv.MoveNext())` + 本體首行
  get_Current 純賦值 + 前方 `recv = expr.GetEnumerator();`
  形狀符合時改寫 `foreach (var x in expr)`；支援
  `using (recv)` 包裹與 try/finally 僅 Dispose 包裹移除
  （foreach 含 Dispose 語意，推定）、struct enumerator
  `ref recv`、cast get_Current。形狀不完整不改寫、保留標註。
  統計 `foreach_rewritten`（迴圈數）與既有 `foreach_approx`
  （含 GetEnumerator/MoveNext 的方法數）分母不同，分開揭露。

### 4. WPF/BAML 基礎解析（`analyze_dotnet_wpf`）

- ManifestResource 內嵌資源提取（CLR Resources 目錄 +
  長度前綴）、`.g.resources`/`.resources` v2 條目解析
  （magic/表頭/型別名表/名稱雜湊位置表/名稱區/資料區；
  ResourceTypeCode 子集：Null/String/Boolean/Char/數值/
  Decimal/DateTime/TimeSpan/ByteArray/Stream；使用者型別
  >=0x40 僅記型別名不反序列化；v1 僅子集明標）。
- BAML 記錄串流解析（28 B 表頭 MSBAML + 記錄型別 1..56
  公開規格佈局）：AssemblyInfo/TypeInfo/AttributeInfo/
  StringInfo 表、ElementStart/End、Property/PropertyCustom/
  PropertyWithConverter/PropertyWithExtension/
  PropertyStringReference/PropertyTypeReference/
  PropertyWithStaticResourceId、PropertyComplex/Array/IList/
  IDictionary 起訖、Text/TextWithConverter/TextWithId、
  XmlnsProperty、PIMapping、DefAttribute、ConnectionId、
  ContentProperty、DeferableContentStart 與 key 記錄、
  StaticResource 記錄、ConstructorParameters 等；建 XAML
  樹並輸出 XAML 子集文字。入口 `--wpf` / `--wpf-json [FILE]`。
- 誠實範圍：WPF 內建 known type/property 負 id 未對照名稱表
  （輸出 `KnownType#N`/`KnownProperty#N` 明標）、
  PropertyCustom 緊湊值未解碼（記 serializer id 與位元組數）、
  markup extension 僅近似。

### 5. 真 WinForms 樣本驗證 + 誤判修正 + 列舉擴充

- KeePass 真樣本驗證 InitializeComponent 還原（見量化）。
- 誤判修正（真樣本抓到）：System.Windows.Forms TypeRef 不再
  算 WPF 證據（KeePass 基線誤判 WPF）；WPF 的
  System.Windows.Controls.Control/UserControl 不再算
  WinForms form-like 型別、無 WinForms 證據時
  InitializeComponent（WPF code-behind）不算 WinForms 證據
  （MahApps 基線誤判 WinForms）。
- WinForms 列舉常數對照由 5 種擴充至 29 種（公開 API 常數：
  DialogResult/ScrollBars/View/BorderStyle/FlatStyle 等；
  未知值仍保留數值明標）。

### 6. CLI/GUI 真接線

- CLI 新增 `--dotnet-async`、`--dotnet-async-json [FILE]`、
  `--dotnet-lambda`、`--dotnet-lambda-json [FILE]`、`--wpf`、
  `--wpf-json [FILE]`（非 .NET 回傳碼 1，JSON 不給檔印 stdout）。
- GUI .NET 分頁檢視新增「async/iterator（推定）」、
  「lambda/closure（推定）」、「WPF/BAML（子集）」三選項，
  真接上述分析函式（源碼接線測試；真機 GUI 未驗證）。

## 真樣本量化（全量，非抽樣）

### async/iterator（還原覆蓋 = 改寫點 / IL 點位）

| 樣本 | 狀態機 | async/iterator | stub 對應 | await 點 | await 改寫 | yield 點 | yield 改寫 | 殘餘 goto |
|---|---|---|---|---|---|---|---|---|
| Newtonsoft netstandard2.0 | 108 | 88/20 | 108/108 | 258 | 258（100%） | 31 | 31（100%） | 609 |
| Newtonsoft net20 | 37 | 0/37 | 0/0（舊編譯器無屬性） | 0 | – | 50 | 50（100%） | 68 |
| Serilog netstandard2.0 | 5 | 2/3 | 5/5 | 7 | 7（100%） | 5 | 5（100%） | 24 |
| KeePass（WinForms） | 2 | 0/2 | 0/0 | 0 | – | 3 | 3（100%） | 6 |
| MahApps（WPF） | 7 | 2/5 | 7/7 | 2 | 2（100%） | 7 | 7（100%） | 16 |

口徑：await 改寫覆蓋分母為 get_IsCompleted 檢查點，分子為
腳手架成功移除數；GetResult 改寫數與懸置點數相同（Newtonsoft
258/258）。殘餘 goto 為還原偽碼中狀態分派等無法結構化處，
明標保留；async_iterator 真樣本 0 支，分類路徑僅合成/程式
邏輯，未以真樣本證實。

### lambda/closure

| 樣本 | lambda | local func | DisplayClass | 建立點 | 有建立點 lambda | 快取欄位/引用 | 捕捉欄位 |
|---|---|---|---|---|---|---|---|
| Newtonsoft netstandard2.0 | 107 | 5 | 70 | 71 | 71 | 57/166 | 87 |
| Newtonsoft net20 | 138 | 0 | 70 | 89 | 89 | 76/249 | 74 |
| Serilog | 87 | 5 | 39 | 83 | 83 | 47/117 | 31 |
| KeePass | 183 | 0 | 98 | 180 | 180 | 0/0 | 301 |
| MahApps | 283 | 5 | 113 | 275 | 275 | 133/220 | 205 |

無 ldftn 建立點的 lambda 多為快取 delegate 經 `<>9__` 欄位
引用（引用數另計），不宣稱全部對應。

### 結構化率與 foreach（與第24輪同口徑，完全結構化率不變）

| 樣本 | 方法 | 完全結構化 | goto 殘餘 | foreach 方法標註 | foreach 迴圈改寫 |
|---|---|---|---|---|---|
| Newtonsoft netstandard2.0 | 4,185 | 3,835（91.6%） | 1,211 | 98 | 91 |
| Newtonsoft net20 | 3,865 | 3,586（92.8%） | 594 | 141 | 115 |
| Serilog | 1,198 | 1,153（96.2%） | 69 | 17 | 16 |

foreach 標註分母為方法數、改寫分子為迴圈數，兩者不可直接
相除；改寫後完全結構化率與 goto 殘餘與基線相同（改寫不影響
結構化判定口徑）。

### WinForms 真樣本（KeePass 2.57，基線 vs 本輪）

InitializeComponent 53 個、還原表單 53、控件建立 1,387、
加入父控件 953、屬性設定 8,033、事件接線 757、孤兒控件 46
（基線與本輪相同，還原能力經真樣本證實）。
差異：WPF 誤判 基線是 -> 本輪否；列舉屬性命名
213/505（42.2%）-> 478/505（94.7%），未命名 27（自訂/未收錄
列舉，保留數值）。MahApps 反向誤判：WinForms 基線是
（InitializeComponent 6、form-like 8）-> 本輪否（0）。

### WPF/BAML 真樣本（MahApps.Metro 2.4.10 net47）

ManifestResource 4（內嵌 4）、.g.resources 1、資源條目 290
（含 ColorNames.resources）、BAML 文件 149、記錄 189,638、
元素 32,296、屬性 52,230、解析錯誤 0、XAML 文字資源 1。
XAML 輸出 85,385 行，其中 52,171 行含 KnownType#（61.1%，
known type 名稱未對照的誠實量化）。

## 測試

- 新增 `test_round25_a.py` 19 項全過（合成：async 識別/對應/
  await 改寫、iterator yield、結構化 stub/lambda 標註、
  lambda closure/建立點/快取、foreach 改寫含單元形狀、
  .g.resources 條目值、BAML 樹/XAML/ConnectionId、壞 BAML/
  壞 magic、WinForms/WPF 誤判；真樣本：Newtonsoft async、
  Serilog lambda、KeePass WinForms、MahApps WPF/BAML；
  CLI 三入口+JSON+非 .NET 回傳碼；GUI 接線源碼斷言）。
  實跑 19 tests OK（約 144 秒）。
- 迴歸：`tests/test_round24_a.py` 合成+WinForms+CLI+GUI
  子集 15 項以 VB6_TOOL 指向本副本實跑全過（真樣本子集
  未重跑，整合階段跑）；未跑全量測試套件（整合階段跑）。

## 未解 / 邊界（誠實明標）

- async/iterator 還原為推定偽碼：狀態分派 if/switch、殘餘
  goto（Newtonsoft 609 處）保留；try/catch 跨 await 的
  例外語意、async void、ConfigureAwait 捕捉上下文細節、
  區域變數原名（hoisted 以外）未還原；async_iterator 無真
  樣本；混淆組件預期識別率下降。
- lambda：delegate 型別推論、expression tree、匿名型別
  還原未做；local function 僅清單未還原；捕捉變數原名以
  欄位名為準。
- foreach：陣列 for 形狀、pattern-based GetEnumerator
  （無介面）等形狀未改寫；改寫為推定。
- WPF/BAML：known type/property 名稱表未對照（XAML 行
  61.1% 含 KnownType#）、PropertyCustom 緊湊值（brush/
  thickness 等）未解碼、markup extension/StaticResource
  解析近似、.resources v1 與使用者型別反序列化未做、
  BAML 寫回未做。
- WinForms：.resx 內容、DataBindings、第三方控件語意仍
  未還原（同第24輪）；列舉未命名 27 處。
- GUI 新檢視未真機驗證；Windows 真機未驗證。
- 競品差距矩陣 #5/#20 建議更新：#5 部分（結構化+async/
  iterator/lambda/foreach 基礎）、#20 部分（WinForms 真樣本
  證實、WPF/BAML 基礎解析子集）；付費版未實測，不宣稱超越。

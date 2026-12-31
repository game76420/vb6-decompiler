# VB6 反編譯器第二十六輪 A 線：.NET 深度（delegate 型別推論／WPF known 名稱表／.NET Analytic）

日期：2026-12-31。基線 round25（`work/vb6_tool.py`
75,119 行，SHA-256 a60b4b0e…3943a）。本線只在
`reports/round26_a_work/vb6_tool.py` 副本開發
（76,954 行，SHA-256 d59b04fb…bac0，diff +1,857/−22 行，淨增 +1,835 行），未改 work/ 本體（雜湊與基線一致，
已驗證）。產出：`reports/round26_a.patch`（2,091 行，
已驗證可套用到基線副本、套用後雜湊與副本一致、
py_compile 通過）、新增測試
`reports/round26_a_work/test_round26_a.py`（12 項全過，
整合時放入 `tests/`）、本 diag、量化腳本與紀錄
`reports/round26_a_work/quantify.py` / `quantify.json` /
`quantify.log`。樣本只靜態分析、絕不執行；本輪未新抓
樣本，沿用 round25/round23 既有真樣本（來源與雜湊見
round25_a_diag.md）。未拆任何競品核心，競品僅學公開
宣稱；付費版未實測，不宣稱超越。

## 做了什麼

### 1. delegate 型別推論（`analyze_dotnet_delegates`）

入口 `--dotnet-delegate` / `--dotnet-delegate-json [FILE]`，
GUI .NET 分頁新增「delegate 型別推論」檢視（真機 GUI
未驗證，明標）。

- delegate 宣告還原（證實）：TypeDef 基底為
  `System.MulticastDelegate` 者，取 Invoke 簽章＋參數名＋
  泛型參數 variance（out/in）與 constraints＋access
  modifier，還原 `delegate …;` 宣告。例如 MahApps
  `delegate void RangeSelectionChangedEventHandler<T>(object
  sender, …RangeSelectionChangedEventArgs<T> e);`、
  Newtonsoft `delegate TResult MethodCall<T, TResult>(T
  target, object[] args);`。
- 建立點（證實）：全方法掃描 ldftn/ldvirtftn 後接 newobj
  delegate 建構子（建構子簽章 `(object, IntPtr)` 驗證），
  delegate 型別取自 newobj MemberRef/TypeSpec parent；
  目標含 lambda、一般方法與 method group。快取模式
  `newobj; dup; stsfld <>9__x` 一併識別。
- lambda 參數型別（證實）：取 MethodDef 簽章＋參數名；
  delegate 型別由建立點對應。`analyze_dotnet_lambdas`
  已整合：建立點記錄 delegate_type、lambda 記錄
  delegate_types、偽碼標頭標 delegate 型別。
- 相容性檢查：目標方法簽章 vs delegate Invoke 簽章，
  分 exact / variance_compatible（object 參數/回傳）/
  differs_unverified（參考型別不同、可能為逆變但無繼承
  階層證據，不宣稱）/ mismatch（參數數或基本型別不符）/
  unknown（外部 delegate Invoke 簽章不在本組件且不在
  公開 API 已知表，不捏造）。泛型 delegate 依 arity
  對應同名多 arity 型別（如 Newtonsoft net20 自有
  Func`1～Func`5、KeePassLib GFunc/GAction）並代入
  型別參數。BCL/WPF/WinForms 常見 delegate（Action/Func/
  Predicate/Comparison/Converter/EventHandler、
  RoutedEventHandler、PropertyChangedCallback 等公開 API）
  Invoke 簽章內建對照。
- 簽章使用點：欄位、方法參數/回傳、屬性（PropertyMap）、
  事件（EventMap）中的 delegate 型別；證實＝TypeDef
  delegate 或公開 BCL delegate 名，推定＝名稱以
  EventHandler/Callback/Delegate 結尾的啟發式（明標）。

### 2. WPF known type/property 名稱表

- 名稱表來源：dotnet/wpf 公開原始碼（MIT）
  `PresentationFramework/System/Windows/Markup/KnownTypes.cs`
  的 KnownElements/KnownProperties enum 順序轉錄（僅取
  名稱與順序，未複製程式邏輯）；BAML 內以負 id 儲存，
  MaxKnownType=759、MaxKnownProperty=268。
  `_R26A_BAML_KNOWN_TYPES` 759 筆、
  `_R26A_BAML_KNOWN_PROPERTIES` 271 筆（id 137
  MaxDependencyProperty、269 MaxProperty 為 enum 標記
  非真實屬性，不還原；270/271 在 MaxKnownProperty 之外
  保留對照）；known strings 僅 -1 Name、-2 Uid。
  轉錄已驗證：筆數恰 759/271、無重複，抽查 id 全對
  （Binding=20、BooleanConverter=46、Border=50、
  Grid=254、Setter=556、Style=620、TextBlock=638、
  XamlBrushSerializer=744、ZoomPercentageConverter=759；
  property 如 FrameworkElement_Margin=49、Grid_Column=61、
  Panel_Children=213、Style_Setters=238 等）。
- `parse_baml` 改查表還原 type_name/attr_name/string_value
  並累計 known_name_stats；表外 id 仍明標
  `KnownType#N`/`KnownProperty#N`。附屬屬性顯示
  `Owner.Prop`（Grid.Row、DockPanel.Dock），繼承的
  DependencyProperty 只寫屬性名（XAML 慣例）；
  ContentProperty 顯示全名。
- PropertyWithExtension：extension 名稱省略 Extension
  後綴（`{StaticResource …}`、`{DynamicResource …}`）；
  TemplateBinding 值為 DependencyProperty 成員 id
  （負=known property、正=AttributeInfo），還原如
  `{TemplateBinding Background}`；0x4000 旗標值為型別 id；
  0x2000 靜態成員（靜態資源鍵）成員表未對照，明標
  `{x:Static Member#vid}` 並計 unresolved（MahApps
  57 處）。OptimizedStaticResource 同理。
- PropertyCustom serializer 名稱對照（正值=known type id、
  0x4000=value-is-type 旗標、負值=known type 負 id），如
  DependencyPropertyConverter、XamlBrushSerializer、
  ColorConverter、Int32Converter；緊湊值本身仍未解碼，
  明標未解碼位元組數。
- `analyze_dotnet_wpf` stats 新增 known 名稱還原計數、
  resolution_rate、xaml_lines、
  xaml_lines_with_unresolved_known。

### 3. .NET Analytic 行為分類（`analyze_dotnet_analytic`）

入口 `--dotnet-analytic` / `--dotnet-analytic-json [FILE]`，
GUI .NET 分頁新增「.NET Analytic 行為分類」檢視
（真機 GUI 未驗證，明標）。

- 八分類：file 檔案操作、registry 登錄操作、network
  網路通訊、process 程序/執行、reflection 反射/動態
  載入、crypto 加密/編碼、sysinfo 系統資訊蒐集、
  interop 原生互操作。
- 證實＝IL 呼叫點（call/callvirt/newobj/jmp）命中
  命名空間限定規則表（parent 精確名或命名空間前綴＋
  方法集合，含 get_ 屬性對應；密碼學再分雜湊/HMAC、
  DPAPI、安全隨機、非對稱、對稱子分類），或 P/Invoke
  宣告（ImplMap 表，沿用既有 VB Analytic classify_api
  規則，memory/hook→interop、dynamic→reflection）並
  統計其呼叫點。推定＝僅 TypeRef 存在敏感型別且無
  該型別呼叫點（明標）。字串模式（URL、登錄路徑、
  powershell/cmd.exe 等工具名、IP）僅列線索，不宣稱
  行為。分類僅描述能力面向，不宣稱惡意或實際執行；
  多數附正當用途提醒。
- Finding 以（分類, 子分類, 標題, 信心, 證據種類）聚合，
  含 call_sites 與最多 3 個範例位置（型別::方法 IL
  offset）；summary 依分類給 confirmed/inferred/
  call_sites。非 .NET 輸入回傳碼 1（與既有 --dotnet-*
  一致）。

## 真樣本量化（quantify.py 實跑，靜態分析）

### delegate 型別推論

| 樣本 | delegate TypeDef/宣告還原 | ldftn/建立點有型別 | 相異 delegate 型別 | lambda/有 delegate 型別 | lambda 參數型別數 | 快取欄位 | 相容性 exact/unknown/differs | 簽章使用點 證實/推定 |
|---|---|---|---|---|---|---|---|---|
| MahApps.Metro 2.4.10 net47 | 6/6 | 988/988 | 116 | 283/275 | 242 | 52 | 872/87/28（variance 1） | 341/34 |
| KeePass 2.57 | 53/53 | 1,296/1,296 | 150 | 183/180 | 248 | 0 | 1,240/54/2 | 363/9 |
| Newtonsoft netstandard2.0 | 9/9 | 129/129 | 70 | 107/71 | 113 | 47 | 110/19/0 | 261/17 |
| Newtonsoft net20 | 17/17 | 156/156 | 87 | 138/89 | 172 | 73 | 111/45/0 | 390/9 |
| Serilog netstandard2.0 | 0/0 | 94/94 | 57 | 87/83 | 88 | 31 | 90/4/0 | 116/0 |

五支樣本建立點建構子簽章吻合率皆 100%，相容性
mismatch 皆 0。unknown 為外部 delegate Invoke 簽章
不在本組件且不在公開 API 已知表者（MahApps 87、
KeePass 54、Newtonsoft net20 45 等），不捏造；
differs_unverified 為參考型別不同、可能逆變未證實。

### WPF known 名稱還原（MahApps.Metro）

BAML 149 文件、記錄 189,638、元素 32,296、屬性
52,230、解析錯誤 0。known type 還原
55,370/55,370（100%）、known property
8,555/8,555（100%）、known string 201/201（100%）、
serializer 5,391/5,391（100%）；XAML 85,385 行含
未解 known id 0 行（round25 為 61.1% 行含
KnownType#）。靜態資源鍵成員未解 57 處明標。
樣例：`<Setter Property="/*custom serializer
DependencyPropertyConverter, 2 bytes 未解碼*/"
Value="{DynamicResource
MahApps.Brushes.ThemeForeground}" />`、
`<SolidColorBrush po:Freeze="True"
Color="#FF87794E /*converter ColorConverter*/" />`。

### .NET Analytic

| 樣本 | 掃描方法/呼叫指令 | finding 證實/推定 | 證實呼叫點 | P/Invoke 宣告/有呼叫點 | 字串線索 |
|---|---|---|---|---|---|
| MahApps.Metro | 3,768/16,143 | 18/0 | 19 | 11/11 | 0 |
| KeePass 2.57 | 9,325/71,868 | 364/0 | 984 | 183/182 | 24 |
| Newtonsoft netstandard2.0 | 4,064/18,717 | 28/0 | 104 | 0/0 | 28 |
| Newtonsoft net20 | 3,707/14,679 | 36/0 | 170 | 0/0 | 18 |
| Serilog | 1,098/2,886 | 6/0 | 10 | 0/0 | 0 |

KeePass 分類（證實 finding/呼叫點）：file 53/352、
registry 11/111、network 37/63、process 19/88、
reflection 14/96、crypto 42/222、sysinfo 12/44、
interop 176/257。MahApps 以 reflection 6/18、
interop 11/13、sysinfo 1/1 為主。五支真樣本
TypeRef-only 推定皆 0（敏感型別都有呼叫點），推定
路徑由合成測試覆蓋。

## 測試

- 新增 `test_round26_a.py` 12 項全過：合成 fixture
  （delegate 宣告含泛型 variance、ldftn/newobj 建立點、
  快取欄位、lambda 參數型別、簽章使用點證實/推定
  分級、BAML known 名稱/TemplateBinding/serializer/
  表外 id 明標、Analytic 八分類呼叫點/P/Invoke/
  TypeRef-only 推定/字串線索、CLI 三入口＋JSON＋
  非 .NET 回傳碼 1、GUI 接線源碼斷言）9 項＋真樣本
  3 項（MahApps WPF known 還原率 100% 與 delegate
  門檻、KeePass delegate/Analytic、Serilog/Newtonsoft
  delegate/Analytic）。
- 回歸：round25_a 測試 19 項以 VB6_TOOL 指向本副本
  執行全過（192 秒；log
  `round26_a_work/test_round25_regression.log`）。

## 未解／邊界（誠實明標）

- PropertyCustom 緊湊值未解碼（僅 serializer 名稱
  對照）；靜態資源鍵成員表未對照（MahApps 57 處
  `{x:Static Member#vid}` 明標）。
- 外部 delegate Invoke 簽章 unknown（見上表）；
  differs_unverified 未以繼承階層證實逆變；
  expression tree、匿名型別未做。
- Analytic 規則表為子集：未命中規則的呼叫不分類；
  命中僅證明能力面向呼叫點存在，不證明實際執行或
  惡意；字串線索不宣稱行為。推定（TypeRef-only）
  真樣本未出現，僅合成覆蓋。
- GUI 新增檢視真機未驗證（僅源碼接線斷言）。
- 競品差距矩陣建議更新（不升「已有」）：#5 .NET
  反編譯補 delegate 型別推論、#17 Analytic 補 .NET
  行為分類（部分）、#20 WPF 補 known 名稱表
  （MahApps 名稱還原 100%、XAML 未解 known 行
  61.1%→0%）；PropertyCustom 解碼仍未解，矩陣
  維持「部分」。

# VB6 反編譯器第三十五輪 C 線 diag：競品矩陣 10 項「部分」以官網公開宣稱為基準補深

日期：2027-01-01（Asia/Taipei）
基準裁決：張書維「我不用買付費版，只要付費版說明有寫進去的我就做到更好」。
本輪以 vb-decompiler.org 官網公開說明／功能清單為對照基準，逐項判定
「超過宣稱／達到宣稱／未達宣稱」。不買付費版、不拆競品核心、不找破解版；
結論只對官網公開宣稱，不宣稱實測超越付費版產品本身。

## 基線與工作副本

- 基線：`work/vb6_tool.py` 101,890 行，
  SHA-256 `d8e529ea97f1a7ba61eb731a12f26008ca678dc28254cece0f10dda107a25016`
- 工作副本：`reports/round35_c_work/vb6_tool.py` 102,651 行（淨增 761 行），
  SHA-256 `11740cce6ccc981fd6c59db1ee3d1decff78a84f18597d92988679077516e6a8`
- 未改 `work/` 本體、未改 `original/`；樣本只靜態分析，絕不執行
  （自有模擬器 stub 除外）。
- 量化腳本：`reports/round35_c_work/quantify_r35c.py`，同腳本跑基線與副本，
  before/after 同口徑；輸出 `quant_before.json`／`quant_after.json`。
- Patch：`reports/round35_c.patch`（1,093 行），已驗證可套用到基線副本，
  套用後 SHA-256 與工作副本一致。
- 新測試：`tests/test_round35_c.py` 15 項全過；
  回歸 `test_round34_c`（10 項）、`test_round32_c`（13 項）、
  `test_round26_c`（22 項）全過（皆以 `VB6_TOOL` 指定工作副本）。

## 官網宣稱對照表（宣稱短引，來源為公開頁面，2027-01-01 抓取）

| # | 項目 | 官網宣稱（短引） | 來源 | 我們實測 | 判定 |
|---|---|---|---|---|---|
| 3 | Native 反組譯 | Pentium Pro 等級、支援 MMX 與 FPU | order.htm | SSE/AVX/EVEX/CET 既有；本輪 VEX 密碼學 corpus 13/13 命名正確（基線 0/13） | **超過宣稱** |
| 4 | Native 部分反編譯 | 部分還原；FAQ 稱最高約 75% | order.htm、faq.htm | jump-table 補 sub 正規化＋位元組索引兩層表；無同口徑 GT 量測，不宣稱達 75% | **未達宣稱**（證實不足） |
| 5 | .NET 反組譯/反編譯 | IL 與 C# 反編譯；FAQ 稱最高約 95%，不保證可直接編譯 | order.htm、faq.htm、dotnet-decompiler.htm | Newtonsoft 真樣本：4,185 方法、完全結構化 3,835、goto 殘餘 1,211（backward 1,178／forward 33）；無同口徑 GT | **未達宣稱**（證實不足） |
| 6 | Universal unpacker | 支援 UPX、NSPack 等常見殼；FAQ 自述通用解包僅簡單殼、僅 32 位元 Windows | order.htm、faq.htm | 9 類自動靜態解包；偵測簽名區段 80→88、字串 38→42；不需在 32 位元 Windows 執行樣本 | **超過宣稱** |
| 10 | API 原型 | 還原多數標準 Win32 API 原型 | order.htm | 原型 1,113→1,224 支、DLL 29→38、結構 123、常見抽查 66/67（缺 wsprintfA，varargs 不假造）、raw 重名 0、vb_name 碰撞 0 | **達到宣稱**（「多數」無分母，不灌稱超過） |
| 12 | 混淆器 | 提供 anti-decompilation 混淆功能 | order.htm | 改名/字串編碼既有；lint 新增區塊配對（合成壞例 0→3 錯誤、好例 0 誤報）；真編譯待 Windows 真機 | **達到宣稱**（功能面；真編譯未證實） |
| 16 | Tracing | 逐步模擬；help 自述不支援指令可能跳過、旗標顯示不完整、無反向追蹤 | order.htm、help/tracing.htm | 旗標/斷點/watch/x64 既有；本輪 CMPccXADD 16 條件碼真模擬、PREFETCHIT0/1 模擬 | **超過宣稱** |
| 19 | 搜尋/xref/改名 | 程序與文字搜尋、xref、改名（含衝突與保留字檢查、undo）、全域變數引用、.NET find references | help/string_search.htm、help/viewing_of_code.htm、help/string_references.htm | 本輪補全域變數讀/寫/宣告分類、改名 session undo/redo、.NET IL token xref（Newtonsoft 真樣本 28,654 邊、unresolved 0） | **超過宣稱**（核心功能；GUI 游標互動未比） |
| 20 | WinForms/WPF 還原 | WinForms 視覺還原、WPF 由 BAML 還原；複雜模板/綁定自述可能部分 | help/description.htm、dotnet-decompiler.htm | BAML serializer 解碼 11、僅偵測 2（Style/Template 未解碼）；resx 型別還原合成 fixture 2/8→7/8＋metadata/alias | **未達宣稱** |
| 21 | .NET x64 Native 反組譯 | .NET 組件內 x86/x64 native code 可反組譯 | help/description.htm、faq.htm | mode64 corpus 既有 35/35；本輪再加 VEX 密碼學/CMPccXADD/PREFETCHIT 13/13 | **超過宣稱** |

合計（本 10 項）：超過宣稱 5／達到宣稱 2／未達宣稱 3。
程式內對照表：`gap_audit_r35c()`／`format_gap_audit_r35c()`，整合時矩陣改此格式。

## 逐項 before/after 量化與卡點

### #3 Native 反組譯（超過宣稱）
- 公開編碼 corpus（合成位元組，非真樣本）：VSHA512RNDS2/MSG1/MSG2、
  VSM3MSG1/MSG2、VSM3RNDS2、VSM4KEY4/RNDS4、CMPccXADD（抽 3 條件碼）、
  PREFETCHIT0/1 共 13 例，命名正確 0/13→13/13，長度全對。
- 密碼學 8 支僅解碼命名、`sim_supported=False` 明標未模擬；
  CMPccXADD 與 PREFETCHIT 可模擬（corpus 內 sim_supported 2→5，
  基線 2 為 PREFETCHIT 被當 hint nop）。
- 卡點：完整 ISA（AVX-512 全集／AMX／APX）仍子集，不宣稱全集。

### #4 Native 部分反編譯（未達宣稱）
- 合成 fixture：`sub idx,10; cmp idx,4; ja default; movzx idx,byte[idx_table+idx];
  jmp qword[jump_table+idx*8]`。
  基線：count 5、targets 含 0,0 兩個假項、證據「部分表項不在影像內（推定）」、
  pseudo Case 0–4。副本：case_base=10、index_values [0,1,1,2,0]、
  case_targets 5 項全正確、證據「表項全在影像內（證實）」、pseudo Case 10–14。
- 卡點：官網 75% 無同口徑 GT（何謂「還原」比例未定義），不宣稱達到；
  型別推論仍啟發式。

### #5 .NET 反組譯/反編譯（未達宣稱）
- 真樣本（靜態）：Newtonsoft.Json.netstandard2.0.dll 4,185 方法，
  完全結構化 3,835、含 goto 319 方法、goto 殘餘 1,211
  （backward 1,178／forward 33）、每方法 0.289；
  exprtree factory_calls 72、unhandled 0、lambdas_partial 7。
  本輪未改此項數字（與第 34 輪同口徑重跑確認）。
- 卡點：95% 宣稱無同口徑 GT；非 ILSpy 等級，不宣稱可直接編譯。

### #6 Universal unpacker（超過宣稱）
- 自動解包維持 9 類（UPX NRV2B/2D/2E/LZMA、ASPack、aPLib/AP32、
  FSG 1.31/1.33/2.0、MEW 11 SE、MPRESS、Petite 2.x、PECompact 2.x、NSPack 2.3）。
- 偵測簽名：區段 80→88（新增 .vmp3/.enigma/.obsid/.dnguard/.koivm/
  .reactor/.agile/.babel）、字串 38→42（DNGuard/KoiVM/VMProtectSDK/ThemidaSDK），
  僅偵測、不假解包；無真樣本殼不宣稱可解。
- 對照 FAQ 自限（僅簡單殼、僅 32 位元 Windows、custom/protected 無法處理）：
  我們為跨平台靜態解包，不執行樣本。

### #10 API 原型（達到宣稱）
- 原型 1,113→1,224（+111，候選 129 剔除既有重名 18）、DLL 29→38
  （新增 bcrypt/winhttp/dwmapi/uxtheme/gdiplus/imm32/odbc32/rasapi32/oleacc）。
- 稽核新增：raw_entries 1,224、raw_duplicate_names []、
  vb_name_collisions 0 組（新原型造成的 GetLongPathNameW/GetShortPathNameW
  碰撞已以 override 保留全名修掉）、as_any_params 443。
- 常見抽查 66/67，缺 wsprintfA（varargs，不假造原型）。
- 卡點：「多數」無分母、全 Win32 未覆蓋、Declare 真機編譯未驗證。

### #12 混淆器（達到宣稱，功能面）
- `vb_source_lint()` 新增區塊配對：If（單行 If 不入堆疊）/Select Case/Do/While/
  For/With/Type/Enum 與 End X/Loop/Wend/Next。
  合成壞例（缺 End If）錯誤 0→3；合成好例（含單行 If）0 誤報。
- 卡點：真編譯待 Windows 真機 VB6.EXE /make，不宣稱混淆產出可編譯。

### #16 Tracing（超過宣稱）
- CMPccXADD 真模擬：旗標如 cmp mem,reg1（SZP/CF/OF/AF），
  條件成立才 mem += reg2，reg1 恆回寫舊 mem 值；測試涵蓋成立/不成立/CF 條件。
- PREFETCHIT0/1（0F18 /7、/6，僅 64 位元 RIP 相對為有效形）解碼＋no-op 模擬；
  非 RIP 相對維持 hint nop。
- 卡點：shadow-stack 權限未模擬；密碼學指令僅解碼未模擬。

### #19 搜尋/xref/改名（超過宣稱）
- `find_global_references()`：全域變數引用分 declare/write/read，
  合成 fixture 4 處（declare 1／write 1／read 2），跳字串與註解；
  明標文字層推定、同名區域遮蔽未解析。
- `RenameSession`：改名 undo/redo（快照式），測試還原與重做皆正確。
- `dotnet_method_xref()`：真樣本 Newtonsoft 4,185 方法、邊 28,654
  （method 18,846／field 9,808／self 29／unresolved 0）；
  明標反射/動態呼叫不在內。
- 卡點：GUI 游標高亮互動未比；VB xref 仍文字引用推定。

### #20 WinForms/WPF 還原（未達宣稱）
- resx 合成 fixture（8 項）：型別還原 2/8→7/8
  （Point/Size/Rectangle/Color/Decimal 精確字串/Char/Guid），
  binary base64 decoded_len=5，metadata 1、aliases 1（基線皆 0）。
  另補 SByte/UInt16、Boolean/Char/Guid/DateTime/TimeSpan 驗證與 typed_error。
- 卡點：BAML `XamlStyleSerializer`/`XamlTemplateSerializer` 仍僅偵測未解碼
  （解碼 11／僅偵測 2 不變），故整體判定未達宣稱，不以 resx 補深灌升格。

### #21 .NET x64 Native 反組譯（超過宣稱）
- 同 #3 corpus（mode64）13/13；既有 mode64 corpus 35/35 不變。
- 卡點：其他編譯器 x64 真樣本未測；完整 ISA 仍子集。

## 未解總表（明標，不灌分）

1. #4 75%／#5 95%：官網百分比無同口徑 GT 定義，無法誠實宣稱達到或超過；
   需先定義可量測口徑（如結構化方法比例）並明標與官網口徑不同。
2. #20 Style/Template BAML serializer 未解碼。
3. #3/#21 完整 ISA 子集（AVX-512 全集／AMX／APX）；VEX 密碼學僅解碼未模擬。
4. #10 全 Win32 未覆蓋；#10/#12 真機編譯未驗證（Windows 真機 VB6）。
5. #16 shadow-stack 權限未模擬。
6. #6 無真樣本殼不假解包；偵測簽名僅偵測。
7. 付費版產品本身未實測；本輪所有「超過」僅指超過官網公開宣稱文字。

# VB6 反編譯器第二十三輪 B 線：.NET IL 反組譯 + C# 偽碼子集

日期：2026-12-30。基線 round22（work/vb6_tool.py 57,545 行，
SHA-256 20ea1431…ad38，與 round22_baseline 一致）。
本線只在 `reports/round23_b_work/vb6_tool.py` 副本開發
（59,512 行，SHA-256 6a522135…a8ec，diff +1,971/−4 行），未改 work/ 本體。
產出：`reports/round23_b.patch`（87 KB，已驗證可套用到基線副本、
套用後雜湊與副本一致、py_compile 通過）、
`reports/round23_b_work/test_round23_b.py`（16 項全過）、本 diag。
樣本只靜態分析、絕不執行；opcode/簽章格式依 ECMA-335 公開規格，
未拆任何競品核心。

## 做了什麼

1. **IL 反組譯基礎**（`disassemble_dotnet_il` /
   `format_dotnet_il_text`）
   - 完整 metadata 上下文（`_r23b_load_context`）：45 表全部列值、
     #Strings/#US/#Blob/#GUID、TypeDef 方法/欄位範圍、
     NestedClass 巢狀型別名、GenericParam 名稱。
   - MethodDef RVA → IL body：tiny/fat header（maxstack、
     init locals、locals 簽章 token）、EH 資料區段
     （small/fat 子句、catch 型別 token、filter/finally/fault）。
   - opcode 表 218 個（單 byte 190 + 0xFE 前綴 28），operand
     種類：none/u8/i8/i32/i64/f32/f64/token/branch8/branch32/
     switch/var16/prefix 參數。未知 opcode、operand 截斷誠實
     報錯並停止該方法解碼，不猜測續解。
   - token 解析：TypeRef/TypeDef/TypeSpec/MemberRef（方法與欄位、
     parent 含 TypeSpec）/MethodDef/Field/MethodSpec（泛型實例）/
     StandAloneSig（calli/locals）/ldstr #US 字串（含跳脫）。
   - 簽章解析（#Blob）：方法簽章（calling convention、hasthis、
     generic、vararg sentinel、byref 回傳/參數）、欄位簽章、
     locals 簽章、型別（CLASS/VALUETYPE/VAR/MVAR/PTR/BYREF/
     SZARRAY/ARRAY/GENERICINST/FNPTR/cmod/pinned）。
   - 分支/switch 目標驗證（須落在指令邊界或 code 結尾），
     無效目標計數明標。
2. **C# 偽碼還原子集**（`decompile_dotnet_csharp_pseudo` /
   `format_dotnet_csharp_text`，全程標「推定」）
   - 方法簽名：存取修飾、static/virtual/abstract/sealed、
     .ctor/.cctor、泛型參數名、Param 表參數名、ref/out/in
     （依 Param flags）、locals 宣告。
   - 直線堆疊式敘述還原：ldarg/ldloc/stloc、ldc/ldstr/ldnull、
     二元運算/比較/conv、call/callvirt/newobj/calli（接收者與
     參數依簽章）、欄位存取、陣列、box/cast/isinst、ldobj/stobj、
     ldftn/ldtoken/sizeof 等；分支/switch 以 goto 標籤呈現；
     EH 以註解列出子句、catch/filter 入口種子例外物件。
   - 未還原/堆疊異常逐項計數（`/*stack?*/`、堆疊殘留註解），
     不假裝完整。
3. **入口**
   - CLI：`--dotnet-il`、`--dotnet-csharp`、`--dotnet-method TEXT`
     （型別::方法子字串/token/rid；單獨使用等同 --dotnet-il）、
     `--dotnet-max-methods N`（預設 200，0=全部）、
     `--dotnet-il-json FILE`；`--dotnet-info` 追加 IL/C# 入口提示，
     `parse_dotnet_metadata` 的 note 更新為指向新入口
     （WinForms/WPF 仍明標未做）。非 .NET 檔案回傳碼 1 並明示。
   - GUI：新增第 10 分頁「.NET IL」（index 9，不動既有分頁序），
     IL/C# 檢視切換、方法篩選、重新解析鈕，切入分頁懶載入，
     上限 100 方法；檢視選單與 `--gui-tab dotnet` 接線。
     GUI 未在真機互動驗證（本環境無顯示），僅源碼接線測試防迴歸。

## 真樣本驗證（公開下載，只靜態分析）

來源：NuGet 官方 flat container
（`https://api.nuget.org/v3-flatcontainer/<id>/<version>/<id>.<version>.nupkg`），
2026-12-30 下載，存 `reports/round23_b_work/samples/`
（第三方二進位僅供本地驗證，不進公開包）：

| 檔案 | 大小 | SHA-256 |
|---|---|---|
| newtonsoft.json.13.0.3.nupkg | 2,441,966 | 872fc189…c77 |
| serilog.4.2.0.nupkg | 656,917 | edfdc4a4…dbb |
| Newtonsoft.Json.netstandard2.0.dll | 705,296 | 8c1dd5c1…d80 |
| Newtonsoft.Json.net20.dll | 580,880 | 0f89b82c…34f |
| Serilog.netstandard2.0.dll | 163,328 | 41ca9370…f7f |

全量解碼結果（全部 MethodDef，非抽樣）：

| 樣本 | MethodDef | tiny/fat/無本體 | 指令 | code B | EH 子句 | 相異 opcode | 未知/未解析 token/無效分支 |
|---|---|---|---|---|---|---|---|
| Newtonsoft netstandard2.0 | 4,185 | 2,882/1,182/121 | 98,733 | 260,321 | 313 | 134 | 0/0/0 |
| Newtonsoft net20 | 3,865 | 2,703/1,004/158 | 73,978 | 190,453 | 282 | 135 | 0/0/0 |
| Serilog netstandard2.0 | 1,198 | 901/197/100 | 15,497 | 38,417 | 48 | 114 | 0/0/0 |
| 合計 | 9,248 | — | 188,208 | 489,191 | 643 | — | 0/0/0 |

C# 偽碼子集同三支全量：敘述 30,204 / 22,980 / 4,852，
未還原/堆疊異常 114 / 102 / 27，合計 243 / 188,208 指令
= 0.129%（分母為 IL 指令總數；異常主因控制流合併點的堆疊值
在直線還原下不可知，已逐處標 `/*stack?*/` 或殘留註解）。
已知方法對照：Serilog `Log.Information(string)` 還原為
`public static void Information(string messageTemplate)` +
`Serilog.Log.Write(2, messageTemplate);`（參數名、static/public
正確；enum 常數未還原名稱，顯示數值 2，見未解）。

## 測試

- 新增 `reports/round23_b_work/test_round23_b.py` 16 項全過
  （合成 .NET fixture：tiny/fat/locals/EH small 子句/switch/
  ldstr/token 解析/未知 opcode 誠實錯誤/非 .NET；
  C# 簽名與敘述；真樣本全量斷言；CLI IL/C#/JSON/info/非 .NET
  回傳碼；GUI 接線源碼斷言）。本機實跑 16 tests OK
  （CPU 受限時約 152 秒，合成子集本身 <1 秒）。
- 迴歸：既有 `tests/test_round21_d.py` 對副本實跑 20 項，
  19 過、1 失敗——唯一失敗是第 354 行斷言舊 note 含
  「未做 IL 反組譯」，本輪 IL 已實作、note 已更新，
  整合時須同步更新該斷言（預期變更，非迴歸）。
- 未跑全量測試套件（整合階段跑）；work/ 本體未改動
  （雜湊與基線一致）。

## 未解 / 邊界（誠實明標）

- C# 僅直線堆疊偽碼子集：未做 if/while/for/try-catch 結構化、
  async/iterator 狀態機還原、lambda/匿名型別還原、屬性/事件
  存取器合併、enum 常數名稱、字串內插還原；不宣稱完整 C#
  反編譯，以 IL 為準。
- WinForms/WPF/BAML 還原、.NET Analytic 行為分類未做
  （gap matrix #20/#17 維持原狀態）。
- 混淆組件（名稱混淆、控制流混淆、字串加密）僅能照 metadata
  與 IL 如實輸出，未做反混淆；token 指向不存在列時計入
  未解析數（真樣本為 0，合成未知 opcode 有測試）。
- ARRAY 型別簽章的 sizes/loBounds 已解析跳過但不呈現；
  cmod 以註解呈現；FNPTR 以 `fnptr<...>` 呈現（非 C# 語法）。
- GUI .NET IL 分頁未真機驗證；Windows 真機未驗證。
- 真樣本為 netstandard2.0/net20 函式庫 DLL；WinForms exe、
  .NET Framework 完整 exe、NativeAOT/ReadyToRun 映像未驗證。

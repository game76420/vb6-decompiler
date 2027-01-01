# VB6 反編譯器第三十一輪 E 線診斷：付費版不確定項補深

日期：2026-12-31。張書維追加「繼續加強付費版不確定是否超過
的部分」。基線 `round31_baseline/vb6_tool.py` 92,814 行
（SHA-256 `6f26114d…7ca`，與 `work/` 一致、未改 work 本體）；
副本 `reports/round31_e_work/vb6_tool.py` 93,815 行
（SHA-256 `dd8fe95f…4c1`，diff +1,001 淨行）。
產出：`reports/round31_e.patch`（1,197 行，路徑
`a/vb6_tool.py`／`b/vb6_tool.py`，已驗證可套用到基線副本、
套用後雜湊與副本一致）、本 diag、測試
`tests/test_round31_e.py`（15 項全過）、量化
`reports/round31_e_work/quantify_r31e.py`／`.json`／`.log`。
樣本只靜態分析、絕不執行；競品欄為廠商公開宣稱、付費版
未實測，不宣稱超越。與 A–D 線重疊處（VB4 opcode/.bas/
新樣本/VB4-16）未重做。

## 結論

矩陣 12 項「部分」逐項補深，**誠實升「已有」僅 1 項
（#13 HEX Editor）**，其餘 11 項維持「部分」並明標卡點。
若整合，矩陣 22 項由已有 10／部分 12 變為
**已有 11／部分 11／未做 0**。新 CLI：`--gap-audit`、
`--api-audit`、`--proc-xref`、`--code-search`。

## 逐項（補了什麼／量化／升格與否／卡點）

| # | 項目 | 補了什麼 | 量化證據 | 判定 |
|---|---|---|---|---|
| 3 | Native 反組譯 | 0F38 SHA 7 支、GF2P8MULB、GF2P8AFFINEQB/INVQB、ADOX/ADCX、MOVDIRI/ENQCMD(S)/MOVDIR64B/CLDEMOTE、CLWB/CLFLUSHOPT/PCOMMIT（舊版誤判 xsaveopt/clflush/mfence）、RDPID（舊誤判 rdseed）、SERIALIZE/CLZERO/XEND/XTEST、WBNOINVD、PREFETCHW、XBEGIN/XABORT（舊 unknown）、XSAVEC/XSAVES/XRSTORS 命名 | 合成 corpus 28 條：基線正確 0/28（誤判 5、泛稱 21、unknown 2）→ 本輪 28/28，其中 sim_supported 18/28 | **部分**：完整 ISA（AVX-512 全集/AMX/APX/新擴充）仍子集；SHA/MOVDIRI/ENQCMD 僅解碼未模擬明標 |
| 4 | Native 部分反編譯 | jump-table switch 偵測 `detect_native_jump_tables`（cmp 上限+ja 預設+jmp [reg*4+table]，表項全在影像內才計證實）+ `format_jump_table_pseudo` Select Case 偽碼 | 合成 fixture 3 項表偵測 1/1、表項在影像 3/3；真樣本未掃到實例（未宣稱） | **部分**：非完整模擬引擎，lea+mov+jmp 變體未認、型別/結構推論啟發式 |
| 5 | .NET 反組譯/反編譯 | expression tree 工廠全表：Increment/Decrement/Pre/Post IncrementAssign（++x/x++ 等）、DebugInfo/ClearDebugInfo（註記呈現）、ArrayAccess、MemberBind/ListBind；新增 10 個統計計數，unhandled 歸零路徑補齊 | 真樣本：Newtonsoft netstandard2.0 工廠 72、unhandled 0、lambda 完整 0/7 partial 7/7（與第29輪基線一致，無退步）；MahApps/KeePass/net20 工廠 0/0 分母為 0 不宣稱還原率；新工廠真樣本實例 0，僅合成/名稱表驗證 | **部分**：結構化 C# 殘餘 goto、async 例外語意推定、匿名型別等未全，非 ILSpy 等級。注意：`tests/test_round29_a.py` 斷言「Increment 仍 unhandled」整合時須更新（證據：本輪已還原） |
| 6 | Universal unpacker | `unpacker_support_matrix()` 逐殼列明自動 vs 僅偵測，`--gap-audit` 揭露 | 自動解包 9 類（UPX/ASPack/aPLib/FSG/MEW/MPRESS/Petite2.x/PECompact2.x LZMA/NSPack2.3）、僅偵測 6 類 | **部分**：WinUpack/Petite 1.2/PECompact 非 LZMA/NSPack 多 block 無真樣本不假解包，「universal」不成立 |
| 10 | API 原型 | `api_prototype_audit()` + `--api-audit`：逐 DLL 計數、結構證據等級、常見 API 覆蓋抽查 | 原型 753 支/24 DLL、結構 123 個/欄位 773、證據 A103/B16/C4、回呼 17 型；常見清單抽查 66/67（98.5%），缺 wsprintfA（varargs，VB Declare 無法正確表達，明標不假造） | **部分**：全 Win32 未覆蓋、B/C 級 20 支未升 A、真機編譯驗證未做；競品「多數」宣稱未實測不比較 |
| 11 | Fast scheme | `benchmark_fast_scheme()` 量測 harness（normal/fast 交替、CPU 中位數、輸出檔數比對） | 小樣本 2 支（fontlist/progressbar）speedup 0.84×/1.11×、檔數相同（6/6、7/7）；小樣本噪聲大不下結論。wbloggar 大樣本量測逾時未取得（平行負載，明標未測） | **部分**：加速未穩定證實、品質取捨（跳過 6 類分析）明標；雙方案 stack/nostack 為既有「已有」未動 |
| 12 | 混淆器 | `obfuscation_strength_report()`：改名數/字串編碼數/殘留原名量化 | 合成專案：全域改名 ≥1、殘留原名 0；既有一鍵診斷腳本+編譯前清單（第27輪）不變 | **部分**：本機無 VB6 編譯器/Wine，真編譯驗證路徑＝使用者 Windows 真機跑一鍵診斷腳本貼回報告，未回報前不宣稱可編譯 |
| 13 | HEX Editor | selection、copy_hex/copy_text、paste_hex/paste_text、fill、replace_all（群組 undo/redo 一次全還原）、不等長拒絕 | 測試涵蓋 copy/paste/fill/replace 3 處/群組 undo-redo/不等長報錯全過 | **已有（升格）**：競品宣稱 Copy/Paste、Undo/Redo 已涵蓋；等長覆寫（不插入/刪除避免 PE 位移）明標為設計邊界 |
| 16 | Tracing | ADOX/ADCX 旗標語意（CF/OF 分工）、GF2P8MULB/AFFINE 模擬、CLWB/CLFLUSHOPT/PCOMMIT/SERIALIZE/WBNOINVD/PREFETCHW/XEND no-op 明標、CLZERO 清 64B、RDPID 模擬值、XTEST ZF=1、XBEGIN 中止 fall-through 推定 | trace 合成：adcx 序列與 gf2p8+clwb+serialize 序列皆非 unsupported（測試全過）；corpus sim_supported 0→18/28 | **部分**：外部 stub 推定、SHA/MOVDIRI/ENQCMD 未模擬、非完整引擎；P-Code Tracing 既有子集不變 |
| 19 | 搜尋/xref/改名 | `build_procedure_xref`（程序呼叫圖 callers/callees、同名 ambiguous 計數不猜）、`search_code_text` 全文搜尋、`rename_variable_in_code` 變數級改名（跳字串/註解、關鍵字拒絕）；CLI `--proc-xref`/`--code-search` | 真樣本 fontlist：程序 2、邊 1、ambiguous 0；全文搜尋 "Sub" 5 處；合成 xref 3 邊正確、改名 3 處且字串/註解未動 | **部分**：xref 為還原敘述文字引用（推定，非 P-Code 呼叫指令證實）；大樣本 xref 因逐程序反編譯效能未測（wbloggar 逾時，明標） |
| 20 | WinForms/WPF 還原 | BAML `XamlDoubleCollectionSerializer` 解碼（count+compact double、嚴格等長驗證，佈局比照 PointCollection、無真實例推定明標） | MahApps 真樣本：BAML 149 文件、PropertyCustom 解碼 5,391/5,391、known type/property/string/serializer 皆 100%（與基線一致）；KeePass WinForms 53 表單/控件 1,387/屬性 8,033/事件 757 | **部分**：DoubleCollection 無真實例、其餘 serializer/資源（.resx）未全 |
| 21 | .NET x64 Native 反組譯 | 同 #3 解碼補齊（mode64 同路徑） | corpus 28/28（mode64）；python embed 語料未重掃（第29輪 unknown 歸零口徑不變） | **部分**：其他編譯器（MinGW/Rust/Go）x64 真樣本未測 |

附帶補深（既有「已有」項）：#8 字串寫回加
`apply_string_edit_with_slack`——原字串後有 NUL padding
時可加長至容量+slack-終止符，無 slack 仍拒絕（不移位）；
測試：AB+4 NUL 可寫 ABCDE（used_slack 3）、超限拒絕。
#7 雙方案、#17 Analytic（VB 已有/.NET 分類第26輪）本輪未動。

## 測試與回歸

- `tests/test_round31_e.py` 15 項全過（解碼 corpus、
  模擬 trace、HEX、xref/搜尋/改名、jump table、API/
  unpacker/gap 稽核、字串 slack、exprtree 名稱表、
  DoubleCollection、混淆強度）。
- 回歸：`test_round24_b.py` 24 項、`test_round27_a.py`
  12 項（VB6_TOOL=副本）全過。
- 已知整合更新點：`test_round29_a.py` Increment
  unhandled 斷言須改為已還原（見 #5）。
- 全量測試未跑（整合線執行）；Windows 真機 GUI 未測。

## 未解 / 卡點彙總

- 付費版未實測，所有「部分」判定以競品公開宣稱範圍為準，
  不宣稱超越或追平。
- 真編譯（混淆器/API Declare）、真 AVX-512/SHA 函式、
  其他編譯器 x64、WinUpack/Petite 1.2 等殼、含
  Increment/DebugInfo 的 .NET 真樣本，皆缺真樣本/真機，
  路徑已備（診斷腳本/矩陣揭露）待回報或新樣本。
- Fast 大樣本加速、xref 大樣本效能未測明標。

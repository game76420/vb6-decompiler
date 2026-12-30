# VB6 反編譯器第二十一輪 D：競品功能差距矩陣

日期：2026-12-30。張書維指示：「繼續下一輪，哪些功能競品有我還沒做，幫我加入」。

邊界：只學競品（VB Decompiler）**公開功能清單**，不拆競品核心、
不找破解版、不複製其素材。競品欄為**廠商公開宣稱**（官網
order.htm 功能表與 help/description.htm，2026-12-30 查閱），
與我們**實測**分開標示；付費版未實測，不宣稱超越付費版。
競品版本/價格：Lite 免費、Educational Home $99、Single
Developer $249、+Tracing $379、+Analytic $599（官網宣稱）。

狀態定義：**已有**＝有程式功能＋測試/量化證據；**部分**＝
子集可用但範圍/品質未達宣稱；**未做**＝無實作（本輪新做者
標「本輪加入子集」）。

| # | 競品宣稱功能（廠商宣稱） | 競品版本 | 我們狀態 | 我們的證據（程式/測試/量化） |
|---|---|---|---|---|
| 1 | 表單與使用者控件反編譯（frm/frx、ctl/ctx） | 全版本（含 Lite） | 已有 | `decompile_to_source`、`generate_frm_source`、designer 預覽；第二十輪全 79 支 correct 95.06%、fail 0（保守口徑） |
| 2 | P-Code 代碼反編譯（還原 VB 敘述、COM/OLE、API） | 付費 | 已有（殘餘 approx 明標） | `decompile_pcode_to_vb`、VB5/VB6 opcode 表、msvbvm 靜態校正；繁中 P-Code 無真樣本未解 |
| 3 | Native 程序反組譯（Pentium Pro、MMX/FPU） | 全版本 | 部分 | `disassemble_native_capstone`（有 capstone 時）＋內建 `disassemble_native_simple`；MMX 專門還原未做，FPU 僅特徵推型 |
| 4 | Native 部分反編譯（代碼模擬引擎） | 付費 | 部分 | IR/CFG 結構化 `ir_to_vb_pseudo`、`recover_native_pseudo`；非完整模擬引擎，啟發式部分明標推定 |
| 5 | .NET 反組譯/反編譯（VB/C# → MS IL 與 C#） | 付費 | **部分（本輪加入基礎）** | 本輪 `parse_dotnet_metadata`：CLR header、metadata streams、#Strings/#US、45 表計數、TypeDef/MethodDef/TypeRef/Assembly 名稱、IL 本體粗統計。**未做** IL 反組譯、C# 反編譯、WinForms/WPF 還原 |
| 6 | Universal x86 unpacker（UPX、NSPack 等） | 全版本（含 Lite） | **部分（本輪加入第一期）** | 本輪 `detect_packers`：20+ 殼區段/字串簽名＋熵/結構指標分級；`unpack_upx_static`：UPX NRV2B 靜態解壓至映像（自產加殼檔逐位元組驗證＋真 VB 樣本副本加殼對照，filter 0x16 E8/E9 還原）；overlay 取出、區段重建。**未做** NRV2D/2E/LZMA 解壓、NSPack 等其他殼解包、可執行 PE 重建（匯入/重定位/資源合併） |
| 7 | 兩種反編譯方案（with/without stack parsing） | 付費 | 部分 | P-Code 有堆疊式敘述還原與結構化後處理，但無競品式雙方案切換開關；未做明確模式選項 |
| 8 | String References 還原與編輯（Unicode） | 付費 | 部分 | `build_string_xrefs`（字串→引用方法/指令、JSON、查詢）；字串常數**編輯寫回**未做 |
| 9 | 語法著色 | 全版本 | 已有 | `gui_syntax_spans` GUI 著色 |
| 10 | API 呼叫還原（多數 Win32 API 原型） | 全版本 | 部分 | 匯入/IAT、Declare 還原、API 分類與 arity 推導；完整原型庫未做 |
| 11 | Fast decompilation scheme | 付費 | 未做（明確模式） | 有效能優化與快取，但無競品式快速方案開關；不宣稱等同 |
| 12 | Anti-decompilation / obfuscator（保護自己軟體） | 付費 | 未做（本輪做反向偵測） | 競品此項是**產生混淆**保護軟體；本輪依指示做**偵測與還原輔助**：`detect_obfuscation` 名稱混淆/字串加密跡象/控制流指標分級＋可讀佔位改名建議 JSON。產生混淆器本身未做，是否要做待張書維拍板 |
| 13 | HEX Editor（Copy/Paste、Undo/Redo） | 付費 | 部分 | `HexEditorCore`、GUI HEX 分頁、CLI `--hex-patch/--hex-out`（副本修補、原檔不變）；完整 Copy/Paste/Undo/Redo 體驗未逐項驗證 |
| 14 | 反編譯結果存單一檔案 | 全版本 | 已有 | `export_single_file`、`--export-single` |
| 15 | 程序清單匯出 MAP / IDA script / HIEW names | 付費 | 已有（未在該軟體實測明標） | `export_map_text`/`export_idc_text`/`export_hiew_text`，CLI 明標未在 IDA/HIEW 實測 |
| 16 | Tracing（Native/P-Code 逐步模擬，不執行代碼） | Tracing/Analytic 版 | 部分 | P-Code Tracing 模擬已有（`run_trace_for_target8`、斷點/監看/stub/匯出，外部呼叫全 stub）；**Native Tracing 未做** |
| 17 | Analytic Report（檔案/登錄/視窗/程序/CallByName/VarPtr 行為分類） | Analytic 版 | 已有（VB5/6）；.NET 部分 | `build_analytic_result` 繁中行為報告＋JSON，證實/推定分級；.NET Analytic 僅本輪 metadata 基礎，未做行為分類 |
| 18 | AI Helper（Ollama/OpenAI 處理還原代碼） | 付費 | 已有（未驗證明標） | `--ai-explain/--ai-rename/--ai-cleanup`、ollama/openai/mock 後端；真後端未驗證 |
| 19 | 程序/文字搜尋、xref、變數改名 | 付費（說明頁） | 部分 | `gui_search_procedures`、字串 xref、改名註記檔與 AI 改名建議；完整變數級改名/xref 圖未做 |
| 20 | .NET WinForms/WPF 視覺還原（BAML） | 付費（說明頁） | 未做 | 無 BAML/WinForms 還原；排後續輪 |
| 21 | .NET x64 Native 代碼反組譯 | 付費（說明頁） | 部分（表頭） | 本輪 `parse_pe_header_raw` 支援 PE32+ 表頭/區段/匯入計數；x64 反組譯未做（既有 parse_pe 仍僅 PE32） |
| 22 | VB5 支援 | 全版本 | 已有 | MSVBVM50 偵測、VB5 opcode/ordinal 表、真樣本實測（第二十輪 AutoISP VB5 99.99% 自洽口徑） |

## 本輪加入子集（可驗證）

1. **Unpacker 第一期**：殼偵測擴充（簽名＋指標分級，信心
   高/中/低附證據）、UPX pack header 解析、NRV2B 靜態解壓
   （le32 bit reader；演算法以自產 UPX 4.2.2 加殼檔與 stub
   靜態反組譯實證，原文逐位元組對照）、filter 0x16 E8/E9
   還原、overlay 取出、區段重建。CLI：`--packer-scan`、
   `--unpack-out`、`--overlay-out`、`--rebuild-pe-out`、
   `--gap-scan`。偵測-only 明標（NRV2D/2E/LZMA、其他殼）。
2. **Obfuscator 偵測與還原輔助**：已知混淆器簽名、.NET
   名稱混淆評分、字串加密跡象（#US 缺失/#Blob 高熵）、IL
   分支/switch 密度指標（粗掃推定）、可讀佔位改名建議。
   CLI：`--obfuscation-scan`、`--rename-map-out`。
3. **.NET metadata 基礎解析**：CLR header、BSJB metadata
   root、streams、#Strings/#US/#Blob、#~ 表格計數與名稱
   列出、IL 本體統計。CLI：`--dotnet-info`、`--dotnet-json`。

## 排第二十二輪（未做明標）

- UPX NRV2D/2E/LZMA 解壓、filter 0x26 等其他 filter 還原、
  解壓映像→可執行 PE 重建（匯入/重定位/資源合併）、
  NSPack/ASPack 等其他殼解包（需真加殼樣本逐殼驗證）。
- .NET IL 反組譯與 C# 反編譯、WinForms/WPF/BAML 還原、
  .NET Analytic 行為分類、x64 反組譯。
- Native Tracing 模擬、字串常數編輯寫回、雙反編譯方案/
  Fast scheme 明確開關、完整 API 原型庫。
- 產生混淆器（競品 anti-decompilation）是否要做，待拍板。

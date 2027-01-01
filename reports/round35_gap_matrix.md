# VB6 反編譯器第三十五輪差距矩陣：官網宣稱對照＋VB1–VB6 覆蓋

日期：2027-01-01。基準裁決（張書維）：「我不用買付費版，
只要付費版說明有寫進去的我就做到更好」。本矩陣改以
vb-decompiler.org 官網公開說明逐項對照：宣稱原文短引＋
來源 URL、我們實測、判定（超過宣稱／達到宣稱／未達
宣稱）。付費版產品本身未實測；「超過」僅指超過官網
公開宣稱文字，不宣稱實測超越付費版。宣稱原文與來源
彙整見 `round35_vendor_claims.md`（2027-01-01 抓取）。
三套量化口徑分列不混算：GUI GT 口徑（VB4-32/5/6）、
解碼器敘述口徑（VB1/2/3，無 GT，非與原版原始碼
一致率）、VB4-16 口徑（無 GT）。

來源 URL（下表以檔名簡稱）：
- order.htm = https://www.vb-decompiler.org/order.htm
- faq.htm = https://www.vb-decompiler.org/faq.htm
- description.htm = https://www.vb-decompiler.org/help/description.htm
- Products.htm = https://www.vb-decompiler.org/Products.htm
- help/* = https://www.vb-decompiler.org/help/（各頁見 C 線 diag）

## 官網宣稱對照表（22 項）

C 線 10 項（#3/4/5/6/10/12/16/19/20/21）判定沿用
`round35_c_diag.md`；其餘 12 項以既有實測數字判定。
無同口徑 GT 的百分比宣稱（#2 85%、#4 75%、#5 95%）
明標未達／無法核對，不灌分。

| # | 項目 | 官網宣稱（短引） | 來源 | 我們實測 | 判定 |
|---|---|---|---|---|---|
| 1 | 表單/控件還原 | "Decompiling of the forms (frm and frx) and user controls (ctl, ctx)"；專長 VB5/6 | order.htm、faq.htm | VB1–VB6 全版本表單/designer；既有 258 支 GUI GT 161,966/4,546/0、den 166,512=97.27%（before/full 逐支全等，round35_final.json）；新 GT 8 支 99.43% 分開報 | **超過宣稱**（版本覆蓋 VB1–VB4 為宣稱外） |
| 2 | P-Code 反編譯 | "highest success rate"；FAQ "up to 85%" | order.htm、faq.htm | COM/API 處理已有；85% 無同口徑 GT（何謂還原比例未定義），GUI GT 口徑非程式碼還原率，不冒充 | **未達宣稱**（無法核對） |
| 3 | Native 反組譯 | Pentium Pro 等級、MMX 與 FPU | order.htm | SSE/AVX/EVEX/CET 既有；VEX 密碼學 corpus 13/13（基線 0/13） | **超過宣稱** |
| 4 | Native 部分反編譯 | 部分還原；FAQ 最高約 75% | order.htm、faq.htm | jump-table 補 sub 正規化＋位元組索引兩層表；無同口徑 GT，不宣稱達 75% | **未達宣稱**（證實不足） |
| 5 | .NET 反組譯/反編譯 | IL 與 C#；FAQ 最高約 95%，不保證可編譯 | order.htm、faq.htm | Newtonsoft 4,185 方法、完全結構化 3,835、goto 殘餘 1,211；無同口徑 GT | **未達宣稱**（證實不足） |
| 6 | Universal unpacker | UPX、NSPack 等；FAQ 自述僅簡單殼、僅 32 位元 Windows | order.htm、faq.htm | 9 類自動靜態解包；偵測簽名區段 88、字串 42；跨平台不執行樣本 | **超過宣稱** |
| 7 | 雙反編譯方案 | "Two decompilation schemes (with and without stack parsing)" | order.htm | `--decompile-scheme stack\|nostack`＋GUI 下拉，真樣本行數差可量測（R28） | **達到宣稱** |
| 8 | 字串引用還原/編輯 | Unicode 支援；新字串長度不得超過原長度 | order.htm、faq.htm | 副本寫回：等長/較短補零、較長報錯、拒覆寫原檔、回讀驗證；xref 清單 | **達到宣稱**（同長度限制） |
| 9 | 語法上色 | "Syntax coloring in decompiled code" | order.htm | GUI Code 檢視語法著色（字串內關鍵字不著色、註解引號不開字串，test_round3_gui） | **達到宣稱** |
| 10 | API 原型 | 還原多數標準 Win32 API 原型 | order.htm | 原型 1,224 支、DLL 38、結構 123、常見抽查 66/67（缺 wsprintfA varargs 不假造） | **達到宣稱**（「多數」無分母） |
| 11 | Fast scheme | "Fast decompilation scheme" | order.htm | wbloggar 839 程序交替量測加速 1.55x、輸出比對量化（R32）；小樣本噪聲明標 | **達到宣稱** |
| 12 | 混淆器 | anti-decompilation 混淆功能 | order.htm | 改名/字串編碼＋lint 區塊配對（壞例 0→3 錯誤、好例 0 誤報）；真編譯待 Windows 真機 | **達到宣稱**（功能面） |
| 13 | HEX Editor | "Copy/Paste and Undo/Redo" | order.htm | selection/copy/paste/fill/replace_all/群組 undo-redo（R31 升格）；等長覆寫邊界明標 | **超過宣稱**（fill/replace 為宣稱外） |
| 14 | 單檔匯出 | "Save a decompiled data to a single file" | order.htm | `export_single_file`＋GUI 匯出窗/CLI `--export-single` | **達到宣稱** |
| 15 | MAP/IDA/HIEW 匯出 | 程序清單存 MAP、IDA script、HIEW Names | order.htm、faq.htm | MAP/IDC/NAMET 三格式匯出＋GUI 匯出窗 | **達到宣稱** |
| 16 | Tracing | 逐步模擬；help 自述不支援指令可能跳過、旗標不完整、無反向追蹤 | order.htm、help/tracing.htm | 旗標/斷點/watch/x64 既有；CMPccXADD 16 條件碼真模擬、PREFETCHIT0/1 模擬 | **超過宣稱** |
| 17 | Analytic 報告 | 檔案/登錄/視窗/程序操作分類＋CallByName/VarPtr | order.htm、description.htm | 八分類呼叫點證實（KeePass 984、P/Invoke 183，R28）；規則表子集、字串僅線索 | **達到宣稱**（規則表子集明標） |
| 18 | AI Helper | LLM 本地（Ollama Qwen3）後處理、改名、Goto 轉 While/For | faq.htm、description.htm | Ollama/OpenAI 相容/Mock 後端＋提示模板＋AI 分頁已有；真模型輸出品質未量化（僅 mock 驗介面流程） | **未達宣稱**（證實不足） |
| 19 | 搜尋/xref/改名 | 程序與文字搜尋、xref、改名、全域變數引用、.NET find references | help/string_search.htm 等 | 全域變數讀/寫/宣告分類、改名 undo/redo、.NET IL token xref（Newtonsoft 28,654 邊、unresolved 0） | **超過宣稱**（GUI 游標互動未比） |
| 20 | WinForms/WPF 還原 | WinForms 視覺還原、WPF 由 BAML 還原；複雜模板/綁定可能部分 | help/description.htm | BAML serializer 解碼 11、僅偵測 2（Style/Template 未解碼）；resx 型別還原 7/8 | **未達宣稱** |
| 21 | .NET x64 Native 反組譯 | .NET 組件內 x86/x64 native code 可反組譯 | help/description.htm、faq.htm | mode64 corpus 35/35＋VEX 密碼學/CMPccXADD/PREFETCHIT 13/13 | **超過宣稱** |
| 22 | 版本專長範圍 | 專長 VB5/6 與 C# .NET；Delphi/C++ 不支援警告 | faq.htm | VB1/VB2/VB3/VB4-16/VB4-32/VB5/VB6＋.NET；缺 runtime 內建表解碼（R35 A） | **超過宣稱**（宣稱外加分項） |

合計（22 項）：**超過宣稱 8／達到宣稱 9／未達宣稱 5**。
其中 C 線 10 項子計：超過 5／達到 2／未達 3（沿用 diag）。

## VB1–VB6 逐版覆蓋矩陣

| 版本 | 偵測 | 表單/控件 designer | 程序/事件 | 偽 Basic | 反組譯檢視 | decompile 匯出 | 量化（分口徑） | 程度 |
|---|---|---|---|---|---|---|---|---|
| VB1 (VBRUN100) | 已有（NE 正式匯入） | 已有（vb16_decoder 轉換） | 已有（事件推定明標） | 已有（partial 明標） | 未支援明標 | .vbp/.frm/.frx/.bas | 解碼器口徑全 524 支中 VB1 169 支 restored 81.14%、parse_error 0、desync 0；主 11 支 79.33%；缺 runtime 與有 runtime 逐支全等（R35 A） | 部分（程序名推定；tabblob Indent 推定） |
| VB2 (VBRUN200) | 已有 | 已有 | 已有（程序名推定明標） | 已有 | 未支援明標 | .MAK+.FRM/.FRX/.BAS+.vbp 骨架明標 | VB2 175 支 99.87%、desync 0；缺 runtime 全等（R35 A） | 已有（缺 runtime embedded 明標） |
| VB3 (VBRUN300) | 已有 | 已有 | 已有（程序名推定明標） | 已有 | 未支援明標 | .MAK+.FRM/.FRX/.BAS+.vbp 骨架明標 | VB3 180 支 99.72%、desync 0；主 11 支 100.00%；缺 runtime 全等（R35 A） | 已有（缺 runtime embedded 明標） |
| VB4-16 (VB40016) | 已有 | 已有（GUITable/designer） | 已有（1,630 支列舉含 Function wrapper 495、事件 GT 482＋推定 246/794、未知 66） | 已有（stack 偽 Basic） | 已有（逐 token opcode 反組譯） | .vbp/.frm/.bas+pcode_listing+pseudo_basic+解碼器子目錄 | B 線 6 支合併分母 token 命名 131,066/131,220=99.883%、未知 154 次、敘述嚴口徑 5,148/5,564=92.52%、desync 0；舊語料子集命名 99.996%/94.95% 不變 | 部分（真名未解、簽名剩 4 支、推定語意 426 次） |
| VB4-32 (VB40032) | 已有 | 已有 | 已有 | 部分 | 已有（命名 856/860） | .vbp/.frm/.bas | GUI GT 口徑 99.04% raw/99.19% conservative（11 支，R34 gui-split） | 部分（程序歸屬/簽名無證據不假造） |
| VB5 (MSVBVM50) | 已有 | 已有 | 已有 | 部分 | 已有 | .vbp/.frm/.bas/.cls | GUI GT 99.23%/99.33%（19 支） | 已有（Native 部分反編譯為啟發式） |
| VB6 (MSVBVM60) | 已有 | 已有 | 已有 | 部分 | 已有 | .vbp/.frm/.bas/.cls | GUI GT 96.53% raw/96.95% conservative（228 支，R34 gui-split；R35 258 支 full 逐支與 before 全等，故分版數字不變）；新 GT 8 支 99.43% 分開報不混算 | 已有（Native/.NET 部分，見宣稱對照表） |

註：VB4-32/5/6 gui-split 為 R34 整合版實跑；R35 258 支
before/full 實跑逐支全等（97.27%、fail 0），見
`round35_final.json` 與 `round35_report_final.md`，
故 gui-split 分版數字不變。

## 本輪變化（相對第 34 輪）

- A：VB1/2/3 缺 runtime 內建 operand 長度表（3,202 token
  入表），全 524 支缺 runtime restored 0→94.93% 且與
  有 runtime 逐支全等、desync 0；tabblob 語意解碼
  （67 實例、entries 37）；SSList prop64 variant 消
  parse_error 6 例（1,464→1,458，本輪計數口徑含 VB2/3）。
- B：VB4-16 Function wrapper 新列舉 495 支（程序
  1,135→1,630）、簽名舊 28 支全解（剩 4）、事件推定
  命名 +246（未知 312→66）、call_far stub 0→2,016；
  合併分母命名率/敘述率下降為分母擴大，舊語料子集
  逐項不變。
- C：矩陣改官網宣稱格式，10 項判定超過 5/達到 2/
  未達 3；API 原型 1,113→1,224 支；偵測簽名區段
  80→88、字串 38→42。
- D：新真樣本 19 支（GT 8 支 26,030/149/0、den 26,179
  =99.43%，分開報；繁中 P-Code 仍未取得）；大/小表單
  Client 尺寸與置中文字裁切修復（fail 1→0）。

## 未解（誠實明標）

- 宣稱百分比 #2 85%／#4 75%／#5 95% 無同口徑 GT，
  無法核對；#18 AI Helper 真模型品質未量化；#20
  Style/Template BAML serializer 未解碼。
- VB1 程序名/控件類別推定；embedded 表外 token 仍
  desync/partial；tabblob Indent offset 推定、最大
  tab 容量未解；SSList prop64 真名未解；VB2/3
  control_records parse_error 1,458 未歸零；匯出 IDE
  實開未測，不宣稱可直接編譯。
- VB4-16 方法/成員/變數真名、未知 token 154 次
  （合併）、推定語意 426 次、事件槽位未知 66、
  簽名未解 4 支、wrapper 候選 2 支未驗證、
  assembly_mismatches 1,488、stack_residuals 343。
- 繁中 P-Code 樣本未取得（累計查證見 SAMPLES_R35.md）；
  完整 ISA 子集（AVX-512 全集/AMX/APX）；真編譯
  （混淆/API）待 Windows 真機；無真樣本殼不假解包。
- Windows 真機 GUI 未測（Xvfb 截圖驗證）。

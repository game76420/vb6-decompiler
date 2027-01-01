# 第三十三輪 B 線報告：VB4-16 opcode 補齊（命名/反組譯/偽 Basic）

日期：2027-01-01。只改副本 `reports/round33_b_work/vb6_tool.py`
（96,398 → 98,829 行），未動 `work/vb6_tool.py`，未改
`analyze`/`analyze_vb4_16` 入口簽名。產出
`reports/round33_b.patch`（2,697 行，a/b 路徑 -p1，已驗證套用到
`round33_baseline/vb6_tool.py` 後與副本逐位元一致，副本 SHA-256
`161b534d…74c9`）與 `tests/test_round33_b.py`（71/71 PASS）。
樣本只靜態分析、絕不執行；無原始碼 GT，只報結構/命名數字，
不宣稱正確率。未打包。

## 結論

VB4-16 從「程序列舉 1,135 支、事件槽位推導、P-Code 只有無損
word 清單、opcode 命名未解」推進到：**全程序 DP tiling 解碼、
逐 token opcode 命名反組譯、stack 表達式偽 Basic 敘述、
結構化 If/Else/Do/For/Select、call 身分分級**，未知 token
明標 `UNKNOWN_XXXX` 不猜名。6 支真樣本合計 82,901 token，
命名 80,903（97.59%：語意證實 79,735／推定 1,168）、未知
1,998（2.41%）、proven-oplen 81,597（98.43%）、desync 0 支；
敘述嚴口徑 restored 2,462/3,465（71.05%）。

## 移植來源與證據

來源為同專案解碼器 `rodents_revenge_html/tools/vb1_decoder/
vb1_decoder.py` v40 第四十輪 A/B 的 VB4-16 層（機械抽取改名
`_VB4_*`→`_VB4_16_*`、`_vb4_*`→`_vb4_16_*`，非手抄）：

- token = VB40016.DLL seg4 handler near offset
  （direct-threaded，NEXT=`add si,N; jmp WORD PTR [si-2]`）；
  operand 長度由 handler 符號模擬 SI 推進 (const,coeff) 推導，
  embedded oplen 表 277 token 為該模擬產物，無 runtime DLL
  亦可解（DLL 不打包）；branch token
  0x1474/0x147C/0x148B/0x3D79 線性 oplen=2。
- 語意表 287 token（證實 253／推定 34）＋small-int 家族
  （0x321B 起步距 8，值 0..16）：證實＝handler 反組譯直接
  支持渲染行為；推定與未知不計 restored。
- VB40016 非駐留名表 185 筆（RTC 名）供 call_far import 身分；
  輔助表 param_prep/set_obj/variant_assign/runtime_calls/
  binop_size/convert_size 一併移植。
- 渲染層（stack 表達式＋結構化）與 DP tiling 解碼一併移植。

本線適配（與解碼器差異，明列）：

1. 解碼改吃主工具既有程序列舉（stub/desc_seg/desc_off/
   ProcSize），不重做 thunk/wrapper 掃描；程序覆蓋與
   第三十二輪基線相同（1,135 支，末 word 全 0x1069）。
2. NE reloc chain 自行全走（含 type3 import；主工具
   `parse_ne` 只存 type2 鏈與 ordinal 清單，不足定身分）。
3. call_far 內部 target 對已列舉 stub 表（grade=`stub`，
   解碼器為 wrapper 表）；6 支樣本此級為 0，內部 target
   皆落 `native_seg<seg>_<off>` 明標（744 次），不冒充
   已命名程序。wrapper 程序列舉未做（見未解）。
4. 簽名以 endtok 定 Sub/Function 回傳寬度、desc[0]=4+4*argc
   定參數數；28 支 desc[0] 為 6/10/14/18 不合式，明標
   簽名未解、argc=0（不猜 +2 語意）。
5. 產出原始碼註解 ASCII 化（同 VB4-32 慣例，英文樣本
   cp1252 寫中文註解會變 `?`）：只轉註解部分，不動程式碼
   與字串字面值；GUI 檢視保留中文原文。

## 相依（A 線共用模組合約）

預設全內嵌、自足，patch 可獨立套用。若同目錄另有
`vb16_decoder.py` 且其檔案**明載**
`VB4_16_TOKEN_TABLES = (oplen_dict, semantics_dict)`，才延遲
載入並覆蓋/擴充內嵌表（stats `opcode_table_source` 明標
來源）；無此明載屬性則不執行該模組，A 線 VB1-3 路由模組
存在與否不改變本層行為。載入失敗退回內嵌表並明標。
合約有測試覆蓋（無屬性不執行／明載表擴充）。

## 量化（6 支真樣本，無 GT）

口徑：token＝DP tiling 切出的指令；命名＝語意表有名稱
（證實/推定分計）；未知＝語意表無名稱；proven-oplen＝
operand 長度來自 embedded oplen/ret 表（未知 token 以
0..16 偶數 oplen 推定 tiling）；敘述嚴口徑＝BOS 0x0F92
切分、段內非 BOS token 全 proven-oplen 且語意證實、且
渲染未觸發 mark_bad（stack underflow、未解 call 身分、
推定/未知等）才計 restored，stack 殘留 flush 註解另計
診斷不否決；子敘述口徑以 stack 清空點切分，並列不混算。

| 樣本 | 程序 | token | 命名（證實/推定） | 未知 | proven-oplen | distinct（未知） | 敘述 restored | 子敘述 restored |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nettimer | 30 | 4,465 | 4,371（4,304/67） | 94 | 4,405 | 140（20） | 76/124 | 628/811 |
| dblock | 42 | 2,410 | 2,355（2,322/33） | 55 | 2,385 | 138（11） | 101/124 | 293/385 |
| rolodial | 197 | 19,817 | 19,197（18,996/201） | 620 | 19,340 | 218（73） | 528/739 | 2,333/3,266 |
| 45s | 168 | 15,414 | 15,287（15,015/272） | 127 | 15,358 | 216（41） | 113/196 | 1,304/1,607 |
| pa16 | 353 | 18,857 | 18,188（17,949/239） | 669 | 18,391 | 279（75） | 610/816 | 2,398/3,382 |
| codead16 | 345 | 21,938 | 21,505（21,149/356） | 433 | 21,718 | 242（55） | 1,034/1,466 | 3,357/4,194 |
| **合計** | **1,135** | **82,901** | **80,903（79,735/1,168）** | **1,998** | **81,597** | **全域 410（176）** | **2,462/3,465** | **10,313/13,645** |

- 命名率 97.59%（證實 96.18%／推定 1.41%）、未知率 2.41%、
  proven-oplen 98.43%（推定 oplen 1,304）；解碼程序
  1,135/1,135、desync 0。
- 結構化：If 1,093（Else 246）、Do While 2、For/Next 39、
  Select Case 28；保留 GoTo 561、If-GoTo 708、label 定義 1,864。
- call_far 2,586：import（RTC 名）1,842、native 744、
  stub 0、unresolved 0；method call 3,020；vtable IID
  身分 4,854。診斷：assembly_mismatches 923、
  stack_residuals 607（size model 填充規則未定案，明標
  不否決 restored，同解碼器口徑）。
- 簽名：argc 分布以 0 為主（事件程序），最高 5；
  簽名未解 28 支（dblock 7、pa16 21）。

與第三十二輪基線對照：程序 1,135、表單 72、控件 1,483、
事件槽位 794（推導命名 482／未知 312）、一般程序 341、
P-Code 462,160 bytes **全不退步**；opcode 命名 0 →
80,903/82,901，敘述未還原 → 嚴口徑 2,462/3,465，
listing 由 word hex 升級為逐 token 反組譯。

## 實作接線

- 新增 opcode 層（表、`_vb4_16_decode_proc`、
  `_vb4_16_render_proc`、`_vb4_16_structure`、
  `_vb4_16_reloc_chains`、`_vb4_16_build_ctx`、
  `_vb4_16_signature`、`_vb4_16_disasm_lines`、
  `_vb4_16_decode_all`、`vb4_16_opcode_name`、
  `vb4_16_form_bodies`、`vb4_16_form_pcode_listings`、
  `_vb4_16_source_safe_lines`、`_vb4_16_effective_tables`）。
- `_vb4_16_attach_procs` 尾端全程序解碼＋渲染＋量化：
  每支 proc 填 `signature`/token 統計/`basic_lines`/
  `disasm_lines`/`desync`；`vb4_16_stats` 填 `opcode_*`、
  敘述/結構化/call 統計與表來源。解碼失敗只記 error
  不拖垮分析。
- `_vb4_16_proc_body_lines(data, proc, ne=None, ctx=None,
  name=None)` 改回偽 Basic 本體（舊兩參數呼叫相容；
  無 ne 時 reloc 身分未解明標）。
- decompile：.frm 事件本體為偽 Basic；一般程序池
  `Sub Proc_<seg>_<off>(arg1, …)`＋本體＋簽名等級註解；
  `pcode_listing.txt` 逐 token 反組譯（token+operands
  依序即原 word 串流）；README 更新揭露。
- `format_report` 新增 Opcode token/Proven-oplen/敘述
  嚴口徑三行；`compile_mode_label`/`VB4_16BIT_MESSAGE`
  更新；GUI `gui_code_view_availability` VB4-16 pcode
  改可用，`show_object_code` 新增 VB4-16 vb/pcode 分支
  （表單事件偽 Basic／opcode 反組譯；非表單物件指向
  一般程序池產出）。

## 測試

- 新增 `tests/test_round33_b.py`：**71/71 PASS**
  （`VB6_TOOL=reports/round33_b_work/vb6_tool.py`）。
  覆蓋表本體、合成解碼、未知不猜、vb16_decoder 合約、
  6 支量化與 R32 基線不退步、全程序本體/反組譯/未知
  明標、source-safe 註解無 CJK、GUI/report/decompile
  出口。
- 回歸：`test_round31_d.py` 50/51、`test_round32_b.py`
  50/55；失敗全為本輪取代的舊斷言（pcode 檢視未解、
  listing 非反組譯、README/compile label「opcode 命名
  未解」、frm 結構註解），整合時需更新該 6 條斷言，
  其餘結構數字全過。Windows 真機 GUI 未測。

## 未解（明列，不假裝支援）

1. 未知 token 1,998 次／全域 176 種、推定語意 1,168 次：
   需更多 handler 證據或 GT 樣本；未知 oplen 為推定
   tiling，邊界可能錯位（已明標 inferred-oplen）。
2. 方法/成員/區域變數/全域真名未解，以
   vtable_/member_/local_/global_ 身分名呈現；事件名
   仍為 32 位槽位表推導，未知槽位 312 支不猜名。
3. 一般程序歸屬（表單私有/標準模組/類別方法同池）、
   程序名未解；簽名未解 28 支（desc[0]=6/10/14/18
   語意未定案）；Function 回傳型（endtok
   0x103F/0x104A/0x1032）程序不在既有列舉內（stub
   掃描只認末 word 0x1069），wrapper 程序未列舉，
   call_far 內部 target 因此只到 native 身分。
4. assembly_mismatches 923／stack_residuals 607：
   stack 尺寸模型填充規則未定案，敘述可能有
   `?stack`/flush 註解；restored 口徑不因此否決，
   讀者須知悉。
5. 屬性 thunk（82 支）目標語意、外部控件完整屬性、
   MDIForm、繁中樣本、Windows 真機 GUI 未測（同前輪）。
6. analyze 現在全程序解碼＋渲染並快取 basic/disasm
   行，開啟大樣本較 R32 慢、記憶體較高；若整合後
   GUI 體感不佳，可改惰性渲染（stats 需另算）。

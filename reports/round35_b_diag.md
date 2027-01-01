# 第三十五輪 B：VB4-16 真名/歸屬補深診斷

張書維指示「繼續下一輪」。工作副本在 `reports/round35_b_work/vb6_tool.py`
（102,115 行，基線 `work/vb6_tool.py` 101,890 行），patch 為
`reports/round35_b.patch`（430 行，已驗證套用到基線副本後逐位元相同，
工作副本 SHA-256 `c21f99ba…a619`）。`work/` 本體與 `original/` 未改。
樣本與 runtime 只靜態分析，絕不執行。無 VB4-16 原始碼 GT，不宣稱正確率。

## 結論

本輪最大發現：**此前列舉的 1,135 支程序全是 Sub**。Function 程序入口是
另一種 26-byte wrapper，此前完全未列舉。新增列舉 495 支 Function 程序後，
分母擴大，所有合併數字必須與舊語料分開看（見下表）。舊 1,135 支 Sub
語料逐程序對照（diag18）：token/敘述/restored/語意證實·推定·未知/
proven-oplen 全部不變，零退步；改變的只有 argc（41 支，含舊簽名未解
28 支全解）與事件命名/stack 註記/call 歸屬等本輪目標項。

## 量化（6 支真樣本：nettimer/dblock/rolodial/45s/pa16/codead16）

| 項目 | before（舊分母） | after 舊語料子集 | after 新增 wrapper | after 合併 |
|---|---|---|---|---|
| 程序 stubs | 1,135 | 1,135 | 495 | 1,630 |
| Function 程序 | 0（未列舉） | 0 | 495 | 495 |
| 一般程序 | 341 | 341 | 495 | 836 |
| P-Code bytes | 462,160 | 462,160 | 241,350 | 703,510 |
| opcode token | 82,463 | 82,463 | 48,757 | 131,220 |
| 命名 token | 82,460（99.996%） | 82,460 | 48,606 | 131,066（99.883%） |
| 語意證實 | 82,280 | 82,280 | 48,360 | 130,640 |
| 語意推定 | 180 | 180 | 246 | 426 |
| 未知 token | 3 次/3 種 | 3 | 151 | 154 次 |
| proven-oplen | 82,461 | 82,461 | 48,628 | 131,089 |
| 敘述（嚴口徑分母） | 3,465 | 3,465 | 2,099 | 5,564 |
| restored | 3,290（94.95%） | 3,290 | 1,858（88.52%） | 5,148（92.52%） |
| sub 敘述/restored | 11,368/11,139 | 同左 | 10,113/9,485 | 21,481/20,624 |
| desync 程序 | 0 | 0 | 0 | 0 |
| 事件槽位 | 794 | — | — | 794 |
| 事件命名 GT 推導 | 482 | — | — | 482 |
| 事件命名推定（新） | 0 | — | — | 246 |
| 事件槽位未知 | 312 | — | — | 66 |
| call_far stub | 0 | — | — | 2,016 |
| call_far native | 744 | — | — | 177 |
| call_far import/unresolved | 1,844/0 | — | — | 3,519/0 |
| 簽名未解 | 28 | 0 | 4 | 4 |
| stack_residuals | 690 | — | — | 343 |
| stack 丟棄呼叫結果（新計） | — | — | — | 530 |
| assembly_mismatches | 773 | — | — | 1,488 |
| 語意表/oplen 表 | 409/422 | — | — | 410/423 |

注意：未知 token 3→154、assembly_mismatches 773→1,488、restored 率
94.95%→92.52% 都是分母擴大（新列舉的 Function 語料本來就沒被量過），
不是退步；舊語料子集逐項不變（上表第 3 欄）。wrapper 語料未知 token
151 次主要種類：0x3A93、0x12FA、0x38A3、0x0006、0x397A 等，
無 handler 證據，不猜名（0x1012 已推定命名，見下）。

逐樣本 wrapper：nettimer 3、dblock 83、rolodial 0（全檔無 `59 5A`
入口形態，不虛構）、45s 16、pa16 309、codead16 84。候選 497 支中
2 支未通過驗證（末 word 0x0004 等），未列舉、列未解。

## 證據

### 1. Function wrapper 列舉（新）

入口形態（靜態掃描 497 候選）：
`59 5A 36 A1.... 05 00 00 50 68 <imm16> 52 51 B8 <desc_off> BA <desc_seg 重定位> EA <w> <w>`。
描述子佈局與 B9 stub 相同（ProcSize 在 +4、P-Code 在描述子之前、
desc word4=8），與 1,135 支已知 Sub 描述子零重疊，解碼 desync 0。
末 word 分布：0x104A（word 回傳）365、0x1032（dword）83、
`1012 0010` 48、0x0004 1。驗證條件：desc 重定位 type2、ProcSize
偶數 ≥4、desc w4=8、w0 偶數 4..80、末 word 為 exit 家族。
合併進 stub 表後 call_far 目標歸屬大幅改善：stub 0→2,016、
native 744→177（合併分母；舊語料的 native 多數正是這些 wrapper）。

### 2. 0x1012 = Variant Function exit（推定）

48 支 wrapper 以 `1012 0010` 結尾，運算元恆為 16（Variant 寬度）。
推定為 ExitProc Variant return，語意表/oplen 表各 +1（410/423），
信心標「推定」。其參數 frame 亦不同：param offset 全 ≥12、desc w0
多為 %4==2，推定回傳指標佔 offset 10 的 2 byte、參數自 12 起
（param_base=12、param_bytes=arg_bytes−2），48 支全數套用。

### 3. 簽名：desc[0] = 4 + arg_bytes；28 支未解全解（推定 argc）

已知事件對照證實 arg_bytes：無參數事件 w0=4、Unload/KeyPress
（1 參數）8、KeyDown/QueryUnload（2 參數）12、Mouse*（4 參數）20。
舊 28 支未解 w0 只有 6/10/14/18（arg_bytes 2/6/10/14，非 4 倍數，
舊式 argc=arg_bytes/4 失效）。其 local operand 落在參數區
[10, 10+arg_bytes) 的 offset 恰好鋪滿（間距 2/4/8/16），故
argc=len(offsets) 推定，28 支全解。另有 13 支舊程序 argc 因
2-byte 參數打包被舊式低估、tiling 更正（argc 改變共 41 支）。
argc 一律標推定（arg_bytes 本身證實）；渲染參數名改用實際
param_offsets。新增 wrapper 中 4 支（pa16）param offset 未鋪滿
（未引用參數缺席），誠實留簽名未解，不猜。

### 4. 事件槽位推定命名 +246，未知 312→66

GT 推導命名維持 482 不動；新增獨立推定表 `_VB4_16_EVENT_SLOTS_INFERRED`
（等級明標「推定（槽位序+desc[0] 參數位元組一致）」），證據為出現
次數、desc[0] 參數位元組、與已知 GT 槽位的序連續性：
Form QueryUnload 0x50（12 次，w0=12）、Form Activate 0x54（15）、
Image Click 0x2C（40）、CheckBox Click 0x2C（18）、
OptionButton Click 0x2C、ComboBox Change 0x2C（6）、
ListBox Click 0x2C/DblClick 0x30、PictureBox Click 0x30（12）、
Label Change 0x2C（2，證據弱）、Threed.SSCommand Click 0x4C（104）。
合計推定 246，未知剩 66。Mouse 家族槽位（SSCommand 0x5C/0x60/0x64
等，w0=20 只證四參數）Down/Move/Up 順序未證，不命名。

附帶修類別歸屬 bug：SSCommand 記錄 GUID 首 byte 0x42 與 CheckBox
GUID 家族撞名，99 支 Click 被誤標 CheckBox；設計器 ProgID 為外部
類別（含 `.`）時改以設計器為準。VB4-32 GT 樣本 milltime 原始碼有
Form_Activate 但 exe 較舊、無該 handler，故 Form Activate/QueryUnload
維持推定、不宣稱 GT 證實。

### 5. stack_residuals size model：丟棄呼叫結果分計

殘留多為敘述結束時 stack 上只剩 `*_result`（呼叫回傳值被敘述丟棄）。
BOS 時若 stack 全為 `_result`，改計 `stack_discarded_results`（530）
並註記「敘述結束丟棄呼叫結果」，混合/非 result 殘留仍計
stack_residuals（690→343，合併分母下仍下降）。此為 size model
推定，非 runtime 行為證實。assembly_mismatches 分類（target/taken
位元組：(8,4) 333、(2,4) 165、(4,0) 57 等）顯示字串/隱含參數
size 建模缺口，無安全通則修法，留未解。

## 未解（不猜）

- 方法/成員/變數真名：vtable IID 呼叫 5,592 次（合併）、method
  呼叫 3,160 次、late-bound dispatch 描述子，IID+offset 身分可列，
  真名無型別庫證據，不命名。`e98916xx-…` 為 VB intrinsic GUID
  家族僅止於此。
- 未知 token：舊 3 個（0004/FF4A/0006，皆在 0x1077 之後，疑
  0x1077 變體運算元，無證據不改 oplen）；wrapper 語料新增 151 次。
- 推定語意 426 次（合併）無 handler 證據，不升級。
- assembly_mismatches 1,488（合併）size model 未解，分類如上。
- 事件槽位未知 66：SSCommand Mouse 家族、ListBox 0x3C/0x40/0x44/
  0x50/0x58、PictureBox 0x40/0x60/0x64、外部控件（MSGrid.Grid、
  MSOutl.Outline、VBX.MhCardDeck 等）。
- 類別 prop-thunk 82 槽（0x1C/0x20/0x24 三槽，疑 Get/Let/Set）
  目標身分未證（far 目標字重複、疑 runtime 修補），只列舉不宣稱
  解析；`prop_thunk_targets` 目前等於列舉數，非已解析目標數。
  類別 stub referenced_by 已加 slot offset 歸屬。
- wrapper 候選 2 支未通過驗證；簽名未解 4 支（pa16 wrapper）。
- Windows 真機 GUI 未測。

## 測試

- 新測試 `tests/test_round35_b.py`：38 PASS / 0 FAIL
  （`VB6_TOOL=reports/round35_b_work/vb6_tool.py`）。
- 舊測試對工作副本：round32_b 27 PASS/28 FAIL、round33_b
  38 PASS/33 FAIL、round34_b 15 PASS/9 FAIL。逐項檢視 FAIL
  全屬分母擴大/命名層/表大小等預期過時斷言（stub 數、事件
  命名/未知、一般程序/P-Code bytes、handlers 總數、末 word
  全 0x1069、表 409/422、量化總量），無真退步；舊語料子集
  數字不變已由 diag18 逐程序對照證明。整合時依下節更新斷言。

## 整合時需更新的舊斷言（預期）

- 語意表 409→410、oplen 表 422→423（0x1012 推定新增）。
- stubs 1,135→1,630、一般程序 341→836、P-Code bytes/token/
  敘述總量改合併分母（或改斷言舊語料子集）。
- 事件 handlers 總數 = GT 482 + 推定 246，未知 312→66。
- 「每支程序末 word 0x1069」不再成立（Function exit 家族）。
- call_far native/stub 分布改變（744/0 → 177/2,016 合併）。
- 簽名 grade 文案改 arg_bytes 證實 + argc 推定；類別
  referenced_by 加 ` slot0x..` 後綴。

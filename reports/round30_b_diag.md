# 第三十輪 B 線診斷：VB4 32 位元 P-Code opcode 差異與反編譯

基線 `round30_baseline/vb6_tool.py`（90,252 行，SHA-256
`dbe8620875cfa5550e4c9d94bff8a057b16e9df6c805a831e82c9d794f394a24`），
只改副本 `reports/round30_b_work/vb6_tool.py`。樣本與
VB40032.DLL 只靜態分析、絕不執行、不載入；DLL 真檔不打包
（交付仍雙 DLL msvbvm50/60）。VB4 16 位元（VB40016/NE）不做、
排後續明標。樣本來源/大小/SHA-256 見 `samples/SAMPLES_R30B.md`。

## 1. VB40032 分派表（證實）

- PE：image base `0x0F720000`，`ENGINE` 區段 RVA 0x82000
  （vsize 0xB3B7）。VB5/6 的 `FF 24 85` 引用計數法在 VB4 失效
  （每位址只出現 1 次）；改以「指向 ENGINE 的連續 DWORD run」
  定位：全檔最長 run **1,034 項**，檔案偏移 0x959F4（.data），
  VA **`0x0F7B99F4`**，前後皆非 ENGINE 指標。
- 驗證：ENGINE 內 dispatch tail `FF 24 45 F4 99 7B 0F`
  （`jmp *0x0F7B99F4(,%eax,2)`）共 **449 處**引用此表 VA。
- **編碼差異（證實）**：VB4 opcode 是 **WORD**，串流存
  `index*2`（偶數）；handler 入口 ESI 指向運算元起點。
  無 lead byte 擴展，編號空間與 VB5 完全不同、不是 VB5 表子集，
  逐項對照須以語意/handler 行為對應，不可按編號對齊。
- 表項 1,034（index 0x000–0x409），唯一 handler 715 個。
  最常見 handler `0x0F7A21F5` 出現 **174 次**，判定 invalid 槽
  （該址為可呼叫的 SEH 安裝函式，非 dispatch tail，編譯器不
  發射指向它的 opcode）；index 0 即 invalid（VB5/6 opcode 0
  為 Bos，不同）。故 **有效 860 支、invalid 174 支**（分母
  1,034）。對照 VB5：表 1,332、有效 1,143、invalid 189；
  VB6 新增 20 支（UDT/Variant、VarLateMem 家族）在 VB4 無
  對應編號，屬 VB5/6 新增；VB4 專有為 word 編碼、invalid
  槽位置、inline UTF-16 字串（0x3AF）、opcode 編碼小整數
  （0x149–0x153 = LitSmallI2 0–10）等。
- `load_vb40032(path)` 實作上述定位與驗證（run 長度 1,034、
  tail 引用 ≥100、invalid 佔 174），`vb40032_handler_va` /
  `msvbvm_handler_va(..., "VB4")` 回 handler VA；未提供 DLL
  時用內建表並明標。

## 2. 運算元長度（證實/推導）

方法：基線 x86 解碼器對每支有效 handler 做 CFG 走訪
（狀態 VA+ESI delta，call 假設 ESI 保存——MSVC callee-saved，
明標假設；error stub 路徑修剪）。分母 860 支：

- 單一長度 799 支（operand 0:350、2:282、4:101、6:14、8:9、
  10:6，含 operand+var 37 支落穿路徑給出長度）。
- 特殊/變長逐支判讀 60 支：ExitProc 家族 operand 0
  （0x15E、0x1BC–0x1C5）、Branch 0x1F3/BranchF 0x1F4/
  Gosub 0x1FA/Return 0x1B9/Error 0x1B8、OnGosub/OnGoto
  0x385/0x386（總長 4+首 WORD 跳表位元組數）、FFree*
  0x3A2–0x3A4（總長 4+首 WORD）、inline 字串 0x3AF/0x3B6
  （總長 4+首 WORD）、LateMem 類 0x396–0x39D
  （總長 2+8/10+((首 WORD−6/8)&~3)）等。
- **未解 1 支：0x1B2**（jmp 至 .text helper，運算元長度無
  證據），不入表、反組譯明標 `Unk_`。入表 859 支。

## 3. 語意命名（推定明標）

326/860 支以 handler 行為與 msvbvm50 同語意 opcode 對照命名
（正規化 handler 指令序列比對 + 運算元長度相容過濾 + 高頻
opcode 人工判讀），用 VB5 同名使既有 decompiler 可運作；
型別寬度變體可能同名（如 ImpI4 兩支），屬推定。其餘
534 支名為 `VB4_XXXX` 明標未命名，不創造語意。無公開 VB4
專屬 opcode 表可參照（網路查證：公開表為 VB5/6；競品
VB4 decompiler 行銷宣稱未實測、不作證據）。

## 4. 程序 descriptor 與 P-Code 邊界（證實）

- Trampoline：`33 C9 BA <desc> A1 <bss> E9 rel32`（VB5/6 為
  `33 C0 BA <desc> 68 <engine> C3`，不同）；descriptor
  ProcSize WORD 在 **+0x04**（VB5/6 在 +0x08），P-Code 在
  descriptor 之前 ProcSize bytes，尾為 ExitProc（word 0x2BC）。
- `resolve_pcode_descriptor` / `extract_pcode_for_method` 已
  支援 VB4 trampoline 形狀判定，避免誤套 VB5/6 偏移。

## 5. 走訪量化 before/after（同程序邊界，實測）

| 樣本 | 程序 | VB4 表指令 | VB4 未知 | VB4 截斷 | 基線 VB5 表指令 | VB5 未知率 |
|---|---|---|---|---|---|---|
| 3DMAZE | 40 | 17,997 | 0 | 0 | 13,458 | 2,443/13,458 = 18.2% |
| CALENDAR | 44 | 6,085 | 0 | 0 | 4,185 | 595/4,185 = 14.2% |
| EzFTP | 30 | 1,548 | 0 | 0 | 1,500 | 307/1,500 = 20.5% |
| SUBMARINE | 26 | 6,427 | 0 | 0 | 5,429 | 1,146/5,429 = 21.1% |
| 合計 | 140 | 32,057 | 0（0%） | 0/140 | 24,572 | 4,491/24,572 = 18.3% |

VB4 表走訪 140/140 程序恰達 descriptor 邊界（指令總長 =
ProcSize），未知率 0、截斷率 0。基線 VB5 表（byte 解碼）對
VB4 串流失步，未知率 14.2–21.1% 且指令數不可比（失步後
計數無意義，僅作 before 對照）。

## 6. 反組譯與 decompile 能到哪（明標）

- `pcode_ops_for_runtime("VB4")` 回 859 支表；
  `disassemble_pcode(..., runtime="VB4")`（或目前 runtime
  為 VB4）走 word 解碼，奇數 word/超界/invalid 明標 `Unk_`。
- `detect_vb_runtime_version` 認 VB40032→`"VB4"`；
  `compile_mode_label` 明標「VB4 32 位元 P-Code（無
  native）」——VB4 全 P-Code、無 native 編譯（樣本與分派表
  證實）。
- decompile：已命名 opcode 產出敘述（樣本指令命名覆蓋
  3DMAZE 77.8%、CALENDAR 67.8%、EzFTP 76.9%、SUBMARINE
  81.8%，分母為各樣本指令數；覆蓋率≠正確率），未命名產出
  明標註解行。新增 LitSmallI2（0–10）與 LitStrInline
  （inline UTF-16 還原）敘述支援。四支樣本 decompile 共
  產出 12,154 行（6146/2838/818/2352），未逐行以 GT 原始碼
  核對正確率，明標未驗證。

## 7. 計數（誠實分開）

- 實質修正：VB4 分派表定位、859 支 opcode 表（運算元長度）、
  word 反組譯、descriptor 邊界、runtime 偵測/標籤、decompile
  兩類敘述——皆有上述證據。
- 驗證：140 程序走訪恰達邊界、未知/截斷 0；test_round30_b
  13 項全過；VB5/VB6 回歸 test_round3_pcode 18 項、
  test_round6 全過（副本實跑）。
- 部分：語意命名 326/860（推定）；decompile 敘述覆蓋
  67.8–81.8%（正確率未以 GT 核對）。
- 跳過/未解：0x1B2 運算元長度；534 支未命名；VB4 16 位元
  （VB40016/NE）排後續；VB40032.DLL 本體版本未提取證實；
  EzFTP 下載來源未紀錄；Windows 真機 GUI 未測。

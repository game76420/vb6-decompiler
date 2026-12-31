# 第二十七輪 B 線診斷：EVEX 模擬 + C++ 例外還原

接手完成（前代理因系統重啟中斷）。基線
`round27_baseline/vb6_tool.py` 80,705 行 →
`reports/round27_b_work/vb6_tool.py` 82,805 行（+2,100）。
patch：`reports/round27_b.patch`（2,344 行，+2,124/-24，
SHA-256 3180079a…0d5；已驗證對基線 `patch -p1` 套用後
與 B 線副本逐位元相同）。主體 `work/vb6_tool.py` 未動，
待整合者套 patch。樣本只靜態分析，絕不執行；外部呼叫全 stub。

## 盤點（已完成不重做）

- EVEX 解碼：P0–P3 完整欄位（mm/pp/W、vvvv+V' 與
  R/X/B/R' 五位元暫存器編號、LL 向量寬、b broadcast、
  aaa writemask、z zeroing、disp8*N 縮放），取代基線
  「僅解長度不模擬」分支；子集外 `sim_supported=False` 明標。
- EVEX 模擬子集（`_r27b_exec_evex` 等）：zmm0–31 +
  k0–7 mask 暫存器、merge/zeroing 遮罩語意、vmovaps/upd/
  dqa/dqu、浮點 add/sub/mul/div/min/max/sqrt 與 logic、
  整數 add/sub/mul/min/max/and/or/xor/abs、vcmp/vpcmp
  寫 k、vptestnm/m、vblendm、broadcast、permute/valign/
  insert/extract、shift（imm/variable）、vpternlog、FMA、
  cvt 子集、vpopcnt/vplzcnt、scalef/getexp/rndscale；
  k 指令（kmov/kand/kor/kxor/knot/kortest/kshift，VEX 編碼）
  一併解碼模擬；VEX/legacy SSE 與 zmm 上半部同步語意、
  CPUID/XGETBV 特性位元（測試覆蓋）。
- C++ EH（`analyze_cpp_eh` / `format_cpp_eh`）：
  x86 FuncInfo（magic 0x19930520/21/22 驗證、unwind map、
  try block map、catch HandlerType、TypeDescriptor 型別名
  基本 demangle、handler stub 掃描、假 magic 拒絕）；
  x64 走 .pdata handler 分類（jmp IAT thunk 辨識
  __CxxFrameHandler4 → FuncInfo4 部分解析、
  __CxxFrameHandler3 → FuncInfo RVA 解析、
  __C_specific_handler → scope table __except/__finally、
  GS handler 本體 pattern 推定明標、身分不明以 FuncInfo
  magic 為證據試解析 `cxx_eh3_magic`）。
- CLI：`--cpp-eh-info`、`--cpp-eh-json FILE`（含 --help）。

## 量化（quantify_r27b.py 重跑完成，log/json 在 round27_b_work/）

口徑：python-3.12.10-embed-amd64.zip 全部 31 支 PE
（.dll/.pyd/.exe）可執行區段線性循序解碼，含資料/填充
誤判，未知率為上限估計，非逐函式反組譯正確率。

- 總計 3,191,706 指令：unknown 15,312（0.48%）、
  sim_unsupported 17,773、VEX 15,516（支援 15,013）、
  EVEX 323（支援 27、未支援 296）、k 指令 5。
  EVEX 絕大多數來自 libcrypto-3.dll（303，其中支援 21）：
  線性掃描含資料誤判與 AVX-512 專用路徑，支援率
  27/323 不得解讀為真函式內 EVEX 覆蓋率，明標。
- 代表樣本基線對照（同口徑）：python312.dll 705,196
  指令 unknown 532 不變；基線誤判 VEX 16（未支援 8）
  → B 線 VEX 15（未支援 7）+ EVEX 1（未支援，明標），
  即原 EVEX 前綴誤判已正確歸類。vcruntime140.dll
  23,720 指令 VEX 241 全支援、與基線相同；_wmi.pyd 相同。
- C++ EH（同批 31 支）：.pdata 38,309 筆、含 handler
  1,557；分類 seh_c_specific 122、gs_handler 635、
  cxx_eh4 4（皆 _wmi.pyd，FuncInfo4 解析 4 筆）、
  unknown 796（多為 libcrypto-3.dll 706、libssl-3.dll 69，
  handler 身分未辨識，明標）；scope table 122 張共
  230 筆；x64 classic FuncInfo 0 筆（此批無 Handler3 真樣本）。
- x86 真樣本：ST6UNST.EXE magic 候選 14、驗證通過 7
  （try/catch 0）、handler stub 7；r20_tw_extracut.exe
  外層候選 71 全拒絕（加殼/資料誤判，誠實拒絕不硬湊）；
  其內嵌 PE 切片 @0x1233b0 候選 70、通過 11、
  try block 6、catch 6、catch 型別 prog_event、
  handler stub 11。

## 測試

- `tests/test_round27_b.py` 15 項全過（82.1s，
  log `round27_b_work/test_round27_b.log`）：EVEX 解碼
  欄位/高暫存器/mask/broadcast/disp8*N、未支援明標、
  32 位元邊界；模擬 load/add/xor、mask merge/zero、
  broadcast/scalar、整數/shift/FMA/cmp 寫 k、blendm/
  cvt/permq/masked store、VEX/legacy zmm 同步、k 指令、
  CPUID/XGETBV；C++ EH x86 FuncInfo try/catch、
  x64 EH4+scope+FuncInfo、demangle、CLI --cpp-eh-info/--help。
  整合前以 `VB6_TOOL=reports/round27_b_work/vb6_tool.py`
  指定副本；整合後預設載入 `work/vb6_tool.py` 直接可跑。
- 接手時 1 FAIL 根因：測試 fixture `make_pe64_cpp_eh`
  版面不一致（4 個 section header 蓋到 .text raw、
  FuncInfo RVA0x5000/0x5100 超出 .xdata raw 範圍），
  非工具邏輯錯誤（真樣本量化 handler 分類正常）。
  已重寫 fixture 為 RVA→raw 一致版面（.text 0x1000→0x400、
  .rdata 0x2000→0x800、.pdata 0x3000→0xC00、
  .xdata 0x4000→0x1000、FuncInfo4 RVA0x4800、
  FuncInfo RVA0x4900），未改工具本體，修後 15/15。

## 未解（明標）

- EVEX 子集外指令僅解欄位/長度、`sim_supported=False`；
  LL=11 rounding/SAE 與 b=1 暫存器來源 rounding 未模擬；
  rsqrt14/rcp14 以 double 精確值近似（真機為近似指令，
  差異明標）。真 AVX-512 函式樣本未驗證（量化 EVEX
  多為線性掃描誤判/專用路徑）。
- FuncInfo4 壓縮 map（unwind/try/IP-to-state）未還原，
  只回報 header、disp 候選與原始位元組（partial=True）；
  header 位元語意未還原。
- FuncInfo magic 0x19930521/22 尾欄（pESTypeList/EHFlags）
  佈局推定，無真樣本驗證；x64 Handler3 無真樣本
  （僅合成 fixture + magic 證據路徑）。
- handler unknown 796 筆身分未辨識（libcrypto/libssl
  內部 handler）；GS handler 本體 pattern 為推定。
- 不執行 handler、不做真 unwind；Windows 真機未測。

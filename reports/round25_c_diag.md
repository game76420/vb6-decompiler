# VB6 反編譯器第二十五輪 C 線：Native/x64 模擬補深

日期：2026-12-31。基線 `round24_baseline/vb6_tool.py`（69,051 行，
SHA-256 fe5fb9d4…e8d75，與 work/ 相同）。本線只在
`reports/round25_c_work/vb6_tool.py` 副本開發（72,514 行，
SHA-256 94d4510f…4729，diff +3,535/−72 行含 patch 標頭計數），
未改 work/ 本體。產出：`reports/round25_c.patch`（175,845 B，
已驗證可套用到基線副本、套用後雜湊與副本一致、py_compile
通過）、`reports/round25_c_work/test_round25_c.py`（新增測試
22 項全過）、`reports/round25_c_work/quantify_r25c.py` +
`quantify_r25c.log`（真樣本量化）、本 diag。開發輔助檔同在
round25_c_work/：`apply_r25c.py`（套用腳本）、
`r25c_sse_decode.inc`、`r25c_block.py`、`samples_dl/`（真樣本）。
樣本只靜態分析/模擬，絕不執行樣本真碼；模擬器為自有實作，
外部呼叫全 stub。

## 做了什麼

### 1) Native Tracing 補深：MMX / FPU 補齊 / SSE 基礎（子集明標）

- 解碼器 `_r24b_decode` 擴充：追蹤 66/F2/F3 前綴（SSE 語意，
  非 rep）、MMX/SSE operand 型別 `("mm",idx,64)` /
  `("xmm",idx,128)`、未知/未模擬分開標記
  （`unknown` vs `sim_supported=False`，後者長度正確不 desync）。
- MMX：整數向量全組模擬（punpck/pack/pcmpgt/pcmpeq/padd/psub
  含飽和、pmullw/pmulhw/pmulhuw/pmuludq/pmaddwd/psadbw/
  pavgb/pavgw/pmin/pmax、psll/psrl/psra imm 與暫存器計數、
  pand/pandn/por/pxor、movq/movd、pinsrw/pextrw、pmovmskb、
  maskmovq、emms/femms）。mm 暫存器與 x87 堆疊分離保存
  （真機 mm 為 x87 低 64 位元別名，emms 後標籤差異未模擬，
  近似明標）。
- SSE/SSE2 基礎：浮點 ps/pd/ss/sd（add/sub/mul/div/min/max/
  sqrt/rsqrt/rcp、and/andn/or/xor、cmp imm 謂詞、comiss/
  ucomiss/comisd/ucomisd 旗標、movups/pd/ss/sd、movaps/pd、
  movl/hps/pd、unpckl/h、shufps/pd、movmskps/pd、cvt 全組
  含 cvtpi2ps/cvtps2pi/cvtsi2ss/cvtss2si 等）、整數向量
  （movdqa/movdqu、pshufd/hw/lw、punpckqdq、movntps/pd/q/dq、
  maskmovdqu）。SSE3/SSE4.1 常用（hadd/hsub/addsub、
  movsldup/movshdup/movddup、lddqu、blendps/pd、pblendw、
  palignr、roundps/pd/ss/sd、pinsrb/d/q、pextrb/d/q、
  extractps、insertps、dpps/dppd、pmovsx/zx 全組、pcmpgtq、
  pmulld、phminposuw）；SSSE3 常用（pshufb、phadd/phsub
  含飽和、pmaddubsw、psign、pmulhrsw）。子集外明標：
  AES/PCLMULQDQ/PCMPISTRI/MPSADBW/3DNow 僅解碼不模擬；
  AVX/VEX/EVEX 僅解長度不模擬（vzeroupper 無 ModRM 已處理）。
- FPU 補齊：真名解碼（原 `fpu_d9_5` 改 `fsqrt` 等，
  `fpu_op` 欄位保留分派）；常數 fldl2t/fldl2e/fldlg2/fldln2；
  超越函數 f2xm1/fyl2x/fptan（push 1.0）/fpatan/fxtract/
  fprem/fprem1/fyl2xp1/fsqrt/fsincos/frndint/fscale/fsin/fcos
  （Python double 近似，80-bit 精度差異明標）；fcmovb/e/be/u
  與 fcmovnb/ne/nbe/nu；fxam 分類；fist 依預設最近偶數捨入
  （原截斷已修正）、fisttp m16/m32/m64 截斷；fbld/fbstp
  packed BCD；fldenv/fnstenv/frstor/fnsave 近似（僅 CW/SW，
  堆疊未還原明標）；fldcw/fnstcw 存取控制字；ffreep。
  fdecstp/fincstp 數值不變近似（堆疊指標旋轉未建模）。
- 共用非控制流執行 `_r25c_exec_common`（x86-32/x64 共用）：
  新增 movsxd、bswap、cmpxchg、xadd、bsf/bsr/tzcnt/lzcnt/
  popcnt、shld/shrd、crc32、movbe、cmpxchg8b、rdrand/rdseed
  （確定性模擬值明標）、ldmxcsr/stmxcsr、fxsave/fxrstor/
  xsave/xrstor 近似、pause/lfence/mfence/sfence/clflush/
  prefetch/endbr64/32、cpuid/rdtsc/rdtscp/xgetbv 模擬值
  （CPUID 宣稱 SSE4.2/POPCNT、不宣稱 AVX，避免誤導至
  VEX 路徑，明標）；rcl/rcr 改含 CF 環正確旋轉（原簡化）；
  mul/div 補 16/64 位元與商溢位 fault；bt 記憶體位元基底；
  imm32 符號擴展（REX.W）、push imm 符號擴展、ah/ch/dh/bh
  與 spl/bpl/sil/dil 區分編碼（operand idx>=16）。
- 結果 dict 新增 `mm_regs/xmm_regs/mxcsr/mode64`，文字輸出
  非零時列出 xmm/mm。

### 2) x64 模擬基礎（REX/r8-r15/RIP 相對執行子集）

- `_R25CX64Sim`：16 個 64 位元暫存器（32 位元寫入零擴展、
  16/8 位元保留高位、ah 高位元組）、旗標、合成堆疊
  （rsp=0x7FFFFFFDE000、哨兵回傳、Win64 參數
  rcx/rdx/r8/r9 + 堆疊 [rsp+0x28..] 推定）、稀疏寫入覆寫層
  + 影像區段底圖、RIP 相對定址、fs/gs 基底以 0 計明標
  （gs=TEB 未建模）。
- 執行子集：整數/控制流（call/jmp/jcc/loop/jrcxz/ret，
  內部跟隨、IAT/影像外全 stub 回傳 rax 模擬值、thunk
  jmp stub 後 ret、斷點/步數上限/呼叫深度保護）、字串指令
  （rcx 計數）、FPU/MMX/SSE 與 x86-32 共用執行函式。
  syscall/int3/ud2/hlt/in/out 停止明標。
- API：`trace_x64_bytes`、`trace_x64_for_pe_data`
  （VA/RVA/入口、PE32 明標拒絕）、`format_x64_trace`。
- CLI 真接線：`--x64-trace [VA]`、`--x64-trace-steps`，
  stub/斷點/參數沿用 `--native-trace-stub/-break/-args`
  （參數前 4 個 rcx/rdx/r8/r9）；`--native-trace` 對 PE32+
  仍明標拒絕並指向 `--x64-trace`。
- GUI 真接線：Tracing 分頁模式新增「Native x64」（程序欄
  填 VA/RVA、空白=入口，stub 欄沿用 Native 格式），逐步
  紀錄以 rax/rsp/r8/r9 渲染進同一 Treeview；順修既有
  Native 模式 `trace_run/trace_step_once` 對 dict 結果取
  `.steps` 的 bug。GUI 僅 Xvfb 啟動煙霧（python.exe 與
  b_Othello.exe 皆進入 mainloop 無 traceback），Native x64
  模式未做點擊自動化、Windows 真機未測，明標。

### 3) 真 x64 原生樣本驗證（公開樣本，只靜態分析）

來源：python.org 官方 Python 3.12.10 embed amd64
`https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip`
（11,133,606 B，SHA-256 4acbed6d…a3c3），解出
`python.exe`（104,952 B，SHA-256 4d6f5f81…859a）與
`python312.dll`（6,945,272 B，SHA-256 9a0e3435…2120），
存 `round25_c_work/samples_dl/`，絕不執行。
量化口徑分開揭露（`quantify_r25c.log`）：

- 線性掃描 .text（指令邊界假設線性連續，含 int3 填充與
  跳表資料，高估未知率，不作覆蓋率宣稱）：
  - python.exe：1,255 條，未知 0（0.00%），已解碼未模擬 0，
    向量 3 條。基線（round24 解碼器）同口徑 1,276 條、
    未知 16（1.25%）。
  - python312.dll：705,196 條，未知 532（0.08%），已解碼
    未模擬 18（vex 15、sse_0f38 2、evex 1），向量 9,460 條
    （movups 2,336、movaps 2,214、movsd 1,200、xorps 600、
    movdqa 557、movdqu 448、ucomisd 288、movq 285…）。
    基線同口徑 726,285 條、未知 20,594（2.84%）。
    殘餘未知首 byte 以 0x44（REX.R 後接未涵蓋 opcode）、
    0x06/0x07（64 位元無效，多為跳表資料）為主。
- 入口模擬（已執行口徑，未支援停止計 1）：
  - python.exe 入口 0x1400012a0：2,000 步 step_limit
    （相異 VA 261、stub 62、未支援 0、未映射讀 516）；
    20,000 步仍 step_limit（stub 615、未支援 0）。迴圈源於
    stub 回傳 0（__p___argc/Py_Main 等被反覆呼叫，推定），
    非未支援指令所致。CRT security cookie、CPUID/XGETBV
    偵測路徑皆已模擬通過。
  - python312.dll 入口（DllMain）：41 步 returned，
    stub 0、未支援 0、未映射讀 4。

## 驗證

- 新增測試 22 項全過（`round25_c_work/test_round25_c.py`，
  約 55 秒）：MMX paddb/packuswb/punpck/shift/psadbw、
  SSE addps/movmskps、SSE2 paddd/pshufd、scalar ss/sd 轉換、
  comiss 旗標、SSSE3 pshufb、SSE4 pmovzxbw、AES 未模擬明標、
  FPU 常數/fsqrt/frndint、fptan/fsin、fist 捨入 vs fisttp
  截斷、fcmov、BCD、x64 REX/r8/r15/零擴展、RIP 相對、
  imm64、內部 call、IAT stub、movsxd、x64 SSE、syscall/
  VEX 未支援、ah/spl 部分暫存器、合成 PE32+ 入口 stub、
  CLI --x64-trace 與 native-trace 拒絕、解碼名稱回歸。
- 回歸：`tests/test_round24_b.py` 對本副本 24 項中 23 過，
  1 項預期差異：`test_unknown_and_fpu_unsupported` 原斷言
  fptan 未支援，現已模擬（returned）。整合時須更新該斷言
  （改測真正未支援者如 AES 或 syscall），明標不掩蓋。
- CLI 真樣本：`--x64-trace --x64-trace-steps 30` 對
  python.exe 輸出正常（stub 名稱、RIP 相對 IAT、暫存器）。

## 未解 / 誠實邊界

- 模擬結果是推定：初始暫存器/物件指標為 0、未映射讀回 0、
  stub 回傳預設 0、CPUID/RDTSC/RDRAND 為模擬值；分支走向
  可能與真實執行不同（python.exe 入口 step_limit 即源於此），
  不宣稱等同真跑。Win64 參數預覽為推定，非證實 argc。
- 未模擬：AVX/VEX/EVEX（僅解長度）、AES/PCLMULQDQ/
  PCMPISTRI/MPSADBW/3DNow（僅解碼）、cmpxchg16b、SEH 例外
  流程、gs:TEB、fxsave/xsave 完整狀態、x87 堆疊標籤與
  mm 別名關係、FPU 80-bit 精度（double 近似）、MXCSR
  捨入/例外遮罩對運算的影響、denormal/NaN payload 細節。
- 線性掃描未知率含資料誤判，不作覆蓋率宣稱；已執行口徑
  未支援 0 不含未走到的分支。python312.dll 向量指令
  9,460 條為線性口徑計數，非逐條執行驗證。
- GUI Native x64 未做點擊自動化、Windows 真機未測；
  capstone 路徑仍未實測（本機無 capstone，內建子集為
  實測路徑）。真樣本僅 Python 官方 embed 一組，未測其他
  編譯器（MSVC 以外）產出的 x64 程式。
- 整合注意：解碼器前綴追蹤、FPU 真名（mnemonic 變更，
  `fpu_op` 新欄位）、operand 高位元組編碼 idx>=16、
  stub 回傳改 64 位元遮罩，皆為跨線共用面；其他線若依賴
  `fpu_xx_y` mnemonic 或 byte operand idx 4-7 語意需同步。
  block 插入 def main 前（約 2,200 行）+ 解碼器內嵌
  MMX/SSE 表（約 950 行），與其他線 patch 同改解碼器/
  CLI 參數區/GUI Tracing 頁需人工合併該三處。

# 第三十二輪 A 線診斷：VB4-32 opcode 推定 195 支逐支 GT/handler 核對

日期：2026-12-31
基線：`round32_baseline/vb6_tool.py`（94,985 行，SHA-256
`75b0046d1585710e0a66ae6a76c3016b9893685ebb9935a43550b696ef49f1a8`）
副本：`reports/round32_a_work/vb6_tool.py`（未修改 `work/vb6_tool.py`）
Patch：`reports/round32_a.patch`
測試：`tests/test_round32_a.py`（7/7 PASS）

VB40032.DLL（`samples/r30b_dl/3dmaze/VB40032.DLL`，722,192 B，
SHA-256 `07c89d29…b8a`，見 SAMPLES_R30B.md）、msvbvm50.dll 與
所有樣本 exe/dll 均只做靜態分析，未執行、未載入。

## 結論

| 項目 | 基線 | 本輪 | 變化 |
|---|---:|---:|---:|
| VB4 有效 opcode | 860 | 860 | — |
| 已命名 | 856 | 856 | 名稱/運算元長度零更動 |
| 證實 | 661 | **851** | **+190** |
| 推定 | 195 | **5** | -190 |
| 未命名 | 4 | 4 | 0x0E3/0x2EF/0x3F9/0x406 不變 |

推定 195 支逐支核對：190 支升級證實，5 支維持推定明標
（0x3F3 CExtInstUnk、0x3FA GetRecOwn3、0x3FB GetRecOwn4、
0x3FC PutRecOwn3、0x3FD PutRecOwn4）。本輪不改任何名稱與
運算元長度，只改證據分級與註解；逐支證據碼見文末核對表。

同 handler 同名變體（如 MemLdR4 四槽、ImpAdLdStr 四槽、
DivR8 兩槽、ImpAdCallI4 四槽）證實至操作/家族層級，槽位
區別靠家族格位——與既有證實重複名（AddR4 兩槽等）慣例
相同，明標不宣稱槽位語意逐一區分。

## 方法（四條獨立證據線）

### 1. 正規化 handler 簽名 + 鄰居負對照（H1/H2）

第三十一輪 sim 的低分多因正規化不足，本輪改進：

- CFG walk 修 1–3 byte padding gap 中斷（VB4 handler
  `orw $1,global` 後 1 byte gap 曾使 ThisVCallHresult/
  ThisVCallHidden/OnErrorGoto/Resume 等 walk 只剩 1 token；
  推定中 9 支受影響，證實中 23 支）。
- 正規化：dispatch tail 與 next-opcode fetch 移除、ADV
  （esi 推進）金額抽出另驗、frame offset（-0xNN(%ebp)）
  統一、esi operand disp 統一、絕對目標以映射（見下）
  解析；另算暫存器正規化版 sim2n（FnLenVar/FDupVar 等
  暫存器配置不同者），取 sim_best=max(sim2,sim2n)。
- 鄰居負對照：與對齊序列 ±1..3 的 VB5 handler 比 sim，
  margin=sim_best−鄰居最高。margin=0 多為同 handler
  同名兄弟（預期），margin<0 需其他證據才升級。

分布：推定 sim_best ≥0.9 有 30 支、0.8–0.9 有 20 支、
0.7–0.8 有 20 支（第三十一輪舊 sim ≥0.7 者為 0 支，
因推定定義即舊 sim<0.7 或長度不同）。驗證：既有證實
654 支（對齊表內）以同一 H/G/O 規則（margin 缺值以 0
計、低估）548 支通過，其餘證實靠原 handler/GT 證據；
推定鄰居 sim ≥0.8 者 36 支（多為同名兄弟與同家族），
故 H1 單獨不看 margin 時僅用於 sim_best≥0.8 且另有
家族/出現佐證者，逐支碼見核對表。

### 2. Helper 目標映射（T）

以證實 654 對的 handler 絕對目標（call/jmp/lea/mov imm）
位置對應投票，學 VB4→VB5 helper 映射 111 條（投票
284 個 VB4 目標，入選門檻 ≥2 票且純度 ≥0.8；典型
10/10、14/14）。推定中 9 支目標序列經映射與 VB5
對應 handler 完全相同（tg_match，多為 ImpAdSt 家族），
54 支部分命中（tg_partial，如 VarMove/VarCopy helper）。
映射只用證實對學習，不用推定對，避免循環論證。

附帶查證：VB40032 與 msvbvm50 匯出表皆 1,911 項、
base 100，共同命名 219 支中 216 支 EAT index 相同
（例外 VBDllGetClassObject/VBDllUnRegisterServer 互換、
EbResetProjectNormal 移位），序號對應成立；但 handler
call 目標多為內部 helper 而非 EAT 入口，故以映射為主、
匯出名（__vbaGet3 等）為 helper 身分參照。

### 3. GT/真樣本出現與邊界走訪（G/O）

VB4-32 真樣本 22 支（GT 附原始碼 11 支、無 GT 11 支），
trampoline 掃描 + descriptor ProcSize 取 P-Code，只計
邊界 exact 且未知 opcode 0 的程序：

| 集合 | 樣本 | 程序 | exact | 指令 |
|---|---:|---:|---:|---:|
| GT | 11 | 1,080 | 1,073 | 112,493 |
| 無 GT | 11 | 1,136 | 1,134 | 113,754 |

GT 樣本：3dmaze、ezftp、easyc、milltime、dswin、
easyc_small、h5e2、planman、sd、bitvectr、atomic。
dswin 7 支程序非 exact（未知 267）與 copycode 2 支
（未知 14）明標排除於計數，不猜其內容；其餘 20 支
全 exact。推定 195 支中 105 支在樣本出現（GT 出現
80 支），出現且 exact 走訪即運算元長度證據；90 支
未出現者以 handler ADV（esi 推進金額＝size，或分段
ADV 和＝size，或尾端 ADV）驗長度，195 支長度證據
全覆蓋（出現走訪 105、ADV 66、ADV 分段和 15、
尾端 ADV 1、變長基底 ADV 8）。變長 8 支為
LateMem/LateId Named 家族（0x396–0x39D），未在樣本
出現，長度公式基底（ADV 8/10）與 handler 相符，
但公式全形未經出現驗證，明標。

出現本身只證長度不證名稱，故 G/O 規則要求同時
sim_best≥0.5 且 margin>0（O 另要求 margin>0.1）。

### 4. 家族格位 + handler 特徵（F1–F9）

其餘靠逐家族判讀 handler 直接特徵（與 VB5 對應
handler 逐指令對照）：

- **F1 比較 Var/TextVar/Between（14 支）**：ecx/ebx
  imm 0=binary、1=text 與 VB5 相同；lea ebx 比較表
  指標依運算子遞增（Eq 0x…d6f、Ne d70、Le d72…，
  VB5 表 0x741bed60 起同序）；共用 VarCompare call；
  格位在每組比較的 Var/TextVar 槽（Str/TextStr 已證實
  為錨）。
- **F2 DivR8/DivVar（3 支）**：0x0AB/0x0AC 同 handler
  `fdivrp`（VB5 對應 handler 為間接 jmp 指標表，舊 sim
  =0 的原因）；MulR4 已證實兄弟同為 `fmulp` 形；GT
  出現 48/129 次。DivVar sim 0.737。
- **F3 CDbl/CSng/CDateR8（9 支）**：FPU 序列與 VB5
  逐指令相同（fstpl/fldl=R8、fstps/flds=R4、fildll+
  fdivs=Cy、fcoml 邊界=CDateR8），VB4 多 fnstsw
  溢位檢查段為舊 sim 低因。
- **F4 Get/PutRec/Owner（8 支，0x166–0x16D）**：lea
  helper 本體與 VB5 __vbaGet3/Put3/GetOwner3 等比對，
  GetRec3/GetRecOwner3 本體 sim=1.0（9 token 全同），
  其餘常數參數（Get push 1、Put push 0）與 ret 參數
  數（0xc=3 參、0x10=4 參）直接區分 3/4 與 Get/Put。
- **F5 St 格位 VarAd/Unk（12 支）**：Ary1StVarg/
  IStDarg/IWMemStDarg 的 VarAd/VarAdFunc/VarUnk/
  VarUnkFunc 欄，helper 本體 sim 0.68–0.85、tg_partial，
  同欄其他列（FSt/ImpAdSt 等）已證實為錨。
- **F6 ImpAdLd/St 格位（0x290–0x2B1 推定全數）**：
  載入/儲存寬度與 VB5 逐指令相同（movzbl=UI1、
  push 4(%eax)+push (%eax)=Cy、flds/fldl=FPR、
  pop (%eax)+pop 4(%eax)=R8 等），差異僅定址
  （VB4 dword offset+base、ADV6；VB5 word index
  查 import 表、size4），運算元多一 WORD 為編碼差，
  非名稱疑義。
- **F7 ImpAdCall（0x310–0x31D、0x33F）**：VB4
  `call *(%esi)` 後回傳處理逐型別可辨——UI1 xor ah、
  I4 push eax、R4 fstps、R8 fstpl、Cy push edx/eax、
  FPR4 留 FPU 堆疊無 push、Hresult js 錯誤檢查；
  GT Declare As Long 大量出現（ImpAdCallI4 GT 907 次、
  FPR4 GT 2,687 次）與回傳型別相符。
- **F8 ThisVCallHidden（3 支）**：同 handler，gap 修復
  後 sim 0.706，ThisVCall 家族格位（UI1/I2/R4/R8/Cy
  已證實）。
- **F9 逐支判讀（22 支）**，代表：
  - Stop（0x1B2）：GT 出現 5 次，GT 原始碼有 Stop
    陳述（dswin LOGENTRY.FRM、planman Genlib.bas/
    mnSwitch.frm、sd XPRTDEST.FRM），size2 經 exact
    走訪證實，第三十一輪 size 推定解除。
  - LitVarStrInline（0x3B6）：GT 出現 2,159 次，handler
    設 Variant vt=8、inline UTF-16 字串可讀，變長
    公式經 exact 走訪證實。
  - BranchT：jne 與已證實 BranchF 的 je 僅條件相反，
    其餘逐指令相同；GT 出現 49 次。
  - LineInputVar：vt=8 檢查/轉換後 call 與已證實
    LineInputStr 相同 helper（0xf78eea0）。
  - FreeVarNoPop：helper 位元組靜態解碼 push esi/
    mov 8(esp),esi/mov (esi),cx/test 0x40,ch，與 VB5
    對應 helper 同形（objdump 線性反組譯在 ENGINE
    跳表資料處失步，逐位元組判讀）。
  - StAryMove/Copy（0x3F1/0x3F2）：helper 分別為
    move（清來源）與 copy（vt=8 檢查後 call move
    helper），與已證實 0x401/0x402 同名對照。
  - VerifyVarObj/PVarObj：cmp 9/0xd、and 0xbf 常數
    與 VB5 相同，P 版多一層 deref。
  - Redim/RedimPreserve：lea ecx helper 不同
    （0xf795f29/0xf79607a，VB5 亦兩支不同 helper），
    參數 push 序列相同；GT Redim 出現 15 次。
  - 其餘 LdPrUnkVar（cmp 9/0xd）、Close、CVarRef、
    ExitForAryVar、EraseDestruct、ForEachCollObj、
    LateMemNamedStAd、FStVarNoPop/MemStVarCopy/
    WMemStVar(Copy) 皆 handler 前綴/常數/helper 與
    VB5 對應逐項相符，sim/margin/出現見核對表。

## 維持推定 5 支（不灌分）

- **0x3F3 CExtInstUnk**：VB4 handler 僅 call helper
  （push 0、push 兩參、ret 8），VB5 對應 handler 為
  純 dispatch（無操作），無出現、sim 0.667 但鄰居
  更高，名稱語意無直接證據。
- **0x3FA–0x3FD Get/PutRecOwn3/4**：VB4 handler call
  完整實作 helper（非 F4 的薄 wrapper），與 VB5
  __vbaGetOwner3 等薄 wrapper 本體 sim 僅 0.03–0.29；
  PutRecOwn GT 出現 13/18 次只證長度。格位與名稱
  合理但無直接 handler 證據，維持推定。

## 未解

- 未命名 4 支（0x0E3/0x2EF/0x3F9/0x406）不變。
- 推定 5 支如上；LateMem/LateId Named 變長公式未經
  樣本出現驗證（名稱已證實，長度公式明標）。
- dswin 7 支、copycode 2 支程序非 exact 走訪原因
  未查（不影響本輪計數，排除明標）。
- Windows 真機 GUI 未測；VB4-16 不在本線範圍。

## 測試

- 新測試 `tests/test_round32_a.py`：**7/7 PASS**（計數
  851/5/4、推定剩餘清單、代表性升級、名稱/長度零
  更動、GT 樣本 exact 走訪、分析訊息計數、VB5/VB6
  回歸）。
- 既有測試中斷言舊計數者（test_round31_a 的 661/195、
  Stop 推定等）整合時需更新；本線未改既有測試。

## 逐支核對表（推定 195 支）

欄位：sim_best＝正規化 handler 簽名相似度（max(sim2,
sim2n)）；margin＝sim_best−鄰居最高 sim；GT/全出現＝
exact 程序內出現次數；長度＝運算元長度證據；
證據碼 H1 sim≥0.8、H2 sim≥0.7 且 margin>0、T 目標
映射全同、G GT 出現+sim≥0.5+margin>0、O 出現+
sim≥0.5+margin>0.1、F1–F9 家族/handler 特徵（見上）。

| Op | 名稱 | size | sim_best | margin | GT出現 | 全出現 | 長度 | 證據碼 | 結果 |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| 027 | AndVar | 4 | 0.737 | +0.316 | 52 | 70 | 出現走訪 | H2+G+O | 證實 |
| 02F | EqVar | 4 | 0.645 | -0.043 | 269 | 453 | 出現走訪 | F1 | 證實 |
| 031 | EqTextVar | 4 | 0.645 | -0.022 | 0 | 0 | ADV | F1 | 證實 |
| 03A | NeVar | 4 | 0.600 | -0.045 | 66 | 83 | 出現走訪 | F1 | 證實 |
| 03C | NeTextVar | 4 | 0.667 | +0.046 | 0 | 0 | ADV | F1 | 證實 |
| 045 | LeVar | 4 | 0.688 | +0.043 | 0 | 0 | ADV | F1 | 證實 |
| 047 | LeTextVar | 4 | 0.667 | +0.022 | 0 | 0 | ADV | F1 | 證實 |
| 050 | GeVar | 4 | 0.688 | +0.043 | 1 | 3 | 出現走訪 | G+F1 | 證實 |
| 052 | GeTextVar | 4 | 0.667 | +0.022 | 0 | 0 | ADV | F1 | 證實 |
| 05B | LtVar | 4 | 0.645 | -0.043 | 10 | 26 | 出現走訪 | F1 | 證實 |
| 05D | LtTextVar | 4 | 0.645 | -0.022 | 0 | 0 | ADV | F1 | 證實 |
| 066 | GtVar | 4 | 0.600 | -0.021 | 74 | 135 | 出現走訪 | F1 | 證實 |
| 068 | GtTextVar | 4 | 0.667 | +0.022 | 0 | 0 | ADV | F1 | 證實 |
| 07C | BetweenVar | 2 | 0.706 | -0.074 | 0 | 0 | ADV | F1 | 證實 |
| 07E | BetweenTextVar | 2 | 0.688 | -0.081 | 0 | 0 | ADV | F1 | 證實 |
| 0AB | DivR8 | 2 | 0.000 | -0.500 | 48 | 99 | 出現走訪 | F2 | 證實 |
| 0AC | DivR8 | 2 | 0.000 | -0.500 | 129 | 143 | 出現走訪 | F2 | 證實 |
| 0AE | DivVar | 4 | 0.737 | +0.000 | 16 | 20 | 出現走訪 | F2 | 證實 |
| 0DD | FnLenVar | 4 | 0.857 | +0.000 | 26 | 37 | 出現走訪 | H1 | 證實 |
| 0DF | FnLenBVar | 4 | 0.857 | +0.000 | 0 | 0 | ADV | H1 | 證實 |
| 106 | CI2UI1 | 2 | 1.000 | +0.500 | 158 | 178 | 出現走訪 | H1+H2+G+O | 證實 |
| 12A | FnCDblCy | 2 | 0.400 | +0.127 | 0 | 0 | ADV | F3 | 證實 |
| 12B | FnCDblR8 | 2 | 0.316 | +0.000 | 0 | 0 | ADV | F3 | 證實 |
| 12C | FnCDblR8 | 2 | 0.316 | +0.000 | 0 | 0 | ADV | F3 | 證實 |
| 12F | FnCSngI4 | 2 | 0.435 | +0.149 | 0 | 0 | ADV | F3 | 證實 |
| 130 | CSng | 2 | 0.316 | +0.000 | 0 | 0 | ADV | F3 | 證實 |
| 131 | CSng | 2 | 0.316 | +0.000 | 0 | 0 | ADV | F3 | 證實 |
| 132 | FnCSngCy | 2 | 0.444 | +0.124 | 0 | 0 | ADV | F3 | 證實 |
| 133 | FnCSngVar | 2 | 0.435 | +0.115 | 0 | 0 | ADV | F3 | 證實 |
| 138 | CDateR8 | 2 | 0.489 | +0.424 | 3 | 6 | 出現走訪 | F3 | 證實 |
| 15A | VCallHresult | 8 | 0.603 | +0.303 | 5515 | 11089 | 出現走訪 | G+O | 證實 |
| 15B | ThisVCallHresult | 8 | 0.800 | +0.533 | 483 | 1689 | 出現走訪 | H1+H2+G+O | 證實 |
| 160 | CheckTypeVar | 6 | 0.686 | +0.212 | 0 | 3 | 出現走訪 | O | 證實 |
| 164 | LdPrUnkVar | 2 | 0.512 | +0.112 | 0 | 0 | ADV | F9 | 證實 |
| 166 | GetRec3 | 2 | 0.400 | +0.000 | 7 | 7 | 出現走訪 | F4 | 證實 |
| 167 | GetRec4 | 2 | 0.400 | -0.145 | 10 | 10 | 出現走訪 | F4 | 證實 |
| 168 | PutRec3 | 2 | 0.333 | -0.167 | 3 | 3 | 出現走訪 | F4 | 證實 |
| 169 | PutRec4 | 2 | 0.333 | -0.282 | 12 | 12 | 出現走訪 | F4 | 證實 |
| 16A | GetRecOwner3 | 4 | 0.750 | +0.000 | 0 | 0 | ADV分段和 | F4 | 證實 |
| 16B | GetRecOwner4 | 4 | 0.750 | +0.000 | 0 | 0 | ADV分段和 | F4 | 證實 |
| 16C | PutRecOwner3 | 4 | 0.778 | +0.000 | 0 | 0 | ADV分段和 | F4 | 證實 |
| 16D | PutRecOwner4 | 4 | 0.778 | +0.000 | 0 | 0 | ADV分段和 | F4 | 證實 |
| 17E | AryLdPr | 2 | 1.000 | +0.333 | 793 | 945 | 出現走訪 | H1+H2+G+O | 證實 |
| 17F | AryLdRf | 2 | 1.000 | +0.143 | 0 | 6 | 出現走訪 | H1+H2+O | 證實 |
| 196 | Ary1StVar | 2 | 0.548 | +0.221 | 0 | 2 | 出現走訪 | O | 證實 |
| 1A0 | Ary1StVarCopy | 2 | 0.578 | +0.284 | 27 | 31 | 出現走訪 | G+O | 證實 |
| 1A7 | Ary1StVargAd | 2 | 0.538 | +0.038 | 0 | 0 | ADV | F5 | 證實 |
| 1A8 | Ary1StVargAdFunc | 2 | 0.505 | +0.005 | 0 | 0 | ADV | F5 | 證實 |
| 1A9 | Ary1StVargUnk | 2 | 0.513 | -0.020 | 0 | 0 | ADV | F5 | 證實 |
| 1AA | Ary1StVargUnkFunc | 2 | 0.486 | -0.014 | 0 | 0 | ADV | F5 | 證實 |
| 1AF | LineInputVar | 2 | 0.160 | -0.126 | 0 | 1 | 出現走訪 | F9 | 證實 |
| 1B2 | Stop | 2 | 0.372 | +0.272 | 5 | 5 | 出現走訪 | F9 | 證實 |
| 1E6 | FStVar | 4 | 0.541 | +0.166 | 733 | 959 | 出現走訪 | G+O | 證實 |
| 1F0 | FStVarCopy | 4 | 0.559 | +0.175 | 141 | 181 | 出現走訪 | G+O | 證實 |
| 1F7 | BranchT | 4 | 0.625 | -0.125 | 49 | 81 | 出現走訪 | F9 | 證實 |
| 1FB | OnErrorGoto | 4 | 0.684 | +0.444 | 80 | 270 | 出現走訪 | G+O | 證實 |
| 1FC | Resume | 4 | 0.610 | +0.284 | 95 | 103 | 出現走訪 | G+O | 證實 |
| 21B | IStDargAd | 4 | 0.523 | +0.040 | 0 | 0 | ADV | F5 | 證實 |
| 21C | IStDargAdFunc | 4 | 0.488 | +0.005 | 0 | 0 | ADV | F5 | 證實 |
| 21D | IStDargUnk | 4 | 0.500 | -0.018 | 0 | 0 | ADV | F5 | 證實 |
| 21E | IStDargUnkFunc | 4 | 0.472 | -0.010 | 0 | 0 | ADV | F5 | 證實 |
| 22A | PrintObj | 4 | 1.000 | +0.429 | 0 | 89 | 出現走訪 | H1+H2+O | 證實 |
| 22D | Close | 2 | 0.500 | +0.000 | 23 | 77 | 出現走訪 | F9 | 證實 |
| 24B | IWMemStDargAd | 4 | 0.543 | +0.038 | 0 | 0 | ADV | F5 | 證實 |
| 24C | IWMemStDargAdFunc | 4 | 0.511 | +0.006 | 0 | 0 | ADV | F5 | 證實 |
| 24D | IWMemStDargUnk | 4 | 0.518 | -0.021 | 0 | 0 | ADV | F5 | 證實 |
| 24E | IWMemStDargUnkFunc | 4 | 0.491 | -0.015 | 0 | 0 | ADV | F5 | 證實 |
| 253 | FStVarNoPop | 4 | 0.586 | +0.319 | 0 | 0 | ADV | F9 | 證實 |
| 260 | MemLdUI1 | 4 | 1.000 | +0.200 | 60 | 73 | 出現走訪 | H1+H2+G+O | 證實 |
| 261 | MemLdI2 | 4 | 1.000 | +0.200 | 114 | 348 | 出現走訪 | H1+H2+G+O | 證實 |
| 262 | MemLdR4 | 4 | 1.000 | +0.000 | 0 | 19 | 出現走訪 | H1 | 證實 |
| 263 | MemLdR4 | 4 | 1.000 | +0.000 | 0 | 0 | ADV | H1 | 證實 |
| 264 | MemLdR8 | 4 | 1.000 | +0.000 | 363 | 363 | 出現走訪 | H1 | 證實 |
| 265 | MemLdR8 | 4 | 1.000 | +0.000 | 0 | 0 | ADV | H1 | 證實 |
| 266 | MemLdRfVar | 4 | 1.000 | +0.333 | 0 | 8 | 出現走訪 | H1+H2+O | 證實 |
| 267 | MemLdR4 | 4 | 1.000 | +0.000 | 0 | 84 | 出現走訪 | H1 | 證實 |
| 268 | MemLdR4 | 4 | 1.000 | +0.000 | 0 | 21 | 出現走訪 | H1 | 證實 |
| 269 | MemLdFPR4 | 4 | 1.000 | +0.250 | 0 | 3 | 出現走訪 | H1+H2+O | 證實 |
| 26A | MemLdFPR8 | 4 | 1.000 | +0.250 | 69 | 69 | 出現走訪 | H1+H2+G+O | 證實 |
| 26C | MemLdRfVar | 4 | 1.000 | +0.333 | 885 | 2688 | 出現走訪 | H1+H2+G+O | 證實 |
| 270 | MemStUI1 | 4 | 1.000 | +0.000 | 69 | 73 | 出現走訪 | H1 | 證實 |
| 271 | MemStI2 | 4 | 1.000 | +0.000 | 45 | 143 | 出現走訪 | H1 | 證實 |
| 272 | MemStR4 | 4 | 1.000 | +0.000 | 14 | 23 | 出現走訪 | H1 | 證實 |
| 273 | MemStR4 | 4 | 1.000 | +0.000 | 0 | 0 | ADV | H1 | 證實 |
| 274 | MemStCy | 4 | 1.000 | +0.000 | 296 | 296 | 出現走訪 | H1 | 證實 |
| 275 | MemStCy | 4 | 1.000 | +0.000 | 0 | 0 | ADV | H1 | 證實 |
| 276 | MemStVar | 4 | 0.553 | +0.145 | 0 | 2 | 出現走訪 | O | 證實 |
| 280 | MemStVarCopy | 4 | 0.568 | +0.221 | 0 | 0 | ADV | F9 | 證實 |
| 284 | CVarRef | 6 | 0.476 | +0.032 | 233 | 696 | 出現走訪 | F9 | 證實 |
| 28E | FLdPrThis | 2 | 1.000 | +0.778 | 4652 | 8658 | 出現走訪 | H1+H2+G+O | 證實 |
| 290 | ImpAdLdUI1 | 6 | 0.545 | +0.181 | 5 | 8 | 出現走訪 | G+O+F6 | 證實 |
| 291 | ImpAdLdI2 | 6 | 0.545 | +0.181 | 128 | 872 | 出現走訪 | G+O+F6 | 證實 |
| 292 | ImpAdLdStr | 6 | 0.444 | +0.000 | 0 | 81 | 出現走訪 | F6 | 證實 |
| 293 | ImpAdLdStr | 6 | 0.444 | +0.000 | 0 | 0 | ADV | F6 | 證實 |
| 294 | ImpAdLdCy | 6 | 0.545 | +0.000 | 3 | 3 | 出現走訪 | F6 | 證實 |
| 295 | ImpAdLdCy | 6 | 0.545 | +0.000 | 0 | 0 | ADV | F6 | 證實 |
| 296 | ImpAdLdRf | 6 | 0.444 | +0.222 | 2 | 22 | 出現走訪 | F6 | 證實 |
| 297 | ImpAdLdStr | 6 | 0.444 | +0.000 | 165 | 429 | 出現走訪 | F6 | 證實 |
| 298 | ImpAdLdStr | 6 | 0.444 | +0.000 | 0 | 421 | 出現走訪 | F6 | 證實 |
| 299 | ImpAdLdFPR4 | 6 | 0.444 | +0.222 | 0 | 0 | ADV | F6 | 證實 |
| 29A | ImpAdLdFPR8 | 6 | 0.444 | +0.177 | 4 | 4 | 出現走訪 | F6 | 證實 |
| 29B | ImpAdLdPr | 6 | 0.364 | +0.034 | 1146 | 3044 | 出現走訪 | T+F6 | 證實 |
| 29C | ImpAdLdRf | 6 | 0.444 | +0.158 | 59 | 1955 | 出現走訪 | F6 | 證實 |
| 29D | ImpAdLdVar | 6 | 0.571 | +0.349 | 1 | 1 | 出現走訪 | T+G+O+F6 | 證實 |
| 2A0 | ImpAdStUI1 | 6 | 0.545 | +0.000 | 12 | 14 | 出現走訪 | F6 | 證實 |
| 2A1 | ImpAdStI2 | 6 | 0.545 | +0.000 | 199 | 567 | 出現走訪 | F6 | 證實 |
| 2A2 | ImpAdStR4 | 6 | 0.444 | +0.000 | 0 | 49 | 出現走訪 | F6 | 證實 |
| 2A3 | ImpAdStR4 | 6 | 0.444 | +0.000 | 0 | 0 | ADV | F6 | 證實 |
| 2A4 | ImpAdStR8 | 6 | 0.545 | +0.000 | 4 | 4 | 出現走訪 | F6 | 證實 |
| 2A5 | ImpAdStR8 | 6 | 0.545 | +0.000 | 0 | 0 | ADV | F6 | 證實 |
| 2A6 | ImpAdStVar | 6 | 0.487 | +0.179 | 0 | 11 | 出現走訪 | F6 | 證實 |
| 2A7 | ImpAdStStr | 6 | 0.476 | +0.023 | 46 | 204 | 出現走訪 | T+F6 | 證實 |
| 2A8 | ImpAdStAd | 6 | 0.593 | +0.212 | 0 | 3 | 出現走訪 | O+F6 | 證實 |
| 2A9 | ImpAdStFPR4 | 6 | 0.571 | +0.057 | 0 | 0 | ADV | T+F6 | 證實 |
| 2AA | ImpAdStFPR8 | 6 | 0.571 | +0.057 | 29 | 29 | 出現走訪 | T+G+F6 | 證實 |
| 2AB | ImpAdStVarAd | 6 | 0.667 | +0.035 | 0 | 0 | ADV分段和 | F6 | 證實 |
| 2AC | ImpAdStVarAdFunc | 6 | 0.618 | +0.011 | 0 | 0 | ADV分段和 | T+F6 | 證實 |
| 2AD | ImpAdStVarUnk | 6 | 0.667 | +0.035 | 0 | 0 | ADV分段和 | F6 | 證實 |
| 2AE | ImpAdStVarUnkFunc | 6 | 0.618 | +0.011 | 0 | 0 | ADV分段和 | T+F6 | 證實 |
| 2AF | ImpAdStAdFunc | 6 | 0.480 | +0.180 | 0 | 38 | 出現走訪 | T+F6 | 證實 |
| 2B0 | ImpAdStVarCopy | 6 | 0.515 | +0.199 | 2 | 96 | 出現走訪 | G+O+F6 | 證實 |
| 2B1 | ImpAdStStrCopy | 6 | 0.528 | +0.341 | 95 | 122 | 出現走訪 | T+G+O+F6 | 證實 |
| 2BA | CopyBytes | 4 | 0.750 | +0.625 | 0 | 4 | 出現走訪 | H2+O | 證實 |
| 2BE | ExitForAryVar | 6 | 0.500 | -0.150 | 0 | 0 | ADV分段和 | F9 | 證實 |
| 2D6 | FMemStVar | 6 | 0.562 | +0.150 | 280 | 284 | 出現走訪 | G+O | 證實 |
| 2E0 | FMemStVarCopy | 6 | 0.574 | +0.183 | 9 | 9 | 出現走訪 | G+O | 證實 |
| 2E2 | CastAd | 6 | 0.714 | +0.314 | 62 | 338 | 出現走訪 | H2+G+O | 證實 |
| 2E3 | CastAdVar | 6 | 0.750 | +0.380 | 17 | 18 | 出現走訪 | H2+G+O | 證實 |
| 2E4 | New | 6 | 0.750 | +0.350 | 0 | 12 | 出現走訪 | H2+O | 證實 |
| 2E5 | NewIfNullRf | 6 | 0.833 | +0.000 | 0 | 0 | 尾端ADV6 | H1 | 證實 |
| 2E6 | NewIfNullAd | 6 | 0.833 | +0.000 | 93 | 200 | 出現走訪 | H1 | 證實 |
| 2E7 | NewIfNullPr | 6 | 0.818 | +0.035 | 787 | 2612 | 出現走訪 | H1+H2+G | 證實 |
| 2E9 | CVarDateVar | 4 | 0.714 | +0.214 | 0 | 0 | ADV | H2 | 證實 |
| 2EE | CStrVarVal | 4 | 0.667 | +0.286 | 56 | 60 | 出現走訪 | G+O | 證實 |
| 2F9 | ThisVCallHidden | 4 | 0.706 | -0.044 | 0 | 0 | ADV | F8 | 證實 |
| 2FA | ThisVCallHidden | 4 | 0.706 | -0.044 | 0 | 0 | ADV | F8 | 證實 |
| 2FC | ThisVCallHidden | 4 | 0.706 | -0.044 | 0 | 0 | ADV | F8 | 證實 |
| 2FD | ThisVCallCbFrame | 12 | 0.906 | +0.628 | 0 | 0 | ADV分段和 | H1+H2 | 證實 |
| 309 | VCallFPR8 | 4 | 0.857 | -0.066 | 0 | 0 | ADV | H1 | 證實 |
| 30A | VCallFPR8 | 4 | 0.857 | -0.066 | 0 | 0 | ADV | H1 | 證實 |
| 30C | VCallFPR8 | 4 | 0.857 | -0.066 | 0 | 0 | ADV | H1 | 證實 |
| 30D | VCallCbFrame | 10 | 0.979 | +0.656 | 0 | 0 | ADV | H1+H2 | 證實 |
| 310 | ImpAdCallUI1 | 6 | 0.207 | -0.255 | 0 | 0 | ADV | F7 | 證實 |
| 311 | ImpAdCallI4 | 6 | 0.143 | -0.221 | 72 | 204 | 出現走訪 | F7 | 證實 |
| 312 | ImpAdCallI4 | 6 | 0.143 | -0.221 | 477 | 692 | 出現走訪 | F7 | 證實 |
| 313 | ImpAdCallR4 | 6 | 0.400 | +0.073 | 0 | 0 | ADV | F7 | 證實 |
| 314 | ImpAdCallR8 | 6 | 0.400 | +0.073 | 0 | 0 | ADV | F7 | 證實 |
| 315 | ImpAdCallCy | 6 | 0.207 | +0.064 | 0 | 0 | ADV | F7 | 證實 |
| 317 | ImpAdCallI4 | 6 | 0.143 | -0.005 | 248 | 1052 | 出現走訪 | F7 | 證實 |
| 318 | ImpAdCallI4 | 6 | 0.143 | -0.005 | 110 | 162 | 出現走訪 | F7 | 證實 |
| 319 | ImpAdCallFPR4 | 6 | 0.077 | +0.000 | 14 | 27 | 出現走訪 | F7 | 證實 |
| 31A | ImpAdCallFPR4 | 6 | 0.077 | -0.256 | 251 | 336 | 出現走訪 | F7 | 證實 |
| 31C | ImpAdCallFPR4 | 6 | 0.077 | -0.256 | 2422 | 4078 | 出現走訪 | F7 | 證實 |
| 31D | ImpAdCallCbFrame | 10 | 0.610 | +0.403 | 0 | 0 | ADV | F7 | 證實 |
| 33F | ImpAdCallHresult | 6 | 0.526 | +0.321 | 0 | 0 | ADV | F7 | 證實 |
| 350 | EraseDestruct | 6 | 0.588 | -0.432 | 0 | 0 | ADV分段和 | F9 | 證實 |
| 378 | ForEachCollObj | 10 | 0.706 | +0.000 | 0 | 0 | ADV分段和 | F9 | 證實 |
| 37B | NextEachCollObj | 10 | 0.743 | +0.057 | 0 | 0 | ADV分段和 | H2 | 證實 |
| 37C | NextEachVar | 6 | 0.824 | +0.036 | 0 | 0 | ADV分段和 | H1+H2 | 證實 |
| 37D | CheckType | 6 | 0.667 | +0.286 | 25 | 27 | 出現走訪 | G+O | 證實 |
| 37E | Redim | 12 | 0.696 | -0.027 | 15 | 49 | 出現走訪 | F9 | 證實 |
| 37F | RedimPreserve | 12 | 0.696 | -0.015 | 0 | 10 | 出現走訪 | F9 | 證實 |
| 382 | FDupVar | 6 | 0.857 | +0.286 | 0 | 1 | 出現走訪 | H1+H2+O | 證實 |
| 388 | LateMemCall | 8 | 0.836 | +0.072 | 352 | 367 | 出現走訪 | H1+H2+G | 證實 |
| 389 | LateMemLdVar | 8 | 0.836 | +0.050 | 232 | 417 | 出現走訪 | H1+H2+G | 證實 |
| 38A | LateMemCallLdVar | 10 | 0.842 | +0.021 | 184 | 226 | 出現走訪 | H1+H2+G | 證實 |
| 38B | LateMemSt | 6 | 0.800 | +0.104 | 259 | 407 | 出現走訪 | H1+H2+G+O | 證實 |
| 38C | LateMemCallSt | 8 | 0.800 | +0.133 | 0 | 18 | 出現走訪 | H1+H2+O | 證實 |
| 38D | LateMemStAd | 8 | 0.809 | +0.070 | 0 | 0 | ADV分段和 | H1+H2 | 證實 |
| 396 | LateMemNamedCall | -1 | 0.828 | +0.061 | 0 | 0 | 變長基底ADV | H1+H2 | 證實 |
| 397 | LateMemNamedCallLdVar | -1 | 0.839 | +0.025 | 0 | 0 | 變長基底ADV | H1+H2 | 證實 |
| 398 | LateMemNamedCallSt | -1 | 0.773 | +0.034 | 0 | 0 | 變長基底ADV | H2 | 證實 |
| 399 | LateMemNamedStAd | -1 | 0.792 | -0.052 | 0 | 0 | 變長基底ADV | F9 | 證實 |
| 39A | LateIdNamedCall | -1 | 0.931 | +0.131 | 0 | 0 | 變長基底ADV | H1+H2 | 證實 |
| 39B | LateIdNamedCallLdVar | -1 | 0.935 | +0.135 | 0 | 0 | 變長基底ADV | H1+H2 | 證實 |
| 39C | LateIdNamedCallSt | -1 | 0.909 | +0.039 | 0 | 0 | 變長基底ADV | H1+H2 | 證實 |
| 39D | LateIdNamedStAd | -1 | 0.917 | +0.047 | 0 | 0 | 變長基底ADV | H1+H2 | 證實 |
| 3B6 | LitVarStrInline | -1 | 0.211 | -0.224 | 2159 | 3717 | 出現走訪 | F9 | 證實 |
| 3BD | FreeVarNoPop | 2 | 0.667 | -0.133 | 0 | 0 | ADV | F9 | 證實 |
| 3D6 | WMemStVar | 4 | 0.553 | +0.153 | 0 | 0 | ADV | F9 | 證實 |
| 3E0 | WMemStVarCopy | 4 | 0.568 | +0.190 | 0 | 0 | ADV | F9 | 證實 |
| 3E6 | DestructAnsiOFrame | 8 | 0.714 | +0.279 | 0 | 1 | 出現走訪 | H2+O | 證實 |
| 3E8 | FStVarCopyObj | 4 | 0.565 | +0.210 | 274 | 622 | 出現走訪 | G+O | 證實 |
| 3E9 | VerifyVarObj | 2 | 0.345 | +0.000 | 0 | 0 | ADV | F9 | 證實 |
| 3EA | VerifyPVarObj | 2 | 0.387 | +0.000 | 0 | 0 | ADV | F9 | 證實 |
| 3F1 | StAryMove | 2 | 0.167 | -0.633 | 2 | 79 | 出現走訪 | F9 | 證實 |
| 3F2 | StAryCopy | 2 | 0.160 | -0.840 | 0 | 0 | ADV | F9 | 證實 |
| 3F3 | CExtInstUnk | 2 | 0.667 | -0.333 | 0 | 0 | ADV | — | 推定維持 |
| 3F4 | ArrayRebase1Var | 2 | 0.800 | -0.200 | 0 | 0 | ADV | H1 | 證實 |
| 3FA | GetRecOwn3 | 6 | 0.500 | -0.300 | 0 | 1 | 出現走訪 | — | 推定維持 |
| 3FB | GetRecOwn4 | 6 | 0.500 | -0.300 | 0 | 1 | 出現走訪 | — | 推定維持 |
| 3FC | PutRecOwn3 | 4 | 0.400 | -0.171 | 13 | 13 | 出現走訪 | — | 推定維持 |
| 3FD | PutRecOwn4 | 4 | 0.400 | -0.100 | 18 | 18 | 出現走訪 | — | 推定維持 |
| 3FF | CBoolVarNull | 2 | 0.667 | +0.167 | 87 | 235 | 出現走訪 | G+O | 證實 |
| 400 | Bos | 4 | 1.000 | +0.500 | 0 | 0 | ADV | H1+H2 | 證實 |

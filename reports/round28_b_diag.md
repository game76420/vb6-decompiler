# VB6 反編譯器第二十八輪 B 線診斷

範圍：EVEX 子集外指令、embedded rounding/SAE 模擬、FuncInfo4 壓縮 map 解析。基線 `round28_baseline/vb6_tool.py` 84,983 行；本輪副本 `reports/round28_b_work/vb6_tool.py` 87,311 行（+2,328 行）。主程式 `work/` 未直接修改。樣本只靜態分析、絕不執行；外部呼叫 stub。

## 量化結果

### EVEX 合成 corpus（針對本輪子集，非真函式覆蓋率）

口徑：`reports/round28_b_work/quantify_r28b.py` 內 207 條 GNU as 組譯指令（本輪新增群組 + rounding/SAE + VSIB 高暫存器），基線與本輪同口徑 decode 對照；objdump 別名（vpcmple*、vpclmulhqhqdq、vcmpeqps）正規化後比對。

| 指標 | 基線 | 本輪 |
|---|---:|---:|
| corpus 總數 | 207 | 207 |
| EVEX 辨識 | 207 | 207 |
| mnemonic 正確 | 22 | 207 |
| sim_supported | 14 | 207 |

注意：corpus 是刻意挑選的本輪子集，207/207 只證明這些合成編碼可解碼且標示可模擬，不可解讀為完整 AVX-512 或真函式覆蓋率。子集外 EVEX 仍僅解欄位/長度、`sim_supported=False` 明標。

### C++ EH（Python embed zip 31 支 PE，靜態）

口徑：`python-3.12.10-embed-amd64.zip` 全部 31 支 PE，`analyze_cpp_eh` 基線 vs 本輪。

| 指標 | 基線 | 本輪 |
|---|---:|---:|
| .pdata | 38,309 | 38,309 |
| 含 handler | 1,557 | 1,557 |
| handler unknown | 796 | 780 |
| seh_c_specific | 122 | 138 |
| gs_handler | 635 | 635 |
| cxx_eh4 | 4 | 4 |
| FuncInfo4 | 4 | 4 |
| FuncInfo4 map 完整 | 0（未解析） | 4 |
| FuncInfo4 partial/推定 | — | 4 |
| FuncInfo4 unwind entries | 0 | 1 |
| FuncInfo4 IP-to-state entries | 0 | 4 |
| try block / catch（真樣本） | 0 / 0 | 0 / 0 |

handler unknown 減少 16 筆來自 export 本體與 `jmp rel32` thunk 鏈辨識（新增 PE export directory 解析）；剩餘 780 筆多為 libcrypto/libssl，未逐一查明，不宣稱全解。真樣本 4 筆 FuncInfo4 皆在 `_wmi.pyd`，無 try/catch；try/catch/handler array 以合成 PE fixture 驗證（見測試）。

## EVEX 新增模擬群組

- Byte/word permute：vpermb/w、vpermt2b/w、vpermi2b/w、vpshufbitqmb、vptestmb/w、vptestnmb/w、vpcmpb/w/ub/uw、vpcmpeqq/gtq。
- Expand/compress/conflict：vpexpandd/q、vexpandps/pd、vpcompressd/q、vcompressps/pd（含 compress store）、vpconflictd/q。
- Rotate/shift：vprold/q、vprord/q imm、vprolvd/q、vprorvd/q、vpsravw、vpsllvw、vpsrlvw（vprolw 等不存在的編碼未自創）。
- 整數乘法：vpmullq、vpmuldq、vpmulhrsw、vpmaddubsw。
- FP special：vrangeps/pd/ss/sd、vreduceps/pd/ss/sd、vfixupimmps/pd/ss/sd、vfpclassps/pd/ss/sd、scalar vscalef/getexp/getmant/rsqrt14/rcp14。
- Down-convert：vpmovwb/db/qb/dw/qw/qd 與 signed/unsigned saturating 版，reg 與 masked store。
- Up-convert：vpmovsxbw/bd/bq/wd/wq/dq、vpmovzxbw/bd/bq/wd/wq/dq。
- FP/int cvt 擴充：ps/pd↔udq、qq/uqq 雙向、vcvtph2ps、vcvtps2ph imm rounding、vcvtusi2ss/sd、vcvtss/sd2usi 與 trunc 版。修正基線 mm1 op0x5B pp1/pp2 名稱顛倒（pp0 vcvtdq2ps、pp1 vcvtps2dq、pp2 vcvttps2dq）。
- Shuffle/dup：vpshufhw/lw、vmovsldup、vmovshdup、vmovddup、vpermilps/pd imm/reg。
- Insert/extract 256-bit chunk：vinsert/vextract f32x8/f64x4/i32x8/i64x4。
- VSIB gather/scatter：vgather/vscatter/vpgather/vpscatter 全形；index 暫存器五位元編碼（SIB.index + EVEX.X + EVEX.V'），mask 強制、aaa=0 或 b=1 明標未支援。
- Crypto/GFNI/IFMA/VNNI/BF16/BITALG：vaesenc/aesenclast/aesdec/aesdeclast、vpclmulqdq、vgf2p8mulb/affineqb/affineinvqb、vpmadd52luq/huq、vpmultishiftqb、vpopcntb/w、vpdpbusd/s、vpdpwssd/s、vcvtneps2bf16、vcvtne2ps2bf16、vdpbf16ps。
- Broadcast 擴充：vbroadcastf32x2/i32x2、vpbroadcastmb2q/mw2d；broadcast element 大小與 mask element 分開計算，避免 cvt/VNNI/AES/BF16 的 `{1toN}` 算錯。

語意查證：GNU as/objdump 2.42 核對編碼；主機 CPU oracle（支援 AVX512F/BW/CD/DQ/VL、VBMI/VBMI2、BITALG、VNNI、BF16、IFMA、VAES、VPCLMULQDQ、GFNI）核對 vrange/vreduce/vfixupimm/vfpclass/GFNI affine/vpmultishiftqb/vcvtne2ps2bf16 等語意。主機不支援 AVX512ER，vexp2/vrsqrt28/vrcp28 無本機 oracle，以精確值近似並明標；rsqrt14/rcp14 同為精確值近似，真機近似差異明標。

## Embedded rounding / SAE

- `b=1` 且 ModRM mod=3 時，P2 的 L'L 為 rounding mode（00 rn、01 rd、10 ru、11 rz），packed 寬隱含 512-bit、scalar 維持 scalar；文字顯示 `{rn-sae}` 等後綴，結果 dict 新增 `evex_rounding`/`evex_sae`/`evex_form` 等欄位。
- 逐指令以 assembler 核對 `{rn-sae}` 與 `{sae}` 接受與否，plan 逐指令標 `er="round"`/`"sae"`/None，不泛化未查證指令。SAE-only 僅 LL=00 合法；非法 b=1 reg 形式、SAE-only LL≠0、scalar LL≠0 明標未支援。
- Rounding 執行以 `fractions.Fraction` exact 運算：FP add/sub/mul/div、vsqrt（整數平方根 exact 比較）、FMA、vscalef、packed/scalar cvt（含 udq/uqq/qq、usi GPR cvt）；涵蓋 binary16/32/64、subnormal、overflow 方向性（rn/ru/rd/rz 對正負 overflow 分別決定 inf 或 max finite）、NaN/Inf/signed zero、cvt-to-int ties 與 indefinite。
- SAE 本身無數值效果（未模擬 FP exception），明標。

## FuncInfo4 壓縮 map

證據：`_wmi.pyd` 4 筆真 FuncInfo4 + `vcruntime140_1.dll` 內 `__CxxFrameHandler4`（export RVA 0x3F70）runtime parser 靜態反組譯。只靜態分析，未執行 handler、未做真 unwind。

已實作：

- Compressed unsigned int：首 byte 低 nibble tag，1B/7bit、2B/14bit、3B/21bit、4B/28bit、5B/dword 五種長度，邊界檢查、截斷明標。
- Header 與欄位順序：header、[BBT compressed]、[dispUnwindMap]、[dispTryBlockMap]、dispIPtoStateMap（永遠）、[dispFrame compressed]。bits：0x01 catch funclet、0x02 separated、0x04 推定 BBT、0x08 unwind、0x10 try、0x20 推定 EHS、0x40 noexcept、0x80 未確認保留位元原樣回報並標 partial。
- IP-to-state map：compressed count + 累加 ipDelta + stateEncoded-1。
- Separated table：count + 每筆 funcBeginRVA/dispIPtoState，依 func begin 選表；無符合標 partial。
- Unwind map：type 0/1/2/3、action RVA、type1/2 extra；action 名稱經 handler identity 解析（如 `_wmi.pyd` destructor 的 `VCRUNTIME140.DLL.__std_terminate`）。
- TryBlockMap + handler array + HandlerType4：adjectives、dispType（TypeDescriptor 名稱 demangle）、dispCatchObj、dispOfHandler、continuation（RVA 或 compressed offset 兩形）。
- Handler identity：export 本體、`jmp [rip+IAT]`、`jmp rel32` thunk 鏈（上限 8 跳防循環）；`parse_pe64` 新增 export directory 解析。
- `analyze_cpp_eh` 將 FuncInfo4 try/catch 計入總數與 catch types；`format_cpp_eh` 輸出 flags/unwind/try-catch/IP map/reasons。map 截斷、disp 超界、count 異常保留 `partial=True` 與 reasons；`map_complete` 與 partial 分開（推定欄位存在時 partial 仍為 True，誠實明標）。

真樣本解碼（`_wmi.pyd`，4/4 map 完整）：三筆 header 0x60（EHS 推定 + noexcept）各 1 筆 IP entry、state=-1；destructor header 0x68 含 unwind 1 筆（type3、action `__std_terminate` thunk）與 IP entry state=0。

推定明標：BBT（0x04）與 EHS（0x20）名稱、unwind `to_state = encoded-2` 的 bias、unwind extra 語意皆未完全證實，輸出保留 encoded 原值並標推定。

## 測試

`tests/test_round28_b.py`：18 tests 全過（`VB6_TOOL=reports/round28_b_work/vb6_tool.py python3 tests/test_round28_b.py`，約 53 秒，含 CLI 子程序）。

涵蓋：新指令 decode 表、VSIB 高暫存器與非法 mask、rounding 四模式 decode 與非法形式、packed/scalar rounding tie、overflow、subnormal tie、sqrt/FMA/cvt rounding、SAE-only、permute/expand/compress/conflict、rotate、down/up cvt（含 saturating）、gather/scatter、range/reduce/fpclass、VAES/GFNI/VNNI/BF16、shuffle/extract/scalar GPR cvt、compressed int 五種長度邊界、FuncInfo4 合成 PE（unwind type0-3、try/catch 型別、adjectives、continuation、separated、catch funclet dispFrame、BBT）、截斷 partial、export/jmp thunk/import thunk 三種 handler identity、CLI `--cpp-eh-info`。

注意：`tests/test_round27_b.py` 中「b=1 reg rounding 未模擬」斷言已被本輪功能取代，整合時需更新該舊斷言（合法 rounding/SAE 現在 `sim_supported=True`）。

## 產出檔案

- `reports/round28_b.patch`（2,831 行，SHA-256 `40ef1068e0c407694ccfc3781e5a07abf73be079651dc59c81344861ef9fcb12`；已驗證可套用到基線且結果與副本逐位元相同）
- `reports/round28_b_diag.md`（本檔）
- `tests/test_round28_b.py`
- `reports/round28_b_work/vb6_tool.py`（SHA-256 `4cb80a755c6385f79621f6fc7add6057ed410ba5516ab9d72111e3dc1d568c05`）
- `reports/round28_b_work/quantify_r28b.py`、`reports/round28_b_work/quantify_r28b.json`

## 未解 / 明標事項

- EVEX 子集外仍有指令僅解欄位/長度、`sim_supported=False`；不宣稱完整 AVX-512。
- SAE 無 FP exception 模擬；rsqrt14/rcp14/vexp2/vrsqrt28/vrcp28 為精確值近似，AVX512ER 無本機 oracle。
- FuncInfo4 BBT/EHS 名稱、unwind to_state bias、unwind extra 語意為推定；handler unknown 剩 780 筆未逐一查明。
- Windows 真機未測；真 AVX-512 函式樣本未驗證；合成 corpus 與合成 PE fixture 不等於真樣本覆蓋。
- 未上傳 GitHub、未同步其他位置（無指示）。

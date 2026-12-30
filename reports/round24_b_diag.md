# VB6 反編譯器第二十四輪 B 線：Native Tracing 模擬第一期 + x64 反組譯基礎

日期：2026-12-31。基線 round23_baseline/vb6_tool.py（60,058 行，
SHA-256 d0d6d1fc…fbca1）。本線只在 `reports/round24_b_work/vb6_tool.py`
副本開發（62,464 行，SHA-256 d055cf98…f7a，diff +2,410/−4 行），
未改 work/ 本體。產出：`reports/round24_b.patch`（111,134 B，已驗證
可套用到基線副本、套用後雜湊與副本一致、py_compile 通過）、
`tests/test_round24_b.py`（24 項全過）、本 diag。
樣本只靜態分析/模擬，絕不執行樣本真碼、不開檔連網（模擬器只讀
已載入的 PE 位元組）。本機無 capstone，內建解碼子集為實測路徑；
capstone 路徑僅 x64 反組譯有寫、未實測（明標）。

## 做了什麼

### 1) Native Tracing 模擬第一期（自有 x86-32 子集模擬器）

- 內建解碼器 `_r24b_decode`（x86-32/x86-64 共用）：前綴
  （66/67/F2/F3/F0/區段）、ModRM/SIB、mov/lea/xchg/push/pop/
  pushad/popad、ALU 全組（add/or/adc/sbb/and/sub/xor/cmp/test）、
  inc/dec/neg/not、shift（rol/ror/rcl/rcr/shl/shr/sar）、
  imul/mul/div/idiv、call/jmp/jcc/loop/jecxz/ret/ret imm16、
  setcc/cmovcc、bt/bts/btr/btc、movzx/movsx、cbw/cwde/cwd/cdq、
  enter/leave、字串指令（movs/stos/lods/cmps/scas + rep）、
  pushfd/popfd/sahf/lahf/wait/cld/std 等、x87 FPU 子集
  （fld/fst/fstp/fild/fist/fistp/fldz/fld1/fchs/fabs/fxch、
  四則與比較含 pop 形式、fucom/fcomi/fucomip、fnstsw/fnstcw、
  fnclex/fninit；80-bit 以 double 近似、超越函數未模擬明標）。
  未知 opcode 明標 `db（未知 opcode）`、size=1 不猜長度；
  截斷明標。
- 模擬器 `_R24BNativeSim`：8 暫存器（含 8/16 位元部分暫存器）、
  旗標 CF/PF/AF/ZF/SF/OF/DF（ALU 完整計算、inc/dec 不動 CF）、
  合成堆疊（ESP=0x19F000、哨兵回傳 0xFFFFFFF0、stack_args 置
  [esp+4..]）、稀疏寫入覆寫層 + 影像區段唯讀底圖；未映射讀取
  回 0 並計數揭露（推定）、fs:/gs: 基底以 0 計明標。
- 外部呼叫全 stub：call [IAT] 以 iat_map 命名、jmp [IAT] thunk
  stub 後等同 ret、call/jmp 至不可執行/影像外目標 stub；
  內部 call 跟隨模擬（深度上限 512）。stub 設定
  `鍵=回傳值[:清理位元組]`（鍵=函式名/DLL.函式/VA/`*`，
  `parse_native_stub_spec`；預設回傳 0、清理 0 = cdecl 假設明標），
  stub 紀錄含堆疊前 8 dword 預覽（參數推定，非證實 argc）。
- 步數上限（預設 10000）、斷點（stop/record 兩模式）、逐步紀錄
  （VA/位元組/指令/暫存器/旗標/分支走向/stub/備註）、統計
  （執行步數/相異 VA/mnemonic 分布/stub/未支援/未映射讀寫）。
  停止狀態：returned/step_limit/breakpoint/unsupported/fault，
  皆附繁中說明；EIP 落入不可執行區段判 fault 明標。
- API：`trace_native_bytes`（合成位元組）、`trace_native_for_pe`
  （PEInfo 區段底圖，可執行判定補讀 characteristics EXECUTE 位）、
  `resolve_native_trace_target`（VA/Object.Method/唯一方法名）、
  `format_native_trace`。
- CLI：`--native-trace VA或程序名`、`--native-trace-steps`、
  `--native-trace-stub`，另加 `--native-trace-break`、
  `--native-trace-args`。PE32+ 檔明標拒絕（僅 x86-32）。
- GUI：Tracing 分頁加模式切換（P-Code/Native），Native 模式
  程序欄可填 VA 或程序名、stub 欄用 Native 格式，逐步紀錄
  渲染進同一 Treeview（暫存器欄位重用）。GUI 未在真機/
  虛擬顯示實測（僅 py_compile 與邏輯共用 CLI 函式，明標）。

### 2) x64 反組譯基礎

- `parse_pe64`：PE32+（magic 0x20B）解析延伸——ImageBase u64、
  入口 RVA/VA、區段（含 R/W/X 旗標）、匯入（8B thunk、
  ordinal 旗標 1<<63、hint、IAT VA、iat_map）、目錄、subsystem；
  PE32 亦可解析供對照（is64=False 明標）。原 parse_pe 不動。
- x86-64 解碼子集（共用 `_r24b_decode(mode64=True)`）：REX 前綴
  （W/R/X/B、r8–r15、REX 後 byte 暫存器 spl/bpl/sil/dil）、
  RIP 相對定址（註記目標 VA 與 IAT 名稱）、mov imm64、
  push/pop 64、cdqe/cqo、syscall/ud2/cpuid/rdtsc 解碼、
  常見 opcode 同上清單；未知 opcode 明標。
- `disassemble_x64` / `format_x64_disasm`：入口或指定 VA/RVA
  線性反組譯，有 capstone 時用 CS_MODE_64（decoder 明標，
  本機無 capstone 未實測），否則內建子集；統計未知比例。
- CLI：`--x64-disasm [VA]`、`--x64-disasm-count`。
  PE32 檔以 x64 解碼時明標僅供對照。x64 不模擬執行（明標）。

## 驗證

- 合成單元測試 24 項全過（`tests/test_round24_b.py`，約 20–30 秒）：
  迴圈求和 1..10=55（33 步）、條件跳 taken/not-taken、
  有號/無號比較旗標、內部 call/ret imm16、IAT stub 設定回傳值
  與 stdcall 清理、影像外 call stub、thunk jmp stub 後 ret、
  堆疊幀與合成參數、記憶體寫讀/lea、shift/imul/mul/div/除零、
  byte 暫存器/movzx、步數上限/斷點、未知 opcode/FPU 超越函數
  未支援明標、FPU 子集（faddp/fistp/fcompp/fnstsw/fnclex）、
  pushad/popad/rep stosb、stub 設定解析錯誤、輸出明標模擬值；
  x64 REX/RIP 相對/imm64/syscall、合成 PE32+ fixture
  （區段/匯入 ExitProcess/IAT/RIP 相對 call 註記）、RVA 參數、
  垃圾輸入拒絕；CLI --x64-disasm、--native-trace VA+stub、
  x64 檔 native-trace 拒絕。
- 真樣本 Native 實測（只模擬，不執行）：
  - b_Othello.exe（Native，835 程序有 VA）前 20 程序、
    步數上限 3000：17 returned、1 fault（Form_MouseMove，
    EIP 落入堆疊——stub 回傳值被當指標，推定）、2 step_limit
    （Form_Resize、lblTitle_MouseMove，stub 回傳 0 疑似迴圈
    等待，推定）；總執行 8,326 步、stub 802 次、未支援 0
    （已執行指令支援率 100%，此口徑不含未走到的分支）、
    相異 VA 合計 3,344。CLI 程序名模式實測
    `frmChat.FormNormal` 37 步 returned、stub 2。
  - 解碼器線性掃描 Othello .text 前 20,000 條：未知 831
    （4.15%）——含 .text 內資料/跳表/填充，線性掃描口徑
    高估未知率，明標不作覆蓋率宣稱。
  - Sovereign_Sovereign.exe 前幾程序 VA 疑似非指令邊界
    （解出 add 連串 + 未知 FF），模擬誠實停止；未深究
    （VA 來源屬既有程序定位，非本線範圍，明標）。
  - 樣本庫唯一 PE32+ 為 MSDOSExeViewer.exe（.NET 組件，
    entry_rva=0、.text 為 IL/metadata、無匯入表），以 x64
    反組譯無意義；x64 驗證以合成 PE32+ fixture 為準，
    真原生 x64 樣本未測（明標）。

## 未解 / 誠實邊界

- 模擬結果是推定：初始暫存器/物件指標為 0、未映射讀回 0、
  stub 回傳預設 0、stdcall 清理需人工設定；分支走向可能與
  真實執行不同（step_limit/fault 多源於此），不宣稱等同真跑。
- 未模擬：SSE/AVX（0F 38/3A 等未知明標）、FPU 超越函數、
  rcl/rcr 簡化（未含 CF 環）、enter 巢狀簡化、SEH 例外流程、
  自我修改碼（寫入覆寫層會被 fetch 讀到，但跳入不可執行
  區段判 fault）、x64 模擬。
- GUI Native 模式未實測（無顯示環境驗證）；capstone x64
  路徑未實測（本機無 capstone）。
- 整合注意：block 插入 def main 前（約 2,400 行），與其他線
  patch 若同改 CLI 參數區/GUI Tracing 頁需人工合併該三處。

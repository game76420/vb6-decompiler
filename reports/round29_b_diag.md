# VB6 反編譯器第二十九輪 B 線診斷

範圍：C++/SEH handler unknown 780 削減。基線 `work/vb6_tool.py` 88,814 行（與 `round29_baseline/vb6_tool.py` 逐位元相同，SHA-256 `7774ad8e…a1c654`）；本輪副本 `reports/round29_b_work/vb6_tool.py` 89,456 行（+642 行）。主程式 `work/` 未直接修改、未打包。樣本只靜態分析、絕不執行；外部呼叫 stub。

## 量化結果（同口徑、同分母）

口徑：`python-3.12.10-embed-amd64.zip` 全部 31 支 PE，`analyze_cpp_eh` 基線 vs 本輪（`reports/round29_b_work/quantify_r29b.py`、結果 `quantify_r29b.json`）。分母為含 handler 的 .pdata 筆數 1,557（.pdata 共 38,309 筆，兩版相同）。

| handler 分類 | 基線 | 本輪 |
|---|---:|---:|
| gs_handler | 635 | 1,279 |
| seh_c_specific | 138 | 138 |
| cxx_eh4 | 4 | 4 |
| gs_handler_seh_scope | 0 | 4 |
| asm_seh_handler（推定） | 0 | 131 |
| cxx_eh4_inferred（推定） | 0 | 1 |
| unknown | 780 | 0 |
| 合計（分母） | 1,557 | 1,557 |

附帶計數（同口徑）：scope table 138 → 142（scope entries 253 → 259，新增為 GS+SEH 全形的 4 張表）；FuncInfo4 4 → 5（map 完整 4 → 5，新增為嚴格驗證推定的 1 筆）；try block / catch 真樣本仍 0 / 0；chained 片段本輪新增揭露 13,687 筆、其中主函式 handler 可解析 1,220 筆（不入 handler 分母，避免重複計數）。

注意：unknown 歸零只成立於此語料（31 支 PE），不宣稱一般 PE 的 handler 全可分類；分類證據逐筆計數於 `handler_evidence_counts`，剩餘 unknown 附 `unknown_reasons` 原因分桶。

## unknown 780 根因分區（逐類計數）

780 筆可完全分區（644 + 131 + 4 + 1 = 780），distinct handler 本體僅 51 個：

| 根因 | 筆數 | 證據 |
|---|---:|---|
| GS stub 經 ILT 跳轉 | 644（libcrypto 575 + libssl 69） | handler RVA 指向 .text 開頭 `jmp rel32` thunk 表（ILT），鏈尾為既有 GS stub 本體（`sub rsp,0x28; mov r8,[r9+0x38]; …; call __GSHandlerCheck; mov eax,1`），handler data 為 cookie offset dword。舊版身分解析只追 export/import、本體 pattern 只看原始 handler RVA（thunk 本身），故全數誤判 |
| 組語 SEH handler | 131（libcrypto，45 個 distinct 本體） | flags=EHANDLER、prolog=0/codes=0；本體手工還原非揮發暫存器到 CONTEXT、複製 CONTEXT（`rep movsq` 0x9A qword）、call `RtlVirtualUnwind`、回傳 1。handler data 長度不一（0/8/16B），113 筆可驗證 protected range 落在函式內、33 筆含 frame offset，其餘為寫死 RIP 相對範圍或 xmm 還原變體 |
| __GSHandlerCheck_SEH 全形 | 4（vcruntime140 ×2、vcruntime140_1 ×1、_wmi ×1） | handler data 為 scope table 後接 cookie offset；本體以 scope count×16 算出 cookie 位址、call __GSHandlerCheck 後依例外旗標 call __C_specific_handler。舊版只認 stub 形 |
| 影像內 FuncInfo4 本體未具名 | 1（vcruntime140） | handler 本體未 export/import（export 的 __CxxFrameHandler4 在 vcruntime140_1），handler data 嚴格驗證為 FuncInfo4（header 0x28、unwind 1 筆、IP-to-state 2 筆落函式內、map 完整） |

任務提及的其他候選在此語料查證結果：`__CxxFrameHandler` 變體（Handler2/3）與 `__C_specific_handler_noexcept` 僅以 vcruntime140 export 存在、無 .pdata handler 引用；`__security_check_cookie` 不是 handler（語料中 GS 檢查的 callee 為 __GSHandlerCheck 本體）；FH4 本體具名引用 4 筆（_wmi）舊版已分類；.pdata 缺口為 chained 片段 13,687 筆舊版未揭露（handler 在主函式，計入分母會重複計數）、UNWIND_INFO version 2 共 4 筆（vcruntime140，flags=0 無 handler，不入分母）。

## 通用修法（證據判準，非樣本模板）

- Thunk 鏈解析 `_r29b_resolve_handler`：export 本體、export forwarder、`jmp [rip+IAT]`（含 REX 形與 delay IAT）、`mov rax,[rip+IAT]; jmp rax`（CFG thunk 形）、`jmp rel32`、`jmp short`，上限 8 跳防循環；先解析到鏈尾本體再做本體判準。`parse_pe64` 新增 delay-load import 解析（目錄 13，併入 `iat_map`）與 `export_forwarder_map`。語料中 delay 目錄僅 _wmi（ole32，非 handler 用途）、forwarder 僅 python3.dll（無 handler），兩者以合成 fixture 驗證，明標非語料證據。
- GS stub 判準收緊：完整 stub 序列 + call 目標須解析到 __GSHandlerCheck 本體 pattern 或具名身分（舊版只比 12B 前綴）。cookie offset 原值記錄於 `handler_details`（低位元旗標語意未解碼，明標 raw）。
- GS+SEH 全形判準：home-slot prologue + scope count 算術 + 兩次 call 目標驗證（GS check 本體、__C_specific_handler 身分）；解析 scope table 與表後 cookie。scope entry handler=1 標記 `handler_constant`（EXCEPTION_EXECUTE_HANDLER 形，推定明標）。
- 組語 SEH 判準（推定明標）：固定 prologue（push rsi/rdi/rbx/rbp/r12–r15/pushfq/sub rsp,0x40 或 lea 形）+ 共用 tail 序列（CONTEXT 複製 + DispatcherContext 拆解）+ CONTEXT 標記 ≥3 + call RtlVirtualUnwind（可經跳轉共用 tail）。「perlasm 生成」歸屬為依生成碼結構的推定，無符號證據。
- 嚴格 FuncInfo4 推定分類：身分不明時須同時滿足 hd 非執行區段、header 保留位元未設、map_complete、IP 落函式內、unwind action 在執行區段、disp map 非執行區段，才分類 `cxx_eh4_inferred` 並標 `inferred=True`。對語料全部 1,557 筆 handler data 試解析，僅真 FH4 5 筆通過（4 具名 + 1 推定），無誤判。
- 身分分類補齊：`__GSHandlerCheck_EH4` / `_EH` / `_SEH` 分別解析 FuncInfo4 / FuncInfo / scope table + cookie（EH/EH4 的 [RVA][cookie] 佈局為推定，語料無此 import，僅合成驗證）；`__C_specific_handler_noexcept` 證據分開計；具名但非已知 CRT 的 handler 分類 `named_other_handler` 不再混入 unknown。
- 輸出新增：`handler_evidence_counts`、`unknown_reasons`、`handler_details`（distinct handler 聚合：kind/identity/final_rva/thunk_hops/evidence/cookie/count）、`asm_seh_handlers`、`chained_entries`、`chained_handler_resolved`；`format_cpp_eh` 同步揭露。

誤判檢查（`reports/round29_b_work/false_positive.py`）：三種本體判準掃描語料全部 38,309 個 pdata 函式入口，僅命中真 handler 本體（GS stub 26、GS+SEH 3，皆為其自身 pdata 入口；組語 SEH 0，因其本體不在 pdata）；distinct handler 鏈尾 106 個中命中 GS stub 26、GS+SEH 3、組語 45，與分類計數一致。

## 測試

`tests/test_round29_b.py`：6 tests 全過（`VB6_TOOL=reports/round29_b_work/vb6_tool.py python3 tests/test_round29_b.py`，亦在 `work/` 目錄下跑過）。合成 PE fixture 涵蓋：ILT/short+rel32 鏈→GS stub、GS+SEH 全形本體與身分、組語 SEH（protected range/frame offset）與只有 prologue 的負例、嚴格 FH4 推定與 IP 超界負例、delay import FH4、GS_EH4/GS_EH、CFG thunk 形 noexcept、具名 handler、forwarder、thunk 循環 unknown 原因、chained 計數、CLI `--cpp-eh-info`。

回歸（同一副本）：`test_round28_b.py` 18 tests、`test_round27_b.py` 15 tests、`test_round24_b.py` 24 tests 全過。

## 產出檔案

- `reports/round29_b.patch`（923 行，SHA-256 `c0e8934b84c450ae3c6843bc4d198b98305851bc1e2cf7c8995dc33c637a1fc6`；已驗證可套用到 `work/vb6_tool.py` 且結果與副本逐位元相同，`a/vb6_tool.py` 路徑格式同前輪）
- `reports/round29_b_diag.md`（本檔）
- `tests/test_round29_b.py`
- `reports/round29_b_work/vb6_tool.py`（SHA-256 `a48b7cdbc46027f0ac8b32cb20b5e8e003094e8b62a552a7a15c0c3ca1dda835`）
- `reports/round29_b_work/quantify_r29b.py`、`quantify_r29b.json`、probe 腳本與 log

## 未解 / 明標事項

- unknown 歸零僅限此語料；其他編譯器/CRT 版本的 handler 本體變體（如不同 GS stub 形、MinGW personality、__except_handler4）未有樣本驗證，判準不成立時仍落 unknown 並附原因桶。
- 組語 SEH 的 perlasm 歸屬、GS_EH/EH4 handler data 佈局、scope handler_constant=1、cookie offset 低位元旗標語意皆為推定明標；EH/EH4 與 delay/forwarder/CFG 形無語料 handler 實例，僅合成 fixture。
- FuncInfo4 BBT/EHS/to_state bias 等前輪推定維持不變；真樣本 try/catch 仍 0。
- Windows 真機未測；未打包、未上傳 GitHub、未改 `work/` 本體（無指示）。

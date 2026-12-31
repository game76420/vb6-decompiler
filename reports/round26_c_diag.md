# 第二十六輪 C 線診斷：AVX/VEX 模擬與 SEH（整合時補寫）

原 C 線代理未留下 diag，本檔由整合者依
`reports/round26_c.patch`、`round26_c_work/test_round26_c.py`
（22 項全過，log `test_round26_c.log`）與
`quantify_r26c.json` 盤點補寫；數字皆取自該等檔案，
未重新量測者明標。樣本只靜態分析，絕不執行。

## 做了什麼

- AVX/VEX 模擬：`_r26c_exec_vex` 等，YMM 暫存器
  （`_r26c_ensure_ymm`）、VEX 128 清上半部而 legacy SSE
  保留上半部的語意差異、整數/浮點/打包/轉換
  （vcvt、vpinsr、vpack、SSSE3）、AES 指令
  （`_r26c_exec_aes`，S-box 由 GF 運算產生）、
  F16C half 轉換、FMA/BMI 測試覆蓋。
- SEH：x86 FS:[0] 例外鏈（`_r26c_seh_chain`）、TEB
  初始化（x86 FS / x64 GS）、handler dispatch
  （continue execution / continue search 耗盡）、
  `scan_seh_x86`（SafeSEH 掃描）、`parse_load_config`。
- x64 unwind：`parse_pdata`（.pdata RUNTIME_FUNCTION）、
  UNWIND_INFO 解析、`find_runtime_function`、
  `seh_info_for_pe_data` / `format_seh_info`。
- CLI：`--seh-info`、`--seh-json FILE`、
  `--native-trace-seh-dispatch`。

## 量化（quantify_r26c.json，真 x64 Python 3.12.10 嵌入包）

- python312.dll：705,196 指令線性掃描未知 532
  （0.0754%）、VEX 15（支援 8、未支援 7，皆為
  EVEX 前綴誤判類 `vex`）、EVEX 1；.pdata 12,516 筆
  （含 handler 352、chained 4,550）。
- vcruntime140.dll：23,720 指令未知 0、VEX 241
  全支援；.pdata 253 筆。
- python.exe / pythonw.exe：未知 0；.pdata 29 / 31 筆。
- 口徑明標：.text 線性掃描含資料誤判，未知率為上限
  估計，非逐函式反組譯正確率。

## 測試

- `test_round26_c.py` 22 項全過（AVX 模擬、SEH
  dispatch、TEB、pdata 解析、CLI --seh-info 等）。

## 未解

- EVEX（AVX-512）僅偵測未模擬；VEX 未支援子集
  （quantify 中 7+2 處）明標。
- SEH handler 本體以 stub/dispatch 語意模擬，
  不執行 handler 代碼；C++ EH（__CxxFrameHandler）
  語意未還原。
- Windows 真機未測。

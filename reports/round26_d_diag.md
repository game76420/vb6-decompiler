# 第二十六輪 D 線診斷：API 原型抽驗、Fast 量化、混淆語法檢查、新樣本量化

## 結論

- API 原型 753 支以 Wine 標頭機器比對 742 支，修正 3 支真錯誤
  （`SetErrorInfo` 回傳、`SHObjectProperties` 與 `IsValidURL`
  寬字串參數）；修正後僅剩 4 項已解釋的慣例差異、型別類別
  問題 0。未逐支人工核對參數型別，不宣稱 753 支全核對。
- Fast 模式 decompile 階段 CPU 中位數加速約 1.12–1.15 倍
  （2 支樣本）；wall-clock 受共享機器噪聲影響不下結論。
  Fast 產出行數較多（跳過結構化），是速度/品質取捨。
- 新增 VB 語法/結構檢查器作為混淆產出編譯驗證的替代路徑，
  明標非真 VB6 編譯；8 支真源 51 檔 13,146 項檢查零誤報，
  真源混淆+還原驗證通過。回歸抓到反編譯產出本身 If/Select
  交錯，驗證改差分判定（只擋混淆新引入錯誤）。
- 新樣本 8 支量化（設計器口徑）conservative
  3,798/18/4、den=3,820、99.42%，與 round25 baseline
  逐項相同，D 線無量化回歸；fail 4 項皆 Attendance 的
  Line 位置。
- 樣本只靜態分析，絕不執行。work 本體未修改（SHA-256 仍為
  基線 `a60b4b0e187980bf3c33cef1e864e63680b72ab5a95ad52d0508c019ad03943a`，
  75,119 行）。開發副本 75,512 行，SHA-256
  `5e5503c154a627128210c924d479a445d66634c41deee48b7c0b4a01165ac9d7`。

## 1. API 原型抽驗（`api_audit.py`）

方法：下載 Wine 標頭 51 檔（`round26_d_work/wine_headers/`），
解析 6,377 個宣告名，與 `_API_PROTOTYPES` 753 支比對
參數個數、void/非 void 回傳，並做型別類別規則檢查
（寬字串誤作 VB String、float/double/int64/word 類別）；
另以 seed 26 按 DLL 分層抽樣 133 支（24 個 DLL，user32 30、
kernel32 27、gdi32 16、其餘 1–8）存列於
`api_audit_sample120.json` 供人工複核，未宣稱已逐支人工核對。

- Wine 有對應宣告：742/753。無對應 11 支：`IsValidURL`、
  `OleCreatePictureIndirect`、`OleLoadPicture`、
  `RtlMoveMemory`、`RtlZeroMemory`、`StrCatA`、`StrCmpA`、
  `StrCmpIA`、`StrCpyA`、`URLDownloadToCacheFileA`、
  `URLDownloadToFileA`（標頭集未含 urlmon/ole 圖片等宣告），
  除 `IsValidURL` 外未稽核，列未解。
- 修正前 mismatch 5 項、型別類別問題 2 項。真錯誤 3 支已修：
  - `SetErrorInfo`（oleaut32）：Wine `oleauto.h` 為
    `HRESULT WINAPI SetErrorInfo(ULONG,IErrorInfo*)`，原誤作
    Sub，改 Function 回傳 Long。
  - `SHObjectProperties`（shell32）：Wine `shlobj.h` 為
    `BOOL WINAPI SHObjectProperties(HWND,DWORD,LPCWSTR,LPCWSTR)`，
    `lpObject`/`lpPage` 原作 VB String 會被 ANSI 轉換，
    改 Long（呼叫端傳 StrPtr）。
  - `IsValidURL`（urlmon）：不在下載標頭集內；已知原型
    `szURL` 為 LPCWSTR（無 A 版，VB 用法須傳 Unicode 位元組
    陣列），原作 String 改 Long（StrPtr）。證據強度低於前
    兩支（外部文件而非本地標頭），整合時可複核。
- 修正後（`api_audit_patched.json`）：mismatch 4 項皆慣例
  差異非錯誤——`WindowFromPoint`/`ChildWindowFromPoint` 的
  POINT 以值傳遞拆成 2 個 Long（VB6 Declare 慣例，argc
  因此 +1）；`ExitProcess`/`ExitThread` 為
  `DECLSPEC_NORETURN` void，作 Sub 正確。型別類別問題 0。
- 限制：機器比對只驗 argc、void/非 void 與上述型別類別
  規則；參數逐支型別（如 ByVal/ByRef、Any vs 具型別指標）
  未全核對。

## 2. Fast 量化（`fast_bench_cpu.py` / `fast_timing.py`）

口徑：同程序交替 normal/fast、每 rep 重新 analyze（analyze
不計入）、`process_time` 計 decompile 階段 CPU；Fast 跳過
`FAST_SKIPPED_ANALYSES` 6 類分析（控制流結構化、欄位型別
還原、方法結構對位等）。

| 樣本 | reps | normal CPU 中位 | fast CPU 中位 | 加速 | 產出 normal→fast |
|---|---:|---:|---:|---:|---|
| r25_ezhengyin（224K） | 3 | 1.027s | 0.894s | 1.150× | 15 檔、4,549→4,577 行 |
| b_Othello（1.2M） | 2 | 10.161s | 9.051s | 1.123× | 92 檔、18,179→18,254 行 |

- 產出 bytes 亦增加（176,336→177,093；852,835→855,749），
  與跳過結構化/簡化的預期一致；未量化產出品質差異。
- `fast_timing.json` 的 wall-clock（含載入+analyze+decompile，
  ezhengyin 3 reps 中位 normal 14.62s / fast 14.28s，單次
  10.5–18.6s 浮動）噪聲大於效應，不作加速證據。
- 原計畫 5–6 支樣本只完成 2 支（前代理中斷）；stealthbot/
  sams/abhoym_Library/PhotoDemon 未測，列未解。結論僅限
  「decompile 階段 CPU 約快 12–15%（2 支）」。

## 3. 混淆器編譯驗證替代：VB 語法檢查器

新增 `validate_vb_syntax_text` / `validate_vb_syntax_dir`
（`syntax_block.py` 為檢查器本體副本）與 CLI
`--vb-syntax-check DIR`；`verify_obfuscation` 串接檢查。
明標：靜態語法/結構檢查，非 VB6 編譯器；型別檢查、控件
屬性、參照解析未做，通過不保證可編譯。

檢查範圍：字串閉合、括號平衡、設計器 Begin/End、Sub/
Function/Property/Type/Enum/If/For/Do/While/Select/With/
#If 區塊配對與巢狀、Else/ElseIf/Case 位置、Exit 目標、
程序/參數/宣告名關鍵字誤用、Declare 缺 Lib、同檔程序重名
（Property Get/Let/Set 同名合法）、GoTo/GoSub/On Error
標籤存在、跨檔混淆改名（ObfG####/ObfDec*）引用有定義。

驗證證據：

- 8 支新樣本真源（GT）全過：51 檔、13,146 項檢查、錯誤 0、
  警告 0（`syntax_gt.json`），零誤報。
- 真源混淆實測（r26_calculator）：全域改名 8、區域改名 12、
  字串編碼 58，還原驗證 1,343 項通過（含語法檢查 1,226 項）
  （`obfuscate_calculator_verify.json`）。
- 回歸發現（重要）：round24 D 真樣本測試（AddressOMatic
  反編譯→混淆→驗證）初版失敗——反編譯產出 `MRandom.bas`
  本身 If 與 Select Case 交錯閉合（Case 出現在 If 內、
  End Select 在 End If 前），檢查器判定正確，但來源既有
  錯誤不應算混淆失敗。`verify_obfuscation` 改差分判定：
  以正規化（去檔:行、改名識別字歸一）多重集比對來源與
  產出錯誤，只擋混淆新引入者；完整清單仍以 `syntax` /
  `syntax_source` 揭露。獨立 `--vb-syntax-check` 維持嚴格。
  此交錯產出本身是反編譯品質問題，非 D 線引入，列未解
  供整合者知悉（未在本線修反編譯結構化）。

## 4. 新樣本量化（`quantify_r26.py`）

下載 14 包（`samples_dl/`），納入有 exe+GT 源碼配對的
8 支（`samples_r26/`，meta 與雜湊見 `samples_r26/meta.json`；
dbViewer 根目錄另一 exe 為同專案重複，未納入；其餘包無
配對未納入）。口徑沿用 round21 final full，D 線無量測
口徑變更；此口徑量設計器/控件屬性，非程式碼邏輯正確率。
8 支皆 VB6 native。

| 樣本 | 大小 | correct/approx/fail（raw） | den |
|---|---:|---|---:|
| r26_agenda | 114,688 | 650/10/0 | 660 |
| r26_attendance | 131,072 | 464/10/4 | 478 |
| r26_calculator | 65,536 | 391/1/0 | 392 |
| r26_checkboxcombo | 20,480 | 13/0/0 | 13 |
| r26_dbviewer | 45,056 | 102/5/0 | 107 |
| r26_geometry | 40,960 | 548/1/0 | 549 |
| r26_divxplayer | 53,248 | 108/2/0 | 110 |
| r26_library | 237,568 | 1,508/3/0 | 1,511 |
| 合計 raw | | 3,784/32/4 | 3,820 |
| 合計 conservative | | 3,798/18/4（99.42%） | 3,820 |

- baseline（round25）與 patched 逐樣本、逐項完全相同
  （`quantify_baseline.json` / `quantify_patched.json`），
  D 線變更（API 宣告 3 支、語法檢查器）未影響量化結果。
- fail 4 項：Attendance frmIncoming/frmOutgoing 各 2 條
  Line 的 position Y 偏差（如期望 (258,60) 實際 (258,68)），
  baseline 同樣存在，非 D 線回歸，未在本線修。
- approx 主因：OCX class_appearance 近似繪製、font 有資料
  但無文字指令可驗；approx/candidate 不算 correct（口徑
  既定，conservative 已含 classifier 判定 14 項）。

## Tests

- 新增 `round26_d_work/test_round26_d.py` 17 項全過：API
  修正 4、語法檢查器 12（含交錯 If/Select 偵測、差分判定、
  混淆產出通過+未定義引用被抓）、Fast 開關形狀 1。
- 回歸（VB6_TOOL 指開發副本）：round24 D 17 項全過
  （差分修正後；修正前 1 項失敗即上述交錯案例）、
  round21 D 20 項全過。
- CLI 煙霧：`--vb-syntax-check` 對 r26_calculator 真源
  通過（2 檔 1,031 項，rc=0），`--help` 含新選項與明標。
- patch 乾淨套用到 round25 baseline 副本、結果與開發副本
  逐位元組相同、`py_compile` 通過。

## 交付檔

- `reports/round26_d.patch`（457 行，SHA-256
  `525c204fa34ef484c149697c796544751ba28a13fb49eb6a13c3b5a14cda5087`；
  只含 `work/vb6_tool.py` 變更，相對 round25 baseline）
- `reports/round26_d_diag.md`（本檔）
- `reports/round26_d_work/`（開發副本、tests、量化/稽核
  JSON、樣本與 GT、Wine 標頭；patch 不含樣本二進位）

整合提示：test 移 `tests/test_round26_d.py`、樣本移
`samples/` 後須同步改 `quantify_r26.py` 路徑；
`api_audit.py` 寫死測 work 本體（baseline 稽核），patched
稽核以 sed 變體產生 `api_audit_patched.json`。

## 未解

- API：11 支 Wine 無對應（除 IsValidURL 外）未稽核；
  753 支參數型別未逐支人工核對；抽樣 133 列待人工複核。
- Fast：僅 2 支樣本、decompile CPU 口徑；大樣本
  （stealthbot/sams/Library/PhotoDemon）與 wall-clock
  加速未證實；Fast 產出品質差異未量化。
- 語法檢查器非真編譯：型別/參照/控件屬性未驗證，混淆
  產出仍不保證 VB6 可編譯；Windows 真機/GUI 未測。
- 反編譯產出 If/Select 交錯（AddressOMatic MRandom.bas）
  為既有品質問題，D 線只揭露未修。
- Attendance Line position 4 項 fail（baseline 既有）未修。
- 其餘下載包（ADO/AppSpy/CSV/CrystalReport/Email/Hotel
  等）無 exe+GT 配對，未納入量化。

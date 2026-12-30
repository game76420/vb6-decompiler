# VB6 反編譯器第二十四輪 D 線：API 原型庫＋雙方案/Fast＋原始碼混淆器

基線 `round23_baseline/vb6_tool.py`（60,058 行），開發於
`reports/round24_d_work/vb6_tool.py`（62,578 行，+2,520 行）副本，
未改 `work/` 本體。產出 `reports/round24_d.patch`
（2,846 行、139,977 B、SHA-256
`f3139fce55159688d6e2bddb62b565d7871c22fb64fa235d2f46bb76696bb137`，
已驗證套回基線逐位元組重現副本）與 `tests/test_round24_d.py`。
只靜態分析、不執行任何樣本。

## 1) API 原型庫

依公開 Win32 API 知識自寫（不抄競品資料庫），結構化原型
**753 支**（舊手寫 Declare 表約 25 支），每支含 dll、參數名/型別/
ByVal-ByRef、回傳型別、VB 名與 Alias：

| dll | 支數 | dll | 支數 |
|---|---|---|---|
| user32 | 189 | ws2_32 | 30 |
| kernel32 | 171 | shlwapi | 28 |
| gdi32 | 98 | ole32 / oleaut32 | 25 / 25 |
| advapi32 | 53 | winmm | 17 |
| shell32 | 32 | wininet | 16 |
| comctl32 / comdlg32 | 13 / 10 | winspool | 10 |
| mpr 7、psapi 6、iphlpapi 5、version 4、crypt32 4、msimg32 3、urlmon 3、powrprof 2、netapi32 1、ntdll 1 | | | |

慣例明標：控制代碼/指標 Long、輸出結構 ByRef As Any（呼叫端傳
UDT 首欄或 ByVal 0& 視 API 而定）、字串緩衝 ByVal As String、
W 版寬字串指標 Long（StrPtr）、`select` 因 VB 關鍵字改名
`api_select` Alias "select"、A/W 版以無尾綴 VB 名＋Alias 宣告
（如 `MessageBox` Alias "MessageBoxA"）。

套用點：

- **Declare 還原**：原型庫併入 `_KNOWN_API_DECLARES`
  （999 個鍵，匯出名與 VB 名皆可查），
  `recover_dll_declares_from_binary` 命中原型時輸出完整參數
  Declare，不再是無參數骨架（測試以字串池 dll/api 對驗證
  RegOpenKeyExA 帶 phkResult）。
- **呼叫註解**：P-Code（`decompile_pcode_to_vb` 回傳前）與
  Native（`native_method_bodies_from_object` 回傳前）還原行中
  呼叫已知 API 者行尾加 `' [API原型] 名稱 Lib "dll" (參數) As 回傳`。
  排除：Declare 行、純註解、字串內容、成員存取（obj.X）、賦值行、
  與 VB 關鍵字/內建函式同名者（Select/Beep/GetObject，文字無法
  區分，不標；Declare 還原仍依二進位證據套用原型）。
- **CLI**：`--api-proto NAME`（接受 MessageBox/MessageBoxA、
  大小寫不敏感；查無回傳碼 1）、`--api-proto-list [DLL]`。

未驗證：753 支未逐支對 MSDN 原型核對，參數名/型別為 VB6 社群
慣用寫法，個別 API 可能有 ByVal/ByRef 或型別寬度出入，使用前
應自行核對；varargs API（如 wsprintfA）VB6 Declare 無法表達，
未收錄。

## 2) 雙方案 / Fast

- `--decompile-scheme stack|nostack`（預設 stack）：stack 為既有
  虛擬堆疊求值；nostack 為 P-Code 逐指令 1:1 譯行
  （`decompile_pcode_nostack`，每行註解含 offset/opcode/運算元，
  字串/分支目標/API 名可解析時附註），不做堆疊摺疊、不做方法
  結構對位，明標非可編譯還原，定位對照/快速檢視。
- `--fast`：跳過明列昂貴分析（`FAST_SKIPPED_ANALYSES`）：
  P-Code 控制流結構化（Select Case 折疊/If-Do 結構化/清理/二次
  簡化）、P-Code 欄位型別還原、P-Code 方法結構對位、Native
  欄位型別還原、Native 結構精修、Native 方法名結構對位。
  CLI 啟動與 decompile 完成時印方案/Fast 跳過清單與耗時。
- **GUI**：Code 頁工具列加「方案」下拉（stack/nostack）與
  「Fast（跳過昂貴分析）」勾選，切換清快取重顯示當前程序；
  CLI `--decompile-scheme/--fast` 亦作 GUI 初始值。Xvfb 冒煙
  驗證選項存在且狀態正確；真機 GUI 未測。

真樣本量測（同程序內 analyze/decompile 分開計時，單次量測、
含噪聲）：

| 樣本 | 方案 | analyze | decompile | 原始碼行數 | API 註解 |
|---|---|---|---|---|---|
| AddressOMatic（P-Code，28,672 B） | stack | 0.50s | 1.49s | 448 | 7 |
| 同上 | nostack | 0.61s | 1.72s | 670 | 6 |
| 同上 | stack+fast | 0.60s | 1.81s | 456 | 5 |
| tw_EasyCal（Native） | full | 0.69s | 4.10s | 777 | 0 |
| 同上 | fast | 0.52s | 3.02s | 777 | 0 |
| r23_connect4（Native） | full | 1.03s | 5.10s | 636 | 0 |
| 同上 | fast | 0.82s | 5.38s | 636 | 0 |

誠實結論：兩路輸出差異可量測（nostack 行數 +50%、fast 行數/
註解數不同）；但 **fast 在小樣本未穩定加速**（AddressOMatic 與
connect4 反而較慢，跳過項占比小、量測噪聲主導；EasyCal 快
26%）。Native 兩樣本 fast 前後原始碼行數相同、API 註解 0 處
（還原行未出現 Win32 API 名，多為 MSVBVM 執行期呼叫），不宣稱
Native 註解/加速已在真樣本證實。大樣本（PhotoDemon 級）fast
效益未測。

## 3) 產生混淆器

`--obfuscate-src DIR --obfuscate-out DIR
[--obfuscate-string-mode xor|chr] [--obfuscate-verify]`，
函式 `obfuscate_vb_source_dir` / `verify_obfuscation`。

- 處理 .bas/.frm/.cls/.ctl 文字（讀取 utf-8→cp950→cp1252
  依序嘗試，輸出 utf-8），其餘檔案原樣複製，檔名不變；
  輸出至新資料夾，拒絕輸出為來源本身或其子資料夾，原檔不動
  （測試以雜湊驗證）。
- 改名：使用者程序（非事件）、模組變數/常數、區域變數、參數
  （全域 ObfG####、區域 ObfL####，確定性順序，區域作用域優先）。
  保留：關鍵字、內建函式、API 原型名、Declare 名、控件名與
  事件程序名（cmdGo_Click/Form_Load 等）、Main、表單/類別公開
  成員（經 obj.成員 存取者）、WithEvents 變數、設計器區
  （Begin/End 屬性）、Attribute 行、標籤、Type 欄位、Enum
  成員、具名引數名、成員存取名。
- 字串加密：xor（預設，`ObfDec24("十六進位", 90)`＋每檔注入
  Private 解碼函式，UTF-16 碼元 XOR）或 chr（Chr$/ChrW$ 串接）。
  Const 字串、Optional 預設值、Declare Lib/Alias 字串因 VB
  語法須為常數而保留並計數明標。
- 對照表 `obfuscation_map.json`：全域/區域改名、每筆字串
  原值與編碼式、跳過計數。**含原名與原字串，屬敏感檔，勿隨
  混淆後原始碼散布**（CLI 與 JSON 內皆明標）。
- 還原驗證（混淆後自動跑，`--obfuscate-verify` 可單獨跑）：
  全域/區域新名出現且原名不再以識別字出現、每筆字串解碼值
  與原值一致且編碼式在輸出檔、事件名保留；竄改輸出可偵測
  （測試涵蓋）。

實測：合成 .bas+.frm+.cls（xor/chr 兩模式）驗證通過；
真樣本 AddressOMatic decompile 輸出（15 檔）混淆：全域改名 9、
區域改名 26、字串加密 8、還原驗證 48 項通過。

明標限制：**只處理原始碼文字、不保證可編譯（本環境無 VB6
編譯器驗證）**；跨模組以 `模組.程序` 形式呼叫的公開程序、
`CallByName`/晚期繫結以字串指定名稱、Type/Enum 內部名稱、
ReDim 未宣告變數等不在改名範圍，混淆後須人工檢查；
控制流混淆、假程式碼插入未做。

## 測試

- `tests/test_round24_d.py` 17 項全過（原型庫結構/查詢/Declare/
  註解排除、stack vs nostack、fast 跳過結構化、混淆 xor/chr/
  竄改偵測/原檔不動、CLI、真樣本三方案＋decompile 輸出混淆
  還原），7.4 秒。
- 回歸抽查 `test_round3_pcode`＋`test_round23_d` 29 項全過。
- GUI Xvfb 冒煙：方案下拉與 Fast 勾選存在、初始狀態正確。
- 未跑全套回歸與量化（整合輪處理）；API 註解為新增行尾註解，
  可能影響以行文字比對的量化口徑，整合時留意。

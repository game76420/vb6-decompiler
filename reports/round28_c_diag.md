# 第二十八輪 C 線診斷：API 結構欄位與回呼簽章補齊

## 結論

- 結構庫 92 個、欄位 648 個；回呼型別 17 個（VB 函式簽章
  16 個＋COM 介面型 1 個）。753 支原型的 256 個 `As Any`
  參數逐一分類完畢：對應結構定義 205 個、緩衝/陣列/泛型/
  不透明分類明列 51 個、未分類 0。另補非 `As Any` 型別的
  結構參數 9 項（打包/指標）與回傳結構 2 項，參數結構對應
  表共 214 項；參數回呼對應 11 項、結構欄位回呼對應 10 項。
- 核對來源：結構與回呼定義以公開文件知識撰寫（每結構標
  公開標頭名）；其中 68 個結構的欄位名/順序以第26輪本地
  Wine 標頭機器核對相符，24 個本地標頭集無此結構（windef/
  minwindef/guiddef/oaidl/iptypes 等標頭未在下載集內），僅
  公開文件知識、證據強度較低，明標於下。大小以 VB6 UDT
  對齊規則計算、與公開文件已知 32 位元 C 大小逐一核對：
  91 個相符，1 個已知差異（SHQUERYRBINFO，見下）。
- work 本體未修改（84,983 行，SHA-256
  `e6ad916eb9b1cb0d1c4648e30455a87e432209988fcfd88d358912c612af5a85`，
  與 round28_baseline 相同）；開發副本 86,020 行（+1,037），
  SHA-256
  `0dda0f4a936f4ee8e4d4a16de00e06fc27fe637ad817e7235e981718208bfe5f`。
  樣本只靜態分析、絕不執行。

## 1. 結構庫（`_API_STRUCT_RAW`，92 個/648 欄位）

每結構含：欄位表（名/型別/陣列長度；型別 Long/Integer/
Byte/Currency/固定長度 String*N/巢狀結構）、公開標頭名、
備註（union、變長、cbSize 須填 LenB、對齊 caveat 等）。
大小由 `_api_struct_size` 依 VB6 UDT 對齊（欄位 min(大小,4)
對齊、尾端補齊）計算，與 32 位元 C 佈局一致。

覆蓋範圍（依參數需求）：kernel32（SECURITY_ATTRIBUTES、
STARTUPINFOA、PROCESS_INFORMATION、FILETIME、OVERLAPPED、
PROCESSENTRY32/MODULEENTRY32/THREADENTRY32、
WIN32_FIND_DATAA、MEMORY_BASIC_INFORMATION、OSVERSIONINFOA
＋EXA、SYSTEM_INFO、MEMORYSTATUS/EX、SYSTEMTIME、
TIME_ZONE_INFORMATION、LARGE/ULARGE_INTEGER）、user32/gdi32
（WNDCLASSA、MSG、RECT、POINTAPI、SIZE、WINDOWPLACEMENT、
FLASHWINFO、PAINTSTRUCT、INPUT＋MOUSE/KEYBD/HARDWAREINPUT、
TRIVERTEX、GRADIENT_RECT/TRIANGLE、BLENDFUNCTION、DEVMODEA、
LOGFONTA、LOGBRUSH、LOGPEN、TEXTMETRICA、LOGPALETTE＋
PALETTEENTRY、DOCINFOA、BITMAP、BITMAPINFO＋HEADER＋
RGBQUAD）、advapi32（LUID、LUID_AND_ATTRIBUTES、
TOKEN_PRIVILEGES、SERVICE_STATUS、SID）、shell32/comctl32
（SHELLEXECUTEINFOA、BROWSEINFOA、SHFILEOPSTRUCTA、
SHFILEINFOA、NOTIFYICONDATAA、SHQUERYRBINFO、
INITCOMMONCONTROLSEX）、comdlg32（OPENFILENAMEA、
CHOOSECOLORA、CHOOSEFONTA、PRINTDLGA、PAGESETUPDLGA、
FINDREPLACEA）、OLE（GUID、PICTDESC、VARIANT、SAFEARRAY＋
SAFEARRAYBOUND）、winmm（JOYINFO、JOYCAPSA）、ws2_32
（WSADATA、SOCKADDR、SOCKADDR_IN、IN_ADDR、FD_SET、TIMEVAL、
HOSTENT）、wininet（URL_COMPONENTSA）、psapi
（PROCESS_MEMORY_COUNTERS）、winspool（PRINTER_DEFAULTSA、
DOC_INFO_1A）、mpr（NETRESOURCEA）、iphlpapi
（IP_ADAPTER_INFO＋IP_ADDR_STRING、MIB_IPADDRTABLE＋ROW、
IP_OPTION_INFORMATION、ICMP_ECHO_REPLY）、crypt32
（DATA_BLOB、CRYPTPROTECT_PROMPTSTRUCT）。

未被參數/回傳/相依直接引用的 6 個為刻意保留的變體/替代
佈局，備註有標明：BITMAP（GetObjectA 泛型輸出之一）、
GRADIENT_TRIANGLE（GradientFill 另一模式）、KEYBDINPUT/
HARDWAREINPUT（INPUT union 其他分支）、OSVERSIONINFOEXA
（GetVersionExA 擴充版）、SOCKADDR_IN（SOCKADDR 實際常用型）。

### 大小核對（稽核腳本人工表逐一比對）

91/92 與公開文件已知大小相符（如 OPENFILENAMEA 88、
STARTUPINFOA 68、WIN32_FIND_DATAA 320、DEVMODEA 156、
NOTIFYICONDATAA 508、WSADATA 400、IP_ADAPTER_INFO 640、
JOYCAPSA 404、TEXTMETRICA 56、TIME_ZONE_INFORMATION 172）。
已知差異 1 個：SHQUERYRBINFO 的 C 大小 24（__int64 對齊
8），VB UDT 計算 20（Currency 對齊 4）；結構備註明標傳入
前以 LenB 核對、cbSize 填實際值，未假裝相符。

### Wine 標頭欄位核對（`round28_c_work/struct_audit.py`）

方法（可重跑）：解析第26輪 Wine 標頭 51 檔的 typedef
struct 欄位名序列，檢查本庫欄位名（小寫）是否為標頭序列的
子序列（union 內欄位、巨集陣列長度等解析假象以人工對照
排除；INPUT.dwType↔C 的 type、PICTDESC union 欄位名等
3 處命名差異在稽核腳本明列對照）。

| 項目 | 數量 |
|---|---:|
| 結構總數／欄位總數 | 92／648 |
| Wine 標頭欄位名/順序核對相符 | 68 |
| 核對不符 | 0 |
| 本地標頭集無此結構（僅公開文件知識） | 24 |

24 個僅公開文件知識者：POINTAPI、RECT、SIZE、SYSTEMTIME、
LARGE_INTEGER、ULARGE_INTEGER、GUID、SECURITY_ATTRIBUTES、
WIN32_FIND_DATAA、VARIANT、SAFEARRAYBOUND、SAFEARRAY、
SOCKADDR、IN_ADDR、SOCKADDR_IN、FD_SET、TIMEVAL、HOSTENT、
IP_ADDR_STRING、IP_ADAPTER_INFO、MIB_IPADDRROW、
MIB_IPADDRTABLE、IP_OPTION_INFORMATION、ICMP_ECHO_REPLY。
其大小仍全數通過上表人工大小核對；欄位名/順序未經本地
標頭機器證明，明標。

## 2. 參數對應（256 個 As Any 全分類）

| 分類 | 數量 |
|---|---:|
| As Any 參數總數（212 支 API） | 256 |
| 對應結構定義（含結構陣列，如 Polygon.lpPoints→POINTAPI[]） | 205 |
| 緩衝（位元組/資料緩衝，如 ReadFile.lpBuffer） | 29 |
| 陣列（純量陣列，如鍵盤狀態 Byte[256]、HANDLE 陣列） | 7 |
| 泛型（依訊息/型別/等級而定，如 SendMessageA.lParam、EnumPrintersA.pPrinterEnum） | 13 |
| 不透明（SECURITY_DESCRIPTOR 自相對變長） | 2 |
| 未分類 | 0 |

（緩衝/陣列/泛型/不透明合計 51，逐項分類文字在
`_API_PARAM_GENERIC`；上表分項依分類文字首詞計數。）

另補非 `As Any` 的結構參數 9 項：AlphaBlend.blendFunction
→BLENDFUNCTION（ByVal Long 打包）、inet_ntoa.inAddr→IN_ADDR
（打包）、SafeArray* 的 psa→SAFEARRAY（7 支，ByVal Long
指標）。回傳結構 2 項：gethostbyname/gethostbyaddr→HOSTENT
（回傳指標）。參數結構對應表合計 214 項，稽核逐項驗證鍵
存在於原型、結構存在於結構庫。

## 3. 回呼簽章（17 個型別）

VB 簽章 16 個（標準模組 Function/Sub 形狀、參數全 ByVal、
AddressOf 取址）：WNDPROC、DLGPROC、TIMERPROC、WNDENUMPROC、
HOOKPROC、LPTHREAD_START_ROUTINE、LPTIMECALLBACK、
BFFCALLBACK、LPOFNHOOKPROC、LPCCHOOKPROC、LPCFHOOKPROC、
LPPRINTHOOKPROC、LPSETUPHOOKPROC、LPPAGESETUPHOOK、
LPPAGEPAINTHOOK、LPFRHOOKPROC。COM 介面型 1 個：
IBindStatusCallback（URLDownloadToFileA/Cache 的 lpfnCB 是
介面指標、非函式指標，vb_signature 為空、備註明標 VB6 須
Implements 或傳 0）。

使用處對應：參數回呼 11 項（CreateThread.lpStartAddress、
CallWindowProcA.lpPrevWndFunc、SetTimer.lpTimerFunc、
EnumWindows/EnumChildWindows.lpEnumFunc、
SetWindowsHookExA.lpfn、DialogBoxParamA/CreateDialogParamA.
lpDialogFunc、timeSetEvent.lpTimeProc、URLDownloadToFileA/
Cache.lpfnCB）；結構欄位回呼 10 項（WNDCLASSA.lpfnWndProc、
BROWSEINFOA.lpfn、OPENFILENAMEA/CHOOSECOLORA/CHOOSEFONTA/
FINDREPLACEA 的 lpfnHook、PRINTDLGA 兩 hook、PAGESETUPDLGA
兩 hook）。mciSendStringA.hwndCallback 是視窗代碼、非回呼，
未誤標（有測試）。

## 4. 程式介面

新增（開發副本 `vb6_tool.py`，接在原型庫之後）：

- `api_struct(name)` / `api_struct_names()`：查結構（大小寫
  不敏感），回傳欄位/大小/標頭/備註/相依/回呼欄位。
- `api_struct_type_block(name, include_deps=True)`：產生 VB6
  `Public Type` 宣告（相依結構先行去重、回呼欄位加註解、
  固定字串與陣列欄位正確輸出）。
- `api_param_struct(api, param)` / `api_param_generic(api,
  param)` / `api_return_struct(api)`：參數/回傳結構對應。
- `api_callback(name)` / `api_callback_names()` /
  `api_param_callback(api, param)`：回呼簽章查詢。
- `format_api_prototype` 附加結構/回呼/泛型/回傳結構行
  （如 `--api-proto CreateProcessA` 列 4 個參數結構）。
- CLI：`--api-struct NAME`、`--api-struct-list`、
  `--api-callback NAME`、`--api-callback-list`（查無回傳碼
  1；`--help` 有說明）。

未改動：753 支原型參數/回傳本身（第27輪核對結果不動）、
Declare 產生、混淆器與其他分析路徑。

## Tests

- 新增 `tests/test_round28_c.py` 13 項全過（VB6_TOOL 指開發
  副本）：結構庫計數/已知大小/查詢/Type 產生（含相依順序、
  固定字串、陣列、回呼註解）5、As Any 256 全分類
  （205/51）1、參數對應樣本與對應表一致性 2、回呼庫/
  簽章全 ByVal/參數對應（含 hwndCallback 不誤標）3、
  format 附加行與 CLI（查/列/查無碼 1/help）3。整合後以
  `VB6_TOOL=work/vb6_tool.py` 可跑。
- 回歸（VB6_TOOL 指開發副本）：`test_round27_c`＋
  `test_round26_d` 共 29 項全過。
- 稽核 `struct_audit.py` 重跑結果如上（錯誤 0），輸出
  `struct_audit.json`/`struct_audit.log` 在工作目錄。
- patch 乾淨套用到 round28 baseline 副本、結果與開發副本
  逐位元組相同、`py_compile` 通過。

## 交付檔

- `reports/round28_c.patch`（1,067 行，SHA-256
  `4e38c1dc27886be5a2919138e9af4b3311b0a18a229bf70c45a9b807126164ec`；
  路徑 a/vb6_tool.py b/vb6_tool.py，相對 round28_baseline）
- `reports/round28_c_diag.md`（本檔）
- `tests/test_round28_c.py`（13 項）
- `reports/round28_c_work/`（開發副本、`struct_data.py`
  資料來源、`gen_block.py` 區塊產生器、`struct_audit.py`
  稽核腳本可重跑＋JSON/log；不含樣本二進位）

## 未解

- 24 個結構欄位名/順序僅公開文件知識、未經本地 Wine 標頭
  機器核對（標頭不在第26輪下載集）；大小已全數核對。
- SHQUERYRBINFO 的 VB UDT 大小（20）與 C（24）對齊差異
  未解（VB6 UDT 無法指定 8 位元組對齊；備註明標以 LenB
  核對、cbSize 填實際值），真機行為未驗證。
- 變長結構（LOGPALETTE、BITMAPINFO、TOKEN_PRIVILEGES、
  SID、SAFEARRAY、MIB_IPADDRTABLE）只給固定部＋1 元素
  佈局，實際緩衝擴大由呼叫端負責，備註明標。
- union 結構（INPUT、PICTDESC、OVERLAPPED、DEVMODEA、
  NOTIFYICONDATAA、SHELLEXECUTEINFOA、VARIANT）以最大/
  常用分支佈局表示，union 語意在備註說明，非完整 union
  型別系統。
- 泛型參數 51 個未給結構定義（依訊息/型別/等級而定的
  本質限制），如 GetTokenInformation 的 TOKEN_* 結構、
  EnumPrintersA 的 PRINTER_INFO_* 未收錄。
- 回呼簽章未在 Windows 真機以 VB6 編譯/執行驗證（本機無
  Wine/VB6，沿第27輪結論）；HOOKPROC 的 lParam 佈局依
  idHook 而定、CBT/WH_* 專用結構（CBT_CREATEWND 等）未收錄。

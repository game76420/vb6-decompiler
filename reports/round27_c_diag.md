# 第二十七輪 C 線診斷：API 參數逐支核對＋混淆器真編譯驗證路徑

## 結論

- API 原型 753 支全部逐支機器核對（Wine 標頭 742 支＋Wine
  無對應 11 支以公開文件知識人工表核對），參數共 2,056 個、
  逐一對位 2,051 個（argc 慣例差 2 支共 5 個參數跳過對位、
  argc 本身有核對），回傳 753 支全核對。參數/回傳真錯誤
  （hard）修正後 0；另抓到並修正 1 支真錯誤：
  `MessageBoxA`/`MessageBoxW` 的 VB 名碰撞（皆映射
  `MessageBox`，同模組同時宣告會重名編譯錯誤），W 版改保留
  全名 `MessageBoxW`。剩餘慣例差異 149 項逐項列於下（分組
  列明、完整清單在稽核 JSON），皆為 VB6 Declare 可用慣例、
  不修。
- 混淆器真編譯：本機環境不可行（Linux、無 Wine），未執行
  原版 VB6.EXE、不假裝編譯通過。改交付真編譯驗證路徑：
  編譯環境檢查＋編譯前檢查清單（本機可跑）＋Windows 一鍵
  診斷腳本產生器（使用者真機雙擊以自己的 VB6.EXE `/make`
  編譯產出原始碼、產出報告貼回；只編譯、不執行產出 exe）。
  真編譯結果待使用者真機回報，明標未驗證。
- work 本體未修改（80,705 行，SHA-256
  `0fca67ff1ee667ac7c61ce2a8e29877c870df53256ad95572ca411ac27688aaf`）；
  開發副本 81,121 行（+416），SHA-256
  `2f85df6ac00f0fcdd8430713b88f3823ba3352ae0d4ccc308e019896566c2672`。
  樣本只靜態分析、絕不執行；原版 VB6.EXE 未打包、未複製進
  本線任何交付檔。

## 1. API 參數逐支核對（`round27_c_work/api_param_audit.py`）

方法（可重跑）：稽核腳本以 ast 靜態擷取 `_API_PROTO_RAW`
（不執行主程式），解析第26輪下載的 Wine 標頭 51 檔
（`round26_d_work/wine_headers/`）宣告，逐支核對：

- 參數個數（argc）、回傳型別類別（void/32/16/8 位元/
  float/double/64 位元/指標/字串指標）；
- 每參數 C 型別類別 vs VB 型別與 ByVal/ByRef：值型別誤作
  ByRef、指標誤作 ByVal Integer/Byte、寬字串（LPCWSTR/BSTR）
  誤作 VB String（ANSI 轉換）、ANSI 字串、float/double/64
  位元堆疊寬度、結構以值傳遞、回呼指標、ByVal As Any
  （VB6 不合法）；
- DLL 欄位 vs 標頭預期 DLL 集合；VB 名碰撞；參數名 VB
  關鍵字；W 版函式 String 參數。
- Wine 無對應 11 支（`IsValidURL`、`OleCreatePictureIndirect`、
  `OleLoadPicture`、`RtlMoveMemory`、`RtlZeroMemory`、
  `StrCatA`、`StrCmpA`、`StrCmpIA`、`StrCpyA`、
  `URLDownloadToCacheFileA`、`URLDownloadToFileA`）以公開
  文件原型知識建人工表逐支核對（腳本 `MANUAL` 表），證據
  強度低於本地標頭，明標。

重跑方式（在 `reports/round27_c_work/`）：

```
python3 api_param_audit.py                                  # 開發副本
python3 api_param_audit.py --tool ../../round27_baseline/vb6_tool.py \
    --out api_param_audit_baseline.json                     # 基線
python3 api_param_audit.py --tool ../../work/vb6_tool.py    # 整合後
```

量化（基線與修正後參數/回傳分級相同，差異只在 VB 名碰撞）：

| 項目 | 數量 |
|---|---:|
| 原型總數 | 753（24 個 DLL，user32 189、kernel32 171、gdi32 98、advapi32 53、其餘 1–32） |
| 核對支數 | 753/753（Wine 742＋人工表 11，無來源 0） |
| 參數總數／逐一對位 | 2,056／2,051（argc 差跳過 5） |
| 參數分級 | ok 1,908、convention 141、hard 0（原始 hard 2 經裁決為慣例，見下） |
| 回傳分級 | ok 749、convention 4、hard 0 |
| DLL 欄位不符 | 0（`OpenProcessToken`/`OpenThreadToken` 在 processthreadsapi.h 但實屬 advapi32，原型庫正確） |
| VB 名碰撞 | 基線 1 組（MessageBoxA/W）→ 修正後 0 |
| 關鍵字參數名 | 0（`Name` 為情境關鍵字、VB6 可作參數名，不計） |
| 修正支數 | 1 支（MessageBoxW VB 名；參數型別本身無真錯誤可修） |

參數型別分佈：Long 1,462、String 315、Any 256、Integer 16、
Byte 7（無 Single/Double/Boolean/Currency 參數，與 Wine
宣告中無 float/double/64 位元值參數相符）；回傳分佈：
Long 712、Sub 32、Integer 8、Currency 1。

### 修正的真錯誤（1 支）

`MessageBoxW`：`_build_api_prototypes` 把 A/W 後綴一律剝除，
`MessageBoxA` 與 `MessageBoxW` 皆映射 VB 名 `MessageBox`
（Alias 分別為 A/W），同一模組同時宣告兩支會重名、VB6
編譯錯誤；舊手寫 Declare 表本來是 `MessageBoxW` 全名，
原型庫併入時覆蓋成碰撞。修正：`_API_VB_NAME_OVERRIDE` 加
`"MessageBoxW": "MessageBoxW"`（保留全名、無 Alias），A 版
維持通用名 `MessageBox`；查詢 `MessageBox`→A 版、
`MessageBoxW`→W 版不變。庫內其餘 752 支無 VB 名碰撞
（`CommandLineToArgvW` 無 A 版對手，映射
`CommandLineToArgv` 無碰撞）。

### 原始 hard 2 項的人工裁決（慣例、不修）

- `SendMessageA.lParam`：C 為 LPARAM 值，VB 作 `lParam As
  Any`（ByRef）是 VB API Viewer 慣例——傳結構/字串位址，
  數值時呼叫端以 `ByVal` 覆寫。
- `WriteConsoleA.lpBuffer`：C 為 `const void *`，緩衝實為
  ANSI 文字，`ByVal lpBuffer As String` 為 API Viewer 慣例。

### 剩餘慣例差異 149 項（逐項列明）

完整逐項清單在 `round27_c_work/api_param_audit_patched.json`
的 `convention` 陣列；以下分組列明，134 項同類者列出全部
函式.參數名：

1. 指標以 `ByRef Long` 宣告（傳變數位址，輸出參數慣例；
   呼叫端傳 Long 變數，語意正確）134 項：
   AdjustTokenPrivileges.ReturnLength、CoCreateInstance.ppv、
   CoGetClassObject.ppv、CommandLineToArgvW.pNumArgs、
   CreateDIBSection.ppvBits、CreateErrorInfo.pperrinfo、
   CreateServiceA.lpdwTagId、CreateStreamOnHGlobal.ppstm、
   CreateThread.lpThreadId、CryptAcquireContextA.phProv、
   CryptCreateHash.phHash、CryptDecrypt.pdwDataLen、
   CryptDeriveKey.phKey、CryptEncrypt.pdwDataLen、
   CryptGenKey.phKey、CryptGetHashParam.pdwDataLen、
   CryptUnprotectData.ppszDataDescr、DoDragDrop.pdwEffect、
   DuplicateHandle.lpTargetHandle、EnumPrintersA.pcbNeeded、
   EnumPrintersA.pcReturned、EnumProcessModules.lphModule、
   EnumProcessModules.lpcbNeeded、EnumProcesses.lpidProcess、
   EnumProcesses.cbNeeded、ExtractAssociatedIconA.lpiIcon、
   ExtractIconExA.phiconLarge、ExtractIconExA.phiconSmall、
   GetAdaptersInfo.pOutBufLen、GetCharWidth32A.lpBuffer、
   GetComputerNameA.nSize、GetDefaultPrinterA.pcchBuffer、
   GetDiskFreeSpaceA.lpSectorsPerCluster、
   GetDiskFreeSpaceA.lpBytesPerSector、
   GetDiskFreeSpaceA.lpNumberOfFreeClusters、
   GetDiskFreeSpaceA.lpTotalNumberOfClusters、
   GetDlgItemInt.lpTranslated、GetErrorInfo.pperrinfo、
   GetExitCodeProcess.lpExitCode、
   GetFileSecurityA.lpnLengthNeeded、GetFileSize.lpFileSizeHigh、
   GetFileVersionInfoSizeA.lpdwHandle、
   GetFullPathNameA.lpFilePart、GetHGlobalFromStream.phglobal、
   GetIpAddrTable.pdwSize、GetScrollRange.lpMinPos、
   GetScrollRange.lpMaxPos、GetTokenInformation.ReturnLength、
   GetUserNameA.nSize、GetVolumeInformationA.lpVolumeSerialNumber、
   GetVolumeInformationA.lpMaximumComponentLength、
   GetVolumeInformationA.lpFileSystemFlags、
   GetWindowThreadProcessId.lpdwProcessId、
   HttpQueryInfoA.lpdwBufferLength、HttpQueryInfoA.lpdwIndex、
   InternetCanonicalizeUrlA.lpdwBufferLength、
   InternetGetConnectedState.lpdwFlags、
   InternetQueryOptionA.lpdwBufferLength、
   InternetReadFile.lpdwNumberOfBytesRead、
   InternetWriteFile.lpdwNumberOfBytesWritten、
   LoadRegTypeLib.ppTLib、LoadTypeLib.pptlib、
   LogonUserA.phToken、LookupAccountNameA.cbSid、
   LookupAccountNameA.cchReferencedDomainName、
   LookupAccountNameA.peUse、LookupAccountSidA.cchName、
   LookupAccountSidA.cchReferencedDomainName、
   LookupAccountSidA.peUse、OleCreatePictureIndirect.ppvObj、
   OleGetClipboard.ppDataObj、OleLoadPicture.ppvObj、
   OpenPrinterA.phPrinter、OpenProcessToken.TokenHandle、
   OpenThreadToken.TokenHandle、ProgIDFromCLSID.lplpszProgID、
   ReadFile.lpNumberOfBytesRead、RegConnectRegistryA.phkResult、
   RegCreateKeyExA.phkResult、RegCreateKeyExA.lpdwDisposition、
   RegEnumKeyExA.lpcName、RegEnumKeyExA.lpcClass、
   RegEnumValueA.lpcValueName、RegEnumValueA.lpType、
   RegEnumValueA.lpcbData、RegOpenKeyExA.phkResult、
   RegQueryInfoKeyA.lpcClass、RegQueryInfoKeyA.lpcSubKeys、
   RegQueryInfoKeyA.lpcMaxSubKeyLen、
   RegQueryInfoKeyA.lpcMaxClassLen、RegQueryInfoKeyA.lpcValues、
   RegQueryInfoKeyA.lpcMaxValueNameLen、
   RegQueryInfoKeyA.lpcMaxValueLen、
   RegQueryInfoKeyA.lpcbSecurityDescriptor、
   RegQueryValueExA.lpType、RegQueryValueExA.lpcbData、
   ReleaseSemaphore.lpPreviousCount、SHGetDesktopFolder.ppshf、
   SHGetMalloc.ppMalloc、SHGetSpecialFolderLocation.ppidl、
   SHGetValueA.pdwType、SHGetValueA.pcbData、
   SafeArrayAccessData.ppvData、SafeArrayGetElement.rgIndices、
   SafeArrayGetLBound.plLbound、SafeArrayGetUBound.plUbound、
   SafeArrayPutElement.rgIndices、SearchPathA.lpFilePart、
   SendMessageTimeoutA.lpdwResult、
   SetFilePointer.lpDistanceToMoveHigh、
   StgCreateDocfile.ppstgOpen、StgOpenStorage.ppstgOpen、
   StringFromCLSID.lplpsz、ToAscii.lpChar、
   UrlEscapeA.pcchEscaped、UrlUnescapeA.pcchUnescaped、
   VerQueryValueA.lplpBuffer、VerQueryValueA.puLen、
   VirtualProtect.lpflOldProtect、WNetEnumResourceA.lpcCount、
   WNetEnumResourceA.lpBufferSize、WNetGetConnectionA.lpnLength、
   WNetGetUserA.lpnLength、WNetOpenEnumA.lphEnum、
   WideCharToMultiByte.lpUsedDefaultChar、
   WriteConsoleA.lpNumberOfCharsWritten、
   WriteFile.lpNumberOfBytesWritten、WritePrinter.pcWritten、
   accept.addrlen、getpeername.namelen、getsockname.namelen、
   getsockopt.optlen、ioctlsocket.argp、recvfrom.fromlen。
2. POINT 以值傳遞拆 2 個 Long（argc +1）2 項：
   `WindowFromPoint`、`ChildWindowFromPoint`（第26輪已知）。
3. 8 位元值（BOOLEAN）以 ByVal Long 宣告（堆疊同寬）3 項：
   `SetSuspendState` 的 Hibernate/ForceCritical/
   DisableWakeEvent。
4. 8 位元回傳（BOOLEAN）以 Long 宣告 2 項：
   `SetSuspendState`、`IsPwrSuspendAllowed`。
5. 16 位元值以 ByVal Long 宣告 1 項：`GetFileTitleA.cbBuf`
   （WORD）；16 位元回傳以 Long 宣告 1 項：`GetFileTitleA`
   （short）。
6. 64 位元回傳以 Currency 宣告 1 項：`GetTickCount64`
   （VB6 無 Int64，同寬慣例）。
7. 4 位元組結構以值傳遞以 ByVal Long 打包 2 項：
   `AlphaBlend.blendFunction`（BLENDFUNCTION）、
   `inet_ntoa.inAddr`（in_addr）。
8. ANSI 字串以 ByVal Long 宣告 1 項：`gethostbyaddr.addr`
   （C 為 `const char *` 但實傳 IP 位元組，Long 正確）。
9. 上述人工裁決 2 項：`SendMessageA.lParam`、
   `WriteConsoleA.lpBuffer`。

合計 134+2+3+2+1+1+1+2+1+2 = 149 項，與稽核 JSON 一致。

### 稽核限制（明標）

- 機器分類依 C 型別類別與 typedef 表（ALG_ID、INTERNET_PORT、
  LSTATUS 等已依標頭 typedef 補入）；結構欄位層級、回呼
  函式簽章參數、有號/無號語意、輸出緩衝大小語意未核對。
- winbase.h 等標頭的 DLL 對應為集合核對（kernel32/advapi32
  皆可），該集合內的逐支 DLL 歸屬靠人工抽查（advapi32 53
  支名單全檢視無誤），非機器逐支證明。
- 人工表 11 支證據為公開文件知識，非本地標頭；其中
  `RtlZeroMemory` 標 ntdll（ntdll 有匯出；VB 慣例常寫
  kernel32，兩者皆可，未改）。
- 不宣稱人工逐字閱讀 2,056 個參數名語意；宣稱為機器逐支
  對位＋hard/review/慣例逐項人工裁決。

## 2. 混淆器真編譯驗證路徑

環境檢查結果（實測）：平台 Linux、無 Wine
（`which wine/wine64` 皆無）；`reference/vb6_archive/pe/`
有靜態提取的 VB6.EXE（1,880,064 B）但無 Wine 無法執行，
且原版專有、只供本地，本線未執行、未複製、未打包。
結論：本機真編譯不可行，依任務改做檢查清單＋一鍵診斷，
未假裝編譯通過。

新增（副本 `vb6_tool.py`，CLI 比照既有慣例、`--help` 有
說明）：

- `vb6_compile_env_check()` / `--vb-compile-env-check`：
  平台、Windows/Wine、VB6.EXE 候選（環境變數 `VB6_EXE`＋
  Windows 常見路徑）是否存在、`can_true_compile_here` 與
  原因；只 stat/which，絕不執行 VB6.EXE 或樣本。
- `vb6_precompile_checklist(dir)` / `--vb-precompile-check
  DIR`：逐項 pass/warn/fail——原始碼檔、.vbp 存在與引用檔
  存在（大小寫不敏感，Windows 檔名慣例）、Reference/Object
  外部參照清單（編譯機須已註冊）、第26輪 VB 語法檢查、
  Attribute VB_Name、.frm/.ctl 引用的 .frx/.ctx 存在、
  啟動點（Startup/Sub Main）、Declare DLL 清單、
  obfuscation_map.json 敏感提醒、本機真編譯環境。回傳含
  `true_compile: False` 與明標（清單通過不保證 /make 成功）。
- `write_vb6_compile_diagnostic(dir)` /
  `--write-vb6-compile-diagnostic DIR`：產生
  `VB6_compile_check.bat`（ASCII+CRLF，避免 cp950 亂碼）與
  `README_真編譯診斷.txt`（utf-8-sig 繁中說明）。腳本在
  Windows 真機：找使用者自己的 VB6.EXE（`VB6_EXE` 環境
  變數或常見安裝路徑）、找 .vbp（參數或同資料夾）、以
  `VB6.EXE /make 專案.vbp /out log` 編譯、把結束碼/log/
  產出 exe 是否存在與大小寫入 `VB6_compile_report.txt`
  供貼回；只編譯、不執行產出 exe，找不到 VB6/.vbp 時
  報告明寫原因。

實測證據：

- `--vb-compile-env-check`：Linux、Wine 無、VB6.EXE 未
  找到、可真編譯 False，原因 2 項明列。
- `--vb-precompile-check` 對第26輪真源
  `r26_calculator_source`（有 .vbp）：pass 7、warn 2
  （stdole2.tlb 外部參照、本機不可真編譯）、fail 0，
  rc=0。過程中抓到並修正檢查器 bug：`REALCALC.FRX` 大寫
  副檔名在 Linux 被誤判缺檔，改大小寫不敏感比對＋去重，
  已加回歸測試。
- `--write-vb6-compile-diagnostic diag_sample`：產生 .bat
  （2,926 B）與說明（1,318 B），範例在
  `round27_c_work/diag_sample/`。
- 混淆產出檢查清單：測試中混淆合成專案後清單通過、
  obfuscation_map.json 正確列 warn。

未驗證（明標）：VB6.EXE `/make` 真編譯本身未跑（無
Windows/Wine）；.bat 未在 Windows 真機執行；型別/參照/
控件屬性錯誤只能真編譯發現，待使用者真機貼回
`VB6_compile_report.txt` 後再裁決混淆產出可編譯性。

## Tests

- 新增 `tests/test_round27_c.py` 12 項全過（VB6_TOOL 指
  開發副本）：MessageBoxA/W 修正與全庫無碰撞 3、稽核慣例
  保留 1、環境檢查 1、編譯前清單 6（含缺引用檔 fail、
  無 .vbp warn、缺 .frx+語法錯誤 fail、.FRX 大小寫、
  混淆產出）、診斷產生器 1、CLI（--help/環境/清單/產生
  器）1。整合後以 `VB6_TOOL=work/vb6_tool.py` 可跑。
- 回歸（VB6_TOOL 指開發副本）：`test_round26_d`＋
  `test_round24_d` 共 34 項全過。
- patch 乾淨套用到 round27 baseline 副本、結果與開發副本
  逐位元組相同、`py_compile` 通過。

## 交付檔

- `reports/round27_c.patch`（455 行，SHA-256
  `9343acaa88c76b3e3d05c1f1dfce4a7cd78f61e5643ee38d189ca39e0c530ce2`；
  路徑 a/vb6_tool.py b/vb6_tool.py，相對 round27_baseline）
- `reports/round27_c_diag.md`（本檔）
- `tests/test_round27_c.py`（12 項）
- `reports/round27_c_work/`（開發副本、`api_param_audit.py`
  稽核腳本可重跑、baseline/patched 稽核 JSON 與 log、
  `diag_sample/` 診斷腳本範例；不含 VB6.EXE 或任何樣本
  二進位）

## 未解

- 真編譯未驗證：待使用者在 Windows 真機跑
  `VB6_compile_check.bat` 貼回報告，才能裁決混淆產出
  是否真可編譯；在此之前混淆器維持「語法檢查＋編譯前
  清單」等級，不宣稱可編譯。
- API 人工表 11 支證據弱於本地標頭（公開文件知識）；
  結構欄位/回呼簽章/有號語意未逐支核對（見稽核限制）。
- 慣例差異 149 項未改（皆可用慣例；若要與 C 型別完全
  對應需改呼叫端約定，屬產品決策未做）。

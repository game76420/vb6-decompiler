# 第二十九輪 C 線診斷：API 結構標頭核對與泛型參數

## 結論

- 結構庫 92→123 個、欄位 648→773 個；逐支證據等級：
  A（本地 Wine 標頭機器核對）103、B（公開 Wine 標頭/IDL
  線上核對）16、C（Microsoft Learn 公開文件核對）4。
  123 支欄位名/順序全數機器核對相符、不符 0；VB UDT 大小
  與 32 位元 C 大小全數一致（差異 0）。
- 第28輪 24 個「僅公開文件知識」全數結案：5 個其實在本地
  標頭集內（第28輪解析器漏認 WS() 巨集與 typedef union），
  本輪解析器補齊後升 A；16 個以公開 Wine 標頭/IDL 線上
  核對為 B；3 個以 Microsoft Learn 文件核對為 C。逐支
  等級與來源寫入程式（`evidence_level`/`evidence`），
  `--api-struct` 與 `--api-struct-list` 顯示。
- 泛型參數：256 個 As Any 中結構對應 205→206
  （WNetEnumResourceA.lpBuffer 改 NETRESOURCEA[]）、泛型
  分類 51→50、未分類 0。50 個中 12 個參數已有變體表
  （共 56 項，依選擇子對應結構/純量），其餘 38 個為本質
  泛型（緩衝/純量陣列/任意記憶體）明標，分類即完整說明。
- SHQUERYRBINFO 對齊差根因更正：第28輪假設 C 大小 24
  （__int64 自然對齊 8）錯誤；C 端 shellapi 佈局為 pack 4
  （i64Size 位移 4、i64NumItems 位移 12、總長 20），與 VB
  UDT 20 一致。證據：pinvoke.net 明標 Pack=4/Size=20、
  JNA 範例 cbSize=20、多個 VB6 範例以 Currency 欄位＋
  Len/LenB 直接呼叫成功。備註已改寫，`c_size=20`。
- work 本體未修改（88,814 行，SHA-256
  `7774ad8e41abe71e6acee2be352e4575d3bda4673d8ccf44a9151eb719a1c654`）；
  開發副本 89,103 行（+289），SHA-256
  `e932b47f3e00f78ccae677c801b1e87d8c12174583042d437b2ad6cdf4ae732e`。
  樣本只靜態分析、絕不執行；未打包。

## 1. 24 結構證據核對（逐支等級）

方法（可重跑 `round29_c_work/struct_audit29.py`）：A 級以
本地 Wine 標頭解析欄位序列做子序列核對（解析器本輪補
WS(name) 巨集展開與 typedef union）；B/C 級以本輪線上
查證的公開來源欄位序列轉錄於稽核腳本 `PUBLIC_FIELDS`
（附來源 URL）做同法核對。誠實邊界：B/C 的欄位序列是
人工轉錄自公開頁面後機器比對，不是直接下載標頭檔解析；
證據強度低於 A，故分級明標。

| 等級 | 數量（24 支中） | 結構 |
|---|---:|---|
| A 本地 Wine 機器核對 | 5 | LARGE_INTEGER、ULARGE_INTEGER（winnt.h union）、FD_SET、TIMEVAL、HOSTENT（winsock2.h WS 巨集） |
| B 公開 Wine 標頭/IDL 線上核對 | 16 | POINTAPI、RECT、SIZE（windef.h）；SYSTEMTIME、SECURITY_ATTRIBUTES、WIN32_FIND_DATAA（minwinbase.h）；GUID（guiddef.h）；VARIANT、SAFEARRAYBOUND、SAFEARRAY（oaidl.idl）；IP_ADDR_STRING、IP_ADAPTER_INFO（iptypes.h，後者 18 欄位全序核對）；MIB_IPADDRROW、MIB_IPADDRTABLE（ipmib.h）；IP_OPTION_INFORMATION、ICMP_ECHO_REPLY（ipexport.h） |
| C Microsoft Learn 文件核對 | 3 | SOCKADDR、SOCKADDR_IN（ws2def.h 文件）、IN_ADDR（inaddr.h 文件；C 名 S_un.S_addr，VB 以 s_addr 承接） |

全庫等級分佈 A103/B16/C4：A 含第28輪已核對 68＋上表 5＋
本輪新增本地標頭結構 30；C 含上表 3＋新增
VS_FIXEDFILEINFO（本地標頭集無定義，Microsoft Learn 核對）。

命名差異明標：RECT 的 VB 欄位 Left/Top/Right/Bottom 對 C
小寫 left/top/right/bottom（核對以小寫比對）；POINTAPI 對
C 名 POINT；IN_ADDR 的 s_addr 對 S_un.S_addr；
MIB_IPADDRROW 的 wType 為 XP 起名稱（2000 以前 unused2）。

## 2. 泛型參數分類（51→50，變體表 12 參數/56 項）

| 分類 | 第28輪 | 第29輪 |
|---|---:|---:|
| As Any 總數 | 256 | 256 |
| 結構對應 | 205 | 206 |
| 緩衝 | 29 | 28 |
| 陣列 | 7 | 7 |
| 泛型 | 13 | 13 |
| 不透明 | 2 | 2 |
| 未分類 | 0 | 0 |

（WNetEnumResourceA.lpBuffer 由緩衝改結構陣列對應。）

新增結構 31 個（欄位 +125）：SID_AND_ATTRIBUTES、
TOKEN_USER、TOKEN_GROUPS、TOKEN_OWNER、
TOKEN_PRIMARY_GROUP、TOKEN_DEFAULT_DACL、TOKEN_SOURCE、
TOKEN_STATISTICS（56，C 端 pshpack4）、
TOKEN_GROUPS_AND_PRIVILEGES（44）、TOKEN_ORIGIN、
TOKEN_LINKED_TOKEN、TOKEN_ELEVATION、
TOKEN_MANDATORY_LABEL、TOKEN_MANDATORY_POLICY、
TOKEN_AUDIT_POLICY（27）、TOKEN_APPCONTAINER_INFORMATION、
TOKEN_CONTROL（40）、SECURITY_DESCRIPTOR 與
SECURITY_DESCRIPTOR_RELATIVE（各固定部 20）、
PRINTER_INFO_1A/2A/3/4A/5A/6/7A/8A/9A（16/84/4/12/20/
4/8/4/4）、NONCLIENTMETRICSA（344）、LINGER（4）、
VS_FIXEDFILEINFO（52）。除 VS_FIXEDFILEINFO 為 C 級外
皆 A 級（本地 winnt.h/winspool.h/winuser.h/winsock2.h）。

變體表 `_API_PARAM_VARIANTS`（`api_param_variants()` /
`api_param_generic_info()` 查詢，`format_api_prototype`
附加「變體:」行，超過 8 項截斷顯示並標總數）：

- EnumPrintersA.pPrinterEnum：Level 1/2/4/5 →
  PRINTER_INFO_1A/2A/4A/5A 陣列（4 項，全覆蓋）。
- GetTokenInformation.TokenInformation：26 個
  TokenInformationClass → TOKEN_* 結構或 Long（類別
  1–13、16–21、25–29、31、40）；未涵蓋類別（14、15、
  22–24、30、32–39、41–50）以 `variant_note` 明標未收錄，
  不假裝全覆蓋。
- GetObjectA.lpvObject：HBITMAP/HBRUSH/HPEN/HFONT/
  HPALETTE → BITMAP/LOGBRUSH/LOGPEN/LOGFONTA/Integer。
- SystemParametersInfoA.lpvParam：常見結構型 uiAction
  （NONCLIENTMETRICSA/LOGFONTA/RECT），其餘明標依文件。
- VerQueryValueA.pBlock：`\` → VS_FIXEDFILEINFO、
  Translation → Integer[]、StringFileInfo → String。
- getsockopt/setsockopt.optval：SO_LINGER → LINGER、
  SO_RCVTIMEO/SNDTIMEO → TIMEVAL、多數 → Long/Integer。
- Get/SetFileSecurityA.pSecurityDescriptor：不透明改
  SECURITY_DESCRIPTOR(_RELATIVE) 固定部＋變長尾段。
- SendMessageA.lParam、SafeArrayGet/PutElement.pv：
  本質泛型，變體表僅列代表例並明標依訊息/元素型別。

其餘 38 個泛型參數（緩衝 28 中的多數、陣列 7、任意
記憶體 3 等）屬本質泛型：型別由呼叫端資料決定、無固定
結構可對應，分類文字即完整說明，明標不硬湊結構。

未被參數/變體/回傳/相依引用的 11 個為刻意保留變體：
GRADIENT_TRIANGLE、HARDWAREINPUT、KEYBDINPUT、
OSVERSIONINFOEXA、SOCKADDR_IN（第28輪既有）＋
PRINTER_INFO_3/6/7A/8A/9A（GetPrinter/SetPrinter 用，
原型庫無此二支）、TOKEN_CONTROL（未公開類別佈局參考）。

## 3. SHQUERYRBINFO 對齊差根因

第28輪結論「C 24 vs VB 20」不成立。查證：Microsoft
Learn 欄位為 DWORD＋__int64＋__int64；若自然對齊 8 則
24，但實際 shellapi 佈局為 pack 4、總長 20——pinvoke.net
明標 `[StructLayout(Pack=4), Size=20]` 並註明不加填充
才正確，JNA 範例 cbSize=20，VB Helper/DevX/VBnet 等
VB6 範例皆以 Long＋Currency×2（Len=20）直接呼叫。
故 VB UDT 與 C 一致，差異清零；結構備註改寫為 pack 4
位移說明，新增 `c_size` 欄位（全庫 c_size=size，
`_API_STRUCT_C_SIZE` 覆寫表目前為空，保留給未來真差異）。
真機行為仍未驗證（本機無 Windows/VB6），證據為公開
範例與文件，非實測，明標。

## 4. 程式介面

- `api_struct()` 回傳新增 `c_size`、`evidence_level`、
  `evidence`；`format_api_struct` 與 `--api-struct-list`
  顯示證據等級。
- 新增 `api_param_variants(api, param)`、
  `api_param_generic_info(api, param)`（kind/text/
  variants/variant_note）。
- `format_api_prototype` 泛型參數下附加變體行。
- 未改動：753 支原型本身、回呼庫、Declare 產生與其他
  分析路徑。

## Tests

- 新增 `tests/test_round29_c.py` 10 項全過（VB6_TOOL 指
  開發副本）：證據計數/24 支逐支等級/SHQUERYRBINFO
  對齊 3、新結構大小/Type 相依 2、As Any 分類
  206/50/0 與 kind 分佈、WNet 改對應、變體表 3、
  format 與 CLI 2。
- 回歸 `test_round27_c`＋`test_round26_d` 共 29 項全過。
  （`test_round28_c` 的 92/648/205/51 計數已被本輪取代，
  整合時須同步更新或退役，明標。）
- 稽核 `struct_audit29.py` 重跑：結構 123/欄位 773、
  證據 A103/B16/C4、欄位核對相符 123/不符 0、VB/C
  大小差異 0、As Any 206/50/未分類 0、變體 12 參數/
  56 項、錯誤 0（`struct_audit29.json`/`.log` 在工作目錄）。
- patch 乾淨套用到 baseline 副本、結果與開發副本逐
  位元組相同、`py_compile` 通過。

## 交付檔

- `reports/round29_c.patch`（423 行，SHA-256
  `331a298e4da5c4fb02074a47e11fc24ce2710e7873e4a071c1653117036d25a2`；
  路徑 a/vb6_tool.py b/vb6_tool.py，相對目前 work 本體）
- `reports/round29_c_diag.md`（本檔）
- `tests/test_round29_c.py`（10 項）
- `reports/round29_c_work/`（開發副本、baseline 副本、
  `apply_patch.py` 修改腳本、`struct_audit29.py` 稽核
  可重跑＋JSON/log；不含樣本二進位）

## 未解

- B/C 級 20 支證據為公開頁面人工轉錄欄位序列後機器
  比對，非直接下載標頭解析；要升 A 需把 windef.h/
  minwinbase.h/guiddef.h/oaidl.idl/iptypes.h/ipmib.h/
  ipexport.h/ws2def.h/inaddr.h 納入本地標頭集重跑。
- GetTokenInformation 未涵蓋類別 14、15、22–24、30、
  32–39、41–50 未收錄（多為 Long 或未公開佈局），
  variant_note 明標。
- SystemParametersInfoA 僅列常見結構型 uiAction；
  SendMessageA.lParam、SafeArray 元素、RtlMoveMemory
  等本質泛型無固定結構，明標。
- SHQUERYRBINFO pack 4 結論來自公開範例/文件，未在
  Windows 真機以 VB6 驗證；其餘結構大小同為文件核對，
  非真機實測。
- 變長/union 結構限制沿第28輪（固定部＋1 元素、最大
  分支佈局），本輪新增 TOKEN_GROUPS、SECURITY_DESCRIPTOR
  同此明標。

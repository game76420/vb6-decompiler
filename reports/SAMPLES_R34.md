# 第三十四輪 D 線新樣本（16 支）

日期：2027-01-01。樣本只靜態分析、絕不執行；授權未明者僅供
本地靜態分析，不建議再散布、不打包進交付。下載原始 zip 在
`samples/_dl_r34d/`（yere/GS/legacygamedev 三個 >50MB zip
驗證後已刪，雜湊留下方 JSON）。與既有 `samples/` 頂層
287 支二進位（285 唯一雜湊）比對：16 支皆無重複（探測中
Bin_To_VB V3 與 r31c_bintovb、WeNote 與 r29_wenote、
SSubTmr6/vbalSbar6/vbalTreeView6 與既有重複，皆未收）。

## 優先目標查證

- **繁中 P-Code：仍未取得**。本輪新查：repo 搜尋
  `vb6cht`/`vb6 繁體中文 exe`/`visual basic 6 台灣`/
  `vb6 big5 exe`/`繁體中文 visual basic 6`/`vb6 台灣`/
  `vb6 繁體` 皆 0（或僅自家 repo）；code search
  `"vb6cht.dll"` 52 筆多為 Windows 原始碼外洩 repo
  （未下載），唯一應用 repo jasoncheng7115/netadmin-helper
  （台灣作者 AD 網域管理幫手，繁中 GT）其 exe 已加殼
  （.engine+.adata、.text 熵 8.0，CompilationType=0
  Native，明標非 P-Code、不可量化）；同 repo 夾帶的
  vbalSGrid6.ocx 為 **繁中 Native**（LangID 1028/
  vb6cht.dll，無 GT）、cPopMenu6.ocx 為英文 **P-Code**
  （NativeCodeStart=0，無 GT）。code search
  `"新細明體" extension:frm` 0、`"標楷體"`/`"PMingLiU"`
  各 1（sunnylin0/abc2svgTS，無編譯檔）、
  `"Charset = 136" extension:frm` 10（PSC kenny-lai/
  lam-ri-hui×2/michael-toye-starfield 新候選下載探測
  全原始碼-only；TimoKunze ComboListBox/ExplorerListView
  亦原始碼-only）。`"CompilationType=-1" extension:vbp`
  1768 筆多為惡意程式 repo（未下載）；良性候選
  MirageSource-5 Server vbp 為 -1 但無編譯檔，Client/
  DataEditor 為 Native 且二進位遭 CRLF 損壞（見下）。
- **CRLF 損壞新根因**：MirageSource-5 三支二進位全檔
  LF 皆 CRLF、lone LF=0，VBHeader 欄位位移，舊版只報
  「找不到 VBHeader」；本輪修通用偵測（見 diag）。
- 替代收穫：簡中 Native GT 1（Vb6Tkinter Setup，
  LangID 2052/vb6chs，明標非繁中）、西文 Native GT 2
  （GSZAU/AOSetup，LangID 3082/VB6ES.DLL）、英文
  Native GT 4（Bin_To_VB V1/V2、tini、Diesel）。

## 附 GT 量化樣本（7 支，口徑 R21 final full＋R25-M1，approx 不算 correct）

基線 round34_baseline（第33輪整合版）與 patched 逐支全等，
fail 本來就 0。Diesel 分母含 z_order_pairs 2699/4207，
占比高明標，不單以總百分比宣稱。

| 樣本 | 大小 | baseline=patched correct/approx/fail |
|---|---:|---|
| r34_bintovb_v1 | 45,056 | 137/1/0 den=138 |
| r34_bintovb_v2 | 45,056 | 117/1/0 den=118 |
| r34_tini | 16,384 | 6/0/0 den=6 |
| r34_vb6tk_setup | 36,864 | 22/3/0 den=25 |
| r34_diesel | 1,134,592 | 4207/0/0 den=4207 |
| r34_gszau | 114,688 | 63/0/0 den=63 |
| r34_aosetup | 368,640 | 1144/27/0 den=1171 |

合計 **5696/32/0 den=5728（99.44%）**，與既有 258 支
97.27% 分開報、不混算。approx 主因字體/類別外觀候選
（aosetup font 13＋class 21 raw，conservative 後 27），
無證據轉 correct，不灌分。

## 無 GT／靜態樣本（9 支）

| 樣本 | 大小 | 說明 |
|---|---:|---|
| r34_searchprovider | 32,768 | VB6 Native，Form1/2 控件，repo 無對應 GT |
| r34_vbalsgrid6 | 491,520 | **繁中 Native OCX** LangID 1028/vb6cht.dll，vbalGrid/1 控件，無 GT |
| r34_cpopmenu6 | 122,880 | 英文 **P-Code OCX**，PopMenu/1 控件，無 GT |
| r34_vbalcmdbar6 | 417,792 | VB6 Native OCX，2 表單，無 GT |
| r34_ccrslider | 249,856 | VB6 Native OCX，3 表單，無 GT |
| r34_ad_netadmin | 154,624 | 繁中 GT（33 檔）但 exe 加殼 .engine+.adata，不可量化 |
| r34_mirage_dataeditor | 24,596 | GT 4 檔，CRLF 損壞（CRLF 21/lone LF 0） |
| r34_mirage_autoindent | 36,896 | CRLF 損壞（33/0），無 GT |
| r34_mirage_fmodwrap | 65,597 | CRLF 損壞（62/0），無 GT |

未收：Mirage Client.exe（5,146,283 B，CRLF 18094/0，
>3MB）、GS Cliente.exe（7,655,424 B，>3MB，靜態探測
逾時未完）、yere TenShillings exe（與 Diesel 同型，
未收避免重複灌分母）、Comcot（非 VB）、
EclipseOrigins/legacygamedev（原始碼-only）。

## 來源與雜湊

```json
{
 "r34_bintovb_v1": {
  "size": 45056,
  "sha256": "913b7b04cbd7e005fdb0af8901843e7532c28fccab5e58e5c270c9ea847ab9f3",
  "bin_in_zip": "Binary-metamorphosis-main/Binary metamorphosis V1.0/bin/Bin_To_VB.exe",
  "gt_files": 4,
  "repo": "Gagniuc/Binary-metamorphosis",
  "branch": "main",
  "url": "https://codeload.github.com/Gagniuc/Binary-metamorphosis/zip/refs/heads/main",
  "zip_size": 7751362,
  "zip_sha256": "6d38103eb973aa147464e044737c52a40f402efce1280fb5605680d7cc5a9684",
  "ext": "exe"
 },
 "r34_bintovb_v2": {
  "size": 45056,
  "sha256": "79b1b0ef1b10f8275db2102d7689a279aafebb1f212d9a3bac877d8c53cf8906",
  "bin_in_zip": "Binary-metamorphosis-main/Binary metamorphosis V2.0/bin/Bin_To_VB.exe",
  "gt_files": 4,
  "repo": "Gagniuc/Binary-metamorphosis",
  "branch": "main",
  "url": "https://codeload.github.com/Gagniuc/Binary-metamorphosis/zip/refs/heads/main",
  "zip_size": 7751362,
  "zip_sha256": "6d38103eb973aa147464e044737c52a40f402efce1280fb5605680d7cc5a9684",
  "ext": "exe"
 },
 "r34_tini": {
  "size": 16384,
  "sha256": "85ba464437703ac1164837704c8cba52f4436cdd63f8ddc6c460c0dcb651d683",
  "bin_in_zip": "Binary-metamorphosis-main/tini/tini.exe",
  "gt_files": 2,
  "repo": "Gagniuc/Binary-metamorphosis",
  "branch": "main",
  "url": "https://codeload.github.com/Gagniuc/Binary-metamorphosis/zip/refs/heads/main",
  "zip_size": 7751362,
  "zip_sha256": "6d38103eb973aa147464e044737c52a40f402efce1280fb5605680d7cc5a9684",
  "ext": "exe"
 },
 "r34_vb6tk_setup": {
  "size": 36864,
  "sha256": "69c733426bc6e7ffb7cd73e2674646c7a5e7941855a1bc7c718d7f59e0ca697a",
  "bin_in_zip": "Vb6Tkinter-master/Patchs/Setup for Vb6Tkinter.exe",
  "gt_files": 4,
  "repo": "cdhigh/Vb6Tkinter",
  "branch": "master",
  "url": "https://codeload.github.com/cdhigh/Vb6Tkinter/zip/refs/heads/master",
  "zip_size": 1606324,
  "zip_sha256": "b7d33dc0b3550bc7ad812548d2643598e230995a585f6d34d42586f1fb39937f",
  "ext": "exe"
 },
 "r34_searchprovider": {
  "size": 32768,
  "sha256": "5c9c95262813ce8c97373a4416d87b3df2d87965b9bdc29b8e34e0b2cb80ca93",
  "bin_in_zip": "ViStart-main/Plugins/SearchProvider.exe",
  "gt_files": 0,
  "repo": "lee-soft/ViStart",
  "branch": "main",
  "url": "https://codeload.github.com/lee-soft/ViStart/zip/refs/heads/main",
  "zip_size": 3455295,
  "zip_sha256": "42a44063fca13cb772879b8df76a43d0c0ee79ac5e8856ff57ce9d47e6e0bd6d",
  "ext": "exe"
 },
 "r34_vbalsgrid6": {
  "size": 491520,
  "sha256": "7b5247db31a1bceb834effb7ed8ec55affea0a219861709c8a7c954ff50f482d",
  "bin_in_zip": "netadmin-helper-master/vbalSGrid6.ocx",
  "gt_files": 0,
  "repo": "jasoncheng7115/netadmin-helper",
  "branch": "master",
  "url": "https://codeload.github.com/jasoncheng7115/netadmin-helper/zip/refs/heads/master",
  "zip_size": 1621467,
  "zip_sha256": "d9baaa583f6dd6601e5c9d1dae971e4a3fb51b2c20a905327b3caf527856d7d4",
  "ext": "ocx"
 },
 "r34_cpopmenu6": {
  "size": 122880,
  "sha256": "a37baf44e9d9dcb76d3331206bee65d0430e084238a0835c471caa500924e4fd",
  "bin_in_zip": "netadmin-helper-master/cPopMenu6.ocx",
  "gt_files": 0,
  "repo": "jasoncheng7115/netadmin-helper",
  "branch": "master",
  "url": "https://codeload.github.com/jasoncheng7115/netadmin-helper/zip/refs/heads/master",
  "zip_size": 1621467,
  "zip_sha256": "d9baaa583f6dd6601e5c9d1dae971e4a3fb51b2c20a905327b3caf527856d7d4",
  "ext": "ocx"
 },
 "r34_vbalcmdbar6": {
  "size": 417792,
  "sha256": "40ea92bfc8f85d554dce87c00ef6c788567092fa93dfbcdc9a0199f421bd66c2",
  "bin_in_zip": "netadmin-helper-master/vbalCmdBar6.ocx",
  "gt_files": 0,
  "repo": "jasoncheng7115/netadmin-helper",
  "branch": "master",
  "url": "https://codeload.github.com/jasoncheng7115/netadmin-helper/zip/refs/heads/master",
  "zip_size": 1621467,
  "zip_sha256": "d9baaa583f6dd6601e5c9d1dae971e4a3fb51b2c20a905327b3caf527856d7d4",
  "ext": "ocx"
 },
 "r34_ad_netadmin": {
  "size": 154624,
  "sha256": "5716cc401596bf61d85210182eb7d1cec3ed5dc1f25f619d997962f2f4053980",
  "bin_in_zip": "netadmin-helper-master/AD_netadmin.exe",
  "gt_files": 33,
  "repo": "jasoncheng7115/netadmin-helper",
  "branch": "master",
  "url": "https://codeload.github.com/jasoncheng7115/netadmin-helper/zip/refs/heads/master",
  "zip_size": 1621467,
  "zip_sha256": "d9baaa583f6dd6601e5c9d1dae971e4a3fb51b2c20a905327b3caf527856d7d4",
  "ext": "exe"
 },
 "r34_mirage_dataeditor": {
  "size": 24596,
  "sha256": "d125ead4de9a92811a512a31ce98f10382a64882fcac23a0305882eb4a0096a1",
  "bin_in_zip": "MirageSource-5-main/Client/Data Editor.exe",
  "gt_files": 4,
  "repo": "xxdoc/MirageSource-5",
  "branch": "main",
  "url": "https://codeload.github.com/xxdoc/MirageSource-5/zip/refs/heads/main",
  "zip_size": 3237309,
  "zip_sha256": "e0142fbdbf724fa461d33f3e7d74e3bcc41b62737b45a0bd8b5487b6121f9853",
  "ext": "exe"
 },
 "r34_mirage_autoindent": {
  "size": 36896,
  "sha256": "b1281d0e0b7e4f36ab881c277489b9e4747efcab19738d09d5e98868a230e4e2",
  "bin_in_zip": "MirageSource-5-main/Libraries/AutoIndent.dll",
  "gt_files": 0,
  "repo": "xxdoc/MirageSource-5",
  "branch": "main",
  "url": "https://codeload.github.com/xxdoc/MirageSource-5/zip/refs/heads/main",
  "zip_size": 3237309,
  "zip_sha256": "e0142fbdbf724fa461d33f3e7d74e3bcc41b62737b45a0bd8b5487b6121f9853",
  "ext": "dll"
 },
 "r34_mirage_fmodwrap": {
  "size": 65597,
  "sha256": "b8934b4118a701c46f511fa0b7429d2645672308ed5345065ad3c1d06fdd39b3",
  "bin_in_zip": "MirageSource-5-main/Client/FmodWrap.ocx",
  "gt_files": 0,
  "repo": "xxdoc/MirageSource-5",
  "branch": "main",
  "url": "https://codeload.github.com/xxdoc/MirageSource-5/zip/refs/heads/main",
  "zip_size": 3237309,
  "zip_sha256": "e0142fbdbf724fa461d33f3e7d74e3bcc41b62737b45a0bd8b5487b6121f9853",
  "ext": "ocx"
 },
 "r34_diesel": {
  "size": 1134592,
  "sha256": "ada396fe739b4a33ec858d9c61d7aa01b8a9aecca805606174f717429bc51e13",
  "bin_in_zip": "Diesel-Volume-Control-VB6-main/Diesel-Volume-Control-VB6.exe",
  "gt_files": 42,
  "repo": "yereverluvinunclebert/Diesel-Volume-Control-VB6",
  "branch": "main",
  "url": "https://codeload.github.com/yereverluvinunclebert/Diesel-Volume-Control-VB6/zip/refs/heads/main",
  "zip_size": 69653487,
  "zip_sha256": "962328086ddc6e80b1575207acbd2ec20cbb28f089de93be38519bd773042755",
  "ext": "exe"
 },
 "r34_ccrslider": {
  "size": 249856,
  "sha256": "4ba8aeb03d8fcdae486936cacdce93a13ee92222a9d839466af76f458e3cae21",
  "bin_in_zip": "Diesel-Volume-Control-VB6-main/CCRSlider.ocx",
  "gt_files": 0,
  "repo": "yereverluvinunclebert/Diesel-Volume-Control-VB6",
  "branch": "main",
  "url": "https://codeload.github.com/yereverluvinunclebert/Diesel-Volume-Control-VB6/zip/refs/heads/main",
  "zip_size": 69653487,
  "zip_sha256": "962328086ddc6e80b1575207acbd2ec20cbb28f089de93be38519bd773042755",
  "ext": "ocx"
 },
 "r34_gszau": {
  "size": 114688,
  "sha256": "d016db48ed7117dcc447ca62e60e6b45f8bc26d88b9c55514d2b4712dedf634a",
  "bin_in_zip": "GS-Zone-AO-master/GSZ-AO Auto-updater/GSZAU.exe",
  "gt_files": 7,
  "repo": "jonathanhecl/GS-Zone-AO",
  "branch": "master",
  "url": "https://codeload.github.com/jonathanhecl/GS-Zone-AO/zip/refs/heads/master",
  "zip_size": 56316414,
  "zip_sha256": "71cab58083fc87447dcc48c55266ded9ef8703d8138d2154cad0f97446b8763d",
  "ext": "exe"
 },
 "r34_aosetup": {
  "size": 368640,
  "sha256": "70e53d41d8e95407b6294901a1101a59a6c3625caefc8bd2bec04e08ec6e9776",
  "bin_in_zip": "GS-Zone-AO-master/GSZ-AO/AOSetup/AOSetup.exe",
  "gt_files": 26,
  "repo": "jonathanhecl/GS-Zone-AO",
  "branch": "master",
  "url": "https://codeload.github.com/jonathanhecl/GS-Zone-AO/zip/refs/heads/master",
  "zip_size": 56316414,
  "zip_sha256": "71cab58083fc87447dcc48c55266ded9ef8703d8138d2154cad0f97446b8763d",
  "ext": "exe"
 }
}
```

## 排除（查過未收）

- PSC/TimoKunze charset136 候選 6 repo、sunnylin0、
  EclipseOrigins、VbAsyncSocket/VBCorLib/BasicBox/
  chernobyl/mastodon/Ty2yAntiVirus 等：原始碼-only
  或無 VB 編譯檔。
- 競品/惡意 repo（Semi-VB-Decompiler、CompilationType=-1
  惡意程式集、Windows 原始碼外洩集）：只見搜尋結果，
  未下載未看核心。

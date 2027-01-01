# 第三十五輪 D 線新樣本（19 支）

日期：2027-01-01。樣本只靜態分析、絕不執行；授權未明者僅供
本地靜態分析，不建議再散布、不打包進交付。下載原始 zip 在
`samples/_dl_r35d/`（jdhorvat/binary-lens 59MB 與
Earth-VB6-Widget 57MB zip 驗證後已刪，雜湊留下方 JSON 與
probe_r35.json）。與既有 `samples/` 頂層 299 支唯一雜湊二進位
比對：19 支皆無重複（探測中 cPopMenu 三支、GDIDtester、
CCRSlider、NewTab01、SSubTmr6、vbalTreeView6、Restart 與既有
重複，皆未收）。

## 優先目標查證

- **繁中 P-Code：仍未取得**。本輪新查：repo 搜尋
  `vb6 注音`/`vb6 倉頡`/`visual basic 繁簡`/`vb6 big5 轉換`/
  `taiwan vb6 exe`/`vb6 台灣 程式`/`vb6 進銷存`/`vb6 學生 成績`
  皆 0；`visual basic 6 中文版` 3（書籍/簡中引擎）；
  code search `"標楷體" extension:ctl` 0、
  `"Charset = 136" extension:ctl` 1（PSC PrintPreview，
  下載探測原始碼-only）、`"vb6cht.dll" extension:vbp` 0、
  `"LangID = 1028"` 14（皆非 VB6 編譯檔）、
  `"CompilationType = -1" extension:vbp "Charset = 136"` 0；
  `"VB6CHT"` 204 筆多為 Windows 原始碼外洩 repo（未下載），
  唯一應用仍 r34 已收 jasoncheng7115/netadmin-helper。
  `"Charset=136"` 命中 WenSheng-tw/GT_WIN_WVT，下載探測
  無 VB 原始碼/二進位（src 0、bins 0）。
  網路搜尋台灣 VB6 程式下載：無可取得之繁中編譯檔
  （多為簡中教學頁與微軟 SP6 下載頁）。
  Archive.org：`vb6 AND language:(chi OR zho)` 7 筆皆書籍；
  `title:vb6 AND mediatype:software` 13 筆無繁中應用。
  vbAccelerator 官方站 VB5/VB6 SGrid Full Source zip 連結
  現為 404（站台僅剩靜態 HTML 鏡像），VB5 OCX 未取得。
- **VB5/VB4**：repo 搜尋 `vb5 exe source` 1
  （jdhorvat/binary-lens，下載探測無 VB 二進位/原始碼）、
  `vb40032`/`msvbvm50 exe` 0、`vb5 ocx` 1（同上）。
  本輪無新 VB4/VB5 樣本，明標。
- 替代收穫：簡中 Native GT 1＋OCX GT 1＋靜態 1
  （LangID 2052/vb6chs，明標非繁中）、德文 P-Code DLL 1
  （vbWidgets，NativeCodeStart=0）、西文 OCX 1、
  英文 Native GT 5（CBM V1/V2、Myanmar、ChessBrain、
  Earth、Panzer，計 6 支含 Myanmar）。

## 附 GT 量化樣本（8 支，口徑 R21 final full＋R25-M1，approx 不算 correct）

分母含 z_order_pairs 8,485/26,179（32%）明標，不單以總
百分比宣稱。r35_sbrowser GT 為 .ctl（SBrowser 0 子控件），
量測分母 0，明標不灌分。與既有 258 支 97.27% 分開報、不混算。

| 樣本 | 大小 | baseline correct/approx/fail | patched |
|---|---:|---|---|
| r35_cbm_v1 | 679,936 | 6066/27/0 den=6093 | 6066/27/0 den=6093 |
| r35_cbm_v2 | 1,085,440 | 6695/63/1 den=6759 | 6696/64/0 den=6760 |
| r35_myanmar | 2,150,400 | 5700/56/0 den=5756 | 5700/56/0 den=5756 |
| r35_chessbrain | 323,584 | 57/0/0 den=57 | 57/0/0 den=57 |
| r35_clswindow | 147,456 | 105/0/0 den=105 | 105/0/0 den=105 |
| r35_earth | 1,400,832 | 3131/2/0 den=3133 | 3131/2/0 den=3133 |
| r35_panzer_battery | 1,122,304 | 4275/0/0 den=4275 | 4275/0/0 den=4275 |
| r35_sbrowser | 262,144 | 0/0/0 den=0 | 0/0/0 den=0 |

合計 baseline **26029/148/1 den=26178（99.43%）**；
patched **26030/149/0 den=26179（99.43%）**。
分母 +1：cbm_v2 表單 Client 尺寸修復後多計 1 項
（font correct +1、caption fail→approx，見 diag）。

## 無 GT／靜態樣本（11 支）

| 樣本 | 大小 | 說明 |
|---|---:|---|
| r35_recorder | 114,688 | VB6 Native，3 表單（Form_Main/Form_Settings/ButtonBig），repo GT 為 Audiostation 本體非 recorder，不量化 |
| r35_vbwidgets | 512,000 | **德文 P-Code DLL** LangID 1031/VB6DE.DLL，cwFormButtons，無 GT |
| r35_rc6widgets | 880,640 | 德文 Native DLL LangID 1031，無 GT |
| r35_lavolpe | 839,680 | VB6 Native OCX，AlphaImgCtl+2 屬性頁，無 GT |
| r35_datainter | 28,672 | **西文 Native OCX** LangID 3082/VB6ES.DLL，uDataInter，無 GT |
| r35_mbprgbar | 106,496 | VB6 Native OCX，ProgressBar/frmAbout/pagGeneral，無 GT |
| r35_digitbox | 61,440 | VB6 Native OCX，DigitBoxControl/Form_Main，無 GT |
| r35_applycrc32 | 28,672 | VB6 Native，Form1/4 控件，無 GT |
| r35_vbcodelines | 65,536 | VB6 Native，frmMain/7 控件，無 GT |
| r35_ummm | 98,304 | VB6 Native，無表單（主控台型），無 GT |
| r35_lookhandle | 32,768 | **簡中 Native** LangID 2052/vb6chs.dll，Form1/14 控件，無 GT |

未收：PhotoDemon（repo 無 VB6 exe，僅插件 DLL）、
HijackThis/ViPad/VbVncServer/fafalone 9 repo（原始碼-only
或 twinBASIC）、StealthBot 本體（無編譯檔，僅元件 OCX）、
ao-cliente（zip 373MB 過大未探測完）、Halfpenny
（與 Earth 同型，避免重複灌分母）、KHORO5_May2024
（GT 對應 FOSS 版，舊版表單不一致）。

## 授權（GitHub repo license 欄位查證）

ChessBrainVB MIT、audiostation MIT、UcsFiscalPrinters MIT、
Earth/Panzer GPL-3.0、myanmar NOASSERTION（FOSS 宣稱）、
cbm-transfer/clswindow/SBrowser/StealthBot 無授權標示
（僅本地靜態分析，不再散布、不打包）。

## 來源與雜湊

```json
{
 "r35_cbm_v1": {
  "size": 679936,
  "sha256": "91d4d422380c54efec4690cd7262cf6cf5041872375b5fcc6178571198d1cd34",
  "bin_in_zip": "cbm-transfer-master/V1/CBMXfer.exe",
  "gt_files": 26,
  "repo": "sjgray/cbm-transfer",
  "branch": "master",
  "url": "https://codeload.github.com/sjgray/cbm-transfer/zip/refs/heads/master",
  "zip_size": 6450986,
  "zip_sha256": "146c78d54b11acdfaae82809a441abf264eabad22f023a230d547179f21ce007",
  "ext": "exe"
 },
 "r35_cbm_v2": {
  "size": 1085440,
  "sha256": "5083b9b0da0f76500b527a54e002913ae266a18ea5bbaeb6a692bafa5051a66c",
  "bin_in_zip": "cbm-transfer-master/V2/Source/CBMXfer.exe",
  "gt_files": 33,
  "repo": "sjgray/cbm-transfer",
  "branch": "master",
  "url": "https://codeload.github.com/sjgray/cbm-transfer/zip/refs/heads/master",
  "zip_size": 6450986,
  "zip_sha256": "146c78d54b11acdfaae82809a441abf264eabad22f023a230d547179f21ce007",
  "ext": "exe"
 },
 "r35_myanmar": {
  "size": 2150400,
  "sha256": "0f591026acffb277576752a89c037abed5017f9fcbe5115128043a93f08a7cc6",
  "bin_in_zip": "myanmar_astro_horo-main/bin/MyanmarAstroHoro-FOSS.exe",
  "gt_files": 12,
  "repo": "fossmyanmar/myanmar_astro_horo",
  "branch": "main",
  "url": "https://codeload.github.com/fossmyanmar/myanmar_astro_horo/zip/refs/heads/main",
  "zip_size": 6530067,
  "zip_sha256": "a34920039d061f2ac9417e319ca50ad2c5c170de1733310fc6a19d778e8f8bef",
  "ext": "exe"
 },
 "r35_chessbrain": {
  "size": 323584,
  "sha256": "73c9eb61c61ee69c95b88dfe8f5b7f51128096228d10c207c7d71e95572a8e01",
  "bin_in_zip": "ChessBrainVB-master/ChessbrainVB_V4_10/ChessBrainVB.exe",
  "gt_files": 20,
  "repo": "RZulu54/ChessBrainVB",
  "branch": "master",
  "url": "https://codeload.github.com/RZulu54/ChessBrainVB/zip/refs/heads/master",
  "zip_size": 3737297,
  "zip_sha256": "d1bf177d3883db3600af3438ab53bb807c127fa2205ca86a3c069c30a48b59e4",
  "ext": "exe"
 },
 "r35_clswindow": {
  "size": 147456,
  "sha256": "9b771a255e6b4160af6e2340dfde8ffef3459acfe3e11306717e2c27c557e00a",
  "bin_in_zip": "clswindow-master/Windows程序自动化操作框架.exe",
  "gt_files": 5,
  "repo": "sysdzw/clswindow",
  "branch": "master",
  "url": "https://codeload.github.com/sysdzw/clswindow/zip/refs/heads/master",
  "zip_size": 4759315,
  "zip_sha256": "b1073ff07edb725916a26e8b747bc9f86a7f466d085d59e41730f42d13aa32ff",
  "ext": "exe"
 },
 "r35_earth": {
  "size": 1400832,
  "sha256": "967f02d14715d28a67139e1061b93c6cccbb5ec583f481ba85d9ff8f74b847ec",
  "bin_in_zip": "Earth-VB6-Widget-main/earth.exe",
  "gt_files": 25,
  "repo": "yereverluvinunclebert/Earth-VB6-Widget",
  "branch": "main",
  "url": "https://codeload.github.com/yereverluvinunclebert/Earth-VB6-Widget/zip/refs/heads/main",
  "zip_size": 57277991,
  "zip_sha256": "0d858aef3f9f5a8931993ad4d07ad6dc6bcd1b21af12437654a4aef0cec05f92",
  "ext": "exe"
 },
 "r35_panzer_battery": {
  "size": 1122304,
  "sha256": "30cca7f4b0183d71b715c2e955718047ff08ba438e8a1dc549417072c644c476",
  "bin_in_zip": "Panzer-Battery-Gauge-VB6-main/Panzer-Battery-Gauge-VB6.exe",
  "gt_files": 32,
  "repo": "yereverluvinunclebert/Panzer-Battery-Gauge-VB6",
  "branch": "main",
  "url": "https://codeload.github.com/yereverluvinunclebert/Panzer-Battery-Gauge-VB6/zip/refs/heads/main",
  "zip_size": 18959688,
  "zip_sha256": "68e86517a3d4f20e0f558bc7c6e4290ab24d3e21d896046e2d451a2bf70ad104",
  "ext": "exe"
 },
 "r35_sbrowser": {
  "size": 262144,
  "sha256": "159780a940a40e05c10f66719a874810121536e1ef09041b5111ef508eb2a8e8",
  "bin_in_zip": "vb6-miniblink-SBrowser-master/Build/SBrowser_G_203.ocx",
  "gt_files": 2,
  "repo": "imxcstar/vb6-miniblink-SBrowser",
  "branch": "master",
  "url": "https://codeload.github.com/imxcstar/vb6-miniblink-SBrowser/zip/refs/heads/master",
  "zip_size": 14276924,
  "zip_sha256": "71663c9b6217f522af95272719c41ec1de035cb2f7af1f84cb876bb372090625",
  "ext": "ocx"
 },
 "r35_recorder": {
  "size": 114688,
  "sha256": "e7fe0d71666ffae28dc2a6e441067131c1c4e81b8ee1aa0f4d53ea1c7562d1bc",
  "bin_in_zip": "audiostation-master/Setup/publish/recorder.exe",
  "gt_files": 0,
  "repo": "Sibra-Soft/audiostation",
  "branch": "master",
  "url": "https://codeload.github.com/Sibra-Soft/audiostation/zip/refs/heads/master",
  "zip_size": 21422973,
  "zip_sha256": "f68ecca9c85ca3c55483a5de25f269a36142a0aaeabc44a68827703cdc6f0ad6",
  "ext": "exe"
 },
 "r35_vbwidgets": {
  "size": 512000,
  "sha256": "d3a43e895b6bf9b5bd472842d1caebae0237fcefa109987de0c50e21faf30405",
  "bin_in_zip": "Earth-VB6-Widget-main/vbWidgets.dll",
  "gt_files": 0,
  "repo": "yereverluvinunclebert/Earth-VB6-Widget",
  "branch": "main",
  "url": "https://codeload.github.com/yereverluvinunclebert/Earth-VB6-Widget/zip/refs/heads/main",
  "zip_size": 57277991,
  "zip_sha256": "0d858aef3f9f5a8931993ad4d07ad6dc6bcd1b21af12437654a4aef0cec05f92",
  "ext": "dll"
 },
 "r35_rc6widgets": {
  "size": 880640,
  "sha256": "75952d562d33d9b0eedd577963b8dac4fdfa619c8c1383777c371b167ce819b4",
  "bin_in_zip": "Panzer-Battery-Gauge-VB6-main/BIN/RC6Widgets.dll",
  "gt_files": 0,
  "repo": "yereverluvinunclebert/Panzer-Battery-Gauge-VB6",
  "branch": "main",
  "url": "https://codeload.github.com/yereverluvinunclebert/Panzer-Battery-Gauge-VB6/zip/refs/heads/main",
  "zip_size": 18959688,
  "zip_sha256": "68e86517a3d4f20e0f558bc7c6e4290ab24d3e21d896046e2d451a2bf70ad104",
  "ext": "dll"
 },
 "r35_lavolpe": {
  "size": 839680,
  "sha256": "55fe1bfa921f7490d5ddadd931871f4ea2e3dd278289fc4cbc2bded4478bd742",
  "bin_in_zip": "audiostation-master/Deps/LaVolpeAlphaImg2.ocx",
  "gt_files": 0,
  "repo": "Sibra-Soft/audiostation",
  "branch": "master",
  "url": "https://codeload.github.com/Sibra-Soft/audiostation/zip/refs/heads/master",
  "zip_size": 21422973,
  "zip_sha256": "f68ecca9c85ca3c55483a5de25f269a36142a0aaeabc44a68827703cdc6f0ad6",
  "ext": "ocx"
 },
 "r35_datainter": {
  "size": 28672,
  "sha256": "40021ddebcb97186f51874b4ebde6102b8b4d155765b71e5dba30c52ba73b6fc",
  "bin_in_zip": "audiostation-master/Deps/DataInter.ocx",
  "gt_files": 0,
  "repo": "Sibra-Soft/audiostation",
  "branch": "master",
  "url": "https://codeload.github.com/Sibra-Soft/audiostation/zip/refs/heads/master",
  "zip_size": 21422973,
  "zip_sha256": "f68ecca9c85ca3c55483a5de25f269a36142a0aaeabc44a68827703cdc6f0ad6",
  "ext": "ocx"
 },
 "r35_mbprgbar": {
  "size": 106496,
  "sha256": "e20c60cafd78a59233a8b743937559c61c55047e4cfca1cf141f25b523555fdd",
  "bin_in_zip": "audiostation-master/Deps/MBPrgBar.ocx",
  "gt_files": 0,
  "repo": "Sibra-Soft/audiostation",
  "branch": "master",
  "url": "https://codeload.github.com/Sibra-Soft/audiostation/zip/refs/heads/master",
  "zip_size": 21422973,
  "zip_sha256": "f68ecca9c85ca3c55483a5de25f269a36142a0aaeabc44a68827703cdc6f0ad6",
  "ext": "ocx"
 },
 "r35_digitbox": {
  "size": 61440,
  "sha256": "ee420285d393efcadba90690e0ebe6e489aebf895cea6f45f1a6c6fce4306d2b",
  "bin_in_zip": "audiostation-master/Deps/DigitBox.ocx",
  "gt_files": 0,
  "repo": "Sibra-Soft/audiostation",
  "branch": "master",
  "url": "https://codeload.github.com/Sibra-Soft/audiostation/zip/refs/heads/master",
  "zip_size": 21422973,
  "zip_sha256": "f68ecca9c85ca3c55483a5de25f269a36142a0aaeabc44a68827703cdc6f0ad6",
  "ext": "ocx"
 },
 "r35_applycrc32": {
  "size": 28672,
  "sha256": "98341a7b09004c6bd4cd860c5496b67b7a5b9863d3972f35d8dc9b5264a8889e",
  "bin_in_zip": "StealthBot-master/trunk/util/ApplyCRC32.exe",
  "gt_files": 0,
  "repo": "stealthbot/StealthBot",
  "branch": "master",
  "url": "https://codeload.github.com/stealthbot/StealthBot/zip/refs/heads/master",
  "zip_size": 8795827,
  "zip_sha256": "7db773325703baacb91e0d66a9282e3baf53ad1c6e756547a70801df9d277501",
  "ext": "exe"
 },
 "r35_vbcodelines": {
  "size": 65536,
  "sha256": "bd2ebcc1aeedf5185a12f55b1c0cf77dac357976f55198efb9345d14c997f01f",
  "bin_in_zip": "UcsFiscalPrinters-master/bin/VbCodeLines.exe",
  "gt_files": 0,
  "repo": "Unicontsoft/UcsFiscalPrinters",
  "branch": "master",
  "url": "https://codeload.github.com/Unicontsoft/UcsFiscalPrinters/zip/refs/heads/master",
  "zip_size": 45195971,
  "zip_sha256": "dd0ff7d50b458585428da9f17fbc4dc0546840894f4b8260fba8b10385391959",
  "ext": "exe"
 },
 "r35_ummm": {
  "size": 98304,
  "sha256": "11b9f16a09b4aaa111573846dcfcb28fc973272403b80f19fb7969a9ebfc1d3e",
  "bin_in_zip": "UcsFiscalPrinters-master/bin/UMMM.exe",
  "gt_files": 0,
  "repo": "Unicontsoft/UcsFiscalPrinters",
  "branch": "master",
  "url": "https://codeload.github.com/Unicontsoft/UcsFiscalPrinters/zip/refs/heads/master",
  "zip_size": 45195971,
  "zip_sha256": "dd0ff7d50b458585428da9f17fbc4dc0546840894f4b8260fba8b10385391959",
  "ext": "exe"
 },
 "r35_lookhandle": {
  "size": 32768,
  "sha256": "7e7fd07e473d8f345c59d8533efab76ec34d87daf927aecb84adc2b073642458",
  "bin_in_zip": "clswindow-master/查看窗口句柄.exe",
  "gt_files": 0,
  "repo": "sysdzw/clswindow",
  "branch": "master",
  "url": "https://codeload.github.com/sysdzw/clswindow/zip/refs/heads/master",
  "zip_size": 4759315,
  "zip_sha256": "b1073ff07edb725916a26e8b747bc9f86a7f466d085d59e41730f42d13aa32ff",
  "ext": "exe"
 }
}
```

## 排除（查過未收）

- 競品/惡意 repo（CompilationType=-1 惡意程式集、
  Windows 原始碼外洩集）：只見搜尋結果，未下載未看核心。
- PSC PrintPreview（charset 136 ctl）：原始碼-only。

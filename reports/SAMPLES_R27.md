# 第二十七輪 D 線新樣本（22 支，VB6 Native，附 GT 原始碼）

日期：2026-12-31。樣本只靜態分析、絕不執行；授權未明者僅供本地
靜態分析，不建議再散布、不打包。來源皆 GitHub codeload 分支 zip
（commit 未查證，分支名與 zip 雜湊明列；GT 與 exe 同 repo 同分支）。
與既有 `samples/` 頂層 exe/dll/ocx 及 r26 樣本全雜湊比對（152 支）：
22 支皆無重複。皆 VB6 Native、LangID 0x409。

## 優先目標查證（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**未取得**。
  本輪新查：GitHub repo 搜尋 `vb6 taiwan` 0、`vb6 台灣` 0、
  `vb6 繁體` 1（自家 vb6-decompiler）、
  `language:"Visual Basic 6.0" taiwan` 1
  （hongfu553/Taiwan-Level-B-computer-fix，原始碼-only、無編譯檔）、
  `language:"Visual Basic 6.0" chinese` 10（簡中/象棋類，
  下載 kaoshou/chinese-chess、PSC kaki-cheung、wen-kai-chung、
  chia-wai-min 皆原始碼-only）、`user:Planet-Source-Code taiwan` 0、
  `user:Planet-Source-Code chinese` 8（皆原始碼-only）；
  Archive.org `vb6 taiwan` 0、`monthview visual basic` 0、
  `visual basic taiwan` 166（皆無關）。`vb6 p-code` 9 / `vb6 pcode` 2
  皆反編譯工具本身（不看競品核心）；BinFlip/bn-vb6 zip 無 exe 樣本。
  `vb5 exe sample` 0、`msvbvm50` 0。歷輪「繁中全 Native」觀察維持。
- FlatScrollBar 新編譯樣本：**未取得**。GitHub `flat scrollbar vb6` 0、
  `MSComCtl2 vb6` 0、`user:Planet-Source-Code flat scrollbar` 0；
  PSC scrollbar 28 支為自繪/UserControl（devilito XP Scrollbar
  原始碼-only）。Orientation/Arrows 分離未解維持。
- MonthView 新編譯樣本：**未取得**（原始碼 GT 1 例）。
  `monthview vb6` 等五查詢皆 0；
  `user:Planet-Source-Code monthview` 1：
  supo-ado-and-mshflexgrid-and-monthview-contro__1-11308，
  Form1.frm 含 MSComCtl2.MonthView MonthView1 完整屬性 GT，
  但 zip 無編譯檔（54,110 B），無 blob 可分離旗標順序。
  paul-mather month-view 為自繪 UserControl、原始碼-only。
  旗標順序/Appearance/StartOfWeek 未解維持。
- 替代收穫：AdvGrid.AdvanceGrid 新 OCX 類 1 例（named-bag
  VT_CY/VT_DATE/重複鍵/grid 欄位證據）、MSComctlLib.ListView /
  ProgressBar、RichTextLib.RichTextBox、MSFlexGridLib.MSFlexGrid
  新 GT 實例各 1、模組-only 無表單 2 支（console/namedpipe）、
  空控件表單 2 支（restart/sludge_scale，分母 0）。

## 樣本清單

| 樣本 | 大小 | 表單/控件類（靜態） | baseline correct/approx/fail（conservative） |
|---|---:|---|---|
| r27_advgrid | 28,672 | Form1(6) | 31/1/0 den=32 |
| r27_blocks | 40,960 | InterfaceWindow(2) | 12/0/0 den=12 |
| r27_brainfuck | 45,056 | InterfaceWindow(16) | 34/1/0 den=35 |
| r27_console | 32,768 | 無表單 | 0/0/0 den=0 |
| r27_figures | 40,960 | InterfaceWindow(5) | 10/0/0 den=10 |
| r27_fontlist | 20,480 | Form1(2) | 11/0/0 den=11 |
| r27_guidpath | 45,056 | InterfaceWindow(5) | 28/2/0 den=30 |
| r27_hoofdsteden | 45,056 | HoofdstedenVenster(15), FoutenVenster(1) | 59/3/0 den=62 |
| r27_imagemonitor | 36,864 | MonitorBox(4) | 4/0/0 den=4 |
| r27_klachten | 45,056 | KlachtenVenster(2), LedenVenster(8) | 49/0/0 den=49 |
| r27_listview | 20,480 | Form1(1) | 4/1/0 den=5 |
| r27_namedpipe | 20,480 | 無表單 | 0/0/0 den=0 |
| r27_progressbar | 20,480 | Form1(2) | 10/0/0 den=10 |
| r27_restart | 28,672 | Form1(0) | 0/0/0 den=0 |
| r27_richprint | 20,480 | Form1(2) | 11/0/0 den=11 |
| r27_shapes3d | 282,624 | InterfaceWindow(5) | 19/0/0 den=19 |
| r27_sludge_editor | 204,800 | SSREBox(48), ScriptBox(1), ScreenRegionsBox(1), AboutBox(2), PropertiesBox(20) | 192/2/0 den=194 |
| r27_textbin | 49,152 | TextBinDemoBox(5) | 14/1/0 den=15 |
| r27_winprops | 40,960 | InterfaceWindow(7) | 45/1/0 den=46 |

## 來源與雜湊

```json
{
 "r27_blocks": {
  "repo": "PeterSwinkels/Blocks",
  "url": "https://codeload.github.com/PeterSwinkels/Blocks/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 17056,
  "zip_sha256": "d86b42c5fc35db49b7c583d84c338960910dec74d131ae04afe85ff4796178ce",
  "exe_in_zip": "Blocks-main/Blocks.exe",
  "exe_size": 40960,
  "exe_sha256": "a80a272271341a672e624861015c33ea6d202422e8c0e1f889ce59b8baa00b54",
  "source_files": 3,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_brainfuck": {
  "repo": "PeterSwinkels/Brainfuck-Interpreter",
  "url": "https://codeload.github.com/PeterSwinkels/Brainfuck-Interpreter/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 20249,
  "zip_sha256": "c1f2e8f3cc2ec173f2f5e35d4817f2ec6b5a10b73e00ed9b09aece2f33ed05c0",
  "exe_in_zip": "Brainfuck-Interpreter-main/BF Interpreter/BF Interpreter.exe",
  "exe_size": 45056,
  "exe_sha256": "1536c30ffae6a67df49b99600a17d54efabef31bc096960c0213acbb7bcab3e7",
  "source_files": 3,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_console": {
  "repo": "PeterSwinkels/Console",
  "url": "https://codeload.github.com/PeterSwinkels/Console/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 13456,
  "zip_sha256": "a8281d50583474c70e301ff58ddd1583d9ee15e9f0a6faf88f7010f1ace1a430",
  "exe_in_zip": "Console-master/Console.exe",
  "exe_size": 32768,
  "exe_sha256": "ce4f939ccf3f5470bff2d3a677a975e75e7024de2d4ac8c001a89525842f227e",
  "source_files": 2,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_figures": {
  "repo": "PeterSwinkels/Figures",
  "url": "https://codeload.github.com/PeterSwinkels/Figures/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 15956,
  "zip_sha256": "522a2d6db0f842c41194bafe45584d98d6ceb6610b158bae5a72ebafcd599746",
  "exe_in_zip": "Figures-main/Figures.exe",
  "exe_size": 40960,
  "exe_sha256": "65f580569f3245195073cf9599413ecc97f9a4d1e21b8f1c925400816744d826",
  "source_files": 3,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_guidpath": {
  "repo": "PeterSwinkels/GUID-To-Path",
  "url": "https://codeload.github.com/PeterSwinkels/GUID-To-Path/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 31458,
  "zip_sha256": "ec40737f240530dd5714486e12aa047d343af0e984a191e70e624ba730b126e3",
  "exe_in_zip": "GUID-To-Path-master/GUID to Path.exe",
  "exe_size": 45056,
  "exe_sha256": "67419d92f9f7408def7cb3bee03bf371fe1c4d39673bebce99feaee95c10ec4e",
  "source_files": 4,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_hoofdsteden": {
  "repo": "PeterSwinkels/Hoofdsteden",
  "url": "https://codeload.github.com/PeterSwinkels/Hoofdsteden/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 22396,
  "zip_sha256": "f5f08ee8993e792f13e4b704ded810f41317364789a18a9e986a1f862772ec51",
  "exe_in_zip": "Hoofdsteden-main/Hoofdsteden/Hoofdsteden.exe",
  "exe_size": 45056,
  "exe_sha256": "fc6459d1d49a45b8368e83b15e9991e2a769ee0450a196857af07afde0002617",
  "source_files": 6,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_klachten": {
  "repo": "PeterSwinkels/Klachten",
  "url": "https://codeload.github.com/PeterSwinkels/Klachten/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 19004,
  "zip_sha256": "47d4a6cdb020994a0b9e6932ef884252d060543a6f9f55e1e4a8bd7dd5b1fa45",
  "exe_in_zip": "Klachten-main/Klachten/Klachten.exe",
  "exe_size": 45056,
  "exe_sha256": "2936a171422a187f30dce083bdec998a02ca3b681d995e72924db501ff067f85",
  "source_files": 6,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_sludge_editor": {
  "repo": "PeterSwinkels/SLUDGE-Screen-Region-Editor-and-related-tools",
  "url": "https://codeload.github.com/PeterSwinkels/SLUDGE-Screen-Region-Editor-and-related-tools/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 127879,
  "zip_sha256": "c5a3ea6af32c064f81d9ebeac646b34b2f38544e3e8e25f281ed07e5216c367f",
  "exe_in_zip": "SLUDGE-Screen-Region-Editor-and-related-tools-master/SLUDGE Screen Region Editor.exe",
  "exe_size": 204800,
  "exe_sha256": "65640c99da5704647ed81e4fe9b5d978faed99aa7c7ff5c3f894d98016725061",
  "source_files": 12,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_textbin": {
  "repo": "PeterSwinkels/TextBin",
  "url": "https://codeload.github.com/PeterSwinkels/TextBin/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 24814,
  "zip_sha256": "149ae8841f94c057903762f4b592c1d061ab267c689b24a8fbf636d12e251874",
  "exe_in_zip": "TextBin-main/TextBin/TextBinDemo.exe",
  "exe_size": 49152,
  "exe_sha256": "f0221b0cb55da86f8b60932808469b0d562cbdde5a53172a84b9b21d02d9430b",
  "source_files": 4,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_winprops": {
  "repo": "PeterSwinkels/Window-Properties",
  "url": "https://codeload.github.com/PeterSwinkels/Window-Properties/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 19472,
  "zip_sha256": "1afd0ba0fccb2a4dc552b236ed8394f14a4b0a47a400f7178db0b1be7278ce9d",
  "exe_in_zip": "Window-Properties-main/Window Properties.exe",
  "exe_size": 40960,
  "exe_sha256": "f81b8b5b3ef538a3dc2287a30d9b841204b9bc2d2da7a71fb5e11c324147bf38",
  "source_files": 4,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_shapes3d": {
  "repo": "PeterSwinkels/3d-Shapes---vb6",
  "url": "https://codeload.github.com/PeterSwinkels/3d-Shapes---vb6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 154163,
  "zip_sha256": "9e2060cdf37b8f3d31de181ac56dfe6e2df3ee8f3f253faa96bb6758820f46d0",
  "exe_in_zip": "3d-Shapes---vb6-main/3D Shapes/3D Shapes.exe",
  "exe_size": 282624,
  "exe_sha256": "e0b6ae865552b99cb544857bee87cca60fb71dc7b6be5ac0caf9ff47c1fabc3a",
  "source_files": 4,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_restart": {
  "repo": "yereverluvinunclebert/Restart-Helper-VB6",
  "url": "https://codeload.github.com/yereverluvinunclebert/Restart-Helper-VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 25913,
  "zip_sha256": "8a1839e7fba76127a47ebbfa45a5f11a54235291830167129cb3e4a829602a02",
  "exe_in_zip": "Restart-Helper-VB6-main/restart.exe",
  "exe_size": 28672,
  "exe_sha256": "0abb75973d2f5a80b25e1c4cdfda4a710d426f644cab9f897d32ee6c9e516fb2",
  "source_files": 4,
  "license": "GNU GENERAL PUBLIC LICENSE"
 },
 "r27_listview": {
  "repo": "RizkyKhapidsyah/Menampilkan-Data-ke-ListView__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/Menampilkan-Data-ke-ListView__VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 16049,
  "zip_sha256": "cdfa82c46317fb72833751c7f4ab4ad2b05e8fde67240678fb83b4f632e9683d",
  "exe_in_zip": "Menampilkan-Data-ke-ListView__VB6-master/demo/Project1.exe",
  "exe_size": 20480,
  "exe_sha256": "43b0309a02d406e03ccf5145b24e96c8a966d86b2df3a177db7efa9931f1898b",
  "source_files": 3,
  "license": "This is free and unencumbered software released into the public domain."
 },
 "r27_progressbar": {
  "repo": "RizkyKhapidsyah/Menjalankan-ProgressBar__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/Menjalankan-ProgressBar__VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 8734,
  "zip_sha256": "fcbb917b495d8d90ae563009712a4a9431c4f7dea0725d81e8623625f92e29f5",
  "exe_in_zip": "Menjalankan-ProgressBar__VB6-master/result/Project1.exe",
  "exe_size": 20480,
  "exe_sha256": "f7b3a33710d59219e9dfeaec68b7a2944c903b108be2034e44bb3166c260d090",
  "source_files": 3,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_fontlist": {
  "repo": "RizkyKhapidsyah/Menampilkan-Font-Yang-Terinstall-di-PC__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/Menampilkan-Font-Yang-Terinstall-di-PC__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 14081,
  "zip_sha256": "8c43d649b1fd55109bd7852209f10f3a48e8a4fdc2f036044a7cb99926e95e94",
  "exe_in_zip": "Menampilkan-Font-Yang-Terinstall-di-PC__VB6-main/demo/Project1.exe",
  "exe_size": 20480,
  "exe_sha256": "fcc96208df816928266b4901f6666d6d7336731990e52c9df4c8e97c8b213ba7",
  "source_files": 3,
  "license": "This is free and unencumbered software released into the public domain."
 },
 "r27_richprint": {
  "repo": "RizkyKhapidsyah/Mencetak-Semua-Isi-Rich-TextBox__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/Mencetak-Semua-Isi-Rich-TextBox__VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 10951,
  "zip_sha256": "0a42d3830d8f69cc49c26f2577100d32b2baf02e6ec74f364583b05d5099a5ed",
  "exe_in_zip": "Mencetak-Semua-Isi-Rich-TextBox__VB6-master/demo/Project1.exe",
  "exe_size": 20480,
  "exe_sha256": "4cc0a2a1ed954f9c99dd8a237cd44c89102c217f41ee1233a1b650266e9a9549",
  "source_files": 4,
  "license": "This is free and unencumbered software released into the public domain."
 },
 "r27_advgrid": {
  "repo": "RizkyKhapidsyah/OCX_Advanced_Grid__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Grid__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 103920,
  "zip_sha256": "dfce4d445bdd7816dabc540cbde8425eb1ec05353bb7a7883fe753417ff71b91",
  "exe_in_zip": "OCX_Advanced_Grid__VB6-main/demo/Project1.exe",
  "exe_size": 28672,
  "exe_sha256": "f2613d9962c846f888f917df27caab1259d02d3d387ff3e7467ae6b62693dfcd",
  "source_files": 4,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_namedpipe": {
  "repo": "PeterSwinkels/Named-Pipes",
  "url": "https://codeload.github.com/PeterSwinkels/Named-Pipes/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 12788,
  "zip_sha256": "ffa1cc474ed1353dc4d8c767c432dd9ef870160c05d52e4096901bafbf6eaa04",
  "exe_in_zip": "Named-Pipes-main/Sender.exe",
  "exe_size": 20480,
  "exe_sha256": "a66d14ceb2bc0dfbfe0197f28727a34d504c030cecd8f2a47f497ba2b585866c",
  "source_files": 2,
  "license": "未明（repo 內無 LICENSE 檔）"
 },
 "r27_imagemonitor": {
  "repo": "PeterSwinkels/Image-Monitor",
  "url": "https://codeload.github.com/PeterSwinkels/Image-Monitor/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 11893,
  "zip_sha256": "bf3e0784ddf994a1f293e8bc90a1e51621c69a5fec4a6b59ee477a7189755e68",
  "exe_in_zip": "Image-Monitor-main/Image Monitor.exe",
  "exe_size": 36864,
  "exe_sha256": "cc6fb735dfb255d0e3854169262a780322940027799e4cb25d0ca230a3473e7e",
  "source_files": 3,
  "license": "未明（repo 內無 LICENSE 檔）"
 }
}
```

## 探測未納入（明列）

- 下載探測 51 包（`round27_d_work/dl/`、`dl1_meta.json`、
  `dl3_meta.json`、`probe.json`）：原始碼-only 15 包（PSC MonthView/
  中文象棋/日期選擇器、hongfu553 台灣、kaoshou、OlimilO1402、
  meyskens、gdzx、w2sft、VaderConsulting 5 支等）未納入量化。
- PeterSwinkels 未用 VB6 另 8 支有 exe（Create-Window、Icon-Extractor
  已納入；DOSPad 非 VB、Mathematics/Procedure-Sorter/Get-Memory/
  Find-Executable 模組-only 未納入，避免分母 0 樣本灌數）。
- Rizky OCX_Advanced_Control 7 支 aUfo*.ocx 與 GridAdv.ocx：
  無對應 GT 原始碼（僅 demo 表單），只探測未納入量化。
- Named-Pipes Receiver.exe 與 Sender 同專案，只納 Sender 1 支。

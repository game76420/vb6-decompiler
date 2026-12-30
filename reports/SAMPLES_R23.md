# 第二十三輪 C 線新樣本（2026-12-30）

共 13 支真 VB6 exe，全部附原始碼 GT、只靜態分析、絕不執行。
與既有 `samples/` 頂層 exe/dll/ocx 全雜湊比對：13 支皆無重複。
來源皆 GitHub PeterSwinkels 各 repo 分支 zip（codeload，commit 未查證，
分支名與 zip 雜湊明列；GT 與 exe 同 repo 同分支）。repo 無 LICENSE 檔，
授權未明，僅供本地靜態分析，不建議再散布、不打包。

## 優先目標達成情形（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**未取得**。
  GitHub repo 搜尋 MonthView/FlatScrollBar/taiwan + vb6 皆 0 筆；
  本輪 13 支皆 0x409 + Native。歷輪繁中全 Native 觀察維持。
- FlatScrollBar 新編譯樣本：**未取得**。DiscMaster 新查詢
  `"Begin MSComCtl2.FlatScrollBar" LargeChange` 6 命中皆 .frm
  （VBto 範例、WinZoom、txtrial 範例、Picture Viewer、Fabipo），
  逐一 browse 確認原始碼-only、無編譯檔；商業控件範例依前例不收。
- MonthView 新編譯樣本：**未取得新支**。DiscMaster 新查詢
  `"Begin MSComCtl2.MonthView" ShowWeekNumbers` 8 命中：ADC（既有）、
  Knoton AgendaSource（原始碼-only）、Virtual Hypnotics VH.exe
  （與既有 r19_vh 同源重複）、Chip calendar（原始碼-only）、
  benchmain（原始碼-only）。旗標順序等未解維持。
- 替代收穫：零控件表單真樣本 1 支（r23_connect4，揭露整表
  被丟棄的通用根因，見 round23_c_diag.md）；MSFlexGrid 新 GT
  實例 6 筆（menuexplorer×2/registryeditor/windowscanner/htmldocex×2）；
  Winsock×3、CommonDialog、MDIForm、UserControl 實例多筆。

## 附原始碼 GT（13 支）

### r23_depot.exe
- 487,424 B，SHA-256 `c54d7c1d904a68d39174b87c201cb3d263b3f454e3eab9d923ba438c5dc12b55`
- 來源：`https://codeload.github.com/PeterSwinkels/Depot/zip/refs/heads/main`（zip 236,190 B，SHA-256 `31f96aa2c54235baaf2f81628cb28b2722a15708e9a2de02742c1c24def39fd7`）內 `Depot-main/Depot/Depot.exe`
- GT：`r23_depot_source/`（37 檔）
- 靜態：VB6、project=DepotbeheerderProgramma、LangID 0x409、Native=True、表單 16：BackupVenster(4), DepotbeheerderVenster(5), FaktuurInvoerVenster(12), FaktuurtekstVenster(4), FakturenVenster(4), FaktuurVenster(41), InstellingenVenster(27), KlantenVenster(21), MenuVenster(5), PrinterVenster(8), VoorraadVenster(7), VoorraadCorrigerenVenster(8), VoorraadInvoerVenster(12), InloggenVenster(5), ZoekVenster(9), LijstObject(2)

### r23_imexport.exe
- 196,608 B，SHA-256 `13b46f69acb3cbdb8d42fe20127b294b1e904b73814fdc3da141a545dc02c99c`
- 來源：`https://codeload.github.com/PeterSwinkels/Depot/zip/refs/heads/main`（zip 236,190 B，SHA-256 `31f96aa2c54235baaf2f81628cb28b2722a15708e9a2de02742c1c24def39fd7`）內 `Depot-main/Depot/Import Export/ImExport.exe`
- GT：`r23_imexport_source/`（11 檔）
- 靜態：VB6、project=ImportExportProgramma、LangID 0x409、Native=True、表單 6：WachtwoordVenster(2), GegevensVenster(23), ImportExportVenster(11), InvoerVenster(5), ZoekVenster(9), LijstObject(2)

### r23_deelname.exe
- 110,592 B，SHA-256 `f03c7227a7bfba1177bacfcda2b3e395f490cc16c0146b2bbcce275c75107b42`
- 來源：`https://codeload.github.com/PeterSwinkels/Deelname-Teller/zip/refs/heads/main`（zip 41,111 B，SHA-256 `9bd7b4d975ca0202f9fba5e9f2719f45960079175b4b12377317236351d9fb9d`）內 `Deelname-Teller-main/Deelname/Deelname.exe`
- GT：`r23_deelname_source/`（12 檔）
- 靜態：VB6、project=DeelnameTellerProgramma、LangID 0x409、Native=True、表單 4：HoofdVenster(1), MenuVenster(7), DeelnameDatumsVenster(4), DeelnameVenster(14)

### r23_clientserver.exe
- 61,440 B，SHA-256 `61cecfc04b70f14bd2759a560d5880e3f6bf5ee86a1b53ff1d0e07113ab1327f`
- 來源：`https://codeload.github.com/PeterSwinkels/Client-Server/zip/refs/heads/master`（zip 27,061 B，SHA-256 `49eade0f7ec3e1d17c90193e5d4eaac0508e085a2d8bb355fbfa16703232f8a6`）內 `Client-Server-master/ClntSrvr/ClntSrvr.exe`
- GT：`r23_clientserver_source/`（5 檔）
- 靜態：VB6、project=ClientServerProgram、LangID 0x409、Native=True、表單 1：InterfaceWindow(32)

### r23_menuexplorer.exe
- 73,728 B，SHA-256 `cda6e558b537fcb996ec2d90b55d52669f184fb4066b7aacea9c1ab5d535b959`
- 來源：`https://codeload.github.com/PeterSwinkels/Menu-Explorer/zip/refs/heads/master`（zip 29,298 B，SHA-256 `8af079a591ba2d0e782fc0c658ceb16116fc163e43c2e4263cdbb688019dfccc`）內 `Menu-Explorer-master/Menu Explorer.exe`
- GT：`r23_menuexplorer_source/`（5 檔）
- 靜態：VB6、project=MenuExplorerProgram、LangID 0x409、Native=True、表單 1：MenuExplorerWindow(14)

### r23_registryeditor.exe
- 69,632 B，SHA-256 `45cc9ba16cf5ee6fd3e15a063d1c447e81bc4c6aa3fe3cede7907451d64554d9`
- 來源：`https://codeload.github.com/PeterSwinkels/Registry-Editor/zip/refs/heads/master`（zip 35,740 B，SHA-256 `f3d4aaf537dbf9db391247e9196a23b987208d16afc716e2ce8221abb9c3722f`）內 `Registry-Editor-master/Registry Editor.exe`
- GT：`r23_registryeditor_source/`（5 檔）
- 靜態：VB6、project=RegistryEditorProgram、LangID 0x409、Native=True、表單 1：RegistryEditorWindow(15)

### r23_windowscanner.exe
- 81,920 B，SHA-256 `cd380571a62993b45977404a1dcf824ad28220417e1b50f4dfcb090568f44264`
- 來源：`https://codeload.github.com/PeterSwinkels/Window-Scanner-vb6-/zip/refs/heads/master`（zip 42,603 B，SHA-256 `0aa4e2634b4ae9d30dd466516bf0197a7df3e97a8bef95dd876949c1cd42cbbc`）內 `Window-Scanner-vb6--master/Winscan/Winscan.exe`
- GT：`r23_windowscanner_source/`（5 檔）
- 靜態：VB6、project=WindowscannerProgram、LangID 0x409、Native=True、表單 1：WindowScannerWindow(42)

### r23_htmldocex.exe
- 53,248 B，SHA-256 `11d87244689d96b00433846c3ca662eac7840fbec6c109f46845d808fc44526d`
- 來源：`https://codeload.github.com/PeterSwinkels/HTML-Document-Explorer/zip/refs/heads/master`（zip 23,617 B，SHA-256 `95b0e4172b1f555d7c8529a2b18efd1cdfadf18eba65b5adf6106b1fe910982b`）內 `HTML-Document-Explorer-master/HTML Document Explorer/HTMDocEx.exe`
- GT：`r23_htmldocex_source/`（5 檔）
- 靜態：VB6、project=HTMLDocumentExplorerProgram、LangID 0x409、Native=True、表單 1：InterfaceWindow(9)

### r23_desktopexplorer.exe
- 225,280 B，SHA-256 `e1a17bae85871732f90f5eeb86f4f27c63363838b0ea2d06b2d594d209ce287f`
- 來源：`https://codeload.github.com/PeterSwinkels/Desktop-Explorer/zip/refs/heads/main`（zip 292,714 B，SHA-256 `5781a5c3c642349df718957db01772b6ecacc97255a9e8ba1a2842eb4171bd71`）內 `Desktop-Explorer-main/Desktop Explorer/Desktop Explorer.exe`
- GT：`r23_desktopexplorer_source/`（5 檔）
- 靜態：VB6、project=DesktopExplorerProgram、LangID 0x409、Native=True、表單 1：DesktopExplorerWindow(16)

### r23_consoleshell.exe
- 135,168 B，SHA-256 `927d16a0580e097b52050958f8575966fb7e754c1cac37cea1c5b0cd32baa6b5`
- 來源：`https://codeload.github.com/PeterSwinkels/Console-Shell/zip/refs/heads/master`（zip 95,316 B，SHA-256 `7eb9c3c17b301650e682c574d25b334eadfbdb713cb2f42a919a9c8ac348b28f`）內 `Console-Shell-master/Console Shell.exe`
- GT：`r23_consoleshell_source/`（5 檔）
- 靜態：VB6、project=ConsoleShellProgram、LangID 0x409、Native=True、表單 1：InterfaceWindow(15)

### r23_connect4.exe
- 45,056 B，SHA-256 `36d20eef9c9154d4db72fe439782e14ef5994254422cc1d46b098137e8e1d749`
- 來源：`https://codeload.github.com/PeterSwinkels/Connect-Four/zip/refs/heads/main`（zip 18,674 B，SHA-256 `7c641421fbf498fc5036c7888ffc2e18a012dda414a2d6048214280d103a789e`）內 `Connect-Four-main/Connect4/Connect4.exe`
- GT：`r23_connect4_source/`（5 檔）
- 靜態：VB6、project=Connect4Program、LangID 0x409、Native=True、表單 GT 1（InterfaceWindow 零控件；基線工具誤丟棄為 0，C 線副本修復為 1，見 round23_c_diag.md）

### r23_agenda.exe
- 40,960 B，SHA-256 `0d6ada7373081bb5a68d1b35e85591d61d0852489425ee70b8d36c44324faa9c`
- 來源：`https://codeload.github.com/PeterSwinkels/Agenda/zip/refs/heads/main`（zip 27,123 B，SHA-256 `e6dd43cbe58d3c182c329ff9b4aa2403860a1c4ff172446f0509adc181e5a0dd`）內 `Agenda-main/Agenda/Agenda.exe`
- GT：`r23_agenda_source/`（8 檔）
- 靜態：VB6、project=AgendaProgram、LangID 0x409、Native=True、表單 1：MainWindow(10)

### r23_pictureviewer.exe
- 53,248 B，SHA-256 `1924a7c34eac43d0f46f7fd6e8426592477a312c754ac56caa2e8262ee2da291`
- 來源：`https://codeload.github.com/PeterSwinkels/Picture-Viewer/zip/refs/heads/main`（zip 20,790 B，SHA-256 `99459a717374d95cdb0421bf442f257ae0bb6be5e79e0330011c9eeeab227a93`）內 `Picture-Viewer-main/Picture Viewer/Picture Viewer.exe`
- GT：`r23_pictureviewer_source/`（5 檔）
- 靜態：VB6、project=PictureViewerProgram、LangID 0x409、Native=True、表單 2：ViewerWindow(3), SettingsWindow(15)

## 排除（查過未收）

- DOSPad DOSPAD.EXE：DOS exe（無 PE 簽名），非 VB。
- Agenda Reader.exe、Depot ImExport 以外同 repo 副本：同專案
  第二支僅收 ImExport（不同 project），Reader 未收避免同源灌數。
- Blocks/3D Shapes/GUID-To-Path/Hoofdsteden/Klachten 等同作者
  repo 已下載探測（`samples/_dl_r23/gh/`），控件種類與已收重疊、
  未收錄；探測過程檔在 `samples/_dl_r23/`，不屬正式樣本。

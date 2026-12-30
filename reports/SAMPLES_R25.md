# 第二十五輪 D 線新樣本（2026-12-31）

共 13 支真 VB6 exe，全部附原始碼 GT、只靜態分析、絕不執行。
與既有 `samples/` 頂層 exe/dll/ocx 全雜湊比對：13 支皆無重複。
來源皆 GitHub codeload 分支 zip（commit 未查證，分支名與 zip
雜湊明列；GT 與 exe 同 repo 同分支）。授權未明者僅供本地
靜態分析，不建議再散布、不打包。探測檔 `samples/_dl_r25/`
（含 probe.json，38 repo 探測清單）。

## 優先目標達成情形（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**未取得**。
  本輪新查：GitHub repo 搜尋 `vb6 taiwan` 0 筆、`vb6 chinese`
  4 筆（簡中為主，收 Ezhengyin 1 支，LangID 0x804、Native）；
  DiscMaster deep 搜尋 MonthView/FlatScrollBar/Charset=136
  四查詢皆 timeout 未取得結果（明標未查證完成）。歷輪
  「繁中全 Native」觀察維持。
- FlatScrollBar 新編譯樣本：**未取得**。GitHub `vb6 scrollbar`
  5 repo：Rizky 三支為 VB 內建 H/VScrollBar 範例（已收，
  非 MSComCtl2.FlatScrollBar）、metroslider 為 UserControl
  原始碼-only。Orientation/Arrows 分離未解維持。
- MonthView 新編譯樣本：**未取得**。GitHub `vb6 calendar`
  7 repo：DateTimeControls/Desktop-Calendar 原始碼-only
  （無編譯檔）、Calendar-VB6 已收（自繪日曆、無 MonthView
  控件）。旗標順序/Appearance/StartOfWeek 未解維持。
- 替代收穫：模組-only 無表單真樣本 4 支（揭露 GUITable
  垃圾條目捏造表單根因）、空 Caption 頂層選單 1 例
  （系統匣 popup 根）、WMPLibCtl.WindowsMediaPlayer 新
  OCX 類 1 例（blob 23 欄 GT 全等）、MSAdodcLib.Adodc 與
  ComctlLib.StatusBar 新 GT 實例各 1、簡中 LangID 0x804
  新樣本 1 支（宋体 locale font approx 9 筆）。

## 附原始碼 GT（13 支）

### r25_calendar.exe
- 233,064 B，SHA-256 `cb28536bbbc307b9adc34593b0acb15a9ee49a61bd7ef825889a5db75e799005`
- 來源：`https://codeload.github.com/AlasdairKing/Calendar-VB6/zip/refs/heads/master`（zip 517,536 B，SHA-256 `d05c5149d24499a4ac7233a492470c82aac6da8128a8a45a9c4fcf1b84a16b06`）內 `Calendar-VB6-master/Installer/SourceDir/Calendar.exe`
- 授權 GPLv3（readme 明示）。GT：`r25_calendar_source/`（18 檔）
- 版本差明標：repo 根目錄 Calendar.exe（155,648 B）為舊版
  （frmMain 8 控件、無 frmRTF/frmSystemTray），未收；收錄的
  Installer 版與 GT 五表單控件數全等，另多 frmHelp/
  frmLargeFonts 兩表單 GT 無（binary 較新）。
- 靜態：VB6、project=Calendar、LangID 0x409、Native、
  表單 7：frmMain(22), frmAppointment(6), frmReminder(3),
  frmHelp(2), frmLargeFonts(1), frmSystemTray(4), frmRTF(1)

### r25_detailfinder.exe
- 57,344 B，SHA-256 `262e8aee44063afc2555f3f0ed594959787506a210c98b70795f5f9ca24b2848`
- 來源：`https://codeload.github.com/PeterSwinkels/Detail-Finder/zip/refs/heads/main`（zip 24,174 B，SHA-256 `30f4992957571fa4a1678824f2f6090d0fb79532cd06428a819dfb095a6c69d6`）內 `Detail-Finder-main/Detail Finder.exe`
- GT：`r25_detailfinder_source/`（6 檔）；授權未明
- 靜態：VB6、project=DetailFinderProgram、0x409、Native、
  表單 1：InterfaceWindow(30)，含 H/VScrollBar、File/Dir/
  DriveListBox

### r25_directorytree.exe
- 24,576 B，SHA-256 `13c843b5ef0c192b3d8b6bfa9cea572e27a83600a796e07701e23c329de3fb48`
- 來源：`https://codeload.github.com/PeterSwinkels/Directory-Tree/zip/refs/heads/master`（zip 8,153 B，SHA-256 `c05c3c2c7379ba3afa3f264e4e8737aae9f917e8333c77e04e86387417be8988`）
- GT：`r25_directorytree_source/`（2 檔，Module-only、
  Startup="Sub Main"、無表單）；授權未明
- 靜態：VB6、project=DirectoryTreeProgram、0x409、Native、
  form_count=0、表單 0

### r25_ezhengyin.exe
- 229,376 B，SHA-256 `57080a0ecbb583526cb835a8a8de581c3733568df92fcb5d49aaf72cb82cda1a`
- 來源：`https://codeload.github.com/xxdoc/VB6---EzhengyinWordGame/zip/refs/heads/master`（zip 442,192 B，SHA-256 `b5c7c49a5191ef458dce011047ea0fd2db7ecde591fcce57d807d448d831e4d1`）內 `[2] EXE/` 下 exe（同 repo C 語言版 exe 未收）
- 授權 GPL（LICENSE 檔）。GT：`r25_ezhengyin_source/`（11 檔）
- 靜態：VB6、project=EzhengyinWordGame、LangID 0x804
  （簡中）、Native、表單 4：FormMainWindow(71),
  FormSettings(69), FormDifficultyIndexHelp(5),
  FormGameReport(24)；WMPLibCtl.WindowsMediaPlayer×1
  （Visible=False）

### r25_getenvinfo.exe
- 24,576 B，SHA-256 `ac0ad745a884363a10aedc0567ec1fdb245799a5335ccc41533e749efa2636c9`
- 來源：`https://codeload.github.com/PeterSwinkels/Get-Environment-Information/zip/refs/heads/master`（zip 7,714 B，SHA-256 `0bbc8476751bbd95c3a9c795f8fea3e89e23e917e4770d7aad77e7841354c95d`）
- GT：`r25_getenvinfo_source/`（3 檔，Module-only 無表單）
- 靜態：VB6、project=GetEnvironmentInformationProgram、
  0x409、Native、form_count=0；基線工具誤捏造表單
  （見 round25_d_diag.md）

### r25_listprocesses.exe
- 32,768 B，SHA-256 `f4e22a6d534f74190f487597dd2a9419067780d859873e3ece2d7ca71389a5ab`
- 來源：`https://codeload.github.com/PeterSwinkels/Lists-Processes/zip/refs/heads/master`（zip 15,745 B，SHA-256 `fe79486e9a50bf0b40beb3f72fd117ebd683b84bb04af4377841dfead71e5c7b`）
- GT：`r25_listprocesses_source/`（2 檔，Module-only）
- 靜態：VB6、project=ListProcessesExample、0x409、Native、
  form_count=0、表單 0

### r25_motiondetector.exe
- 45,056 B，SHA-256 `7a5ccfcf0db57dc4da20f2697e15f4922229e3ad4228dedf4a914b11a6118fe8`
- 來源：`https://codeload.github.com/PeterSwinkels/vb6-Motion-Detector/zip/refs/heads/main`（zip 25,559 B，SHA-256 `9b99ad2f377aba9ed529625cf7d804823a0640acb91e2e3c0a360d57babfd2da`）
- GT：`r25_motiondetector_source/`（5 檔）；授權未明
- 靜態：VB6、project=MotionDetectorProgram、0x409、Native、
  表單 1：InterfaceWindow(17，Menu×14)

### r25_scrollblink.exe
- 20,480 B，SHA-256 `a84270329d744080b3328ea3c97ed34e12e3fe23475d141c30cf85c1660991f5`
- 來源：`https://codeload.github.com/RizkyKhapidsyah/Menghindari-Blink-di-Scrollbar__VB6/zip/refs/heads/master`（zip 11,450 B，SHA-256 `5198a51a061c70042eecaab363fd1299e6b053c783acb9381516a841f099d19a`）內 `demo/Project1.exe`
- 授權 Unlicense（LICENSE 檔）。GT：`r25_scrollblink_source/`（4 檔）
- 靜態：VB6、project=Project1、0x409、Native、表單 1：
  Form1(2)，ComctlLib.StatusBar×1（v5，Panels=1）

### r25_scrolllistbox.exe
- 20,480 B，SHA-256 `8d10c68233cae20c6aebff437b42b90e003e9ad18097ee78f42b4ded7a15421e`
- 來源：`https://codeload.github.com/RizkyKhapidsyah/Scrollbar-Horizontal-di-ListBox__VB6/zip/refs/heads/master`（zip 10,938 B，SHA-256 `262f49aecaeccecf73ad0ea6bdb5e917d681cb50d5f830fe53768f6839777e6e`）內 `demo/Project1.exe`
- 授權 Unlicense。GT：`r25_scrolllistbox_source/`（4 檔）
- 靜態：VB6、project=Project1、0x409、Native、表單 1：Form1(1)

### r25_shortcutreader.exe
- 20,480 B，SHA-256 `0b9db5df9bb1ef670c9c785c51aebd40b496cffef6513d95ed7f1b5a707c98b0`
- 來源：`https://codeload.github.com/PeterSwinkels/Shortcut-Reader/zip/refs/heads/main`（zip 6,356 B，SHA-256 `5ad83550cc1a2779bac8adca80864e33e40a6c8c439d5c8be7a6690e1d965bff`）
- GT：`r25_shortcutreader_source/`（3 檔，Module-only）
- 靜態：VB6、project=ShortcutReaderExample、0x409、Native、
  form_count=0、表單 0

### r25_skscroll.exe
- 24,576 B，SHA-256 `7a50549ef5ead93ba202f6a8e40fae46164de8aec3923cc93fffc1f9f30d2c75`
- 來源：`https://codeload.github.com/RizkyKhapidsyah/SK-Controls-MiscSplitter-Scrollbar-Scroll-Form__VB6/zip/refs/heads/main`（zip 15,407 B，SHA-256 `24b27650ddfd57f08340a4d95c23b7ae5082a29be5aa30614611fc7451867c8e`）
- GT：`r25_skscroll_source/`（4 檔）；授權 Unlicense
- 靜態：VB6、project=Project1、0x409、Native、表單 1：
  Form1(7)，MSAdodcLib.Adodc×1（Caption/RecordSource
  與 GT 全等）

### r25_solarsystem.exe
- 32,768 B，SHA-256 `9e09a88a3bbc48da94204a3d2638f688ac5a1305aedf07ac03b9326a651b0efd`
- 來源：`https://codeload.github.com/PeterSwinkels/Solar-System/zip/refs/heads/main`（zip 17,380 B，SHA-256 `af0527129fb7f1ae7e913c53009aea8aa8cc219c01666fff2d9a3cb2b0dbb25e`）
- GT：`r25_solarsystem_source/`（4 檔）；授權未明
- 靜態：VB6、project=SolarSystemProgram、0x409、Native、
  表單 1：InterfaceWindow(1，Timer)

### r25_vb6ball.exe
- 28,672 B，SHA-256 `73c74f0b224dc62f12f26ca13e7d12fbbac0cb323ff5d2fb6fd67f1c7242333a`
- 來源：`https://codeload.github.com/PeterSwinkels/vb6ball/zip/refs/heads/main`（zip 11,442 B，SHA-256 `8228e307ceab8767a6fc03508d8ab723f76a822f51d6b3273bf42ebc0c1d3171`）
- GT：`r25_vb6ball_source/`（3 檔）；授權未明
- 靜態：VB6、project=vb6BallProgram、0x409、Native、
  表單 1：InterfaceWindow(1，PictureBox)

## 排除（查過未收）

- PeterSwinkels 其餘探測 repo（Address/Balls/Bird/Cardfile/
  Code-Editor/CSV2XML/Devices/Game-Library/Math/Menu-3/
  Monsters/VBClock/User-Groups/Analog-Digital-Clock 等）：
  exe 無 MSVBVM60/50 簽名（DOS/VBDOS/其他語言）或無編譯檔，
  未收。完整探測清單 `samples/_dl_r25/probe.json`。
- TimoKunze/DateTimeControls、cocus/vb6-metroslider、
  mesutakcan/Desktop-Calendar：原始碼-only、無編譯檔。
- Calendar-VB6 repo 根目錄舊版 exe 與 Installer 內
  comdlg32.ocx（微軟 OCX 本體）：未收。
- Ezhengyin C 語言版 exe：非 VB，未收。
- DiscMaster 四查詢 timeout：未取得結果，不宣稱查無。

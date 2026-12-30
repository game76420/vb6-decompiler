# 第二十輪 B 線新樣本（2026-12-30）

共 13 支真 VB5/VB6 exe/dll，全部只靜態分析、絕不執行。
與既有 `samples/` 頂層 exe/dll/ocx 全雜湊比對：本輪 13 支
皆無重複（既有僅 Kr00l VBCCR18 一組重複）；收錄後頂層
107 檔、106 支唯一。微軟 runtime/OCX 本體不收錄、不保留
（安裝包拆出的 MSVBVM/VB6CHT/MSCOMCTL 等已刪除，正式
samples 目錄無此類檔案）。授權未明者僅供本地靜態分析，
不建議再散布。

## 優先目標達成情形（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**未取得**。
  本輪新繁中 5 支（ExtraCut/DialCare/NoJunk/WinPick4 VB6、
  AutoISP VB5）全為 0x404 + Native；加上既有繁中樣本，
  繁中全 Native 的觀察再加強，但仍無 P-Code 證據樣本。
- FlatScrollBar 新編譯樣本：**未取得**。DiscMaster 內容搜尋
  `"Begin MSComCtl2.FlatScrollBar"` 等新命中皆 PSC
  原始碼-only、Borg 重複或商業範例；既有仍僅 ccube/borg
  3 實例，Orientation/SmallChange/LargeChange 未解維持。
- MonthView 新編譯樣本：**未取得**。異值 GT（DX7 memo
  ShowToday/ShowWeekNumbers 預設異值、捷克 Calendar
  MultiSelect/ShowWeekNumbers=-1、StartOfWeek 變異）皆
  原始碼-only，同目錄無編譯檔；旗標順序未解維持。
- UpDown 變異：取得 Tapit（Orientation=1 橫向 + GT）。
  工具 extra min/value/increment/max=0/0/1/10、orig_*
  與 GT 全等，但 `updown_flags76_raw=0`、Orientation
  未解出——橫向實例 flags76 仍 0，支持 Orientation
  未持久化於該欄位（或在其他未定位欄位），給整合線。
- Animation AutoPlay/Center：取得 Fabrikam 2 實例
  （設計期 AutoPlay=-1、Center=-1 + GT）與 VisitHosts
  1 實例（設計期預設 + GT）。三實例 FullWidth/Height
  全等 GT，AutoPlay/Center 皆未解出；加上既有
  PDFCreator/pcmania80，「未持久化」由單例擴為多例支持。

## 附原始碼 GT（8 支）

### r20_tapit.exe
- 180,224 B，SHA-256 `f1808593eee2ffbf74329d0ddb096856ba6ef651fd2e296d9d184d7f41274135`
- 來源：DiscMaster `43587/Howtobank.bin/Data/Lect6/80_sTapit.zip/Tapit.exe`
  （zip 136,035 B，SHA-256 `b208cb34e73d27fe9f55d0d90c989cc51b1d5a76c4d67b3ad10eb8ce5bbe1fd2`）
- 授權未明（韓國 Howtobank CD 內附原始碼+exe，未見授權聲明）
- GT：`r20_tapit_source/`（26 檔 frm/frx/bas/cls/vbp/ReadMe；
  rComm.dll 等二進位未收）
- 靜態：VB6、project=Tapit、LangID 0x409、Native
  （NativeCodeVA 0x42A000）、7 表單、ComCtl2.UpDown×1
  （Orientation=1、Enabled=-1，見上）

### r20_fabrikam.exe
- 32,768 B，SHA-256 `eb58de9934f7ccc822137cf8c3e41b78fa88e916b7e75ff4aa80ab621d8e8ff4`
- 來源：DiscMaster `30769/APC0802CD1.iso/workshop/program/files/fabrikam20.exe/Fabrikam v208.zip/Program Files/Fabrikam International Inc/Source/Components/Progress Splash Screen/bin/fabProcessing.exe`
- Microsoft Fabrikam 範例應用，授權未查證，僅本地靜態分析
- GT：`r20_fabrikam_source/`（5 檔）
- 靜態：VB6、project=FabrikamProcessing、0x409、Native
  （0x405000）、2 表單、MSComCtl2.Animation×2
  （AutoPlay=-1、Center=-1，Full 315x49 / 67x49）

### r20_visithosts.exe
- 24,576 B，SHA-256 `dac6e160a8d5304873ace1f13c85b124cbf3ca6415042af353cdc821a4d03b2b`
- 來源：DiscMaster `23630/EPA005.iso/Wersje testowe/NetOp6.5/For Windows/w65e-500.exe/data1.cab/Guest_Files_32/Examples.zip/Examples/NFMscript/Visual Basic/VisitHosts/VisitHosts.exe`
- NetOp 商業產品附 script 範例，授權未明，僅本地靜態分析
  （FILECOPY.AVI 未收）
- GT：`r20_visithosts_source/`（3 檔）
- 靜態：VB6、project=Simple、0x409、Native（0x404000）、
  2 表單、MSComCtl2.Animation×1（設計期預設，Full 305x81）

### r20_stealthbot.exe
- 3,362,816 B，SHA-256 `0236ad20500df65a0a2e6c85047bd1e64ae37682c0c1c2460b6b52bf10dd306e`
- 來源：GitHub `stealthbot/StealthBot` release v2.7-dev493
  `StealthBot-v2.7_Build-493.zip`（1,949,667 B，
  SHA-256 `1524daabfaaeafba8b37695064fbea69a8a54989611b5111926a7d2f5a182ff5`）
- 授權未明（GitHub license=None）
- GT：`r20_stealthbot_source/`（137 檔，master
  `fd88c8b13f64d3b5c3c52855768be1d2ba5a3121` trunk；
  Installer/Components 內微軟 OCX/DLL 未收。release 與
  master 可能有版本差，fail 分類已考量）
- 靜態：VB6、project=StealthBot、0x409、Native
  （0x732000）、21 表單、Menu×181 大型壓力樣本

### r20_semivb.exe
- 1,331,200 B，SHA-256 `2f0bef669f6009f26a5d1f7e466237520f8b6991e3de1c8c0910285b18514d8a`
- 來源：GitHub `VBGAMER45/Semi-VB-Decompiler` raw master
  `Semi VB Decompiler/Install Folder/SemiVBDecompiler.exe`
- 授權未明（license=None）；僅作樣本靜態分析，不拆其
  核心、不借用其邏輯宣稱證據（Helper DLL 非 VB，未收）
- GT：`r20_semivb_source/`（70 檔，master
  `d097e68da60a38a780d41f783844dd7e4856e54b`）
- 靜態：VB6、project=VBDecompiler、0x409、Native
  （0x541000）、9 表單

### r20_vbscroll.exe
- 81,920 B，SHA-256 `355237b129a56e42981f2286ebada9d3b19930f3ba4ada73a8bfb48f0cd4321a`
- 來源：GitHub `hlizard/VBScroll` raw master VBScroll.exe
  （與 GT 同 repo 同 commit，GT 對應最 exact）
- 授權 GPL-2.0
- GT：`r20_vbscroll_source/`（11 檔，master
  `a3195f49a788926b0cb67955c4c868ea300f8008`）
- 靜態：VB6、project=VBScroll、LangID 0x804（簡中）、
  vb6chs.dll、Native（0x410000）、2 表單/UC

### r20_vb6tkinter.dll
- 1,146,880 B，SHA-256 `ab97a683e06288bd73cbe8dacf4653e9486f7a850cfebd0c1474eaa070b3de46`
- 來源：GitHub `cdhigh/Vb6Tkinter` release v1.9.2 zip
  （2,132,065 B，SHA-256 `1dc5498645e51220503533c3f8643ac18d5cd5998a51a5ec32caa1d985c939fd`；
  zip 內 VB6_SP6_Fix 等微軟相關包未收）
- 授權 MIT
- GT：`r20_vb6tkinter_source/`（65 檔，master
  `60c3d2ffd3d739deb67cbc86cfcd3aaf9c9123e3`；release 與
  master 可能有版本差）
- 靜態：VB6、project=Vb6Tkinter、0x804（簡中）、
  vb6chs.dll、Native（0x1F48F000）、7 表單/UC、ActiveX DLL

### r20_desktopcalendar.exe
- 73,728 B，SHA-256 `85d280dfa81efb5b5964238de33ac51fbeb48499621e8bc927b6f0aee46aaa85`
- 來源：GitHub `mesutakcan/Desktop-Calendar` release v1.3
  zip（26,354 B，SHA-256 `b689a09be41d54aa51657af30444a298c5aadddc20746bd6e9f5442c121be380`）
- 授權 GPL-3.0
- GT：`r20_desktopcalendar_source/`（10 檔，main
  `a7d020784fb0baf299b215ee46bcd18ed9175738`）
- 靜態：VB6、project=ASDesktopCalendar、0x409、Native
  （0x40E000）、1 表單（自繪日曆，無 MonthView）

## 繁中無 GT（5 支，皆 Native）

自洽量測口徑（無 GT 對照，correct% 不可與 GT 樣本同等解讀）。

### r20_tw_extracut.exe
- 1,810,432 B，SHA-256 `d405d8cd52285408a7cd3664c8252b01682fc2b3c1ddc82402a53b58033a113a`
- 來源：Softking 鏡像 `https://dl.softking.tw/4109e53ce10bb1f69963014095347822/softking/soft/tw/e/ExtraCut.zip`
  （zip 1,370,092 B 尾端截斷，主程式以 zip 本地表頭提取
  CRC 全等；同包 ExtraCut1/2.dll 非 VB、bass/ogg 未收）
- 免費軟體（Softking 標示 ExtraCut 3.0.0 繁體中文），無 GT
- 靜態：VB6、project=ExtraCut、0x404、vb6cht.dll、Native
  （0x4A2000）、9 表單、自製 UC（ExtraButton×34 等）

### r20_tw_dialcare.exe
- 1,724,416 B，SHA-256 `6595db676607738da7f8638717b2cea56fcd41df86c894e1ca9e8db4c2ea4456`
- 來源：Wayback `https://web.archive.org/web/20020213035558id_/http://www.saintop.com/dc103.exe`
  （安裝包 1,915,904 B，SHA-256 `59ed144c53b234a3e0b1a95da75a22739ad266dd2d04d321b8028678ed3b78fa`；
  靜態拆 SFX zip + MSZIP CAB，微軟檔未收）
- 授權未明（Saintop 共享/免費性質未逐項查證），無 GT
- 靜態：VB6、project=DialCare、0x404、vb6cht.dll、Native
  （0x579000）、8 表單

### r20_tw_autoisp.exe
- 1,969,152 B，SHA-256 `ba8b62c6e52baed5b2fc48947cf7a4e925b917aa4ac9df781ac6b97967f9f6bd`
- 來源：Wayback `https://web.archive.org/web/20010530075206id_/http://www.saintop.com/AutoISP.exe`
  （安裝包 2,358,784 B，SHA-256 `8ab63f215890b5378c12d13bdfa312af0cba5b3e3ee705afa15fbddb04962410`；
  靜態拆 SFX zip + SZDD）
- 授權未明，無 GT
- 靜態：**VB5**（MSVBVM50）、project=AutoISP、0x404、
  vb5cht.dll、Native（0x5B1000）、8 表單

### r20_tw_nojunk.exe
- 503,808 B，SHA-256 `bdebf6c53f43a483fc1ac8bc96a4b113d31d11dde213d42748fda5ff751b825d`
- 來源：Wayback `https://web.archive.org/web/20030626125607id_/http://www.saintop.com/nj206.exe`
  （安裝包 2,126,336 B，SHA-256 `0b1283a3ef1b196c6e999a49614d72d148a8d85b3d10eb2bcf572baad2a0257d`）
- 授權未明，無 GT
- 靜態：VB6、project=NoJunk、0x404、vb6cht.dll、Native
  （0x476000）、5 表單、MSComctlLib Toolbar/ListView/ImageList

### r20_tw_winpick4.exe
- 839,680 B，SHA-256 `faa0f2fe5a956c713589cde02046d4e147f5df94053423acf8247f2496f2ad5f`
- 來源：Wayback `https://web.archive.org/web/20030626131847id_/http://www.saintop.com/wpf104.exe`
  （安裝包 2,338,304 B，SHA-256 `52c2e23428ef1b8cdc961602acbf3558e1229170617666fe878522d6d2e9f150`）
- 授權未明，無 GT
- 靜態：VB6、project=WinPick4、0x404、vb6cht.dll、Native
  （0x4C5000）、4 表單、MSFlexGrid×4

## 排除（查過未收）

- PSC/Planet Source Code 鏡像（DiscMaster 15878 等）：
  FlatScrollBar/Animation/MonthView 線索逐一 browse，
  皆原始碼-only 無編譯檔（PSC 慣例不收編譯檔）。
- 商業控件範例（NCTAudioStudio UpDown 78+ 筆、saxui/
  Xceed/AppMentor/FlyTreeX MonthView、txtrial/VBto
  FlatScrollBar）：依前例不收。
- 重複：PC Master Scheduler.exe 與既有 r18_scheduler
  雜湊全等；Borg's Player 與 r18_borg 重複；ccube 已收。
- 鏡像損壞/未取得：ExtraMidi.zip 截斷、TextMultiReplace
  僅剩 help.txt+ico、ExtraPlayer 回 HTML；Saintop
  Ai276u.exe/wl125.exe Wayback 連線被關閉未取得。
- 價值低未收：ScheduleCheck.exe（0 表單）、StealthBot
  Launcher.exe、Vb6Tkinter Setup exe、SemiVB Helper DLL
  （非 VB）、ExtraCut1/2.dll（非 VB）。
- GitHub/archive.org 搜尋繁中 VB6、FlatScrollBar、
  MonthView：無可驗證新編譯樣本（多為文件/論壇/原始碼）。
- DiscMaster `"Charset = 136"` 查詢 read timeout 未完成。

探測過程檔在 `samples/_dl_r20/`（搜尋 JSON、探測/拆包腳本、
未收候選），不屬正式樣本。

# 第二十一輪 B 線新樣本（2026-12-30）

共 11 支真 VB5/VB6 exe/ocx，全部只靜態分析、絕不執行。
與既有 `samples/` 頂層 exe/dll/ocx 全雜湊比對：本輪 11 支
皆無重複（既有僅 Kr00l VBCCR18 一組重複）；收錄後頂層
118 檔、117 支唯一。微軟 runtime/OCX 本體不收錄、不保留
（FreeFTP 安裝包內 MSVBVM 相關 DLL/OCX、SAMS 資料庫備份
與圖片未收）。授權未明者僅供本地靜態分析，不建議再散布。
GitHub 樣本以 codeload 分支 zip 取得（API 額度受限，
commit 未查證，分支名與 zip 雜湊明列；GT 與 exe 同 repo
同分支，版本對應優於 release/master 分離者）。

## 優先目標達成情形（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**未取得**。
  本輪新繁中 1 支（MDB2SQL VB6）仍為 0x404 + Native；
  繁中全 Native 觀察再加強，仍無 P-Code 證據樣本。
  新查管道：Softking 站內搜尋 VB6/Visual Basic/MSVBVM60/
  MSVBVM50/VB5（新條目 Automatic WallPaper Changer 鏡像
  已失效、MDB2SQL、The Real MP3 Finder 安裝包、某數魔術
  1.2 鏡像回 HTML/1.3 安裝包非 VB 表頭、簡單文書編輯器
  zip 截斷、FreeFTP VB5 英文）；Saintop 未取檔
  （Ai276u/wl125/wl111/nj104/NoJunk1/dc102/apc101/fc102/
  wpf103）Wayback 下載連線被關閉、Softking 鏡像路徑回
  HTML 未取得；DiscMaster `"Charset = 136"` 100 命中僅
  1 筆 .frm（DBMaker DAO 範例，非繁中樣本）。
- FlatScrollBar 新編譯樣本：**未取得**。DiscMaster 新查詢
  `"Begin ComCtl2.FlatScrollBar"` 0 命中、
  `"FlatScrollBar" "Arrows = 1"` 僅 PSC/VBto 範例；
  既有命中目錄（asuper1a/CD-Player=Borg 重複）無新檔。
  Orientation/Arrows 分離、Small/Large 順序未解維持。
- MonthView 新編譯樣本：**未取得**。DiscMaster 新查詢
  `"Begin ComCtl2.MonthView"` 0 命中、`"StartOfWeek ="`、
  `"ShowToday = 0"`、`"MonthRows ="` 皆 100 命中但
  0 筆 .frm（搜尋模糊命中）；既有命中目錄
  （Black Book calendar、win32puzzle、Howtobank
  diarysource/Schedule/SMS/1-skin、Chip calendar.zip）
  皆原始碼-only 無編譯檔；PC Master Scheduler 與既有
  r18_scheduler 重複、ScheduleCheck 0 表單。旗標順序/
  Appearance/StartOfWeek/Title 色未解維持。
- 未定位 OCX 旗標變異（替代收穫）：DTPicker 新 GT 實例
  6 筆（KeepInSync×3 Format=22937602/22937602/22937600、
  CurrentDate 分數/整數；SAMS×3 含明示 Font）；ListView
  新 GT 實例 2 筆（ActiveTools，view 解析值與
  view_candidate 不一致，見 diag）；UpDown Alignment
  查詢命中皆 NCTAudioStudio 商業控件範例（依前例不收）
  與 ADC（既有 r18_adc 同源），無新變異實例。

## 附原始碼 GT（9 支）

### r21_keepinsync.exe
- 24,576 B，SHA-256 `08f11a0fcfe98f684356c98b5d7e7714b956317248c175500bf1adec8a89385c`
- 來源：DiscMaster `23630/EPA005.iso/Wersje testowe/NetOp6.5/For Windows/w65e-500.exe/data1.cab/Guest_Files_32/Examples.zip/Examples/NFMscript/Visual Basic/KeepInSync/KeepInSync.exe`
- NetOp 商業產品附 script 範例，授權未明，僅本地靜態分析
- GT：`r21_keepinsync_source/`（2 檔 frm/vbp）
- 靜態：VB6、project=KeepInSync、LangID 0x409、Native
  （NativeCodeVA 0x404000）、1 表單、MSComCtl2.DTPicker×3

### r21_qa.exe
- 266,240 B，SHA-256 `aa61fc1f4e179c2f95ea393104302aaf149151a008c130ed580fb2ba9c4d64d2`
- 來源：GitHub `PeterSwinkels/Query-Assistant` master 分支
  zip（1,034,912 B，SHA-256 `3c35b00d74bc54461dd62b6ad584bff18ae3c00b77e90c0ceadb61fc4a0cf068`）
  內 `Qa.exe`
- 授權未明（repo 無 LICENSE 檔）
- GT：`r21_qa_source/`（8 檔）
- 靜態：VB6、project=QueryAssistantProgram、0x409、Native
  （0x43F000）、2 表單、31 控件

### r21_kcalc.exe
- 421,888 B，SHA-256 `2a5c6b7ca5382b75440310c828d109c084606b33dd14f87f2b8b4e2a2c3b2041`
- 來源：GitHub `PeterSwinkels/KCalc` main 分支 zip
  （146,800 B，SHA-256 `ea7849274b4763d6ca1b2d1d992ad7626988d7c2d2adc9a0f1a192ba72a60615`）
  內 `KCalc.exe`（原始碼在 `KCalc/` 子目錄）
- 授權未明（repo 無 LICENSE 檔；荷蘭文介面）
- GT：`r21_kcalc_source/`（22 檔含 README）
- 靜態：VB6、project=KeukenCalculatorProgramma、0x409、
  Native（0x465000）、20 表單（含 MDIForm）、294 控件

### r21_sams.exe
- 7,127,040 B，SHA-256 `5fd4c14d7db6326795fd5f306de2e21c821684cea8403ec5869a87f569367b57`
- 來源：GitHub `prashanth-kumar-g/student-attendance-management-system`
  main 分支 zip（11,402,233 B，SHA-256
  `c9aad81b6dd50d09d1ba7e872bd006417e127d022a547a10b214e6161f6d9d01`）
  內 `Student Attendance Management System.exe`
- 授權 CC BY-NC 4.0（repo LICENSE 明示）
- GT：`r21_sams_source/`（38 檔；資料庫 .bak 與圖片未收）
- 靜態：VB6、project=StudentAttendanceManagementSystem、
  0x409、Native（0xA70000）、17 表單（13 Form/MDIForm +
  4 DataReport）、219 控件、MSComCtl2.DTPicker×3、
  ProgressBar×1、CommonDialog×4

### r21_activetools.exe
- 315,392 B，SHA-256 `e5ab38a6863061436fc50c762fe092e11a3b5c2059e11101f9ada61b6c33bce2`
- 來源：GitHub `lvcabral/ActivePack` master 分支 zip
  （1,008,121 B，SHA-256 `542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad`）
  內 `Source/ActiveTools/ActiveTools.exe`
- 授權 MIT（repo LICENSE，Copyright Marcelo Lv Cabral）
- GT：`r21_activetools_source/`（19 檔含 LICENSE）
- 靜態：VB6、project=ActiveTools、0x409、Native
  （0x43D000）、4 表單、MSComctlLib ListView×2/Toolbar/
  StatusBar/TreeView/ImageList×2（葡萄牙文欄位）

### r21_activescroll.ocx
- 86,016 B，SHA-256 `21607efe0fe39f770a30aeec5e096d9cb5c2b093ca8dea3e04de27ecbeaf3997`
- 來源：同 ActivePack zip，`Source/ActiveScroll/ActiveScroll.ocx`
- 授權 MIT（同上）
- GT：`r21_activescroll_source/`（7 檔含 LICENSE；
  Example 子目錄原始碼一併收）
- 靜態：VB6、project=rdActiveScroll、0x409、Native、
  UserControl×1 + frmAbout

### r21_activecal.ocx
- 77,824 B，SHA-256 `9ea71b3b0727120c165296cc9e20272d3724e6f52738e7f38bc3f9a2049ec8d2`
- 來源：同 ActivePack zip，`Source/ActiveCal/Released/ActiveCal.ocx`
- 授權 MIT（同上）
- GT：`r21_activecal_source/`（8 檔含 LICENSE）
- 靜態：VB6、project=rdActiveCal、0x409、Native、
  UserControl（48 控件 Label 陣列日曆）+ frmAbout

### r21_activedate.ocx
- 118,784 B，SHA-256 `5e304029a7365853c7e7be77c66e2995ba6bef55133b9319340323b63423528f`
- 來源：同 ActivePack zip，`Source/ActiveDate/Released/ActiveDate.ocx`
  （同目錄 ActiveDate102.ocx 舊版未收）
- 授權 MIT（同上）
- GT：`r21_activedate_source/`（10 檔含 LICENSE）
- 靜態：VB6、project=rdActiveDate、0x409、Native、
  3 表單/UC、72 控件

### r21_analogclock.exe
- 36,864 B，SHA-256 `fc80e989c3197e41459a23181b18bf95bb15cbec90c863067d39d8eafc465991`
- 來源：GitHub `PeterSwinkels/Analog-Clock` main 分支 zip
  （33,617 B，SHA-256 `df17f0b1eed5840cd9a1ee7186e450f0bc19d99cd02bab46d7a30a89e10cd391`）
  內 `Analog Clock.exe`（子目錄重複副本未收）
- 授權未明（repo 無 LICENSE 檔）
- GT：`r21_analogclock_source/`（6 檔）
- 靜態：VB6、project=AnalogClockProgram、0x409、Native
  （0x407000）、2 表單、自製 UserControl×1

## 無 GT（2 支，繁中 1 + VB5 1）

自洽量測口徑（無 GT 對照，correct% 不可與 GT 樣本同等解讀）。

### r21_tw_mdb2sql.exe
- 40,960 B，SHA-256 `f044e217edb6d7f10c687461b789fbe4f5f6be42db0cac154fc73ddd452000b4`
- 來源：Softking 條目 5026（MDB2SQL 1.0B），鏡像
  `https://d1.softking.tw/4109e53ce10bb1f69963014095347822/softking/old/m/mdb2sql2.zip`
  （zip 21,138 B，SHA-256 `507b436892d08d4c689c822bf8e474c5a4a17307fdbf49ccd4ebf28b33af8bdd`）
- 授權未明，無 GT
- 靜態：VB6、project=MDB2SQL、0x404、vb6cht.dll、Native
  （0x408000）、1 表單、17 控件

### r21_freeftp.exe
- 391,680 B，SHA-256 `a1dd1f918da75f4b419dde0546028a4de1775c5684f34408fdbda9ba1b58be80`
- 來源：Softking 條目 1870（FreeFTP 3.2），鏡像
  `https://dl.softking.tw/4109e53ce10bb1f69963014095347822/softking/soft/en/f/freeftp.zip`
  （zip 1,499,800 B，SHA-256 `964f49d344c29520bbffab9cc0ddbdce37cfc9979601b860e17b80f93aeb5d70`；
  安裝包內微軟 DLL/OCX 與 SETUP 未收）
- 授權未明（免費 FTP 客戶端），無 GT
- 靜態：**VB5**（MSVBVM50）、project=FreeFTP32、0x409、
  Native（0x44E000）、6 表單、194 控件、Inet×3

## 排除（查過未收）

- 商業控件範例（NCTAudioStudio UpDown、txtrial/VBto
  FlatScrollBar）：依前例不收。
- 原始碼-only：Chip calendar/bignum/xppanels/waves、
  Programy autofill/palette/piano/cinform、Black Book
  calendar、win32puzzle PUZZLE28、Howtobank
  diarysource/Schedule/SMS/1-skin/OldBox/WeatherMaker/
  VBSearchFolder3（MonthView/DTPicker/ImageCombo 線索）。
- 重複：Borg's Player（asuper1a/CD-Player）、PC Master
  Scheduler（r18_scheduler 同源）。
- 鏡像損壞/未取得：Automatic WallPaper Changer 2.1.6/2.2.3
  Softking 鏡像失效、簡單文書編輯器 zip 截斷（主程式
  csize 超出檔尾）、某數魔術 1.2 鏡像回 HTML、Saintop
  8 檔 Wayback 連線被關閉。
- 非 VB/價值低：Outlook Helper 中文化檔 Couthelper400
  （無 VBHeader）、The Real MP3 Finder 安裝包（無 VBHeader，
  內含 MSVBVM60 字串但靜態拆包格式未明）、某數魔術 1.3
  安裝包（無 VBHeader）、HTML Document Retriever /
  MS-DOS Exe Viewer（非 VB）、Solar System（1 控件）、
  ScheduleCheck（0 表單）、ActiveDate102.ocx（同專案舊版）。
- GitHub API 額度受限（rate limit），code search 未能用；
  grep.app 無回應。archive.org 台灣/VB6 標題搜尋無新樣本。

探測過程檔在 `samples/_dl_r21/`（搜尋 JSON/log、探測/安裝
腳本、未收候選），不屬正式樣本。

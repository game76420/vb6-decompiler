# 第三十輪 A 線樣本：VB4 32 位元（VB40032.DLL / PE）

樣本只靜態分析、絕不執行；不打包進交付。下載包留存於
`samples/_dl_r30a/`，解出 exe 為 `samples/r30a_*.exe`，
原始碼 GT 為 `samples/r30a_*_source/`。

## 1. r30a_3dmaze.exe — 3DMaze v1.7（附原始碼 GT）

- 大小 104,960 B；SHA-256 `c2888b65548965e3b0a9c8dccaecd539a2bc045332c9236bd149e046de617b46`
- 來源：Internet Archive `3DMAZE`（James L. Dean，freeware，
  說明明載 Visual Basic 4.0 source code included）
  - https://archive.org/details/3DMAZE
  - https://archive.org/download/3DMAZE/3DMAZE.zip
    （1,162,327 B，SHA-256 `a3d514f15105911003613177d293beb8a5542fd26936f702575ca5758673b3f0`）
- GT：`r30a_3dmaze_source/`（3DMAZE.VBP、3DMAZE.FRM/.FRX、PARM.FRM）
- 靜態驗證：PE32，匯入 VB40032.DLL（27 個 ordinal），2 表單、
  外部元件 1（MSComDlg.CommonDialog / COMDLG32.OCX）

## 2. r30a_ezftp.exe — EzFTP / Easy FTP OLE Demo（附原始碼 GT）

- 大小 77,312 B；SHA-256 `9a8f9fca567e39b46afab29a6510bb4ec277e851520e3d36c6b911df45a061bc`
- 來源：第十八輪 DiscMaster 下載留存（`samples/_dl_r18/ezftp/`，
  當時因 VB4 非 VB5/VB6 排除）；原始 URL 未記錄於
  `SAMPLES_R18.md`，本輪查 DiscMaster VB2000 ISO 的 ezftp
  ftp.exe 大小/雜湊不同（76,288 B），非同一檔，不冒充來源。
- GT：`r30a_ezftp_source/`（FTP.VBP、FTP.frm、FTPLogin.frm、
  AboutBox.frm；frm 為 VERSION 5.00 存檔，exe 本體為 VB4）
- 靜態驗證：PE32，匯入 VB40032.DLL（14 個 ordinal），3 表單、
  外部元件 2（EZFTPLib.EZFTP、ComctlLib.ProgressBar）

## 3. r30a_atomic.exe — Atomic Clock for VB4（附原始碼 GT）

- 大小 26,112 B；SHA-256 `44065146465fe51ae5020b68df6fbb23c33177305b6c51a680564718595387eb`
- 來源：DiscMaster Tech Arsenal 3 CD，`basic/atomic.zip`
  （說明：Atomic Clock for VB4，Source code is included）
  - https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/atomic.zip
    （15,316 B，SHA-256 `0f74b08eac4add3fe607ec918e13b2ec49967eb4d29734102e910a89e5acca6f`）
- GT：`r30a_atomic_source/`（ATOMIC.VBP、MAIN.FRM/.FRX、MISC.BAS；
  MAIN.FRM 為 VERSION 4.00）
- 靜態驗證：PE32，匯入 VB40032.DLL（24 個 ordinal），1 表單 +
  1 模組（Module1），外部元件 2（ComctlLib.Slider、
  MSCommLib.MSComm）

## 4. r30a_yahtc.exe — YahtC v4.1（無原始碼 GT）

- 大小 259,072 B；SHA-256 `e899a08c5409e1e52c8b0b3449a3838a01af96d5214c292c7c11085456280e50`
- 來源：DiscMaster Gamers Arsenal 2 CD，`win_nt95/yahtc41.zip`
  （說明：VB40032 required，shareware；包內 YAHTC.EX_ 為未壓縮
  MZ 改名，逐位元組即本 exe）
  - https://discmaster.textfiles.com/file/227/Gamers%20Arsenal%202%20(Arsenal%20Computer).ISO/win_nt95/yahtc41.zip
    （679,933 B，SHA-256 `399066da85a8bd9661a8dedc07bddf2ccb6aaccd46d1e424d0cb03067aab2369`）
- GT：無（`r30a_yahtc_source/` 僅 FILE_ID.DIZ/YAHTC.TXT/REG.TXT）
- 靜態驗證：PE32，匯入 VB40032.DLL（20 個 ordinal），9 表單、
  模組/類別計數 3，外部元件 5（Threed.SSFrame/SSCommand/
  SSPanel/SSOption、MSGrid.Grid），控件共 284 個

## 排除（查過未收）

- `95jack11.zip`（JACKPOT SLOTS v1.1，DiscMaster Gamers
  Arsenal 2，547,655 B，SHA-256
  `0b539293bb6e24f857adee21c8ef519603f3eee603bbba5c4422bec18122b3e0`）：
  JACKPOT.EX_ 為 SZDD 壓縮，本輪自寫 LZSS 解壓長度/消耗吻合
  但內容仍有錯字（PE 簽名不成立），未取得可信 exe，不收。
- `postit.zip`（Tech Arsenal 3）：只有 VB4 原始碼、無編譯 exe，不收。
- VB40032.DLL 本體（3DMAZE 包內附）：微軟 runtime，不作樣本、
  不打包。

# 第三十輪 B 線樣本（VB4 32 位元 P-Code）

四支主樣本皆 PE32、image base 0x400000、只匯入 `VB40032.DLL`
（ordinal 匯入），證實真 VB4 32 位元。樣本與 runtime DLL 只靜態
分析、絕不執行、不載入；`VB40032.DLL` 真檔不打包交付（交付仍
雙 DLL msvbvm50/60），僅寫取得方式與雜湊供校正對照。

| 樣本 | 大小 (B) | SHA-256 | VB40032 匯入數 | 附原始碼 GT |
|---|---|---|---|---|
| `r30b_3dmaze/3DMAZE.EXE` | 104,960 | `c2888b65548965e3b0a9c8dccaecd539a2bc045332c9236bd149e046de617b46` | 27 | 有：3DMAZE.FRM、PARM.FRM、3DMAZE.VBP |
| `r30b_calendar/CALENDAR.EXE` | 82,944 | `4e7c3f3595316e50a72eb72d3e806c20f1f3ee7fdaed932ac8f7a10a27c2484d` | 19 | 無（只有 FILE_ID.DIZ） |
| `r30b_ezftp/FTP.EXE` | 77,312 | `9a8f9fca567e39b46afab29a6510bb4ec277e851520e3d36c6b911df45a061bc` | 14 | 有：FTP.frm、FTPLogin.frm、AboutBox.frm、FTP.VBP |
| `r30b_submarine/SUBMARINE.EXE` | 52,224 | `b33432a2c487448fee96bd40bc40c6c8353be08f8b83c628552f71b486c2ffa6` | 7 | 無（README.TXT、SETUP.LST） |

## 來源

- **3DMAZE**：archive.org identifier `3DMAZE`（metadata 存
  `r30b_dl/3dmaze_meta.json`），title「3DMaze -- Maze Game
  v1.7」、creator James L. Dean、1997，描述明言 Visual Basic
  4.0 且附原始碼；`r30b_dl/3DMAZE.zip` 1,162,327 B，
  SHA-256 `a3d514f15105911003613177d293beb8a5542fd26936f702575ca5758673b3f0`。
  FILE_ID.DIZ 同述 VB4.0。
- **Calendar**：`r30b_dl/CTCAL13.ZIP` 35,880 B，SHA-256
  `cca24f20c40ff3da9e2dc34b3caf8770f28a9fd849025060affb870c07668def`；
  FILE_ID.DIZ「CT Calendar v1.3…VB40032.DLL required.
  Ron Parker (CT Software)」。
- **Submarine**：`r30b_dl/SUBMAR.zip` 910,785 B，SHA-256
  `53fb8740afbb2f5123adb8820da95bfefad1d7a3896efffdaf1a3a7b50dc7fba`；
  README「SUBMARINE Ver. 1.1…required version 4.00.2924
  （VB40032）」作者 Kresimir Vajn；SETUP.LST 列
  Submarine.exe 52,224 B、5/29/1997。注意：4.00.2924 是
  README 要求的版本，手上 DLL 本體版本資源未提取證實，
  不宣稱手上 DLL 即該版。
- **EzFTP**：`r30b_ezftp/FTP.VBP` Title「Easy FTP OLE Demo」、
  VersionCompanyName COOL.STF、©1996 Rod Hewitt，引用
  EZFTP.OCX/comctl32.ocx。**下載來源在 `r30b_dl/` 內無紀錄**
  （無對應 zip/meta），明標來源未紀錄；僅以 EXE 匯入
  VB40032 證實 VB4 32 位元。
- `r30b_dl/search1.json` 為 archive.org 搜尋結果（VB40032 /
  Visual Basic 4.0），含 CTCAL13_ZIP、SUBMAR1.1、3DMAZE 等
  identifier，可作來源參照。`r30b_dl/cthot/`（CT HOTSPOT，
  VBX/16 位元色彩）未選為主樣本，不計入。

## VB40032.DLL（靜態校正用，不打包）

兩份相同：`r30b_dl/3dmaze/VB40032.DLL` 與
`r30b_dl/submar/VB40032.DLL`，722,192 B，SHA-256
`07c89d29d1c88d58ab379799b56127c7da2456c11d751c15de6730ee01ef3b8a`。
隨 3DMAZE/SUBMAR 壓縮包取得；工具未提供 DLL 時用內建 VB4
opcode 表（見 `reports/round30_b_diag.md`）。

# 第三十輪 C 線樣本（VB4 32 位元）

全部驗證匯入 VB40032.DLL、entry push 指向 VB4 header
（簽名 `81 35 54 b6`、compiler_ver 0x976）。樣本只靜態
分析、絕不執行；VB40032.DLL 本體不打包。授權未明者僅
本地靜態分析，不散布。下載原始檔在 `samples/_dl_r30c/`。

## 附 GT（原始碼隨包）

| 檔案 | 大小 | SHA-256 | 來源 | GT |
|---|---|---|---|---|
| r30c_3dmaze.exe | 104,960 | c2888b65548965e3b0a9c8dccaecd539a2bc045332c9236bd149e046de617b46 | archive.org/details/3DMAZE（3DMaze v1.7，James L. Dean，freeware，包內含 VB4 原始碼） | r30c_3dmaze_source/（2 FRM+VBP+FRX，VERSION 4.00） |
| r30c_easyc.exe | 113,664 | 70f72ce104a6eacb31004ff022bd77ba5336f7a2ee4dbcfb98d26a9560db3e2a | GitHub jalbam/easyc | r30c_easyc_source/（3 Frm+Vbp） |
| r30c_milltime.exe | 38,912 | 4096cb9f42bec990c473ce7db6a572504206d39fa34d7f922446d5ac228c8cd0 | GitHub jalbam/vb4_projects milltime/ | r30c_milltime_source/（4 frm+Vbp） |
| r30c_dswin.exe | 198,656 | bb780bfad2e0a5dc5dd389e54323750c571d185a567ffe630ae560190617e53c | GitHub VA3DSO/DeepSkies | r30c_dswin_source/（15 FRM+2 BAS；exe 內 14 表單） |

## 無 GT（只驗不崩潰與結構合理）

| 檔案 | 大小 | SHA-256 | 來源 |
|---|---|---|---|
| r30c_blakes7scr.scr | 339,456 | 0581b26946f6f621cb2091c1a60968d7f7f341aaaae86f7d245df76d046aeaf0 | archive.org blakes7_202005 |
| r30c_puffer.scr | 624,128 | e9a81e88decd6705b20a857d1d836c5bc11927d484add529c456800d0f3b0bed | archive.org win95_puffer2_202005 |
| r30c_siemu.exe | 385,536 | b05b93279376079d80cb68318e924ff2d75d0c15f19d7b8c5aa54fdc23ff5781 | GitHub jalbam/vb4_projects siemu（18 表單） |

## 排除

- Puffer Life Screensaver.scr：非 VB（KERNEL32 等匯入）。
- 3DMAZE15：setup 壓縮（EX_），未用。

LangID：3dmaze/dswin/blakes7/puffer 0x409，
easyc/milltime/siemu 0x40a（西班牙文）。

# 第三十一輪 D 線樣本：VB4 16 位元（VB40016.DLL / NE）

6 支真 VB4-16 shareware/freeware 執行檔，2026-12-31 下載，
**只靜態分析、絕不執行**。**無原始碼 GT**，量化只報結構數字，
不報正確率 %。樣本不打包進交付（第三方 shareware）。

共同靜態驗證（6/6）：MZ + NE（`e_lfanew=0x600`）、NE module
reference 只有 `VB40016`、入口 stub 為 far call 到 VB40016
ordinal 100 後接指向 VB4 header 的 far pointer、header 簽名
`81 35 54 B6` 全檔恰出現 1 次、compiler version `0x0976`、
LanguageID `0x0409`。

| 樣本檔 | 大小 (B) | SHA-256 | 來源 | 表單 | 控件（展開） | 記錄數 |
|---|---:|---|---|---:|---:|---:|
| `r31d_nettimer.exe` | 47,744 | `085eaa1a3c17cc867dbbc1bf1d5e4838caeb7afd782523b7af43f50668281b87` | Funet 鏡像 `nettmr13.zip` 內 `NETTIMER.EXE`（說明明載 REQUIRES VB40016.DLL、v1.3 recompiled under 16-bit VB4）<br>https://boileri.nic.funet.fi/pub/mirrors/Archived/papa.indstate.edu/winsock/time_log/nettmr13.zip | 2 | 45 | 45 |
| `r31d_dblock.exe` | 67,488 | `dbd78aab125f14a27b17b8c1be2b1d6aac69c0118afd8329203569b4737cac2c` | DiscMaster Visual Basic 4 Power Pack `vb4files/dbl12s16/dblock.exe`<br>https://discmaster.textfiles.com/file/17947/Visual_Basic4_Power_Pack.bin/vb4files/dbl12s16/dblock.exe | 3 | 58 | 48 |
| `r31d_45s.exe` | 258,176 | `a83386b8bab55967ef2c2bc1012f37756449fdc5838a7bc34c75cc62d82927a9` | DiscMaster Zodiac/MEDIADEPOT `45S.ZIP` 內 `45S.EX_`（SZDD 解壓，README 明載需 VB40016.DLL）<br>https://discmaster.textfiles.com/file/18372/MEDIADEPOT.ISO/FILES/23/45S.ZIP | 13 | 396 | 160 |
| `r31d_rolodial.exe` | 294,512 | `ceb9a4de60235dcb93fe31d5cdd62788c8b06be783a8db2ff436f8fefc3d6b09` | DiscMaster VB4 Power Pack `vb4files/rolo1516/rolodial.ex_`（SZDD 解壓，說明列 VB40016.DLL 為 16 位需求）<br>https://discmaster.textfiles.com/file/17947/Visual_Basic4_Power_Pack.bin/vb4files/rolo1516/rolodial.ex_ | 9 | 288 | 288 |
| `r31d_codead16.exe` | 449,968 | `95f8b8956063efa3b8c54d7a4d2131523fd5c369edeacc8783d844a61aabc47a` | DiscMaster VB4 Power Pack `vb4files/cd16/codead16.exe`<br>https://discmaster.textfiles.com/file/17947/Visual_Basic4_Power_Pack.bin/vb4files/cd16/codead16.exe | 24 | 297 | 291 |
| `r31d_pa16.exe` | 433,840 | `24231db0bdbc9c9ccbfe56fc99c2cc6ebdd0a60d673189c505805a3b7d8a2dc7` | DiscMaster VB4 Power Pack `vb4files/pa16v302/project.exe`（Project Analyzer 3.0 16 位）<br>https://discmaster.textfiles.com/file/17947/Visual_Basic4_Power_Pack.bin/vb4files/pa16v302/project.exe | 21 | 399 | 377 |

合計：72 表單、1,483 控件（陣列元素展開）、1,209 控件記錄；
72/72 表單解出唯一 cidx 記錄數與表單袋表頭 rec_count 吻合。

下載原始檔（留存 `samples/_dl_r31d/`，不打包）：

- `45s.zip` SHA-256 `ed747f09754b9ad170e4e747fb1805a1ca369afb321e921a3f4bcd2e1a09b3df`
- `nettmr13.zip` SHA-256 `ce19e4d84a29a0bed01ec4616ccc21fcc8d1df171427b3ae3806ec9cfe9bea86`
- `rolodial.ex_` SHA-256 `2ae238493323969bd29a15c4410896f6a435683eb89fc5b54eea348831fa9f94`
- `dblock.exe` / `codead16.exe` / `project.exe` 下載檔與上表
  `samples/r31d_*.exe` 逐位元相同。

## SZDD 解壓說明（附帶發現）

`45S.EX_`、`rolodial.ex_` 為 MS SZDD 壓縮（簽名
`SZDD 88 F0 27 33 41`，未壓縮大小 u32 在 offset 10，串流自
offset 14）。標準 Okumura LZSS（4096 ring、初始空格、r=4078、
flag LSB first、bit1=literal）直接套用會解出錯字；**match
來源索引須再減 2**：`i=((b0|((b1&0xF0)<<4))-2)&0xFFF`。
以文字檔驗證全文正確，且消耗位元組數與檔案長度、輸出長度
與表頭 usize 完全吻合。自寫解壓器留存
`samples/_dl_r31d/szdd.py`。是否把 SZDD 支援整合進工具屬
主線裁決（可能讓第 30 輪排除的 95jack11 重新可解），D 線
未自行擴大範圍。

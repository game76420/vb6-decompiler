# 第三十二輪 D 線新樣本（24 支）

日期：2026-12-31。樣本只靜態分析、絕不執行；授權未明者僅供本地靜態分析，不建議再散布、不打包進交付。下載原始 zip 在 `samples/_dl_r32d/`。與既有 `samples/` 頂層 263 支二進位（261 唯一雜湊）比對：24 支皆無重複（探測中 Rizky Hyperlink 與 r28、TimoKunze ExTvw 與 r28、ActivePack 4 支與 r21、jalbam milltime/siemu 與 r30c 重複，皆未收）。

## 優先目標查證

- **繁中 P-Code：仍未取得**。本輪查：GitHub repo 搜尋 `vb6 taiwan`/`vb6 台灣`/`visual basic 繁體`/`vb6 big5` 皆 0、`vb6 繁體中文` 1（自家 repo）、`繁體 vb` 3（自家 2＋vbam-zh-tw VBA 非 VB6 編譯檔）；code search `"新細明體" extension:frm` 0、`"PMingLiU"` 1（sunnylin0/abc2svgTS 無編譯檔）、`"DFKai-SB"` 0、`"細明體" extension:ctl` 0、`"Charset = 136" extension:ctl` 1（PSC PrintPreview 原始碼-only）、`"Begin VB.Form" "Charset = 136"` 10（PSC/TimoKunze 皆無對應編譯檔，4 個 PSC 候選下載探測全原始碼-only）；`"CompilationType = 1" extension:vbp` 全 GitHub 僅 1 筆（Quackster/hablog 反編譯還原專案，英文）。網路搜尋台灣 VB6 繁中程式：軟體王 MDB2SQL 1.0B（繁中、需 VB6 環境、0.02MB）頁面無直連未取得；守護者隨身碟病毒清除程式（VB6 繁中）載點為失效空間；Archive.org 僅繁中 VB6 書籍。替代收穫：簡中 Native GT 6 支（CoolWind，LangID 2052/vb6chs.dll，明標非繁中）、英文 P-Code 靜態 1 支（hablog server，NativeCodeStart=0）。
- **VB4/VB5/OCX 變異**：VB4-32 新 1（boomjam97 無 GT）、VB3 NE 新 1（boomjam_vb3，VBRUN300，舊版只報 PE 解析失敗，本輪修通用偵測）、OCX 新 14（ActivePack 7 附 GT＋aUfo 7 無 GT）。VB5 真樣本未取得：repo 搜尋 vb5/visual basic 5.0 候選下載探測皆原始碼-only 或非 VB 二進位（rodglins/rmewett/sarikayarslan 無編譯檔、jackgibbons 為 .NET+Crystal、silvoneidal Calculadora 名 v5.0 實為 MSVBVM60 VB6）；code search MSVBVM50 多為 KB 文件。

## 附 GT 量化樣本（14 支，口徑 R21 final full＋R25-M1，approx 不算 correct）

| 樣本 | 大小 | baseline correct/approx/fail |
|---|---:|---|
| r32_activecbo | 114,688 | 101/0/0 den=101 |
| r32_activedate102 | 110,592 | 630/38/0 den=668 |
| r32_activeform | 126,976 | 107/0/0 den=107 |
| r32_activelink | 69,632 | 108/0/0 den=108 |
| r32_activepanel | 122,880 | 123/0/0 den=123 |
| r32_activestatus | 135,168 | 113/0/0 den=113 |
| r32_activetext | 159,744 | 243/1/0 den=244 |
| r32_calculadora | 634,880 | 120/0/0 den=120 |
| r32_cw_init | 28,672 | 0/0/0 den=0 |
| r32_cw_draw | 35,328 | 0/0/0 den=0 |
| r32_cw_text | 31,744 | 0/0/0 den=0 |
| r32_cw_mouse | 30,720 | 0/0/0 den=0 |
| r32_cw_voicefx | 36,864 | 72/8/0 den=80 |
| r32_cw_combined | 39,424 | 0/0/0 den=0 |

合計 baseline **1617/47/0 den=1664（97.18%）**，fail 0。CoolWind 5 支 GT 表單無控件、den=0 明標不貢獻分母（非灌分）；voicefx den=80。approx 主因 activedate102 字體 38（有字體資料但無文字指令可驗，量測口徑保守計 approx，非解析錯誤）。

## 無 GT／靜態樣本

| 樣本 | 大小 | 說明 |
|---|---:|---|
| r32_boomjam97 | 13,312 | VB4-32（VB40032），1 表單 Form1/0 控件，未知事件槽位 0x54 明標 |
| r32_boomjam_vb3 | 6,406 | VB3 NE（VBRUN300），只偵測未支援（本輪修復） |
| r32_hablog_server | 6,242,304 | VB6 P-Code 英文，20 表單（header），6.2MB>3MB 不進分母；全量 analyze 逾 12 分鐘未完（多線並行搶 CPU 下），只報 header 靜態 |
| r32_aufobutton | 86,016 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |
| r32_aufobuttonex | 299,008 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |
| r32_aufocheck | 122,880 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |
| r32_aufocomboex | 294,912 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |
| r32_aufoinput | 126,976 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |
| r32_aufolabel | 57,344 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |
| r32_aufooption | 135,168 | VB6 OCX Native，無 ctl GT（repo 僅測試表單） |

## 來源與雜湊

```json
{
 "r32_activecbo": {
  "size": 114688,
  "sha256": "32ea1438ce848c78214e50c9ffdfa69b1d798e217bd93a4f76d9f8a2c14cecb8",
  "bin_in_zip": "ActivePack-master/Source/ActiveCombo/Released/ActiveCbo.ocx",
  "gt_files": 8,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_activedate102": {
  "size": 110592,
  "sha256": "02df3b7e21cd1efd008d91c47c0fbf9e65aec69b6eb69f441347bac887dfea52",
  "bin_in_zip": "ActivePack-master/Source/ActiveDate/Released/ActiveDate102.ocx",
  "gt_files": 9,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_activeform": {
  "size": 126976,
  "sha256": "82bf6910871de018b2de5cd58f0020924192b576d123938722b173b28164caa9",
  "bin_in_zip": "ActivePack-master/Source/ActiveForm/Released/ActiveForm.ocx",
  "gt_files": 8,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_activelink": {
  "size": 69632,
  "sha256": "c8e0dc47372864009afb2bc4bec7a3bbb1408eef43606e74e32033503b7da93c",
  "bin_in_zip": "ActivePack-master/Source/ActiveLink/ActiveLink.ocx",
  "gt_files": 6,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_activepanel": {
  "size": 122880,
  "sha256": "4c2a7d1284b6d325399170f6f3c6c9934abee91780a98200d4cf186fc7b9e9cc",
  "bin_in_zip": "ActivePack-master/Source/ActivePanel/ActivePanel.ocx",
  "gt_files": 8,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_activestatus": {
  "size": 135168,
  "sha256": "2d8b708ede63f3ef7f7afbdbe1be367b4ff710653f1f3c856d64f9122e4eefa5",
  "bin_in_zip": "ActivePack-master/Source/ActiveStatus/Released/ActiveStatus.ocx",
  "gt_files": 13,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_activetext": {
  "size": 159744,
  "sha256": "e0b4e641fc52dd7eb63983d88daee89e54620af3766ad8afdbcbb7d25caa279a",
  "bin_in_zip": "ActivePack-master/Source/ActiveText/Released/ActiveText.ocx",
  "gt_files": 8,
  "repo": "lvcabral/ActivePack",
  "branch": "master",
  "url": "https://codeload.github.com/lvcabral/ActivePack/zip/refs/heads/master",
  "zip_size": 1008121,
  "zip_sha256": "542347874b37830c1dd9d855afd0dc6d5538886f55c0bd5712b7cbb164c9f1ad",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_calculadora": {
  "size": 634880,
  "sha256": "dc27100dbbd74eb707ec6be2d37aeed9e7bf465bdac88badc326ed916cdd79bf",
  "bin_in_zip": "Projetos_Visual_Basic_Calculadora_Eletronica_v5.0-master/Calculadora_v5.0.exe",
  "gt_files": 5,
  "repo": "silvoneidal/Projetos_Visual_Basic_Calculadora_Eletronica_v5.0",
  "branch": "master",
  "url": "https://codeload.github.com/silvoneidal/Projetos_Visual_Basic_Calculadora_Eletronica_v5.0/zip/refs/heads/master",
  "zip_size": 262992,
  "zip_sha256": "8ca7d061df60627cf6ad640211168a31d96f629e321e0dd88f37d46ef59cffae",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_cw_init": {
  "size": 28672,
  "sha256": "4a15063458f245d7efc3bac590f78bb899592cf2ecad958eb1a9aba75c6fa070",
  "bin_in_zip": "CoolWind2D-GameEngine-CHS-main/开发示例/0.初始化/0.1 初始化引擎/初始化.exe",
  "gt_files": 3,
  "repo": "CoolWindValley/CoolWind2D-GameEngine-CHS",
  "branch": "main",
  "url": "https://codeload.github.com/CoolWindValley/CoolWind2D-GameEngine-CHS/zip/refs/heads/main",
  "zip_size": 8143631,
  "zip_sha256": "d15a923f61ef7af4a891c0027361a616df0a78a48b636334b1b24c394ba9a3a7",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_cw_draw": {
  "size": 35328,
  "sha256": "ca8588aecc50341476ac18f3f6c579e2654d74f8121f85bb0268b832a39c1d19",
  "bin_in_zip": "CoolWind2D-GameEngine-CHS-main/开发示例/1.图像/1.1 绘图/绘图.exe",
  "gt_files": 3,
  "repo": "CoolWindValley/CoolWind2D-GameEngine-CHS",
  "branch": "main",
  "url": "https://codeload.github.com/CoolWindValley/CoolWind2D-GameEngine-CHS/zip/refs/heads/main",
  "zip_size": 8143631,
  "zip_sha256": "d15a923f61ef7af4a891c0027361a616df0a78a48b636334b1b24c394ba9a3a7",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_cw_text": {
  "size": 31744,
  "sha256": "b99c0a171de4ad24d863bd84dfe1b67e1ce9190683d2e2e0fadda6e6f6122cf1",
  "bin_in_zip": "CoolWind2D-GameEngine-CHS-main/开发示例/2.文字/2.1 显示文字/文字.exe",
  "gt_files": 3,
  "repo": "CoolWindValley/CoolWind2D-GameEngine-CHS",
  "branch": "main",
  "url": "https://codeload.github.com/CoolWindValley/CoolWind2D-GameEngine-CHS/zip/refs/heads/main",
  "zip_size": 8143631,
  "zip_sha256": "d15a923f61ef7af4a891c0027361a616df0a78a48b636334b1b24c394ba9a3a7",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_cw_mouse": {
  "size": 30720,
  "sha256": "41e53ca16164b99bcb3e0fedc73297d761eff21fe36f2ade022a1c0c7ae3df01",
  "bin_in_zip": "CoolWind2D-GameEngine-CHS-main/开发示例/3.输入设备/3.1 鼠标检测/鼠标.exe",
  "gt_files": 3,
  "repo": "CoolWindValley/CoolWind2D-GameEngine-CHS",
  "branch": "main",
  "url": "https://codeload.github.com/CoolWindValley/CoolWind2D-GameEngine-CHS/zip/refs/heads/main",
  "zip_size": 8143631,
  "zip_sha256": "d15a923f61ef7af4a891c0027361a616df0a78a48b636334b1b24c394ba9a3a7",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_cw_voicefx": {
  "size": 36864,
  "sha256": "d57b2f34c91f4188711a4f6296554dc24d360c4fd0f251e835063f84970b3e68",
  "bin_in_zip": "CoolWind2D-GameEngine-CHS-main/开发示例/4.音频/4.2 声音效果/动态变声.exe",
  "gt_files": 4,
  "repo": "CoolWindValley/CoolWind2D-GameEngine-CHS",
  "branch": "main",
  "url": "https://codeload.github.com/CoolWindValley/CoolWind2D-GameEngine-CHS/zip/refs/heads/main",
  "zip_size": 8143631,
  "zip_sha256": "d15a923f61ef7af4a891c0027361a616df0a78a48b636334b1b24c394ba9a3a7",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_cw_combined": {
  "size": 39424,
  "sha256": "ffcf353c9d16207d1ea7c759db4f92300e02cbf0c746965d4da7249b591c6919",
  "bin_in_zip": "CoolWind2D-GameEngine-CHS-main/开发示例/5.综合测试/5.1 综合测试1/综合测试.exe",
  "gt_files": 3,
  "repo": "CoolWindValley/CoolWind2D-GameEngine-CHS",
  "branch": "main",
  "url": "https://codeload.github.com/CoolWindValley/CoolWind2D-GameEngine-CHS/zip/refs/heads/main",
  "zip_size": 8143631,
  "zip_sha256": "d15a923f61ef7af4a891c0027361a616df0a78a48b636334b1b24c394ba9a3a7",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_boomjam97": {
  "size": 13312,
  "sha256": "6ba52b1db24b378eb0f591fb2ab117d44269d02a938b2c1448b425fe964d9d47",
  "bin_in_zip": "vb4_projects-master/boomjam/others/JAM Tabla Boom 97.exe",
  "gt_files": 0,
  "repo": "jalbam/vb4_projects",
  "branch": "master",
  "url": "https://codeload.github.com/jalbam/vb4_projects/zip/refs/heads/master",
  "zip_size": 4994428,
  "zip_sha256": "dfa75f8cc622598c97ba5aacb33544f1c2b69627e808a420edd397450ed4c979",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_boomjam_vb3": {
  "size": 6406,
  "sha256": "0985dd2781ae5297ec6ce94ef3ee013320250f2f12914c22fa0dd511cebbda60",
  "bin_in_zip": "vb4_projects-master/boomjam/BOOMJAM.EXE",
  "gt_files": 0,
  "repo": "jalbam/vb4_projects",
  "branch": "master",
  "url": "https://codeload.github.com/jalbam/vb4_projects/zip/refs/heads/master",
  "zip_size": 4994428,
  "zip_sha256": "dfa75f8cc622598c97ba5aacb33544f1c2b69627e808a420edd397450ed4c979",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_hablog_server": {
  "size": 6242304,
  "sha256": "6662b95f7f7f1871afff985992bddf4f719eb80eaf13433b42ef779bd889abb9",
  "bin_in_zip": "hablog-master/bin/server.exe",
  "gt_files": 0,
  "repo": "Quackster/hablog",
  "branch": "master",
  "url": "https://codeload.github.com/Quackster/hablog/zip/refs/heads/master",
  "zip_size": 1962139,
  "zip_sha256": "3ed6177a7b1519b67d9d51469149e060746d85b35a7784595ee69e75520228c8",
  "license_spdx": null,
  "ext": "exe"
 },
 "r32_aufobutton": {
  "size": 86016,
  "sha256": "95d22fd8ff33ba6236fb1484b92d85e315144aeb84562a98e64d8c9c569b4c42",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoButton.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_aufobuttonex": {
  "size": 299008,
  "sha256": "703916ea1101c7281d57d9e5ee5dc5d32b522045356a5c84ccde74e367983116",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoButtonEx.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_aufocheck": {
  "size": 122880,
  "sha256": "9aa39bb8758d84f971386e78ad187d6cf123bbde48eabc1048cd3e53692fc9fe",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoCheck.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_aufocomboex": {
  "size": 294912,
  "sha256": "577bcac4b18c2a8b1ac9ceba27ff7650d407a61b51b743239cfd000462f40cb6",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoComboEx.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_aufoinput": {
  "size": 126976,
  "sha256": "b1a963abcdfcf660a8760911e28bd8a9d47147685ade2fd234b269d8ea66f8c9",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoInput.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_aufolabel": {
  "size": 57344,
  "sha256": "2b065efa861e8713152b2a88115242436c7a84e5880e2c12ecc3a7c2f9c64438",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoLabel.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 },
 "r32_aufooption": {
  "size": 135168,
  "sha256": "28626392c552533a740b3b5f93d2a600e6e64f3bc7e838766916a4264ae53868",
  "bin_in_zip": "OCX_Advanced_Control__VB6-main/(ocx)/aUfoOption.ocx",
  "gt_files": 0,
  "repo": "RizkyKhapidsyah/OCX_Advanced_Control__VB6",
  "branch": "main",
  "url": "https://codeload.github.com/RizkyKhapidsyah/OCX_Advanced_Control__VB6/zip/refs/heads/main",
  "zip_size": 883774,
  "zip_sha256": "a436d930ffd2054cf6a27f1a5c09255a0b705c01034b3e1496cec31282718e4b",
  "license_spdx": null,
  "ext": "ocx"
 }
}
```

## 排除（查過未收）

- TimoKunze Edit/ToolBar/Button/TabStrip/ShellBrowser Controls：原始碼-only 無編譯檔；ExplorerTreeView 與 r28 重複。
- PSC charset136 候選 4 repo（diomidisk/eduardo/el-turko/michael-toye）：原始碼-only。
- VB5 候選 rodglins/VisualBasic、rmewett/VBCTRL、sarikayarslan/vb5-addins、sivamgr WIA：無編譯檔；jackgibbons VisualPersonalBankingSystem：.NET/Crystal 非 VB。
- 競品 repo（vb6-pcode-opcode-db、bn-vb6、VBLens、VBReFormer 等）：只見搜尋結果，未下載未看核心。

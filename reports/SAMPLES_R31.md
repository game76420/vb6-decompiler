# 第三十一輪 C 線新樣本（30 支）

日期：2026-12-31。樣本只靜態分析、絕不執行；授權未明者僅供本地
靜態分析，不建議再散布、不打包。下載原始檔在 `samples/_dl_r31c/`
（GitHub codeload 分支 zip／DiscMaster Tech Arsenal 3 basic/）。
與既有 `samples/` 頂層 231 支二進位全雜湊比對：30 支皆無重複
（探測中 Rizky SK-Controls Project1.exe 與 r25_skscroll 重複、
jalbam vb-utis/easyc 與 r30c_easyc 重複，皆未收）。

## 優先目標查證

- **FlatScrollBar 新編譯樣本：取得**（r31c_mapedit，2 實例＋GT）。
  GitHub code search `"Begin MSComCtl2.FlatScrollBar"` 35 筆、
  `MSComCtl2.FlatScrollBar extension:frm` 25 筆；PSC 17 個候選 repo
  下載探測皆原始碼-only（無編譯檔）；wavesoft/glorylands 的
  MapEdit.exe 為 VB6 Native 編譯檔，含 vScroll1（Max=1、
  Appearance=1，與 GT 同名控件逐值全等）與 scrlValue
  （Max=32767、Appearance=1、Small/Large candidate [10,1]；
  GT 為較舊版 scrlAtt Max=100/LargeChange=10，版本差明標）。
  兩實例皆垂直幾何、Orientation candidate 0，Orientation/Arrows
  分離仍未定案（無橫向實例）。競品 repo（HexIDE 等）未下載。
- **繁中 P-Code：仍未取得**。本輪查：repo 搜尋 `vb6 繁體` 1
  （自家 repo）、`visual basic 繁體中文`/`vb6 台灣`/`vb6 big5`/
  `vb6 mingliu`/`vb6 細明體`/`taiwan visual basic`/`vb6 hong kong`
  皆 0；code search `"細明體" extension:frm` 1（sunnylin0/abc2svgTS，
  無編譯檔）、`"標楷體"` 1（同上）、`MingLiU extension:frm` 3
  （PSC 皆原始碼-only）、`"Charset = 136" extension:frm` 10
  （PSC/TimoKunze，皆無對應編譯檔或已收）。替代收穫：繁中
  **Native** GT 1 支（r31c_cdiubeatup，LangID 0x404、UPX 加殼、
  vbp CompilationType=0 但 exe 本體 Native，明標非 P-Code）、
  簡中 Native 0x804 四支（vbman demos）、charset 134 大樣本
  r31c_sfe。
- **VB4-32 附 GT**：r31c_easyc_small、r31c_h5e2、r31c_planman、
  r31c_sd、r31c_bitvectr（DLL 無表單，den=0 明標）。另 VB4-16
  附 GT 2 支（r31c_vb4dde_src/dest，只偵測不解析）。

## 附 GT 量化樣本（18 支＋bitvectr den=0）

口徑 R21 final full＋R25-M1，approx/candidate 不算 correct。

| 樣本 | 大小 | baseline correct/approx/fail | patched |
|---|---:|---|---|
| r31c_mapedit | 880,640 | 1429/18/0 den=1447 | 1429/18/0 den=1447 |
| r31c_objdesign | 655,360 | 840/4/0 den=844 | 840/4/0 den=844 |
| r31c_tidy | 81,920 | 337/0/0 den=337 | 337/0/0 den=337 |
| r31c_easyc_small | 19,968 | 155/0/0 den=155 | 155/0/0 den=155 |
| r31c_h5e2 | 11,776 | 37/1/0 den=38 | 37/1/0 den=38 |
| r31c_planman | 2,864,640 | 318/19/2 den=339 | 326/17/0 den=343 |
| r31c_sd | 2,353,152 | 250/14/1 den=265 | 251/12/0 den=263 |
| r31c_controlhorario | 36,864 | 65/4/0 den=69 | 65/4/0 den=69 |
| r31c_nmrtaskbar | 323,584 | 15/0/0 den=15 | 15/0/0 den=15 |
| r31c_slavedemo | 45,056 | 345/46/0 den=391 | 345/46/0 den=391 |
| r31c_modbusdemo | 49,152 | 306/43/0 den=349 | 306/43/0 den=349 |
| r31c_masterdemo2 | 45,056 | 197/31/0 den=228 | 197/31/0 den=228 |
| r31c_slavedemo2 | 40,960 | 137/21/0 den=158 | 137/21/0 den=158 |
| r31c_opendialup | 57,344 | 54/0/0 den=54 | 54/0/0 den=54 |
| r31c_cdiubeatup | 472,064 | 1261/4/0 den=1265 | 1261/4/0 den=1265 |
| r31c_bootdreams | 290,816 | 436/0/0 den=436 | 436/0/0 den=436 |
| r31c_sfe | 2,236,482 | 10459/119/0 den=10578 | 10459/119/0 den=10578 |
| r31c_bintovb | 45,056 | 91/1/0 den=92 | 91/1/0 den=92 |
| r31c_bitvectr | 11,776 | 0/0/0 den=0 | 0/0/0 den=0 |

合計 baseline **16732/325/3 den=17060（98.08%）** → patched
**16741/321/0 den=17062（98.12%）**。分母變化：planman +4、
sd −2（Caption 垃圾清除後量測項增減，明標不灌分）。
r31c_nightmare（4,484,360 B）超過前輪 3MB 探測上限，不進
量化分母，列靜態樣本（52 表單/6062 控件解析不崩潰）。

## 無 GT／靜態樣本

| 樣本 | 大小 | 說明 |
|---|---:|---|
| r31c_nightmare | 4,484,360 | VB6，52 表單/6062 控件；>3MB 不進分母（GT 在 repo 未安裝） |
| r31c_exlimiter | 69,632 | VB6 OCX，1 表單 |
| r31c_bpmcontrol | 49,152 | VB6 OCX，1 表單 |
| r31c_certify | 27,136 | VB5（MSVBVM50），1 表單 |
| r31c_align32 | 86,528 | VB4-32，4/4 表單 33 控件 |
| r31c_copycode | 246,272 | VB4-32，13/15 表單 242 控件 |
| r31c_codead32 | 540,160 | VB4-32，22/22 表單 349 控件 |
| r31c_easyrg32 | 16,896 | VB4-32 OLE DLL，1 表單 |
| r31c_pa32project | 478,720 | VB4-32，21/21 表單 399 控件 |
| r31c_vb4dde_src | 9,312 | VB4-16 附 GT，只偵測 |
| r31c_vb4dde_dest | 8,880 | VB4-16 附 GT，只偵測 |

## 來源與雜湊

```json
{
 "r31c_mapedit": {
  "size": 880640,
  "sha256": "2dc8f3c98ca10a7a2420c1bb41f7c908700be0de9d198b4feb2d5ecb22b5fae8",
  "bin_in_zip": "glorylands-master/tools/bin/map-design/MapEdit.exe",
  "gt_files": 30,
  "repo": "wavesoft/glorylands",
  "branch": "master",
  "url": "https://codeload.github.com/wavesoft/glorylands/zip/refs/heads/master",
  "zip_size": 47901905,
  "zip_sha256": "542e9706f56905c3a78436813990fde2640c6be0ccd8b39a0bc080ba4f3c23e1",
  "license_spdx": "GPL-3.0"
 },
 "r31c_objdesign": {
  "size": 655360,
  "sha256": "ee205018a814956f46b56538ff55d5dbc7e3dc4c2fa2a4719b7940999c6bb6cc",
  "bin_in_zip": "glorylands-master/tools/bin/map-design/ObjDesign.exe",
  "gt_files": 15,
  "repo": "wavesoft/glorylands",
  "branch": "master",
  "url": "https://codeload.github.com/wavesoft/glorylands/zip/refs/heads/master",
  "zip_size": 47901905,
  "zip_sha256": "542e9706f56905c3a78436813990fde2640c6be0ccd8b39a0bc080ba4f3c23e1",
  "license_spdx": "GPL-3.0"
 },
 "r31c_tidy": {
  "size": 81920,
  "sha256": "32cb71cb064df32090f1ca79397f9fa6fa44f65fe51817f27aa1917b1f101394",
  "bin_in_zip": "glorylands-master/tools/bin/tileset-archiving/Tidy.exe",
  "gt_files": 3,
  "repo": "wavesoft/glorylands",
  "branch": "master",
  "url": "https://codeload.github.com/wavesoft/glorylands/zip/refs/heads/master",
  "zip_size": 47901905,
  "zip_sha256": "542e9706f56905c3a78436813990fde2640c6be0ccd8b39a0bc080ba4f3c23e1",
  "license_spdx": "GPL-3.0"
 },
 "r31c_easyc_small": {
  "size": 19968,
  "sha256": "15f786cc19b98f6f4abcef946953305b3ffb14f2b9a2826344c76143f631dc2a",
  "bin_in_zip": "vb3_4-master/ejercicos_vb_bits_redede/easyc.Exe",
  "gt_files": 2,
  "repo": "jalbam/vb3_4",
  "branch": "master",
  "url": "https://codeload.github.com/jalbam/vb3_4/zip/refs/heads/master",
  "zip_size": 3132381,
  "zip_sha256": "a5bfe32db8c7d190170268d9cceeb237cd37c94dfa182a299eb473ec0f305740",
  "license_spdx": "NOASSERTION"
 },
 "r31c_h5e2": {
  "size": 11776,
  "sha256": "c8dd356c34c4c5067cdfe253dd14e2f515281e44da514326113e72835453f709",
  "bin_in_zip": "vb3_4-master/ejercicos_vb_bits_redede/h5e2.exe",
  "gt_files": 2,
  "repo": "jalbam/vb3_4",
  "branch": "master",
  "url": "https://codeload.github.com/jalbam/vb3_4/zip/refs/heads/master",
  "zip_size": 3132381,
  "zip_sha256": "a5bfe32db8c7d190170268d9cceeb237cd37c94dfa182a299eb473ec0f305740",
  "license_spdx": "NOASSERTION"
 },
 "r31c_planman": {
  "size": 2864640,
  "sha256": "62f64f6604fdc403fc0ab7aa3d70c9748551445fcda10d6e45afa4d4c007f989",
  "bin_in_zip": "Logan_Design_and_Development_1995-main/PlanMan/PLANMAN.EXE",
  "gt_files": 79,
  "repo": "bulmanent/Logan_Design_and_Development_1995",
  "branch": "main",
  "url": "https://codeload.github.com/bulmanent/Logan_Design_and_Development_1995/zip/refs/heads/main",
  "zip_size": 16215740,
  "zip_sha256": "6544ddd30078f1c421d1363bc934c892ddd44c7d39b79de9c67b8a0308cabd6b",
  "license_spdx": null
 },
 "r31c_sd": {
  "size": 2353152,
  "sha256": "df6e0f2dffe18359707c5c8159c5ae937f1c2617b222ca896f6b1aecb1760137",
  "bin_in_zip": "Logan_Design_and_Development_1995-main/Sd/sd.exe",
  "gt_files": 48,
  "repo": "bulmanent/Logan_Design_and_Development_1995",
  "branch": "main",
  "url": "https://codeload.github.com/bulmanent/Logan_Design_and_Development_1995/zip/refs/heads/main",
  "zip_size": 16215740,
  "zip_sha256": "6544ddd30078f1c421d1363bc934c892ddd44c7d39b79de9c67b8a0308cabd6b",
  "license_spdx": null
 },
 "r31c_controlhorario": {
  "size": 36864,
  "sha256": "e34e434a8e42bd4d13038fd6cd293352988003603a5487f8e07431e50842ea40",
  "bin_in_zip": "ProyectoControl_Horario2-master/controlHorario.exe",
  "gt_files": 3,
  "repo": "Martin7Hacker/ProyectoControl_Horario2",
  "branch": "master",
  "url": "https://codeload.github.com/Martin7Hacker/ProyectoControl_Horario2/zip/refs/heads/master",
  "zip_size": 11467,
  "zip_sha256": "ec53143d68dc47eee7bfc2a586eed8e70620417a87bc2091bb115ec89ff622ae",
  "license_spdx": null
 },
 "r31c_nmrtaskbar": {
  "size": 323584,
  "sha256": "e8abceee8696439a724bcb9c605b1513eb59a427d24db1c6ae533ed74fba717c",
  "bin_in_zip": "Nightmare-Redux-master/NMRTaskBar.ocx",
  "gt_files": 11,
  "repo": "syntax53/Nightmare-Redux",
  "branch": "master",
  "url": "https://codeload.github.com/syntax53/Nightmare-Redux/zip/refs/heads/master",
  "zip_size": 11909810,
  "zip_sha256": "7159c1cc5a8564d35d686c766c5be8ba9bcdc210ad3b269c44b108231c4da6ce",
  "license_spdx": "NOASSERTION"
 },
 "r31c_nightmare": {
  "size": 4484360,
  "sha256": "5cf1637a660e3670cd861cfdcf62837b64dec96895b9bf1690fd096d18358e35",
  "bin_in_zip": "Nightmare-Redux-master/nightmare_redux.exe",
  "gt_files": 135,
  "repo": "syntax53/Nightmare-Redux",
  "branch": "master",
  "url": "https://codeload.github.com/syntax53/Nightmare-Redux/zip/refs/heads/master",
  "zip_size": 11909810,
  "zip_sha256": "7159c1cc5a8564d35d686c766c5be8ba9bcdc210ad3b269c44b108231c4da6ce",
  "license_spdx": "NOASSERTION"
 },
 "r31c_exlimiter": {
  "size": 69632,
  "sha256": "643c6b3ce3b7a0c1263218bfd54f5474105367aad1d73429d796953aaeff271e",
  "bin_in_zip": "Nightmare-Redux-master/exlimiter.ocx",
  "gt_files": 0,
  "repo": "syntax53/Nightmare-Redux",
  "branch": "master",
  "url": "https://codeload.github.com/syntax53/Nightmare-Redux/zip/refs/heads/master",
  "zip_size": 11909810,
  "zip_sha256": "7159c1cc5a8564d35d686c766c5be8ba9bcdc210ad3b269c44b108231c4da6ce",
  "license_spdx": "NOASSERTION"
 },
 "r31c_slavedemo": {
  "size": 45056,
  "sha256": "b62b67a138dd18a96191bb1e7364cd0403c177ea16b8be057730f7e45d09e7b3",
  "bin_in_zip": "vbman-master/src/Demos/Modbus/Slave/SlaveDemo.exe",
  "gt_files": 2,
  "repo": "woeoio/vbman",
  "branch": "master",
  "url": "https://codeload.github.com/woeoio/vbman/zip/refs/heads/master",
  "zip_size": 16371281,
  "zip_sha256": "f9131b3a0681145e4935bdfee683800fbfc1d5c348cdb884380b3e88b8963820",
  "license_spdx": "NOASSERTION"
 },
 "r31c_modbusdemo": {
  "size": 49152,
  "sha256": "9db978670a3cbe8b9f1f5d67045ce6f18cbb5ed179162839c4baab4a5d38c764",
  "bin_in_zip": "vbman-master/src/Demos/Modbus/src/ModbusDemo.exe",
  "gt_files": 5,
  "repo": "woeoio/vbman",
  "branch": "master",
  "url": "https://codeload.github.com/woeoio/vbman/zip/refs/heads/master",
  "zip_size": 16371281,
  "zip_sha256": "f9131b3a0681145e4935bdfee683800fbfc1d5c348cdb884380b3e88b8963820",
  "license_spdx": "NOASSERTION"
 },
 "r31c_masterdemo2": {
  "size": 45056,
  "sha256": "116f55204c805b9998f6c08a08ed1055d4c1a173fa871657347b69bb2f9e4a79",
  "bin_in_zip": "vbman-master/src/Demos/Modbus2/Master/MasterDemo2.exe",
  "gt_files": 2,
  "repo": "woeoio/vbman",
  "branch": "master",
  "url": "https://codeload.github.com/woeoio/vbman/zip/refs/heads/master",
  "zip_size": 16371281,
  "zip_sha256": "f9131b3a0681145e4935bdfee683800fbfc1d5c348cdb884380b3e88b8963820",
  "license_spdx": "NOASSERTION"
 },
 "r31c_slavedemo2": {
  "size": 40960,
  "sha256": "c90d429c2a11052793a262d8caaccb0c360c9e64c04e80ec5d880226e97ff691",
  "bin_in_zip": "vbman-master/src/Demos/Modbus2/Slave/SlaveDemo2.exe",
  "gt_files": 2,
  "repo": "woeoio/vbman",
  "branch": "master",
  "url": "https://codeload.github.com/woeoio/vbman/zip/refs/heads/master",
  "zip_size": 16371281,
  "zip_sha256": "f9131b3a0681145e4935bdfee683800fbfc1d5c348cdb884380b3e88b8963820",
  "license_spdx": "NOASSERTION"
 },
 "r31c_opendialup": {
  "size": 57344,
  "sha256": "c0a101640d4fdcb3397f4b55610de79e6980985fec81b793eed02e5278dffa29",
  "bin_in_zip": "opendialup-main/programs/discador/bin/Discador Open DialUp - ALPHA.exe",
  "gt_files": 3,
  "repo": "jwillians/opendialup",
  "branch": "main",
  "url": "https://codeload.github.com/jwillians/opendialup/zip/refs/heads/main",
  "zip_size": 86432,
  "zip_sha256": "f1a5fe2d39afcc7f905f458497161b0572ec2ecc97abed37c8f799669dc700af",
  "license_spdx": "GPL-3.0"
 },
 "r31c_cdiubeatup": {
  "size": 472064,
  "sha256": "9ebb5f1cdab6ba343592dc1b02caac728b490ee9929ede355231abf03da8b976",
  "bin_in_zip": "CdiuBeatUpEditor-master/_release/CdiuBeatupEditor36.exe",
  "gt_files": 25,
  "repo": "dreamd/CdiuBeatUpEditor",
  "branch": "master",
  "url": "https://codeload.github.com/dreamd/CdiuBeatUpEditor/zip/refs/heads/master",
  "zip_size": 64571050,
  "zip_sha256": "ac32cb95ac8a722662b4dce52a2b657a680952e92de998bea6501ec8185b3639",
  "license_spdx": null
 },
 "r31c_bpmcontrol": {
  "size": 49152,
  "sha256": "0c5fd912cef370850e8f7c4a29b36828a3f9b71fc7ce2eb6d2c64823002e9f8e",
  "bin_in_zip": "CdiuBeatUpEditor-master/_release/BPM_Control.ocx",
  "gt_files": 0,
  "repo": "dreamd/CdiuBeatUpEditor",
  "branch": "master",
  "url": "https://codeload.github.com/dreamd/CdiuBeatUpEditor/zip/refs/heads/master",
  "zip_size": 64571050,
  "zip_sha256": "ac32cb95ac8a722662b4dce52a2b657a680952e92de998bea6501ec8185b3639",
  "license_spdx": null
 },
 "r31c_bootdreams": {
  "size": 290816,
  "sha256": "1adcff03974dbe245421789c514c600c7b6ffa670b544eb7741999c93606849e",
  "bin_in_zip": "BootDreams-main/BootDreams.exe",
  "gt_files": 27,
  "repo": "NaiSan89/BootDreams",
  "branch": "main",
  "url": "https://codeload.github.com/NaiSan89/BootDreams/zip/refs/heads/main",
  "zip_size": 2863907,
  "zip_sha256": "c98113441e0e1885f35dc95038eb50feb585aa911ffcb3ec4655e8ddfe66b849",
  "license_spdx": null
 },
 "r31c_bintovb": {
  "size": 45056,
  "sha256": "45fdb688f8397bb34a02e52b7df58e3b56e2708ea644f03612b1511916862f8d",
  "bin_in_zip": "Binary-metamorphosis-main/Binary metamorphosis V3.0/bin/Bin_To_VB.exe",
  "gt_files": 0,
  "repo": "Gagniuc/Binary-metamorphosis",
  "branch": "main",
  "url": "https://codeload.github.com/Gagniuc/Binary-metamorphosis/zip/refs/heads/main",
  "zip_size": 7751362,
  "zip_sha256": "6d38103eb973aa147464e044737c52a40f402efce1280fb5605680d7cc5a9684",
  "license_spdx": "MIT"
 },
 "r31c_sfe": {
  "size": 2236482,
  "sha256": "3505f59e0d0e214ca18f781f828453f998c2730ca59f3c0a79a43bc963d5ae1e",
  "bin_in_zip": "sfe-master/sfe0.72.20_src/SFE0.72.20.exe",
  "gt_files": 223,
  "repo": "godka/sfe",
  "branch": "master",
  "url": "https://codeload.github.com/godka/sfe/zip/refs/heads/master",
  "zip_size": 16394054,
  "zip_sha256": "72861f203e89c2d3ee1229d37404cda8ee099bfb5dd5b77f25dcc93dca25ec86",
  "license_spdx": null
 },
 "r31c_certify": {
  "size": 27136,
  "sha256": "abf54ccbdeacda806b3baefaad8926d673564542dfd6defdd0bcd9dabb4fcbc6",
  "bin_in_zip": "AnGeL-Bot-master/SourceCode/Resource/certify/certify.exe",
  "gt_files": 0,
  "repo": "bhuebschen/AnGeL-Bot",
  "branch": "master",
  "url": "https://codeload.github.com/bhuebschen/AnGeL-Bot/zip/refs/heads/master",
  "zip_size": 2110678,
  "zip_sha256": "c2f79891d2048f2b9a5d47c8a11725408c4f2f041940a3728ac542b552316eea",
  "license_spdx": null
 },
 "r31c_bitvectr": {
  "size": 11776,
  "sha256": "dbf848a98fc3d8b3ec7abda917f7966d45f8ada91a7c5ae3a4791a9296978f87",
  "bin_in_zip": "BITVECTR.DLL",
  "gt_files": 5,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/bitvctr.zip",
  "zip_size": 10607,
  "zip_sha256": "f5fe7353b7efc3558822268f8caa1f405b8c679c84068975905618c9bc8baea0"
 },
 "r31c_align32": {
  "size": 86528,
  "sha256": "eae2a75fbf5c3efca714958c79ee542c04a5477accdffd25f5b3f1dd68e096a1",
  "bin_in_zip": "ALIGN32.EXE",
  "gt_files": 0,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/aligne12.zip",
  "zip_size": 38882,
  "zip_sha256": "56b03388160b4b3c90b8a968cca9ca1d8ec4837f04c0b82261d36b62095b5e27"
 },
 "r31c_copycode": {
  "size": 246272,
  "sha256": "3a3436fe1ca8061114709cb32d76db00fa25e8be5c58423dac4ba2a6825fca24",
  "bin_in_zip": "COPYCODE.EXE",
  "gt_files": 0,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/cc70_32.zip",
  "zip_size": 121564,
  "zip_sha256": "c829568dd75688ca7ad48c49872fcea27d2d5801042ab22ea98707781e84b80a"
 },
 "r31c_codead32": {
  "size": 540160,
  "sha256": "250b739b4f5b9633c430823b847015c03447a396bd35f8e9173f880d1514e5fe",
  "bin_in_zip": "CODEAD32.EXE",
  "gt_files": 0,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/cd16.zip",
  "zip_size": 320032,
  "zip_sha256": "3d6d99570dca6face91a11e86f2a96ff42a1f71b515e9c29b764949cd2ecb4ab"
 },
 "r31c_easyrg32": {
  "size": 16896,
  "sha256": "971090fab2b4ccb00c3e2687a83ed06c366ce39596be545057e598eee277b190",
  "bin_in_zip": "EASYRG32.DLL",
  "gt_files": 0,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/easyrg32.zip",
  "zip_size": 11502,
  "zip_sha256": "e2e8f64800aa9249095d29f812b197b08f72bcb62cfaa005a7c6bd285983ee62"
 },
 "r31c_pa32project": {
  "size": 478720,
  "sha256": "afe46e21e27861f6c5cdf4d414cfcd98f7a21e916d1daf74d43a46e79a41ff7a",
  "bin_in_zip": "PROJECT.EXE",
  "gt_files": 0,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/pa32v303.zip",
  "zip_size": 357640,
  "zip_sha256": "94ff8d3cc51c8f6e47c36df54a936269472dc022d6d8f40a82bfc1cc5dec26b0"
 },
 "r31c_vb4dde_src": {
  "size": 9312,
  "sha256": "f8c03498b39c320e13b4adaad2a7a797c790e2ad8c09a48ba56bc93c23a59c37",
  "bin_in_zip": "SAMPLESR.EXE",
  "gt_files": 6,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/vb4dde.zip",
  "zip_size": 27107,
  "zip_sha256": "0dff95e024919ad0876d667186a191ee6a6e195c2ac931276691f27a51dc40be"
 },
 "r31c_vb4dde_dest": {
  "size": 8880,
  "sha256": "ed5c254319cdfa93f54fdf80a4abba5e5e7eb77928303b488150b2ac3f347667",
  "bin_in_zip": "DESTPROG.EXE",
  "gt_files": 6,
  "url": "https://discmaster.textfiles.com/file/233/Tech%20Arsenal%203%20(Arsenal%20Computer%20CD-ROM%20Publishers).ISO/basic/vb4dde.zip",
  "zip_size": 27107,
  "zip_sha256": "0dff95e024919ad0876d667186a191ee6a6e195c2ac931276691f27a51dc40be"
 }
}
```

## 排除（查過未收）

- PSC FlatScrollBar/charset136 候選 20+ repo：原始碼-only。
- sunnylin0/abc2svgTS（細明體/標楷體 frm）：無編譯檔。
- azaquan/imswin、Asim-Arif/Impulse-Workspace、
  ssstonebraker/aolunderground-proggies、syntax53/MMUD-Explorer：
  repo 過大（>60MB）未下載。
- fabianoleh/ProjectManX-VB4：codeload 下載失敗（zip 不完整）。
- codearchitects/vbmigration-code-samples：FlatScrB 僅原始碼
  （.NET 版 exe 非 VB6），大包已刪除。
- DiscMaster afwdemo（安裝包）、ahccal10 CAL16（VB4-16 無 GT）、
  errorvb（只有原始碼）、vbwiz（非 VB runtime 匯入）：未收。
- AnGeL-Bot 主程式（botnet 類）未收，僅收 certify VB5 小工具。

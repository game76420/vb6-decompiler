# 第二十九輪 D 線新樣本（31 支，附 GT 原始碼）

日期：2026-12-31。樣本只靜態分析、絕不執行；授權未明者僅供本地
靜態分析，不建議再散布、不打包。來源皆 GitHub codeload 分支 zip
（commit 未查證，分支名與 zip 雜湊明列；GT 與 exe 同 repo 同分支）。
與既有 `samples/` 頂層 exe/dll/ocx 及 r26 樣本全雜湊比對（193 支）：
31 支皆無重複。VB6 Native 24 支＋VB6 P-Code 4 支
（r29_resultados/horario 西班牙文、r29_dabai 簡中、r29_czdownloader）
＋VB5 3 支（cPopMenu 全組）。LangID 0x409／0xC0A／0x804（簡中）混合。

## 優先目標查證（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**仍未取得**。
  本輪查：repo `monthview vb6` 0、`flat scrollbar vb6` 0、`vb6 taiwan` 0、
  `vb6 big5` 0、`msvbvm50` 0；code search `"新細明體" extension:frm` 0、
  `PMingLiU extension:frm` 1（非 VB6 exe）。替代收穫：簡中 P-Code 1 支
  （大摆锤，0x804）、西文 P-Code 2 支、charset 134（GB2312）字體樣本
  （fontsetting 21 例、WeNote 22 例 GT）、VB5 編譯樣本 3 支。
- MonthView 新編譯樣本：**取得**（r29_homefinance，含 DTPicker）。
  GT Appearance=0／ShowToday=0／MultiSelect=-1／MaxSelCount=366／
  MonthColumns=4／MonthRows=3／三色非預設，推翻舊 GUID 錨定顏色讀法
  （見 diag）。ShowToday/ShowWeekNumbers 仍雙 False，位元順序未分離。
- FlatScrollBar 新編譯樣本：**未取得**。code search
  `MSComCtl2.FlatScrollBar extension:frm` 25，候選 repo 下載探測皆
  原始碼-only 或無對應編譯檔；Orientation/Arrows 分離維持 candidate。
- 探測規模：候選 397 repo 下載，60 包有 exe+GT，靜態探測 99 支
  二進位（>3MB 跳過、微軟 OCX/runtime 跳過），納入 31 支；
  重複雜湊、無表單、twinBASIC、近重複（TabExT01）未納入。

## 樣本清單

| 樣本 | 大小 | baseline correct/approx/fail（conservative） | patched |
|---|---:|---|---|
| r29_homefinance | 147,456 | 563/14/0 den=577 | 563/14/0 den=577 |
| r29_colorcontrols | 1,347,584 | 401/47/2 den=450 | 402/48/1 den=451 |
| r29_jlanchor | 253,952 | 537/0/0 den=537 | 537/0/0 den=537 |
| r29_axdbtest | 36,864 | 56/1/0 den=57 | 56/1/0 den=57 |
| r29_testeadm | 143,360 | 436/0/0 den=436 | 436/0/0 den=436 |
| r29_gagniuc1 | 106,496 | 358/3/0 den=361 | 358/3/0 den=361 |
| r29_gagniuc2 | 188,416 | 416/4/0 den=420 | 416/4/0 den=420 |
| r29_vesta | 110,592 | 367/0/0 den=367 | 367/0/0 den=367 |
| r29_alarmclock | 57,344 | 189/3/0 den=192 | 189/3/0 den=192 |
| r29_sqlgen | 77,824 | 224/0/0 den=224 | 224/0/0 den=224 |
| r29_passwordapp | 57,344 | 123/0/0 den=123 | 123/0/0 den=123 |
| r29_teemaps | 106,496 | 184/5/0 den=189 | 184/5/0 den=189 |
| r29_resultados | 581,632 | 273/5/0 den=278 | 273/5/0 den=278 |
| r29_horario | 1,024,000 | 126/1/0 den=127 | 126/1/0 den=127 |
| r29_genhorario | 45,056 | 20/0/0 den=20 | 20/0/0 den=20 |
| r29_fontsetting | 65,536 | 253/2/0 den=255 | 253/2/0 den=255 |
| r29_wenote | 581,632 | 493/3/2 den=498 | 493/3/2 den=498 |
| r29_dabai | 81,920 | 674/0/0 den=674 | 674/0/0 den=674 |
| r29_billy | 61,440 | 158/17/0 den=175 | 158/17/0 den=175 |
| r29_billyinv | 45,056 | 94/10/0 den=104 | 94/10/0 den=104 |
| r29_bedecode | 69,632 | 34/7/0 den=41 | 34/7/0 den=41 |
| r29_czdownloader | 139,264 | 294/2/2 den=298 | 296/4/0 den=300 |
| r29_czsocketdemo | 196,608 | 83/1/1 den=85 | 84/2/0 den=86 |
| r29_modernizr | 790,528 | 388/9/0 den=397 | 388/9/0 den=397 |
| r29_bmptocur | 28,672 | 82/0/0 den=82 | 82/0/0 den=82 |
| r29_mbmouse | 81,920 | 102/0/0 den=102 | 102/0/0 den=102 |
| r29_cpopmenu | 111,616 | 7/0/0 den=7 | 7/0/0 den=7 |
| r29_pmenutst | 151,552 | 417/8/0 den=425 | 417/8/0 den=425 |
| r29_multimenu | 74,752 | 52/2/0 den=54 | 52/2/0 den=54 |
| r29_reader | 32,768 | 7/1/0 den=8 | 7/1/0 den=8 |
| r29_featuretests | 401,408 | 46/0/0 den=46 | 46/0/0 den=46 |

## 來源與雜湊

```json
{
 "r29_homefinance": {
  "repo": "ahmadalibaloch/home-finance-vb6",
  "url": "https://codeload.github.com/ahmadalibaloch/home-finance-vb6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 970795,
  "zip_sha256": "ec716d2bffb51379ce946bf32a864b75f0adc2e6ed357ef8dbb08d9701dbf1fc",
  "exe_in_zip": "home-finance-vb6-main/Release 1.0/HomeFinance.exe",
  "exe_size": 147456,
  "exe_sha256": "a32da1ea6c7f346147a7e1a378378c3b91a7c6c39a7cf45458cddf371bbd8130",
  "source_files": 18,
  "license_spdx": "GPL-3.0",
  "license_head": null
 },
 "r29_colorcontrols": {
  "repo": "EduardoVB/ColorControls",
  "url": "https://codeload.github.com/EduardoVB/ColorControls/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 1104663,
  "zip_sha256": "523d64171c2ea96ce8ae67d3e254162e718b4ec628c38feca7328bc8338489ea",
  "exe_in_zip": "ColorControls-main/ocx/ClrCtrl2.ocx",
  "exe_size": 1347584,
  "exe_sha256": "b2158a52ce4fbf6b5f5d487cf53b11e10ead7783c72615cfdb606f982038cceb",
  "source_files": 62,
  "license_spdx": null,
  "license_head": "MIT No Attribution  Copyright (c) 2024 EduardoVB  Permission is hereby granted, free of charge, to any person obtaining "
 },
 "r29_jlanchor": {
  "repo": "JoseMLiza/ucJLAnchor",
  "url": "https://codeload.github.com/JoseMLiza/ucJLAnchor/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 1539981,
  "zip_sha256": "c9b61a4627e4b7efab96a21284ff2a34f19241d4bf0a94ed605e1a493fe361a9",
  "exe_in_zip": "ucJLAnchor-main/uc/bin/JLAnchor.ocx",
  "exe_size": 253952,
  "exe_sha256": "d786bae67c7a40d5f1ddbec7586f795b6be3ed7392be05d7fe40040b13c9564d",
  "source_files": 71,
  "license_spdx": null,
  "license_head": "                    GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free "
 },
 "r29_axdbtest": {
  "repo": "Axiomedes/AxDbMapping",
  "url": "https://codeload.github.com/Axiomedes/AxDbMapping/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 80400,
  "zip_sha256": "6b97964cae1c073193a1f8788cf7b6280de1eb2fae76306f4ac0151cd900ffe9",
  "exe_in_zip": "AxDbMapping-main/prjTest.exe",
  "exe_size": 36864,
  "exe_sha256": "b58f57b8cff0a31a29b62c073b45897387232b3a841253e58e9ec7b93e841f43",
  "source_files": 7,
  "license_spdx": null,
  "license_head": "                    GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free "
 },
 "r29_testeadm": {
  "repo": "Eduardo-Boquetti/testeAdm",
  "url": "https://codeload.github.com/Eduardo-Boquetti/testeAdm/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 8130664,
  "zip_sha256": "d946a4228e22e28d8bf28e80ca3d6d06ee07429d23248cb016e06a00b8700388",
  "exe_in_zip": "testeAdm-main/TesteAdm/Exec/TesteAdm.exe",
  "exe_size": 143360,
  "exe_sha256": "eaf1f4ac29d7badac6b6d30031cecc0c035bc6b38b21917249904f31f24101f7",
  "source_files": 7,
  "license_spdx": null,
  "license_head": null
 },
 "r29_gagniuc1": {
  "repo": "Gagniuc/Diabetes-prediction-1.0",
  "url": "https://codeload.github.com/Gagniuc/Diabetes-prediction-1.0/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 3416516,
  "zip_sha256": "d2a68e32097ad9fd646bc1edfac4bc0bfb9eb69fc66dbd3e9f0a8339bf25f712",
  "exe_in_zip": "Diabetes-prediction-1.0-main/bin/MCD_prj.exe",
  "exe_size": 106496,
  "exe_sha256": "91f2cb4210c0d5f1c515e7f9c109ac61fd6e7514689aedc52d6d2770b872d9a1",
  "source_files": 5,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2022 Dr. Paul A. Gagniuc  Permission is hereby granted, free of charge, to any person obtaini"
 },
 "r29_gagniuc2": {
  "repo": "Gagniuc/Diabetes-prediction-2.0",
  "url": "https://codeload.github.com/Gagniuc/Diabetes-prediction-2.0/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 4140794,
  "zip_sha256": "a65f87fb561ffe3dab33f482d68ec5c80743f8a316771ab7ed4e768adde6b0fb",
  "exe_in_zip": "Diabetes-prediction-2.0-main/bin/MC_prj.exe",
  "exe_size": 188416,
  "exe_sha256": "e1fc3cae142b9df807ef62bd4ac257ed52c194d0ae9bac4a8a291642c79b4447",
  "source_files": 8,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2022 Dr. Paul A. Gagniuc  Permission is hereby granted, free of charge, to any person obtaini"
 },
 "r29_vesta": {
  "repo": "Gagniuc/Prototype-software-for-Photon-pixel-coupling",
  "url": "https://codeload.github.com/Gagniuc/Prototype-software-for-Photon-pixel-coupling/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 13732529,
  "zip_sha256": "4631844608e6979943575e0bad4df0208129fcd9bf2aa7c450e8c02e57cfbde6",
  "exe_in_zip": "Prototype-software-for-Photon-pixel-coupling-main/bin/Vesta.exe",
  "exe_size": 110592,
  "exe_sha256": "ee7ab4b617994b3013c435325ad168ad4e699f39bc54f62cf5515e4201c098f6",
  "source_files": 4,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2022 Dr. Paul A. Gagniuc  Permission is hereby granted, free of charge, to any person obtaini"
 },
 "r29_alarmclock": {
  "repo": "RizkyKhapidsyah/SK-Alarm_Clock__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/SK-Alarm_Clock__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 47140,
  "zip_sha256": "3c8f320054193f300fbf7f539bbd3e07ac8510fe29e82533c7433b9f219125a4",
  "exe_in_zip": "SK-Alarm_Clock__VB6-main/demo/Alarm Clock v.1.2.exe",
  "exe_size": 57344,
  "exe_sha256": "7071e564edb9c523dadbc615a9fb8d957003596e117a56ff8329194b5fbcb3a0",
  "source_files": 12,
  "license_spdx": null,
  "license_head": "This is free and unencumbered software released into the public domain.  Anyone is free to copy, modify, publish, use, c"
 },
 "r29_sqlgen": {
  "repo": "RizkyKhapidsyah/SK-SQL_Code_Generator_V2__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/SK-SQL_Code_Generator_V2__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 45533,
  "zip_sha256": "f3d2b7a6926f81997a7589b126db837edf0180aa8a7fbb87269da24b1cee5c2f",
  "exe_in_zip": "SK-SQL_Code_Generator_V2__VB6-main/demo/SQLGenerator.exe",
  "exe_size": 77824,
  "exe_sha256": "996c959bb6106725d01eedda16e3a2693f03c301e928828c6ef9fe9be26f6375",
  "source_files": 8,
  "license_spdx": null,
  "license_head": "This is free and unencumbered software released into the public domain.  Anyone is free to copy, modify, publish, use, c"
 },
 "r29_passwordapp": {
  "repo": "RizkyKhapidsyah/SK-Password-Application-ADD-ON__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/SK-Password-Application-ADD-ON__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 32941,
  "zip_sha256": "c1f589da4e0153c908ec904b07a5b29e39c5eb6058f5036c53d7e8456ce48af4",
  "exe_in_zip": "SK-Password-Application-ADD-ON__VB6-main/demo/Password.exe",
  "exe_size": 57344,
  "exe_sha256": "82d90a96549128ae790257638371273d97d569c5841b17f494794db52d585ab3",
  "source_files": 9,
  "license_spdx": null,
  "license_head": "This is free and unencumbered software released into the public domain.  Anyone is free to copy, modify, publish, use, c"
 },
 "r29_teemaps": {
  "repo": "Steema/TeeChart-ActiveX-Samples",
  "url": "https://codeload.github.com/Steema/TeeChart-ActiveX-Samples/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 14339524,
  "zip_sha256": "d1f942e29c24a0ee0856571db317a354e719932ff177c9506ceb98f40ffe4b70",
  "exe_in_zip": "TeeChart-ActiveX-Samples-master/Visual Basic/TeeMaps/TeeMaps.exe",
  "exe_size": 106496,
  "exe_sha256": "c17112dc41fb52bd884dc95e8a5a7a5969316045ece2df6b731c976c26df3e70",
  "source_files": 7,
  "license_spdx": null,
  "license_head": null,
  "note": "GT 僅保留 TeeMaps 子專案目錄（原 repo 1267 檔含其他範例，已修剪避免 GT 誤配）"
 },
 "r29_resultados": {
  "repo": "antoniolosada/EscrutinioML",
  "url": "https://codeload.github.com/antoniolosada/EscrutinioML/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 13209757,
  "zip_sha256": "3b457d0e3e51d73a70ee2ff513aec9f05ca6ecdb7480241aeb705072543dd754",
  "exe_in_zip": "EscrutinioML-main/Resultados.exe",
  "exe_size": 581632,
  "exe_sha256": "60c6c58d3f691a4110c15ed47a110adf632e665dddfcdeebcc7c45c22204ddcc",
  "source_files": 165,
  "license_spdx": "GPL-3.0",
  "license_head": "GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free Software Foundation,"
 },
 "r29_horario": {
  "repo": "antoniolosada/EscrutinioML",
  "url": "https://codeload.github.com/antoniolosada/EscrutinioML/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 13209757,
  "zip_sha256": "3b457d0e3e51d73a70ee2ff513aec9f05ca6ecdb7480241aeb705072543dd754",
  "exe_in_zip": "EscrutinioML-main/Horario.exe",
  "exe_size": 1024000,
  "exe_sha256": "16d766626f7d50640bbd11f11c58c79a98a35321a2dfc39b24f9b4d3ed33924c",
  "source_files": 165,
  "license_spdx": "GPL-3.0",
  "license_head": "GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free Software Foundation,"
 },
 "r29_genhorario": {
  "repo": "antoniolosada/EscrutinioML",
  "url": "https://codeload.github.com/antoniolosada/EscrutinioML/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 13209757,
  "zip_sha256": "3b457d0e3e51d73a70ee2ff513aec9f05ca6ecdb7480241aeb705072543dd754",
  "exe_in_zip": "EscrutinioML-main/GenHorario.exe",
  "exe_size": 45056,
  "exe_sha256": "edaec9a8ad50b3b9498588f07441bbf6499e732d7264dbdf52d1c48332ea5949",
  "source_files": 165,
  "license_spdx": "GPL-3.0",
  "license_head": "GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free Software Foundation,"
 },
 "r29_fontsetting": {
  "repo": "crazyurus/font-setting",
  "url": "https://codeload.github.com/crazyurus/font-setting/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 660647,
  "zip_sha256": "b4cca9b622f5121609552e488072f5582a14bd9af8baf2703515bdc21a829367",
  "exe_in_zip": "font-setting-master/字体设置.exe",
  "exe_size": 65536,
  "exe_sha256": "305ec2a80c4aca145a7c9a2b8d2a9944b3b6b701a5d69b72fd65f2b04f0389e9",
  "source_files": 6,
  "license_spdx": null,
  "license_head": null
 },
 "r29_wenote": {
  "repo": "sysdzw/WeNote",
  "url": "https://codeload.github.com/sysdzw/WeNote/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 341486,
  "zip_sha256": "efd80940249ecd99e446b359d1939de270198c7211ae23db11f0ed7f3e9132e9",
  "exe_in_zip": "WeNote-master/WeNote.exe",
  "exe_size": 581632,
  "exe_sha256": "086f5a0994537b77b429d672517e0de2b51a8147e7f9a15dae4c6636d7e552ef",
  "source_files": 22,
  "license_spdx": null,
  "license_head": null
 },
 "r29_dabai": {
  "repo": "xonoer/VB6---Da-Bai-Chui-Simulator---AbandonedProject",
  "url": "https://codeload.github.com/xonoer/VB6---Da-Bai-Chui-Simulator---AbandonedProject/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 223524,
  "zip_sha256": "1b1e5fd01e2ea895cc492ba3d474b3cb5d0c0171ca443db4ad0d86c7ace5e49c",
  "exe_in_zip": "VB6---Da-Bai-Chui-Simulator---AbandonedProject-master/[2] EXE/大摆锤模拟器 v0.50.exe",
  "exe_size": 81920,
  "exe_sha256": "5a5361ed4caee34882ad605ad3c94cf05a85332faf3ac1ec710410698a9a1579",
  "source_files": 3,
  "license_spdx": null,
  "license_head": null
 },
 "r29_billy": {
  "repo": "xxdoc/GeneBot",
  "url": "https://codeload.github.com/xxdoc/GeneBot/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 14083261,
  "zip_sha256": "5ddf8a948b76960a610d54571aeb5f6c619bcd2512024a5c7488098e2112d30e",
  "exe_in_zip": "GeneBot-master/GeneBOT/Billy.exe",
  "exe_size": 61440,
  "exe_sha256": "72c3d6d5a5770a25c5148587d61a56c4be5284e81fe2fa98efefc43aaac01690",
  "source_files": 16,
  "license_spdx": null,
  "license_head": null
 },
 "r29_billyinv": {
  "repo": "xxdoc/GeneBot",
  "url": "https://codeload.github.com/xxdoc/GeneBot/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 14083261,
  "zip_sha256": "5ddf8a948b76960a610d54571aeb5f6c619bcd2512024a5c7488098e2112d30e",
  "exe_in_zip": "GeneBot-master/evilBot/BillyINV.exe",
  "exe_size": 45056,
  "exe_sha256": "0a4ab4c87989477685b7870dc5a949aff010dfe6ae062e1fa111a456eced2338",
  "source_files": 16,
  "license_spdx": null,
  "license_head": null
 },
 "r29_bedecode": {
  "repo": "cnHopeStudio/Batch-Encryption-DeCoder",
  "url": "https://codeload.github.com/cnHopeStudio/Batch-Encryption-DeCoder/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 39534,
  "zip_sha256": "b57e39a160053ff3036b98b61de035f63dbb31e66824f15ebf7150c5441081e4",
  "exe_in_zip": "Batch-Encryption-DeCoder-main/bin/BEDeCode.exe",
  "exe_size": 69632,
  "exe_sha256": "566e8b86f4c1cdd80efa467a443a9e1a563d7155b95f69a342ea7de92ed72da9",
  "source_files": 5,
  "license_spdx": null,
  "license_head": "                                 Apache License                            Version 2.0, January 2004                    "
 },
 "r29_czdownloader": {
  "repo": "cyberzilla/czSocket",
  "url": "https://codeload.github.com/cyberzilla/czSocket/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 349319,
  "zip_sha256": "8c7d49b3befaa85ce8c2c5712dbf3d33049933802e8fb2ba202e34975cf95a7d",
  "exe_in_zip": "czSocket-main/Demo/Downloader/czDownloader.exe",
  "exe_size": 139264,
  "exe_sha256": "30004a7303d22a0f5fc2debb2a86de945b5ae15367e682fed76d3ef573de8114",
  "source_files": 10,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2026 Abu Dzakiyyah  Permission is hereby granted, free of charge, to any person obtaining a c"
 },
 "r29_czsocketdemo": {
  "repo": "cyberzilla/czSocket",
  "url": "https://codeload.github.com/cyberzilla/czSocket/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 349319,
  "zip_sha256": "8c7d49b3befaa85ce8c2c5712dbf3d33049933802e8fb2ba202e34975cf95a7d",
  "exe_in_zip": "czSocket-main/Demo/SimpleTest/czSocketDemo.exe",
  "exe_size": 196608,
  "exe_sha256": "365790bd968e0e52eaf65dd654e4d6527f5b6de8c74fec29bb104128f7dff695",
  "source_files": 10,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2026 Abu Dzakiyyah  Permission is hereby granted, free of charge, to any person obtaining a c"
 },
 "r29_modernizr": {
  "repo": "mika76/vb6-modernizr",
  "url": "https://codeload.github.com/mika76/vb6-modernizr/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 3480712,
  "zip_sha256": "3f2377da60cd2bfde80312a018fe8600cda533676012f20e627e7c1ca2eb1339",
  "exe_in_zip": "vb6-modernizr-master/compat/VB6Modernizr.dll",
  "exe_size": 790528,
  "exe_sha256": "3687bee596b043eb9320fe6e3b1634f7c07dcedb31e6ae41d9098facc0ece4a8",
  "source_files": 35,
  "license_spdx": null,
  "license_head": "                    GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free "
 },
 "r29_bmptocur": {
  "repo": "opensoldat/polyworks",
  "url": "https://codeload.github.com/opensoldat/polyworks/zip/refs/heads/develop",
  "branch": "develop",
  "zip_size": 1453059,
  "zip_sha256": "62f2cfefaf78ddd87dd32a694fe9621b402e0b860183bfe5924f65664c90465b",
  "exe_in_zip": "polyworks-develop/installer/BMPtoCUR/BMP to CUR.exe",
  "exe_size": 28672,
  "exe_sha256": "9321ed728e2f3a6ce4a281f8279786bd56580b2156625faa1616d5f48bd8ba67",
  "source_files": 30,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2006-2007 Anna Zajaczkowski Copyright (c) 2009-present The PolyWorks Contributors  Permission"
 },
 "r29_mbmouse": {
  "repo": "opensoldat/polyworks",
  "url": "https://codeload.github.com/opensoldat/polyworks/zip/refs/heads/develop",
  "branch": "develop",
  "zip_size": 1453059,
  "zip_sha256": "62f2cfefaf78ddd87dd32a694fe9621b402e0b860183bfe5924f65664c90465b",
  "exe_in_zip": "polyworks-develop/installer/MBMouse.ocx",
  "exe_size": 81920,
  "exe_sha256": "7ff27b4466b57b6fb9a4d89bf96c1f0672c1126f1fd534c06411a56c6542ca95",
  "source_files": 30,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2006-2007 Anna Zajaczkowski Copyright (c) 2009-present The PolyWorks Contributors  Permission"
 },
 "r29_cpopmenu": {
  "repo": "VBGAMER45/cPopMenu.ocx-VB6-Source",
  "url": "https://codeload.github.com/VBGAMER45/cPopMenu.ocx-VB6-Source/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 190752,
  "zip_sha256": "6ff93aae5d633cbbf4783e62187ede5d646316a8fa40841ac09475b0a15f5987",
  "exe_in_zip": "cPopMenu.ocx-VB6-Source-master/Release/cPopMenu.ocx",
  "exe_size": 111616,
  "exe_sha256": "406ea007300294f780035d1b23861217cd4949bc2a486a5a35efa94a205f125a",
  "source_files": 24,
  "license_spdx": null,
  "license_head": null
 },
 "r29_pmenutst": {
  "repo": "VBGAMER45/cPopMenu.ocx-VB6-Source",
  "url": "https://codeload.github.com/VBGAMER45/cPopMenu.ocx-VB6-Source/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 190752,
  "zip_sha256": "6ff93aae5d633cbbf4783e62187ede5d646316a8fa40841ac09475b0a15f5987",
  "exe_in_zip": "cPopMenu.ocx-VB6-Source-master/PMenuTst.exe",
  "exe_size": 151552,
  "exe_sha256": "137be49226eab1ae0a5d7e192672a95a1f9f4a1f6726311244e84283cda5b5f0",
  "source_files": 24,
  "license_spdx": null,
  "license_head": null
 },
 "r29_multimenu": {
  "repo": "VBGAMER45/cPopMenu.ocx-VB6-Source",
  "url": "https://codeload.github.com/VBGAMER45/cPopMenu.ocx-VB6-Source/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 190752,
  "zip_sha256": "6ff93aae5d633cbbf4783e62187ede5d646316a8fa40841ac09475b0a15f5987",
  "exe_in_zip": "cPopMenu.ocx-VB6-Source-master/MultiMenu/MultiMDIMenuTest.exe",
  "exe_size": 74752,
  "exe_sha256": "a2c560d7be42cc5caecea0991c93819801cf94e373a132ef28d3b9ad42541ed3",
  "source_files": 24,
  "license_spdx": null,
  "license_head": null
 },
 "r29_reader": {
  "repo": "PeterSwinkels/Agenda",
  "url": "https://codeload.github.com/PeterSwinkels/Agenda/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 27123,
  "zip_sha256": "e6dd43cbe58d3c182c329ff9b4aa2403860a1c4ff172446f0509adc181e5a0dd",
  "exe_in_zip": "Agenda-main/Agenda/Reader.exe",
  "exe_size": 32768,
  "exe_sha256": "3ec285ba74aa913db282e208316eeb457c7664ab87c62aa996213de458765519",
  "source_files": 7,
  "license_spdx": null,
  "license_head": null
 },
 "r29_featuretests": {
  "repo": "ebartsoft/WinsockVB6",
  "url": "https://codeload.github.com/ebartsoft/WinsockVB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 573608,
  "zip_sha256": "56fc47ad3c173647bee1a5c519f1faa7cf3946eadef0a4522026428360beff1c",
  "exe_in_zip": "WinsockVB6-main/FeatureTests/FeatureTests.exe",
  "exe_size": 401408,
  "exe_sha256": "062d2ff9850d696a6a7c09b15639c4ed4a49ed751c61ba0f0a2a77d354f2762f",
  "source_files": 23,
  "license_spdx": null,
  "license_head": "MIT License  Copyright (c) 2026 EBArtSoft@  Permission is hereby granted, free of charge, to any person obtaining a copy"
 }
}
```

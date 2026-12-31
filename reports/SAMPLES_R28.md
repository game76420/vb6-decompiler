# 第二十八輪 D 線新樣本（19 支，附 GT 原始碼）

日期：2026-12-31。樣本只靜態分析、絕不執行；授權未明者僅供本地
靜態分析，不建議再散布、不打包。來源皆 GitHub codeload 分支 zip
（commit 未查證，分支名與 zip 雜湊明列；GT 與 exe 同 repo 同分支）。
與既有 `samples/` 頂層 exe/dll/ocx 及 r26 樣本全雜湊比對（174 支）：
19 支皆無重複。VB6 Native 18 支＋P-Code 1 支（r28_extvw_techdemo，
LangID 0x407 德文）；LangID 0x409 11 支、0x407 8 支、0xC0A 1 支。

## 優先目標查證（誠實揭露）

- 繁中 P-Code（LangID 0x404 且 NativeCodeStart=0）：**未取得**。
  本輪新查（gh 已登入搜尋）：repo `monthview vb6` 0、`flat scrollbar vb6` 0、
  `vb6 taiwan` 0、`vb6 chinese traditional` 0、`msvbvm50` 0、
  `vb6 p-code sample` 0；code search `"MSComCtl2.MonthView" extension:frm` 153、
  `"MSComCtl2.FlatScrollBar" extension:frm` 25，PSC 候選 11 包下載探測
  （calandar-and-clock、gaurav diary、dreamvb url-manager、0x34 data-logger、
  bryan-a-cairns、jose-m-lopez、ming-han picture-viewer、alex-schulz、
  gerard-dummett 等）**全原始碼-only、無編譯檔**，無 blob 可分離旗標。
  `"新細明體" extension:frm` 0、`PMingLiU` 1（VBA，非 VB6 exe）。
  PSC chinese 8 支全探測，皆原始碼-only。歷輪「繁中全 Native」觀察維持。
- FlatScrollBar／MonthView 新編譯樣本：**未取得**（同上）；
  旗標順序/Appearance/StartOfWeek、Orientation/Arrows 分離維持 candidate/未定位。
- 替代收穫：德文 P-Code 1 支（TechDemo）、OCX 內部新類
  （ExTvw.ExplorerTreeView、SuperTextKontrol.superText、Hyperlink.vbcHyperlink、
  CCRSlider.Slider、DrwCtrl ShapeEx/LineEx）、ComCtl2.UpDown 新 GT 實例 2、
  ComctlLib.TreeView 6＋TabDlg.SSTab 1、字體 charset 162（土耳其）11 例、
  charset 2（Wingdings 3）2 例、西班牙 LangID 0xC0A 1 支。

## 樣本清單

| 樣本 | 大小 | baseline correct/approx/fail（conservative） |
|---|---:|---|
| r28_projectexaminer | 274,432 | 549/2/0 den=551 |
| r28_hyperlink_ocx | 28,672 | 14/0/0 den=14 |
| r28_hyperlink_sample | 16,384 | 8/2/0 den=10 |
| r28_gdidtester | 380,928 | 193/1/0 den=194 |
| r28_ccrslider | 249,856 | 177/0/0 den=177 |
| r28_movecontrols | 65,536 | 80/2/0 den=82 |
| r28_setdefaultfont | 49,152 | 35/0/0 den=35 |
| r28_drwctrl | 286,720 | 18/0/0 den=18 |
| r28_regcleanocx | 45,056 | 41/0/0 den=41 |
| r28_extvw_ocx | 753,729 | 732/5/0 den=737 |
| r28_extvw_browse | 28,672 | 51/2/0 den=53 |
| r28_extvw_customicons | 45,056 | 8/3/0 den=11 |
| r28_extvw_dragdrop | 28,672 | 32/3/0 den=35 |
| r28_extvw_managefav | 24,576 | 46/2/0 den=48 |
| r28_extvw_techdemo | 61,440 | 344/6/0 den=350 |
| r28_extvw_techdemo2 | 45,056 | 129/4/0 den=133 |
| r28_extvw_test | 57,427 | 26/3/0 den=29 |
| r28_supertext_ocx | 102,400 | 137/0/0 den=137 |
| r28_supertext_test | 24,576 | 60/12/0 den=72 |

## 來源與雜湊

```json
{
 "r28_projectexaminer": {
  "repo": "EduardoVB/ProjectExaminer",
  "url": "https://codeload.github.com/EduardoVB/ProjectExaminer/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 116097,
  "zip_sha256": "39bc7d4e6cabe602e6963317f1b8eee57188be47c3f686241ddc07b53224449e",
  "exe_in_zip": "ProjectExaminer-main/bin/ProjectExaminer.dll",
  "exe_size": 274432,
  "exe_sha256": "c2d2e772538b1c3112f624201ec0fb178ecb0d989e151ea66cc8c6225f487ab1",
  "source_files": 9,
  "license_spdx": "MIT-0",
  "license_head": "MIT No Attribution  Copyright (c) 2024 EduardoVB  Permission is hereby granted, free of charge, to any person obtaining "
 },
 "r28_hyperlink_ocx": {
  "repo": "RizkyKhapidsyah/SK-Hyperlink-Activex-OCX-Control__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/SK-Hyperlink-Activex-OCX-Control__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 25974,
  "zip_sha256": "e86ee094924c4c223293301efe2bf5c6e1483ce6a92206f9ee8c13e4296fbeb4",
  "exe_in_zip": "SK-Hyperlink-Activex-OCX-Control__VB6-main/Hyperlink.ocx",
  "exe_size": 28672,
  "exe_sha256": "66fe0744ac313d118ed0e7d2b34eaafd9d3d21806454aaaebcf81d426744e965",
  "source_files": 6,
  "license_spdx": "Unlicense",
  "license_head": "This is free and unencumbered software released into the public domain.  Anyone is free to copy, modify, publish, use, c"
 },
 "r28_hyperlink_sample": {
  "repo": "RizkyKhapidsyah/SK-Hyperlink-Activex-OCX-Control__VB6",
  "url": "https://codeload.github.com/RizkyKhapidsyah/SK-Hyperlink-Activex-OCX-Control__VB6/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 25974,
  "zip_sha256": "e86ee094924c4c223293301efe2bf5c6e1483ce6a92206f9ee8c13e4296fbeb4",
  "exe_in_zip": "SK-Hyperlink-Activex-OCX-Control__VB6-main/demo/Sample.exe",
  "exe_size": 16384,
  "exe_sha256": "50930ed76c9f8a5336ff6fa5a0dbe544658daa273603c894991991a58bfc23ce",
  "source_files": 6,
  "license_spdx": "Unlicense",
  "license_head": "This is free and unencumbered software released into the public domain.  Anyone is free to copy, modify, publish, use, c"
 },
 "r28_gdidtester": {
  "repo": "yereverluvinunclebert/GDID-Tester",
  "url": "https://codeload.github.com/yereverluvinunclebert/GDID-Tester/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 2101478,
  "zip_sha256": "bc0006a8b04b9c53ef0eb280a88957add6fccf4cbd6fbc9ca2f1a8ef0d51ef5d",
  "exe_in_zip": "GDID-Tester-main/GDIDtester.exe",
  "exe_size": 380928,
  "exe_sha256": "e7db6cb4c6944333415975800ccd1c54fe60fd880b96a2e00d8832c0c9606c90",
  "source_files": 9,
  "license_spdx": "GPL-3.0",
  "license_head": "GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free Software Foundation,"
 },
 "r28_ccrslider": {
  "repo": "yereverluvinunclebert/GDID-Tester",
  "url": "https://codeload.github.com/yereverluvinunclebert/GDID-Tester/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 2101478,
  "zip_sha256": "bc0006a8b04b9c53ef0eb280a88957add6fccf4cbd6fbc9ca2f1a8ef0d51ef5d",
  "exe_in_zip": "GDID-Tester-main/CCRSlider.ocx",
  "exe_size": 249856,
  "exe_sha256": "26475af20bd28b36851b9d2b807e113cf1a4f1726dc39c14cf47b8a7559b7bb4",
  "source_files": 9,
  "license_spdx": "GPL-3.0",
  "license_head": "GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free Software Foundation,"
 },
 "r28_movecontrols": {
  "repo": "EduardoVB/Add-In-Move-Selected-Controls",
  "url": "https://codeload.github.com/EduardoVB/Add-In-Move-Selected-Controls/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 31562,
  "zip_sha256": "1be19266809ddf5a034290916667a8549b86e0bc6cbe1157709c25d2cfc3a3fc",
  "exe_in_zip": "Add-In-Move-Selected-Controls-main/bin/MoveControls.dll",
  "exe_size": 65536,
  "exe_sha256": "f26659ff0826bc16afb0d6879581e7e9b29a246e394a832dc25abcd00eb3f3f3",
  "source_files": 4,
  "license_spdx": "MIT-0",
  "license_head": "MIT No Attribution  Copyright (c) 2024 EduardoVB  Permission is hereby granted, free of charge, to any person obtaining "
 },
 "r28_setdefaultfont": {
  "repo": "EduardoVB/Add-In-Set-default-font",
  "url": "https://codeload.github.com/EduardoVB/Add-In-Set-default-font/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 26591,
  "zip_sha256": "097cf366cc420ae158439d43acbd371fe239cd0f84a16ac25407a2147c3f141c",
  "exe_in_zip": "Add-In-Set-default-font-main/bin/SetDefaultFont.dll",
  "exe_size": 49152,
  "exe_sha256": "2df74e8c0453012db795eeb3ea53d6a6bb632a908510dc59d4aa5e5e7c66a322",
  "source_files": 5,
  "license_spdx": "MIT-0",
  "license_head": "MIT No Attribution  Copyright (c) 2024 EduardoVB  Permission is hereby granted, free of charge, to any person obtaining "
 },
 "r28_drwctrl": {
  "repo": "EduardoVB/DrawingControls",
  "url": "https://codeload.github.com/EduardoVB/DrawingControls/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 272252,
  "zip_sha256": "7baa322abd4aaac269845134962a07fbe7d8d8c537d05cbe5ec605f3dc055d47",
  "exe_in_zip": "DrawingControls-main/ocx/DrwCtrl1.ocx",
  "exe_size": 286720,
  "exe_sha256": "090aa915e57c61252bfd5bf1af2811d463ea3fe53ac814ef8b1238845bba11c0",
  "source_files": 23,
  "license_spdx": "MIT-0",
  "license_head": "MIT No Attribution  Copyright (c) 2024 EduardoVB  Permission is hereby granted, free of charge, to any person obtaining "
 },
 "r28_regcleanocx": {
  "repo": "EduardoVB/RegCleanOCX",
  "url": "https://codeload.github.com/EduardoVB/RegCleanOCX/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 24252,
  "zip_sha256": "b0750fa2e95643247c19c223e2a4b02d664ca7dac3d3135996216defe3145fe8",
  "exe_in_zip": "RegCleanOCX-main/release/RegCleanOCX.exe",
  "exe_size": 45056,
  "exe_sha256": "9ca20199b368f77c7ff4adc645a133e33ea235b9ccd5bab357f148b2ceaf57f3",
  "source_files": 4,
  "license_spdx": "MIT-0",
  "license_head": "MIT No Attribution  Copyright (c) 2026 EduardoVB  Permission is hereby granted, free of charge, to any person obtaining "
 },
 "r28_extvw_ocx": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/build/ExTvw.ocx",
  "exe_size": 753729,
  "exe_sha256": "e08f25118acfd0ea0ac835d0960b88dc7af0ef56c50ddc3cbbc60c380e76e610",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_browse": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/BrowseForFolder/bin/Projekt1.exe",
  "exe_size": 28672,
  "exe_sha256": "3dc7c312b2548691fa75e65049e05fa9501e678396626f1c63be40532e05ec30",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_customicons": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/Custom Icons/bin/CustomIcons.exe",
  "exe_size": 45056,
  "exe_sha256": "adaf1b271cc268d560ccc1b5078d3dc0a868321e95c8af57a95cb175623e7cf8",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_dragdrop": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/Drag'n'Drop/bin/Projekt1.exe",
  "exe_size": 28672,
  "exe_sha256": "913f9292c1de0f9be7c444d86d63478ea1a36f7e7f63b51de3b9108e53582444",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_managefav": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/ManageFavorites/bin/ManageFavorites.exe",
  "exe_size": 24576,
  "exe_sha256": "9a48b57d602e985d79434babf974fa1a3911c001cc8981271698f146c539c6fa",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_techdemo": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/TechDemo/bin/TechDemo.exe",
  "exe_size": 61440,
  "exe_sha256": "3bc384c9047294db94b0b9a12ff07a18f9518a41b8f8ad892395c2f7ee786d10",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_techdemo2": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/TechDemo2/bin/TechDemo2.exe",
  "exe_size": 45056,
  "exe_sha256": "841e766490f9f385f85984e6b7fb924f737927137ae843f3b3ea8422fa630b04",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_extvw_test": {
  "repo": "TimoKunze/ExplorerTreeView-VB6",
  "url": "https://codeload.github.com/TimoKunze/ExplorerTreeView-VB6/zip/refs/heads/master",
  "branch": "master",
  "zip_size": 1002958,
  "zip_sha256": "657f849ea0f3e7e1acbd9a174c881d6bbe5b93166c832a7794f0987cf031eb08",
  "exe_in_zip": "ExplorerTreeView-VB6-master/samples/TestApp/bin/Test.exe",
  "exe_size": 57427,
  "exe_sha256": "be25f90b436177b0e3c8dccd5ae0469b2196f7fb0295080ddc2036c830a3008c",
  "source_files": 52,
  "license_spdx": "MIT",
  "license_head": "MIT License  Copyright (c) 2002-2018 Timo Kunze  Permission is hereby granted, free of charge, to any person obtaining a"
 },
 "r28_supertext_ocx": {
  "repo": "mesutakcan/superText-ActiveX-Control",
  "url": "https://codeload.github.com/mesutakcan/superText-ActiveX-Control/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 77154,
  "zip_sha256": "d49031d1d59b0c545efb7c14bf8eaba9917c9f16a776bba027263b29b940f5d3",
  "exe_in_zip": "superText-ActiveX-Control-main/superText.ocx",
  "exe_size": 102400,
  "exe_sha256": "b296783527c3b615f0625a0634854ab17e45d1052d253e838fe0e6d5e17345b5",
  "source_files": 10,
  "license_spdx": "GPL-3.0",
  "license_head": "                    GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free "
 },
 "r28_supertext_test": {
  "repo": "mesutakcan/superText-ActiveX-Control",
  "url": "https://codeload.github.com/mesutakcan/superText-ActiveX-Control/zip/refs/heads/main",
  "branch": "main",
  "zip_size": 77154,
  "zip_sha256": "d49031d1d59b0c545efb7c14bf8eaba9917c9f16a776bba027263b29b940f5d3",
  "exe_in_zip": "superText-ActiveX-Control-main/Test.exe",
  "exe_size": 24576,
  "exe_sha256": "93fafa28b386084f3e829a9da1d2ec088e9dbde3bbb86b2c331bdb020333b492",
  "source_files": 10,
  "license_spdx": "GPL-3.0",
  "license_head": "                    GNU GENERAL PUBLIC LICENSE                        Version 3, 29 June 2007   Copyright (C) 2007 Free "
 }
}
```

## 探測未納入（明列）

- 下載探測共 115 包（`round28_d_work/dl/`、`dl_meta.json`、`probe.json`）：
  PSC MonthView/FlatScrollBar/中文 20 包全原始碼-only 未納入；
  PeterSwinkels 未用 repo 25 支多為 VB.NET（exe 無 VB6 runtime）未納入，
  VB6 模組-only 3 支（Elfproef/ieee754/QBFloat2Str，分母 0）未納入避免灌數；
  EduardoVB/TimoKunze/mesutakcan/OlimilO1402/wqweto 原始碼-only 者未納入；
  EduardoVB ScrollableContainer ScllCnt1.ocx 與既有 r9 樣本雜湊重複未納入；
  yereverluvinunclebert Steampunk 大包（123MB）探測後刪除未納入；
  GDIDtester64.exe 非 VB6、CCRSlider 已納入 ocx 本體。

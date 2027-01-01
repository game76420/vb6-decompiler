# 第三十三輪 A 線 diag：VB1–VB4-16 核心整合（vb16_decoder）

日期：2027-01-01。只在副本做，未改 `work/vb6_tool.py` 本體
（work 與 `round33_baseline/vb6_tool.py` SHA-256 同為
`ff63803e…d26de`，整合前後一致）。未打包。

## 產出

| 檔案 | 說明 |
|---|---|
| `reports/round33_a_work/vb6_tool.py` | 整合後副本，97,281 行（基線 96,398，+883），SHA-256 `e8700f05…a129` |
| `reports/round33_a_work/vb16_decoder.py` | 解碼核心模組，37,295 行，SHA-256 `d19f3a10…c9fa` |
| `reports/round33_a_work/vb16_decoder_LICENSE.txt` | MIT 授權全文（原專案 LICENSE） |
| `reports/round33_a_work/test_round33_a.py` | A 線測試 49 項（整合時移入 `tests/`） |
| `reports/round33_a_work/gui_vb1_designer.png` | Xvfb GUI 截圖（VB1 rodent designer/樹/狀態列） |
| `reports/round33_a.patch` | 相對 `round33_baseline/vb6_tool.py` 的 unified diff，1,087 行 |
| `reports/round33_a_diag.md` | 本檔 |

## 整合方式與取捨

**選定：同目錄模組隨包附帶 + importlib 延遲載入。**
`vb1_decoder.py`（v40，37,282 行）逐字複製為
`vb16_decoder.py`，僅加 13 行出處/授權註解（原檔 SHA-256
`df871c01…8391` 記在檔頭，diff 驗證除註解外零改動）；
授權 MIT（Copyright (c) 2026 game76420），全文隨附
`vb16_decoder_LICENSE.txt`。

取捨：
- 嵌入主檔：主檔 96,398 → 約 133,680 行，每次同步解碼器
  新版要重貼 3.7 萬行、patch 不可讀。否決。
- 同目錄模組：解碼器新版整檔覆蓋＋更新檔頭雜湊即可；
  主檔只留路由/轉換層（+883 行）。代價是**打包必須帶
  `vb16_decoder.py`（與 LICENSE）**，與既有 msvbvm60.dll
  同目錄附帶慣例一致；模組缺失時降級為只偵測版本明標，
  不崩潰、不假裝解析（測試 `decoder_missing_degraded`）。
- 載入搜尋序：`VB16_DECODER_PATH`（檔/目錄）→ 工具同目錄
  → cwd → sys.path。成功快取，同一程序只載一次；VB5/6
  路徑完全不載入解碼器，啟動成本不變。

## 路由與轉換

- `analyze_vb6(path, vb16_runtime=None)`：PE 解析失敗且 NE
  module reference 正式匯入 VBRUN100/200/300/VB40016 時
  路由 `analyze_vb16`（字串提及不算，沿用
  `detect_vb_ne_runtime`/`detect_vb4_16bit` 判定）；PE 表頭
  下匯入 VB40016 的異常情形同路徑。VB4-32/5/6/.NET 路徑
  未動（回歸樣本見下）。
- 轉換：解碼器 report → 既有 `VBForm`/`VBControl`/
  `VBObject`（表單 Caption/幾何 twips、控件類別/Caption/
  幾何/陣列 Index、事件綁定 → `event_handlers`、模組 →
  物件+方法名），偽 Basic 入新容器
  `VBAnalysis.pseudo_basic = {物件: {方法: [行]}}`，並鏡像
  `form.extra["pseudo_basic"]`（與 D 線呈現層假設相容）。
  原始 report 存 `vb16_report`，模組 meta（含推定旗標）
  存 `vb16_modules`，runtime 狀態/統計存 `vb16_runtime`，
  降級說明存 `vb16_degraded`。
- VB4-16 合併策略：先走既有 `analyze_vb4_16`
  （GUITable/designer/事件槽位），解碼器只補偽 Basic 容器
  與模組 meta，**不覆蓋既有 forms/objects/event_handlers
  計數**（pa16 維持 21 表單/399 控件/196 方法/196 事件，
  偽 Basic 方法 787）。VB4 表單模組偽 Basic 為單鍵整包，
  以 Sub/Function 表頭切分逐方法。
- GUI：樹/designer 直接吃 forms/controls（截圖驗證 VB1
  rodent：Forms(3)/Modules(1)/Procedures(58)、Form1 30
  控件、狀態列「VB1 16 位元（VBRUN100.DLL）」）；Code
  檢視 `get_bodies` 與 `get_procedure_code` 加 VB16 分支
  回偽 Basic；`gui_code_view_availability` VB1–3 偽 Basic
  可用、P-Code/Native 明標未支援；狀態列/compile label
  版本明示 VB1/VB2/VB3/VB4-16 + runtime 名。
- CLI：新增 `--vb16-runtime DLL`（自備 runtime，只靜態
  分析不執行）；`--dump` 報告加 VB16 區段（版本/runtime
  路徑/解碼器統計/降級明標/偽 Basic 方法數），品質分級
  有偽 Basic 本體者標 PSEUDO 不標 STUB。
- `--decompile`：VB1 → 解碼器匯出 `.vbp/.frm/.frx/.bas`
  （VB6 目標）；VB2/VB3 → 原版 `.MAK` + 文字 `.FRM/.FRX/
  .BAS`，另附 `.vbp` 骨架並在 README 明標為轉換骨架
  （該年代無 .vbp）；無標準模組時 `.bas` 缺失明標不假造
  （HANGEM 全表單模組即此例）；VB4-16 既有匯出不變，
  另加 `pseudo_basic.txt` + `vb16_decoder_export/` 子目錄
  完整匯出（.vbp/.frm/.frx/.bas），不覆蓋既有檔名。
  皆附 `pseudo_basic.txt`/`decompile_report.txt`/
  `README_還原說明.txt`。解碼器匯出失敗退回骨架匯出明標。

## runtime 降級（誠實明標）

runtime dll 為微軟專有，不隨包散布。搜尋序：
`--vb16-runtime` → `VB16_RUNTIME_DIR` → exe 同目錄 →
工具同目錄 → cwd（檔名不分大小寫）；配錯版由解碼器以
常駐名驗證、明示未使用。

- VB2/VB3 缺 runtime：表單/控件切分可用，token/P-Code
  層未支援解碼（程序/偽 Basic 未還原），`vb16_degraded`
  明標並提示放置方式，不冒充。
- VB1 缺 runtime：表單/程序切分可用，token 以內建表
  解碼、偽 Basic 覆蓋低（rodent 無 runtime 時 desync
  57/58 程序），明標 partial。
- VB4-16 無 runtime：解碼器內建表可解 p-code，程序名/
  簽名/member 名未解部分逐行 partial 明標。

## 真樣本驗證（只靜態分析，絕不執行）

| 樣本 | 版本/runtime | 表單 | 控件 | 物件 | 方法 | 事件 | 偽 Basic 方法 | 匯出 |
|---|---|---|---|---|---|---|---|---|
| rodent.exe `57b69379…`（解碼器 work_v3/orig） | VB1 + vbrun100.dll（同目錄） | 3 | 38 | 4 | 58 | 25 | 58 | .vbp/.frm/.frx/.bas 共 12 檔 |
| RATTLER.EXE（work_v3/samples） | VB1 無 runtime | 2 | 51 | 6 | 81 | 37 | 81（partial 明標） | 14 檔 |
| HANGEM.EXE `c9a97d6a…`（work_v6/samples/vb2） | VB2 + VBRUN200.DLL | 4 | 47 | 4 | 28 | 27 | 28 | .MAK+.vbp骨架/.FRM/.FRX 共 12 檔，.bas 缺明標 |
| HANGEM.EXE | VB2 無 runtime | 4 | 47 | 8（4 seg 模組+4 表單物件） | 0 | 0 | 0 | 16 檔，降級明標 |
| BOGLE.EXE `2cb566e8…`（work_v6/samples/vb3） | VB3 + VBRUN300.DLL | 13 | 132 | 14 | 62 | 50 | 62 | .MAK+.vbp骨架/.FRM/.FRX/.BAS 共 24 檔 |
| r32_boomjam_vb3.exe `0985dd27…`（samples/） | VB3 無 runtime | 1 | 0 | 2 | 0 | 0 | 0 | 9 檔，降級明標 |
| r31d_pa16.exe `24231db0…`（samples/） | VB4-16 無 runtime | 21 | 399 | 21 | 196 | 196 | 787 | 既有匯出+pseudo+子目錄共 67 檔 |
| Sovereign_Sovereign.exe `b9f70366…` | VB6 回歸 | 5 | 216 | 13 | 489 | 148 | 0 | 與基線同 |
| r30a_atomic.exe `44065146…` | VB4-32 回歸 | 1 | 21 | 2 | 8 | 8 | 0 | 與基線同 |

註：BOGLE 控件 132 為 control_records 展開數（含陣列
元素），解碼器 totals.controls_total=98 為名稱表計數，
兩口徑都在 `--dump` 統計行並列，不混算。VB2 無 runtime
物件 8 是 seg 模組與表單無法對應（module_matched=False）
的誠實呈現，不猜對應。

## 測試

- `test_round33_a.py`：**49/49 PASS（SKIP 0）**。涵蓋
  模組載入、VB1/2/3 真樣本計數/幾何/控件/標籤/狀態/
  可用性/程序碼/報告/匯出、VB2 缺 runtime 降級、VB3
  boomjam 降級、VB4-16 計數不退步+偽 Basic、VB4-32/VB6
  回歸、合成 NE（VB40016/VBRUN300/VBRUN100）不崩潰、
  模組缺失降級、CLI --help/--dump/--decompile。
  樣本/runtime 不存在時 SKIP 明示（本機全在，SKIP 0）。
- 既有測試對副本（`VB6_TOOL=round33_a_work/vb6_tool.py`）：
  test_round30_a 17 tests OK、test_round31_d 51/51、
  test_round32_b 55 PASS/0 FAIL、test_round32_d 15/15。
- GUI：Xvfb 實開 VB1 rodent designer 截圖
  `gui_vb1_designer.png`（樹/designer/Properties/狀態列
  正常；GUI 啟動至渲染約 40 秒，為主工具既有啟動成本）。

## 未解 / 明標

- VB2/VB3 程序名原名不在 exe 內：事件處理器為控件真名+
  事件推定名，其餘模組+序號推定（meta
  `method_names_inferred`），不宣稱真名還原。
- 控件類別 `class_guess` 推定處 `extra["class_inferred"]`
  明標；名稱佔位控件（ControlN/ModuleN/segN）明標推定。
- VB4-16 程序名/簽名/member 名、opcode 語意未解部分
  逐行 partial（解碼器口徑），compile label 保留
  「opcode 命名未解部分逐行 partial 明標」。
- 匯出不宣稱可在原版 IDE 直接編譯（IDE 實開未測）；
  VBX 自訂控件屬性/圖片 blob 完整度依解碼器
  `復原報告.md`/`export_stats.json`。
- Windows 真機 GUI、打包後單檔 exe 帶模組方式未測
  （打包不在本線；整合打包須帶 `vb16_decoder.py` +
  `vb16_decoder_LICENSE.txt`，或 PyInstaller 以
  `--add-data` 附帶並驗證同目錄載入）。
- 與 D 線呈現層整合注意：本線已填 `pseudo_basic` 容器與
  `form.extra["pseudo_basic"]`；`compile_mode_label`/
  `gui_status_text`/`gui_code_view_availability`/
  `decompile_to_source` 兩線都改，整合時需人工合併，
  本線版本字串保留舊測試子字串（VB40016、opcode 命名
  未解、VB4 16 位元）。

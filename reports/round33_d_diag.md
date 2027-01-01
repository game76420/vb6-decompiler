# 第三十三輪 D 線 diag：GUI/CLI 版本明示與匯出（呈現層）

副本 `reports/round33_d_work/vb6_tool.py`（96,883 行，基線 work/ 96,398 行）
產 `reports/round33_d.patch`（23 hunks，+526/−41，淨 +485 行；
SHA-256 `3f205cd7…17cb`）。未直接改 work/、未打包。
patch 已驗證可乾淨套用到基線且結果與副本逐位元相同。

## 與 A 線介面假設（整合時對齊）

- `VBAnalysis.vb_runtime` ∈ `VB1/VB2/VB3/VB4-16/VB4/VB5/VB6`
  （既有 `VB4` 語意 = 32 位元，呈現正規化為 `VB4-32`；
  亦容忍 `VB4-32/VBRUN300.DLL/MSVBVM60` 等別名，未知回未判定不猜）。
- 表單/控件/方法已填 `forms/objects`（`VBForm.controls/event_handlers`、
  `VBObject.method_names`）。
- 偽 Basic 本體容器（任一即可，`gui_pseudo_bodies` 彙集）：
  `form.extra|obj.extra|analysis` 之 dict
  `pseudo_basic|method_bodies|bodies`（`{方法:行}` 或 `{物件:{方法:行}}`），
  或 list `vb4_events|events|procs|pseudo_procs|legacy_procs|vb*_procs`
  （元素 dict：`name|method` + `lines|body|text`，可帶 `object|form` 歸屬）。
  A 線若採其他欄位名，整合時只需在 `gui_pseudo_bodies` 加鍵名。
- 本線不解析二進位、不改核心路由；VB1–3 目前基線仍只偵測
  （表單 0），呈現層以合成資料驗證，整合後以真樣本複驗。

## 新增呈現層函式（19 支，集中一區塊，gui_is_usercontrol_name 前）

`vb_version_key/label/line`、`vb_is_legacy`、`gui_window_title`、
`gui_summary_text`、`gui_tree_root_label`、
`gui_control_class_short/is_known`、`gui_designer_fallback_label`、
`gui_control_draw_plan`、`gui_tree_control_label`、
`gui_pseudo_bodies`、`gui_pseudo_basic_text`、
`format_export_manifest`、`decompile_legacy_to_source`
（+ 內部 `_gui_method_count/_gui_control_count/_pseudo_lines_of`）。

## 改動既有函式清單（供整合衝突檢查，皆呈現層）

| 函式 | 改動 |
|---|---|
| 模組 docstring | 標題改 VB1–6 |
| `compile_mode_label` | 加 VB1–3 分支與 `VB4-32` 別名；VB4/VB4-16 原字串不變 |
| `decompile_to_source` | 開頭加 VB1–3 分流至 `decompile_legacy_to_source`（其餘不動） |
| `format_report` | 加 `VB 版本:` 行；`Runtime:` 改名 `編譯模式:` |
| `export_analysis` | 回傳寫出檔案清單 `List[str]`（舊呼叫端忽略回傳相容） |
| `gui_code_view_availability` | 加 VB1–3：vb 可用、pcode/native 明標不支援 |
| `gui_status_text` | 七版皆明示版本標籤；VB5/6 附 Native/P-Code；就緒文案改 VB1–VB6 |
| `run_gui` 內部 | 初始標題/狀態列、開啟對話框/關於文案改 VB1–VB6 |
| `run_gui.load_file` | 摘要改 `gui_summary_text(a)`、載入後 `root.title(gui_window_title(a))` |
| `run_gui.populate_project_tree` | 根節點改 `gui_tree_root_label(a)`（`[VB3] 專案（表單/物件數）`） |
| `run_gui.populate_tree_children` | 控件節點改 `gui_tree_control_label(c)`（未知類別加「近似」） |
| `run_gui.draw_form_preview` | `kind=="other"` 新增 fallback 分支（見下） |
| `run_gui.show_object_code` | VB1–3 的 vb 檢視顯示偽 Basic（不走 VB5/6 PE 路徑） |
| `run_gui.on_decompile` | 完成訊息改版本+匯出清單 manifest |
| `main` | `--help` 說明 VB1–VB6；新增 `--vb-version`；CLI 表頭版本行；`--decompile/--export` 印 manifest |

未改：核心解析/路由、opcode、designer 已知類別繪製、VB4/VB5/VB6 匯出路徑。

## 任務逐項

1. GUI 版本明示：標題（`VB6 反編譯器（VB1–VB6）— [VB3] 專案`）、
   狀態列（版本標籤+表單/物件/方法/字串/匯入）、摘要分頁
   （`VB 版本:` 行+控件數）、專案樹根節點 `[版本]`、控件節點
   未知類別「近似」明標。七版（VB1/2/3/4-16/4-32/5/6）一致。
   designer fallback：`_ctrl_style` 表外類別（VB1–3 VBX 如
   Grid/Gauge/Graph/Outline/SpinButton/ThreeD、未知 OCX）舊版
   落入按鈕分支只畫 caption 易誤導；改虛線框+`名稱\n[類別 近似]`。
   已知類別鏡像表 `GUI_KNOWN_CONTROL_CLASSES` 與 `_ctrl_style`
   鍵同步，測試以源碼比對防漂移。
   Code 分頁：VB1–3 顯示偽 Basic（版本標頭+本體；本體未填
   只列事件/方法骨架並明標未還原，不假造敘述）。
2. CLI：`--help` 明示支援 VB1–VB6；新增 `--vb-version`
   查詢（只印版本行/編譯模式/專案/表單物件方法控件數，
   未判定回 1；與 `--dump/--decompile` 併用則版本行併入輸出）。
   選新增旗標而非只靠既有輸出的理由：腳本/AI 可低成本分版
   路由，不必解析整份 dump。`--dump` 報告與 CLI 表頭皆有
   版本行；`--decompile/--export` 輸出版本行+匯出檔案清單
   （共 N 檔+逐檔）。VB1–3 `--decompile` 走 legacy 匯出：
   `.frm`（設計+偽 Basic）/`.bas`/`decompile_report.txt`/
   `README_還原說明.txt`；README 明標 `.frm` 為現行呈現格式、
   不宣稱與原版 VB1–3 文字格式逐字相同。
3. 衝突最小化：如上表，只改呈現層；新增程式集中單一區塊。
4. 測試/截圖：見下。

## 驗證（計數誠實）

- `tests/test_round33_d.py`：**99 PASS / 0 FAIL**（合成
  VBAnalysis 七版呈現、designer fallback、偽 Basic 三種容器、
  legacy 匯出/manifest、CLI `--help/--vb-version/--dump/
  --decompile` 以真 VB3 樣本 `r32_boomjam_vb3.exe` 靜態分析）。
- 回歸：`tests/test_round32_d.py` 以本副本跑 **15/15 PASS**
  （VB3 偵測訊息不變）。其餘全套未跑，整合時跑。
- GUI 煙霧：Xvfb 以副本開 VB3 樣本截主畫面 1 張
  `~/workspace/your_files/vb6_decompiler_gui_round33_main_vb3.png`
  已親看：摘要版本行、樹根 `[VB3]`、狀態列 VB3 皆可見；
  表單/物件 0 為 A 線整合前現況，不冒充已解析。
  標題列在 Xvfb 無視窗裝飾未入圖，標題由單元測試覆蓋。
- `reports/round33_screenshots.py` 雛形：規劃 6 張
  （VB1/VB2/VB3 designer、VB3 Code 偽 Basic、樹 icon 特寫、
  VB3 主畫面），檔名 `vb6_decompiler_gui_round33_*.png` 放
  your_files/；VB1/VB2 樣本以環境變數/glob 尋找，缺席明標
  SKIP 不冒充。整合後（work/ + A 線樣本）正式跑滿至少 5 張。

## 未做/限制（明標）

- VB1/VB2 真樣本尚缺，designer fallback 以合成控件驗證，
  真 VBX 類別名以 A 線解析結果為準（未知者自動 fallback）。
- 偽 Basic 完整度依 A 線本體；本線只呈現與骨架明標。
- Windows 真機 GUI 未測（Xvfb 煙霧 1 張）。

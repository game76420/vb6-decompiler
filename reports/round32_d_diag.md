# 第三十二輪 D 線診斷：新真樣本 24 支（繁中 P-Code 仍未取得）＋VB3 NE 偵測修復

日期：2026-12-31。主程式本體 `work/vb6_tool.py` 未改；
修復只在副本 `reports/round32_d_work/vb6_tool.py`
（94,985 → 95,023 行，SHA-256
`c88f145f1706779981a67f073c7631f4f8a2a4c3ba54b10abac5c4d0b007f33f`），
patch `reports/round32_d.patch`（54 行，a/b 路徑 `-p1`，
SHA-256 `2fb30918e969fce104c16edd814d39019071749ff10a5f0e71e122fd68a44221`，
對基線副本實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行、不打包進交付；競品 repo
（vb6-pcode-opcode-db/bn-vb6/VBLens/VBReFormer 等）只見
搜尋結果、未下載未看核心。

## 結論

- 新真樣本 **24 支**（與既有 263 支/261 唯一雜湊無重複），
  清單/來源/雜湊見 `samples/SAMPLES_R32.md`，樣本
  `samples/r32_*`。附 GT 量化 14 支＋無 GT 靜態 10 支。
  探測規模：GitHub repo 搜尋 17 查詢、code search 16 查詢、
  候選 23 repo 下載探測、網路搜尋 4 查詢。
- 量化（R21 final full＋R25-M1，approx 不算 correct）：
  baseline **1617/47/0、den=1664、97.18%**；patched
  **1617/47/0、den=1664、97.18%**（逐支全等，VB3 修復
  不影響 GT 集）。fail 本來就 0，無 fail 可修。
- **繁中 P-Code 仍未取得**（查證見 SAMPLES_R32.md）。
  替代：簡中 Native GT 6 支（LangID 2052/vb6chs，明標
  非繁中，其中 5 支 den=0）、英文 P-Code 靜態 1 支
  （hablog server，NativeCodeStart=0、20 表單、>3MB
  不進分母）。
- **VB5 真樣本未取得**（候選全原始碼-only/非 VB；
  Calculadora 名 v5.0 實為 VB6 MSVBVM60，100% den=120）。

## 1. 新樣本組成

- OCX 附 GT 7（lvcabral/ActivePack 未收過的
  ActiveCbo/ActiveDate102/ActiveForm/ActiveLink/
  ActivePanel/ActiveStatus/ActiveText）：合計
  1425/39/0 den=1464，5 支 100%。
- OCX 無 GT 7（Rizky aUfo 系列）：靜態解析不崩潰，
  表單 2–4/控件 14–117。
- 簡中範例 6（CoolWind2D CHS）：voicefx 72/8/0 den=80；
  其餘 5 支 GT 表單無控件 den=0，明標不貢獻。
- VB4-32 1（boomjam97，無 GT，1 表單/0 控件，未知
  事件槽位 0x54 明標）、VB3 NE 1（見下）、P-Code 1。

## 2. 修復：VB1/2/3 NE 偵測（通用規則，非樣本專用）

- 根因：`analyze_vb6` PE 解析失敗分支只認 VB40016
  （VB4-16），VB3 NE 檔（module reference=VBRUN300）
  一律報「PE 解析失敗: 缺少 PE 簽名」，使用者無從得知
  是 VB3、也無法區分損壞檔。
- 證據：r32_boomjam_vb3.exe（6,406 B，NE，字串
  VBRUN300/TABLAJAM/Form1）與同 repo VB4-32 版
  boomjam97 對照；VBRUN100/200/300 為 VB1/2/3 公開
  runtime 名。
- 修法：新增 `detect_vb_ne_runtime`（與
  `detect_vb4_16bit` 同法，只認 NE module reference
  表、不認字串提及、表格損壞回空不猜）；PE 失敗分支
  偵測到時設 `vb_runtime=VB1/2/3` 並明標「只偵測，
  表單/控件/P-Code 解析未支援，不假裝還原」。
  只偵測不解析，誠實降級；VB1/VB2 無真樣本，映射
  依公開 runtime 名推定、測試只驗 VB3 真樣本＋負例。

## 3. approx 殘餘（未修，誠實列出）

- activedate102 字體 38：「有字體資料但無文字指令
  可驗」量測口徑保守計 approx，非解析錯誤，無證據
  可轉 correct，不灌分。
- voicefx 8、activetext 1 同類字體/候選項。

## 4. 未解

- 繁中 P-Code、VB5 真樣本仍未取得（多輪累計查證
  見 SAMPLES_R31/R32.md）；繁中 Native 已有 den=1265 GT。
- VB1/2/3 表單/P-Code 解析未支援（只偵測）；
  VB4 boomjam97 未知事件槽位 0x54 無 GT 不猜名。
- hablog 全量 analyze 逾 12 分鐘未完（多線並行搶
  CPU 下量測，單獨跑未測），只報 header 靜態；
  大型 P-Code 效能待主線評估。
- aUfo OCX 無 ctl GT，正確率未量化。

## Tests

- 新增 `tests/test_round32_d.py` 15 項（script-style，
  預設指 D 線副本，`VB6_TOOL` 可改指整合版）：VB3
  偵測/訊息/負例 7、VB4 boomjam97、簡中 LangID、
  hablog P-Code header、OCX header 3。實跑 **15/15 PASS**。
- 量化腳本 `reports/round32_d_work/quantify_r32.py`
  （沿用 R31 C 口徑 harness），baseline/patched JSON
  與 log 存 work 目錄；探測/安裝腳本
  `probe_r32.py`/`install_r32.py`、搜尋記錄
  `search_r32.json`、盤點 `inventory_r32.json`。

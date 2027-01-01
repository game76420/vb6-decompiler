# VB6 反編譯器第三十三輪整合報告：VB1–VB6 全版本

日期：2027-01-01。基線 `round33_baseline/vb6_tool.py`
96,398 行（第32輪）→ 整合版 `work/vb6_tool.py`
**100,210 行**，另隨包同目錄模組 `vb16_decoder.py`
37,295 行 + `vb16_decoder_LICENSE.txt`（MIT）。
只靜態分析樣本、絕不執行；推定逐項明標；計數誠實，
三套量化口徑分列不混算。

## 四線整合與人工合併

- A 線 VB1/2/3 路由整合（+883 行）：NE 正式匯入
  VBRUN100/200/300/VB40016 路由解碼器，轉換
  VBForm/VBControl/VBObject + pseudo_basic 容器；
  VB4-16 保留既有計數、解碼器只補偽 Basic。
  模組缺失/runtime 缺失降級明標不崩潰。
- B 線 VB4-16 opcode（+2,431 行）：DP tiling 解碼、
  逐 token 命名反組譯、stack 偽 Basic、結構化；
  6 支 token 命名 80,903/82,901 = 97.59%
  （證實 96.18%/推定 1.41%）、未知 2.41% 明標、
  敘述嚴口徑 2,462/3,465 = 71.05%、desync 0。
- C 線分版本口徑與基線：819 支盤點；VB1 主11支
  restored 79.33%、VB2 99.88%、VB3 100%（解碼器
  敘述口徑，無 GT）；VB4-16 29支 thunk 98.36%；
  VB4-32 99.04%/VB5 99.23%/VB6 96.53%（GUI GT
  raw 口徑）。詳見 round33_c_diag.md。
- D 線 GUI/CLI 呈現（+485 行）：七版版本明示、
  --vb-version、designer fallback 虛線近似框、
  legacy 匯出與 manifest。

人工合併（A+B+D 三 patch，衝突 4+2 處）：
compile_mode_label VB4-16 以 B 證據為準（命名已
補齊、未知明標，取代 A 線「命名未解」字串，A 測試
斷言同步更新註明證據）；gui_code_view VB4-16
pcode 改可用（B）、VB1–3 偽 Basic 可用（A/D 一致）；
gui_status_text 用 D 版 vb_version_label 七版明示；
decompile_to_source 有 vb16_report 走 A 解碼器
export_project（.MAK/.FRM/.BAS 等），無報告
（合成/降級）走 D legacy 匯出；main 同時保留
--vb-version（D）與 --vb16-runtime（A）。
整合後發現 draw_form_preview fallback 依賴
gui_control_draw_plan，抽取式舊測試 NameError
（round27_d/28_d 各 1 error），已改自足標籤
fallback 修復並重跑通過。

## 各版本程度

見 `round33_gap_matrix.md` 逐版矩陣。摘要：
VB1 部分（79.33% 主集、缺 runtime 覆蓋低明標）、
VB2/VB3 已有（99.88%/100% 主集、缺 runtime 降級）、
VB4-16 部分（命名 97.59%、真名/簽名/wrapper 未解）、
VB4-32 部分（GUI GT 99.04%）、VB5 已有（99.23%）、
VB6 已有（96.53%）。22 項競品矩陣維持
已有 12/部分 10/未做 0，不灌升格；付費版未實測，
不宣稱超越。

## 量化（before/full 同集合同口徑）

258 支 GUI 量化（before=round33_baseline 第32輪，
full=整合版，分片 6+6 實跑，round33_final.json）：
before 與 full 逐數全等、不退步、fail 0——
all244（258 支）correct 161,966 / approx 4,546 /
fail 0 / 分母 166,512 = 97.27%（conservative 口徑；
raw correct 161,336 = 96.89%）。首跑 full 曾
fail 12/分母 -110，根因 D designer fallback 誤套
VB5/6 未知 OCX（caption/fore_color 未套用），
限縮 fallback 至 VB1–3 後 full 重跑全等。
分版（full gui-split）：VB4-32 11支 raw 99.04%/
conservative 99.19%、VB5 19支 99.23%/99.33%、
VB6 228支 96.53%/96.95%，fail 全 0。

分版本表（C 線口徑彙整，分列不混算）：
VB1/2/3 解碼器敘述口徑、VB4-16 口徑見上；
VB4-32/5/6 GUI GT 口徑以本輪 full 258 支
gui-split 拆分（round33_quantify_versions.py）。

## 測試

全量 90 檔 **1,504 項、skipped 5、failures 0、
errors 0**（首跑 errors 2 同根因修復後重跑
round27_d/28_d/33_d 共 117 項全過；摘要
round33_tests_summary.txt）。新測試 A 49/49、
B 71/71、D 99/99。B 線指出的 6 條舊斷言
（test_round31_d 1 條、test_round32_b 5 條）已更新
並註明 R33 B 證據。Windows 真機 GUI 未測。

## 截圖

Xvfb 6 張（逐張親看，your_files/）：
designer_vb1（rodent Form1 30控件、fld 近似框、
[VB1] 樹根、狀態列 VB1 16 位元）、designer_vb2
（HANGEM Hangem1 47控件）、designer_vb3（BOGLE
FontChange）、code_pseudo_vb3（偽 Basic 本體+
推定明標）、tree_icons（[VB6] 樹 icon 特寫）、
main_vb3（摘要 VB 版本行）。檔名皆
vb6_decompiler_gui_round33_*.png。VB1/VB2 designer
選單標籤溢出表單框為既有繪製呈現，未在本輪改。

## 打包

`vb6_decompiler_round33.zip`（工具 vb6_tool.py +
vb16_decoder.py + LICENSE + 雙 dll msvbvm50/60 +
assets 原版 icon + tests + tools + 報告 +
readme_simple_draft.md/readme_shots）。
大小與 SHA-256 見交付訊息；解壓全新資料夾實測
--help、--vb-version（VB3 樣本）、VB1 --dump。

樣本不打包；原版 icon 在本地包 assets/、不上
GitHub（精簡 README 草稿已註明）；runtime dll
（vbrun100/200/300、vb40016）不隨包散布，
msvbvm50/60 雙 dll 隨包（既有慣例）。

## 未解

- VB1 全語料 parse_error 62；VB2/3 缺 runtime
  token 層未還原；VB1–3 程序名/控件類別推定明標；
  匯出 IDE 實開未測，不宣稱可直接編譯。
- VB4-16 未知 token 1,998 次/全域 176 種、推定
  語意 1,168 次、真名/歸屬/簽名 28 支、wrapper
  未列舉、assembly_mismatches 923、
  stack_residuals 607。
- 繁中 P-Code 樣本未取得；Windows 真機 GUI、
  PyInstaller 單檔帶模組未測。
- analyze VB4-16 全程序解碼較慢/記憶體較高
  （B 線明標，GUI 體感待真機）。

# VB6 反編譯器第三十五輪整合報告：缺 runtime 內建表＋VB4-16 Function wrapper＋官網宣稱對照＋新樣本

日期：2027-01-01。基線 `round35_baseline/vb6_tool.py`
101,890 行（第 34 輪，SHA-256 `d8e529ea…5016`）→
整合版 `work/vb6_tool.py` **102,953 行**（SHA-256
`f6700fc6…5a23c`，含整合補分類 +5 行，見下），另隨包
同目錄模組 `vb16_decoder.py` **39,109 行**（SHA-256
`0588ee02…66f1`）+ `vb16_decoder_LICENSE.txt`（MIT）。
只靜態分析樣本、絕不執行；推定逐項明標；計數誠實，
三套量化口徑分列不混算。付費版未買、未實測；競品
對照改以官網公開宣稱為基準（張書維裁決：「不用買
付費版，只要付費版說明有寫進去的就做到更好」），
「超過」僅指超過官網宣稱文字，不宣稱實測超越付費版。

## 四線整合與衝突處理

四線 patch 已整合至 `work/`（整合前 102,948 行）；
本收尾輪補跑量化、測試、截圖、報告與打包，並做一處
整合修復（見測試節）。四線重點：

- A 線 VB1/VB2/VB3 缺 runtime 內建 operand 長度表
  （3,202 token 入表）＋tabblob 語意解碼：全 524 支
  缺 runtime restored **0→94.93%**（781,675/823,416，
  解碼器敘述口徑、無 GT），與有 runtime 逐支 12 欄位
  全等、desync 0；分版 VB1 81.14%／VB2 99.87%／
  VB3 99.72%。tabblob 67 實例語意解碼（entries 37），
  Indent offset 推定、最大容量未解明標；SSList prop64
  variant 消 parse_error 6 例（1,464→1,458，計數口徑
  含 VB2/3，VB1 為 0）。表外 token 仍 desync/partial
  明標，不冒充完整 runtime 等價；指定配錯/不可解析
  runtime 不退回 embedded。
- B 線 VB4-16 Function wrapper 列舉：此前 1,135 支
  全是 Sub，新增 Function wrapper **495 支**（程序
  1,135→**1,630**）；簽名舊 28 支全解（剩新 wrapper
  4 支未解）；事件推定命名 +246（GT 482＋推定 246，
  未知 312→**66**/794）；call_far stub 0→2,016。
  合併分母 token 命名 131,066/131,220=**99.883%**、
  敘述嚴口徑 5,148/5,564=**92.52%**、未知 154 次、
  desync 0；舊語料子集命名 99.996%/敘述 94.95%
  逐項不變，合併率下降為分母擴大、非退步（明標）。
- C 線官網宣稱對照：22 項矩陣改宣稱原文/來源/實測/
  判定格式，**超過宣稱 8／達到宣稱 9／未達宣稱 5**
  （C 線 10 項子計超過 5/達到 2/未達 3）。API 原型
  1,113→**1,224 支**（DLL 38、結構 123、抽查 66/67，
  缺 wsprintfA varargs 不假造）；偵測簽名區段 80→88、
  字串 38→42（僅偵測不假解包）；VEX 密碼學 corpus
  13/13、CMPccXADD/PREFETCHIT 模擬、.NET IL xref
  28,654 邊。百分比宣稱 85%/75%/95% 無同口徑 GT，
  明標未達/無法核對，不灌分。
- D 線新真樣本 **19 支**（GT 8 支＋靜態 11 支，與既有
  299 支無重複；清單/雜湊見 `SAMPLES_R35.md`）；
  **繁中 P-Code 仍未取得**（查證見 SAMPLES_R35.md）。
  大/小表單 Client 尺寸（0x35 結構上限/下限放寬＋
  權威標記）與置中文字裁切修復，fail 1→0。

## 各版本程度

見 `round35_gap_matrix.md`（官網宣稱 22 項＋VB1–VB6
逐版矩陣）。摘要：VB1 部分（缺 runtime 已可解碼、
程序名推定、主集 79.33%）、VB2/VB3 已有（缺 runtime
embedded 明標）、VB4-16 部分（wrapper 已列舉、真名/
簽名剩 4/事件未知 66 未解）、VB4-32 部分、VB5/VB6
已有。Native/.NET 部分反編譯為啟發式，百分比宣稱
未達明標。

## 量化（分開報，fail 全 0）

口徑：R21 final full＋R25-M1，approx 不算 correct
（conservative）。本輪無量測口徑變更，
measureonly=before、drawonly=full（明標推導不另列）。

1. 既有 **258 支** GUI GT（before=第 34 輪整合版
   101,890 行、full=本輪整合版 102,948 行，皆分片 6
   實跑，`round35_final.json`；集合鍵 all244 為舊名，
   實際 258 支=all219+vb4new 6+r31cnew19 19+r32new
   14）：before 與 full **逐支逐數全等**——correct
   161,966 / approx 4,546 / fail **0** / 分母 166,512
   = **97.27%**。分版 gui-split 沿 R34（full 逐支全等
   故不變）：VB4-32 11 支 99.04% raw/99.19%
   conservative、VB5 19 支 99.23%/99.33%、VB6 228 支
   96.53%/96.95%，fail 全 0。D 線尺寸/裁切修復未改變
   既有 258 支分數（如實報）。
2. 新 **8 支 GT**（r35_*，整合版實跑
   `round35_new8_full.json`，與既有 258 支分開報不
   混算）：correct 26,030 / approx 149 / fail **0** /
   分母 26,179 = **99.43%**，與 D 線 patched 聚合
   全等（baseline 26,029/148/1）。分母含
   z_order_pairs 8,485/26,179（32%）明標；approx
   主因 font 136。r35_sbrowser .ctl 分母 0 明標。
3. VB1/2/3 解碼器敘述口徑（無 GT，A 線全 524 支）：
   缺 runtime 0→94.93% 且與有 runtime 逐支全等、
   desync 0（詳上）；主 31 支 VB1 79.33%/VB2 99.90%/
   VB3 100.00%。
4. VB4-16 口徑（無 GT，B 線 6 支）：合併命名
   99.883%、敘述嚴口徑 92.52%、未知 154 次、desync 0
   （詳上；舊子集不變）。

量化 full 實跑於整合補分類（+5 行 API 參數分類表）
之前（工具 SHA `c2466766…8588`，102,948 行）；該
修復只動 API 分類表、不參與 GUI 量測路徑，明標
（比照第 34 輪慣例）。

## 測試

全量 **98 檔 1,727 項、skipped 5、failures 0、
errors 0**（`round35_tests_summary.txt`）。
新測試 A 57/57、B 38/38、C 15/15、D 12/12 全過。
首跑 failures 6（5 檔），逐項處理（非放寬斷言）：
(1) test_round26_d/27_c/28_c/29_c API 計數過時斷言
更新為 R35 C 實測（原型 1,113→1,224、As Any
428→443），並發現新 API 15 處 As Any 參數未分類
破壞全分類不變量，整合補分類（結構對應 9：RECT×4/
GUID×3/VARIANT/FILETIME；不透明 6：MARGINS/
GdiplusStartupInput/Output/COMPOSITIONFORM/
MENUBARINFO/ULONGLONG 指標），維持 443=289+154；
(2) test_round32_d VB3 缺 runtime 舊「未支援」訊息
斷言更新為 embedded 明標（R35 A 行為）。該 5 檔
重跑全過，摘要為合併結果並註明。過時斷言
test_round32_b/33_a/33_b/34_b 先前已更新（199 項
全過，含於全量）。Windows 真機 GUI 未測。

## 截圖

Xvfb 6 張（逐張親看，your_files/，檔名
vb6_decompiler_gui_round35_*.png）：designer_vb1
（rodent Form1 30 控件、[VB1] 樹根、狀態列 VB1
16 位元 方法 58；選單標籤溢出表單框為既有繪製
呈現）、designer_vb4_16（nettimer FrmNetTimer
38 控件；表單左/下緣輕微裁切為既有 Fit 呈現）、
designer_cbm（新樣本 frmMain 177 控件、Client
18630x14505 與 GT 相符、Fit 59%）、dotnet
（Newtonsoft MethodDef 4,185、IL 反組譯）、
tree_icons（[VB6] Depot 專案樹 icon 特寫）、
main_cbm（摘要 VB6 Native、表單 10/控件 775/
方法 687）。

## 打包

`vb6_decompiler_round35.zip`（vb6_tool.py +
vb16_decoder.py + LICENSE + 雙 dll msvbvm50/60 +
assets 原版 icon + tests + tools + 四線 diag/官網
宣稱/矩陣/報告/量化 JSON + 精簡 README 草稿/
readme_shots + SAMPLES 清單）。大小與 SHA-256 見
交付訊息；解壓全新資料夾實測結果見交付訊息
（--help 與樣本 --dump）。

樣本不打包；原版 icon 只在本地包 assets/、不上
GitHub（README 草稿已註明）；VB1–VB4-16 runtime dll
不隨包散布（只內嵌 operand 長度數字），msvbvm50/60
雙 dll 隨包（既有慣例）。

## 未解

- 宣稱百分比 P-Code 85%/Native 75%/.NET 95% 無同
  口徑 GT 無法核對；AI Helper 真模型品質未量化；
  WinForms/WPF Style/Template BAML serializer 未解碼
  （解碼 11/僅偵測 2）。
- VB1 程序名/控件類別推定；embedded 表外 token 仍
  desync/partial；tabblob Indent 推定、最大容量未解；
  SSList prop64 真名未解；VB2/3 control_records
  parse_error 1,458 未歸零；匯出 IDE 實開未測，
  不宣稱可直接編譯。
- VB4-16 方法/成員/變數真名、未知 token 154 次
  （合併）、推定語意 426 次、事件槽位未知 66、
  簽名未解 4 支、wrapper 候選 2 支未驗證、
  assembly_mismatches 1,488、stack_residuals 343。
- 繁中 P-Code 樣本未取得；完整 ISA 子集（AVX-512
  全集/AMX/APX，VEX 密碼學僅解碼未模擬）；真編譯
  （混淆/API Declare）待 Windows 真機；無真樣本殼
  不假解包；shadow-stack 權限未模擬。
- Windows 真機 GUI 未測（Xvfb 截圖驗證）。

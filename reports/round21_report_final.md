# VB6 反編譯器第二十一輪最終報告

日期：2026-12-30。張書維指示：「繼續拉高解讀率，找更多樣本」
＋「繼續下一輪，哪些功能競品有我還沒做，幫我加入」。
主程式 `work/vb6_tool.py` 56,378 行（第二十輪 54,804 行），
SHA-256 `e9dd04279e09777b5731102a4ac47e2aca5810ec59834018352a9c9511b3f0fd`。
樣本 exe/dll/ocx 只靜態分析、絕不執行；競品只學公開功能清單，
不拆核心、不找破解版；原版 icon 只進本地包、不上 GitHub。

## 結論先行

- **解讀率：全 102 支 96.53% → 96.76%、fail 0；新 11 支
  97.98% → 98.01%、fail 0；全 113 支 96.61% → 96.83%。**
  增益 +272（102 支 +270、新樣本 +2），與 A 線預估 +270 全等。
- **競品差距 22 項矩陣完成**（已有 8、部分 11、未做 3）；
  本輪加入三項子集：Unpacker 第一期（殼偵測 20+、UPX NRV2B
  靜態解壓）、Obfuscator 偵測與還原輔助、.NET metadata
  基礎解析，皆有 CLI 真入口與測試，非假按鈕。
- 新真樣本 11 支（GT 9、無 GT 2），基線 97.98% fail 0；
  繁中 P-Code、FlatScrollBar、MonthView 新樣本仍未取得，明列未解。
- 全量測試 589 項：首跑 1 項舊斷言失敗（TabStrip 合成 blob
  未寫 +88 NumTabs），修正測試後該項重跑通過；5 skipped。
- decompile 回歸 117 支：116 支 exit 0（含 RC6 重跑 exit 0）；
  PhotoDemon 本輪被 OOM 殺（-9），單獨重跑結果見交付說明。

## 量化（四模式防灌水，保守口徑，approx 不算 correct）

| 集合 | before | measureonly | drawonly | full |
|---|---|---|---|---|
| 全 79 支 | 66,029/3,431/0（95.06%） | 同 before | 66,049/3,411/0（95.09%） | **66,049/3,411/0（95.09%）** |
| 全 89 支 | 82,504/3,649/0（95.76%） | 同 before | 82,567/3,586/0（95.84%） | **82,567/3,586/0（95.84%）** |
| r20 新 13 支 | 29,378/373/0（98.75%） | 29,536/215/0（99.28%） | 29,427/324/0（98.91%） | **29,585/166/0（99.44%）** |
| 全 102 支 | 111,882/4,022/0（96.53%） | 112,040/3,864/0（96.67%） | 111,994/3,910/0（96.63%） | **112,152/3,752/0（96.76%）** |
| r21 新 11 支 | 6,937/143/0（97.98%） | 同 before | 6,939/141/0（98.01%） | **6,939/141/0（98.01%）** |
| 全 113 支 | 118,819/4,165/0（96.61%） | — | — | **119,091/3,893/0（96.83%）** |

分母不變（102 支 115,904；新 11 支 7,080）。measureonly 增益
+158 全為 R21-M1 locale ComboBox 高度量測口徑（WinPick4，
量測端獨立重算）；drawonly +112 為解析/繪製實質進步
（menu_popup +42、Slider +47、ListView/TabStrip/DataGrid/
Adodc ceiling 逐實例 +23，口徑落實明標）；full = 兩者合計
+270，無重計。ceiling 轉正沿用第二十輪標準（實質內容依
解析值繪製、主題度量近似），不宣稱為解析器單獨進步。

## A 線：approx 殘餘轉正（+270）

- menu_popup 不可見根 +42：StealthBot 選單未鏈式解碼，
  根判定改 visible=False 且（depth==0 或 depth 缺席且
  parent 空），depth 明示 >0 不作根。
- Slider blob 定案 +47：MSComctlLib 46＋ComctlLib v5 1 例
  逐欄 GT 全等（Min/Max/Value/TickStyle/TickFrequency 等
  十欄），舊掃描啟發式證實誤報已移除；依 TickStyle 畫刻度。
- ListView flags 定案 +11：bits0-1 View、bits2-3 Arrange、
  bit15 FullRowSelect、bit16 GridLines 等 15 例逐欄全等，
  更正第十六輪 bit5/bit15 誤標；欄寬 HIMETRIC 真值。
- TabStrip +6：+48 定案 TabMinWidth（舊誤作頁籤高 66px
  已修正）、+88 NumTabs、bit0 MultiRow。
- DataGrid 空 Caption 欄位 +5、Adodc 空 Caption 槽 +1。
- locale ComboBox 高度路徑 R21-M1 +158（WinPick4）：
  ambient Style0/2 ComboBox 高全等 CJK 行高+120（300）
  18/18、MS 高 315 者 0 筆，門檻嚴於 Label 路徑；
  其餘 locale 殘餘無證據維持 approx，不放寬。

## B 線：新樣本 11 支

KeepInSync/Qa/KCalc/SAMS/ActiveTools/ActiveScroll.ocx/
ActiveCal.ocx/ActiveDate.ocx/AnalogClock（GT 9）＋繁中
MDB2SQL、VB5 FreeFTP（無 GT 2）。基線 97.98% fail 0，
本輪後 98.01%。KCalc 20 表單 100%、FreeFTP VB5 99.94%。
來源/雜湊見 `samples/SAMPLES_R21.md`，樣本不打包。
繁中 P-Code、FlatScrollBar、MonthView 新編譯樣本再查
仍未取得（管道與排除清單見 SAMPLES_R21.md）。

## C 線：OCX 未定位旗標

Slider 十欄、ListView View/GridLines/Arrange/LabelEdit/
Sorted/SortOrder/HideSelection/FullRowSelect/SortKey/
OLEDragMode、TabStrip TabMinWidth/MultiRow 已定位實作。
UpDown Orientation/Alignment、MSFlexGrid 欄寬證實未
持久化，維持 None 明標；MonthView ShowToday/
ShowWeekNumbers 順序、FlatScrollBar Orientation/Arrows、
ImageCombo Text/Locked 仍 candidate/未解，不計 correct。

## D 線：競品差距與本輪加入

22 項矩陣見 `reports/round21_d_gap_matrix.md`（廠商宣稱
與實測分開，付費版未實測不宣稱超越）：已有 8（表單/控件
反編譯、P-Code、語法著色、單檔匯出、MAP/IDA/HIEW、
Analytic VB5/6、AI Helper、VB5）、部分 11、未做 3
（Fast scheme、產生混淆器、WinForms/WPF BAML）。

本輪加入（CLI：`--gap-scan`、`--packer-scan`、
`--unpack-out`、`--overlay-out`、`--rebuild-pe-out`、
`--dotnet-info`、`--dotnet-json`、`--obfuscation-scan`、
`--rename-map-out`）：

1. **Unpacker 第一期**：20+ 殼簽名＋熵/結構指標分級偵測；
   UPX NRV2B 靜態解壓至映像（自產 UPX 4.2.2 加殼檔逐
   位元組驗證、filter 0x16 E8/E9 還原；真 VB 樣本副本
   加殼對照 .text 10,204/10,240 相同，差 36B 為 filter
   0x26 未還原明標）；overlay 取出、區段重建（不保證
   可執行）。NRV2D/2E/LZMA、其他殼解包 detection-only 明標。
2. **Obfuscator 偵測與還原輔助**：已知混淆器簽名、.NET
   名稱混淆評分、字串加密跡象、IL 密度指標（推定明標）、
   可讀佔位改名建議 JSON（非原始名稱還原）。競品是產生
   混淆保護軟體，產生器未做、待張書維拍板。
3. **.NET metadata 基礎解析**：CLR header、BSJB root、
   streams、#Strings/#US/#Blob、45 表計數、TypeDef/
   MethodDef/TypeRef/Assembly 名稱、IL 本體粗統計。
   IL 反組譯、C# 反編譯、WinForms/WPF 未做。

## 測試與回歸

- 全量 589 項（`reports/round21_tests_full.log`）：首跑
  1 fail（test_mask0b_tooltip，合成 blob 未寫 +88），
  測試修正後重跑通過；5 skipped。本輪新測試
  test_round21_a/c/d/final。
- decompile 回歸 117 支（106＋新 11）：116 支 exit 0；
  RC6 首跑 -9、重跑 exit 0（526 檔）；PhotoDemon -9
  （OOM，產出 151 檔後被殺），單獨重跑見交付說明，
  不宣稱本輪全過。
- 截圖 6 張逐張看過：專案樹原版 icon 特寫、主畫面
  KCalc、競品差距掃描 CLI、新樣本 ActiveTools designer、
  StealthBot 選單修復、Slider 特寫。

## 未解

- 繁中 P-Code、FlatScrollBar/MonthView 新樣本未取得。
- pd* owner-drawn class_appearance 靜態上限（拒絕 glyph
  灌分）；font 無文字 498、back/clipping 分母口徑提案
  待批准未變更。
- MonthView/FlatScrollBar/ImageCombo/TabStrip 部分旗標
  candidate；UpDown 六旗標、MSFlexGrid 欄寬未持久化。
- 競品排第二十二輪：UPX NRV2D/2E/LZMA 與可執行 PE
  重建、其他殼解包、.NET IL/C#/WinForms/WPF、Native
  Tracing、字串編輯寫回、雙方案/Fast 開關、產生混淆器
  待拍板；付費版未實測。
- Windows 真機 GUI、.dsr IDE 載入、IDA/HIEW 未真機驗證。

## 交付包

`vb6_decompiler_round21.zip`：工具＋msvbvm50/60.dll＋
assets 原版 icon＋tests＋tools＋本報告與各線 diag/patch；
樣本、Lite、VB6 本體不打包。大小與 SHA-256 見交付訊息。

# VB6 反編譯器第二十三輪最終報告

日期：2026-12-31。主程式 `work/vb6_tool.py` 60,058 行，
SHA-256 `d0d6d1fc88f70745f4b14e0b56ca5f5324051e9064c97832e85493baf31fbca1`
（量化檔記錄 60,059 行，為計數方式差異，雜湊相同）。
基線第二十二輪 57,545 行。樣本只靜態分析、絕不執行。

## 結論

本輪四線：A 解包擴充（NRV2E＋aPLib/AP32）、B .NET IL 反組譯＋
C# 偽碼子集、C 新樣本 13 支＋零控件表單修復、D PhotoDemon
OOM 修復。GUI 解讀率量化四模式全等（本輪無量測口徑變更，
修復屬分母外或非 GUI 項目，明標不灌分）：

| 集合 | before | measureonly | drawonly | full |
|---|---|---|---|---|
| 全 102 支 | 96.76% | 96.76% | 96.76% | **96.76%**（112,152/3,752/0） |
| r21 新 11 支 | 98.01% | 98.01% | 98.01% | **98.01%**（6,939/141/0） |
| r23 新 13 支 | 99.21% | 99.21% | 99.21% | **99.21%**（1,883/15/0） |
| 全 115 支 | 96.80% | 96.80% | 96.80% | **96.80%**（114,035/3,767/0） |
| 全 126 支 | 96.87% | 96.87% | 96.87% | **96.87%**（120,974/3,908/0） |

fail 全 0。量化明細 `reports/round23_final.json`。
approx 不算 correct（保守口徑，沿用第二十一輪）。

## A 線：解包擴充（NRV2E / aPLib）

- UPX NRV2E 靜態解壓完成，自動解包與 `--unpack-out` 均支援，
  狀態文案明示 NRV2E。真樣本驗證：`r20_tw_extracut.exe` 內嵌
  NRV2E 串流（method 8、filter 0x26）解壓 4,224,200 B，
  Adler-32 與表頭全等，逐位元組正確。
- NRV 寬度變體：method 2–10（NRV2B/2D/2E × 32/8/16-bit）
  全支援；8/16-bit 為合成驗證（明標），32-bit NRV2E 有真樣本。
- aPLib codec＋AP32 標頭路徑（雙 CRC32 驗證）完成，合成往返
  驗證；FSG/MEW/WinUpack/PECompact 本體無真樣本，僅在 AP32
  blob 驗證通過時自動解包並明標 stub 佈局未驗證，其餘維持
  detection-only 並逐殼明示原因。MPRESS/Petite/NSPack 僅偵測。
- 詳見 `reports/round23_a_diag.md`。

## B 線：.NET IL 反組譯＋C# 偽碼子集

- IL 反組譯：218 opcode、token/簽章解析、tiny/fat header、
  EH 子句、分支目標驗證；未知 opcode 誠實報錯不猜。
- C# 偽碼：直線堆疊式敘述還原（全程標推定），未還原逐項計數。
- 入口：CLI `--dotnet-il`/`--dotnet-csharp`/`--dotnet-method`/
  `--dotnet-max-methods`/`--dotnet-il-json`；GUI 第 10 分頁
  「.NET IL」（IL/C# 切換、方法篩選、懶載入、上限 100 方法）。
- 真樣本全量（NuGet 官方，靜態分析）：Newtonsoft.Json
  netstandard2.0＋net20、Serilog netstandard2.0，合計
  9,248 MethodDef、188,208 指令，未知 opcode／未解析 token／
  無效分支皆 0；C# 偽碼未還原 243/188,208＝0.129%。
- 詳見 `reports/round23_b_diag.md`。WinForms/WPF 未做。

## C 線：新樣本 13 支＋零控件表單修復

- 新真樣本 13 支全附原始碼 GT（來源/雜湊
  `samples/SAMPLES_R23.md`），基線即 99.21%、fail 0。
- 通用根因修復：零控件普通 Form 整表被丟棄（connect4
  InterfaceWindow 表單回收 0→1、幾何/旗標與 GT 全等）；
  StartUpPosition 被 Icon 位元流假陽性覆寫（0→2，GT 全等）。
  量化分母以控件項目計、零控件表單貢獻 0，故 % 不變，
  屬分母外正確性修復，不宣稱解讀率增益。
- 繁中 P-Code、FlatScrollBar/MonthView 新樣本仍未取得（未解）。
- 詳見 `reports/round23_c_diag.md`。

## D 線：PhotoDemon OOM 修復

- 根因：decompile 逐物件線性保留無界快取（約 +3.4MB/物件，
  298 檔時 RSS 1036MB 仍成長；第二十一輪四路並行於 151 檔
  OOM -9）。
- 修法：calibrate 不建表直接索引、共享快取、無界快取全有界化、
  全量重建改共享，輸出等價為原則。
- 驗證：PhotoDemon **exit 0 完成**（795 檔），峰值 RSS
  **242.3MB**（原 >1036MB 未完成）；修前 298 檔與修後逐位元組
  相同；kcalc/Othello 產出樹 diff 全等。
- 詳見 `reports/round23_d_diag.md`。

## 測試與回歸

- 全量測試 50 檔：discover 644 項＋script-style 16 項，
  合計 **660 項，failures 0、errors 0、skipped 5**
  （`reports/round23_tests_summary.txt`）。本輪新測試
  a/b/c/d 共 44 項全過。
- decompile 回歸抽驗（`reports/round23_regression.py`）：
  Kawai 四支（自動解 ASPack/UPX NRV2D）與新樣本代表、
  r21_kcalc，結果見 `reports/round23_regression_summary.txt`；
  PhotoDemon 完整 decompile 見 D 線（exit 0、峰值 242MB）。

## 未解 / 邊界（誠實明標）

- 繁中 P-Code、FlatScrollBar/MonthView 新編譯樣本未取得；
  相關旗標 candidate 維持，不計 correct。
- FSG/MEW/WinUpack/PECompact 本體、MPRESS/Petite/NSPack：
  無真樣本，detection-only（AP32 路徑除外）。
- .NET：C# 僅直線偽碼子集（無 if/while/try 結構化、
  async/iterator、lambda、enum 常數名）；WinForms/WPF/BAML
  未做；混淆組件未做反混淆。
- pd* owner-drawn class_appearance、font 無文字等 approx
  殘餘為靜態上限/口徑待拍板，不放寬灌分。
- 重建 PE 供靜態解析、不宣稱可執行；重定位表不重建。
- Windows 真機 GUI、付費版競品未實測，不宣稱超越付費版。
- 原版 icon 只進本地包、不上 GitHub（沿用既定邊界）。

## 交付

- `vb6_decompiler_round23.zip`：工具＋msvbvm50/60.dll＋
  assets 原版 icon＋tests＋tools＋報告（本報告與四線 diag、
  gap matrix、SAMPLES_R23）；樣本/Lite/VB6 本體不打包。
  大小與 SHA-256 見交付訊息；解壓全新資料夾實測通過。
- 截圖 5 張逐張看過：專案樹原版 icon 特寫（Depot）、
  .NET IL 分頁（Serilog）、Kawai2005 自動解 UPX designer、
  新樣本 designer（Depot）、主畫面（PictureViewer）。

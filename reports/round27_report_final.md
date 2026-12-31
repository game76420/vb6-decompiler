# VB6 反編譯器第二十七輪最終報告

日期：2026-12-31。張書維指示繼續下一輪（expression tree、
EVEX、C++ 例外、API 參數核對、更多樣本）。四線 patch
（A .NET、B EVEX/C++ EH、C API/真編譯路徑、D 新樣本）
整合至第二十六輪基線（80,705 行），整合後主程式
**84,983 行**，SHA-256
`e6ad916eb9b1cb0d1c4648e30455a87e432209988fcfd88d358912c612af5a85`，
`py_compile` 通過。樣本只靜態分析、絕不執行；競品只學
公開宣稱，付費版未實測，不宣稱超越。原版 icon 只進
本地包、不上 GitHub。

## 結論

- 全 169 支解讀率 **96.98%**（127,125/3,954/0）、fail 0；
  全 147 支 96.98% 不變；新 22 支 **97.91%**（610/13/0，
  den=623）。本輪改善在 .NET/EVEX/EH/API 深度與屬性
  解碼完整性，VB designer 量化分數不變，明標不灌分。
- 競品矩陣 **已有 10／部分 12／未做 0**（不變，本輪
  部分項補深，無一項誠實升「已有」），見
  `round27_gap_matrix.md`。
- 全量測試 66 檔 **921 項**：首跑 failures 2 皆
  test_round26_c 舊預期（EVEX 僅偵測/不模擬）與 B 線
  新功能衝突，依證據更新斷言後單檔重跑 22 項全過。
  最終 failures 0、errors 0、skipped 5（環境性，
  無 DISPLAY）。本輪新測試 46 項（A12+B15+C12+D7）。
  逐檔結果見 `round27_tests_summary.txt`。

## 量化四模式（approx 不算 correct）

本輪無量測口徑變更：measureonly=before、drawonly=full
（明標推導，非重跑；比照第26輪）；before 為同 SHA
快取列（round26 full 全 147 支＋新 22 支 baseline 實跑），
full 為整合工具全 169 支六分片實跑，逐支與 before
相同（overall/items 零差異）。量化檔 `round27_final.json`。

| 集合 | before | measureonly | drawonly | full |
|---|---|---|---|---|
| 全 147 支 | 96.98%（126,515/3,941/0） | =before（推導） | =full（推導） | **96.98%（fail 0）** |
| r27 新 22 支 | 97.91%（610/13/0） | =before（推導） | =full（推導） | **97.91%（fail 0）** |
| 全 169 支 | 96.98%（127,125/3,954/0） | =before（推導） | =full（推導） | **96.98%（fail 0）** |

新 22 支 den=0 四支（模組-only 2、空控件表單 2）不增
分母；approx 13 為 font 無文字指令 10＋OCX
class_appearance 3，皆靜態上限不硬湊轉正。

## 四線內容

- **A .NET 深度**：expression tree 還原（Expression 工廠
  呼叫鏈→C# lambda，complete/partial 分級，CLI
  `--dotnet-exprtree`；Newtonsoft netstandard2.0 工廠
  72、未處理 0、lambda 7 形式還原、完整 0/7 明標）、
  BAML PropertyCustom 解碼（MahApps 5,391/5,391，該
  樣本 4 種 serializer）、靜態資源鍵（270/270，
  x:Static 未解 57→0；資源本身區塊偏移推定明標）。
- **B EVEX/C++ EH**：EVEX P0–P3 解碼＋zmm/k 模擬子集
  （mask merge/zeroing、broadcast、FMA、permute 等；
  python 3.12 embed 31 支 PE 線性掃描 unknown 0.48%
  含資料誤判口徑、EVEX 支援 27/323 不作真函式覆蓋率）、
  C++ EH（x86 FuncInfo try/catch/型別、x64 .pdata
  handler 分類，CLI `--cpp-eh-info`；FuncInfo4 壓縮
  map 未還原、handler unknown 796 筆明標）。
- **C API/真編譯路徑**：API 原型 753 支參數逐支機器
  核對（Wine 標頭 742＋人工表 11，參數 2,056 個對位
  2,051，hard 修正後 0，修 MessageBoxW VB 名碰撞
  1 支，慣例差異 149 項逐項列明）；混淆器真編譯本機
  不可行（Linux 無 Wine）明標，交付編譯環境檢查
  （`--vb-compile-env-check`）、編譯前清單與 Windows
  一鍵診斷腳本產生器，待真機貼回報告裁決。
- **D 新樣本**：新真樣本 22 支（全附原始碼 GT、VB6
  Native，與既有全雜湊無重複，見 `SAMPLES_R27.md`）；
  named-bag VT_CY/VT_DATE 解碼、重複鍵不同型別保留、
  grid 欄位證據繪製（AdvanceGrid 佔位框→grid 表頭，
  量測口徑不變仍 approx）；既有語料影響掃描零行為變化。

## 截圖

`your_files/vb6_decompiler_gui_round27_*.png` 共 6 張：
專案樹原版 icon 特寫（Depot）、.NET 分頁 KeePass、
.NET 分頁 MahApps.Metro、Kawai2005 designer、
新樣本 r27_advgrid designer、主畫面摘要。逐張檢視
內容正確、不空白；.NET 兩張為預設 IL 檢視（子檢視
見下拉，標註已誠實標明）。

## 未解

- .NET：expression tree Try/Switch/Loop/Label/Goto/
  Dynamic 未還原、真樣本完整還原 0/7；PropertyCustom
  serializer 子集外未解碼、EnumConverter 成員名未解；
  系統資源本身區塊偏移推定未證實。
- Native：EVEX 子集外僅解欄位、rounding/SAE 未模擬、
  真 AVX-512 函式樣本未驗證；FuncInfo4 壓縮 map、
  x64 Handler3 無真樣本、handler unknown 796 筆。
- API 結構欄位/回呼簽章/有號語意未逐支核對；混淆器
  真編譯待 Windows 真機回報，未驗證不宣稱可編譯。
- 繁中 P-Code/FlatScrollBar/MonthView 樣本仍未取得
  （MonthView 僅原始碼 GT）；AdvanceGrid 欄寬單位
  未證實；named-bag VT_DECIMAL/陣列型別無樣本證據。
- Windows 真機 GUI、付費版未實測。

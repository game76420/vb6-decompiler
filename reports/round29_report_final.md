# VB6 反編譯器第二十九輪報告

日期：2026-12-31。張書維指示：「繼續下一輪」。
基線 `round29_baseline/vb6_tool.py` 88,814 行（第28輪整合版）；
整合後主程式 `work/vb6_tool.py` **90,252 行**，
SHA-256 `dbe8620875cfa5550e4c9d94bff8a057b16e9df6c805a831e82c9d794f394a24`。
樣本只靜態分析、絕不執行；計數誠實，approx 不算 correct。

## 結論

全 **219 支**解讀率 **97.06%**（137,266/4,150/3，den=141,419），
**fail 3 非 0**（D 線新樣本 UC 字體/前景繼承未修，明標，
不宣稱 fail 0）；新 31 支 **98.00%**（7,461/149/3）。
競品矩陣已有 10／部分 12／未做 0（不變，四線部分項補深，
無一項誠實升「已有」）。
全量測試 74 檔 1,005 項，skipped 5、failures 0、errors 0
（新測試 33 項；舊斷言 test_round28_a unhandled 1→0、
test_round28_c 計數 92/648/205/51→123/773/206/50 已同步更新）。

## 量化四模式（approx 不算 correct）

本輪無量測口徑變更，measureonly=before、drawonly=full
（明標推導）；full 全 219 支六分片實跑。
口徑注意：full 的 den 比 before 多 4，是 D 線零尺寸 UC
圖示框新增「UC」文字指令量測項（approx+4、correct+4 為
size 轉正），非量測口徑變更、非灌分。
`reports/round29_final.json`。

| 集合 | before | full |
|---|---|---|
| 全 188 支 | 97.01%（129,805/4,001/0） | **97.01%、fail 0** |
| r29 新 31 支 | 98.00%（7,457/145/7，den=7,609） | **98.00%（7,461/149/3，den=7,613）、fail 3** |
| 全 219 支 | 97.06%（137,262/4,146/7，den=141,415） | **97.06%（137,266/4,150/3，den=141,419）、fail 3** |

## 四線

- **A .NET expression tree RuntimeVariables/Dynamic**：
  RuntimeVariables 兩 overload 與 Dynamic/MakeDynamic
  （C# RuntimeBinder 九種 binder＋CSharpArgumentInfo）還原，
  形式為推定 pseudo-C# 明標；未知 binder/成員名/IsEvent
  計 partial。真樣本 5 支分母 0/0，不宣稱真樣本還原率；
  合成 fixture RuntimeVariables 完整 4/5、Dynamic 14/18、
  Binder 16/17。Newtonsoft 工廠 72、未處理 0 不變；
  DebugInfo/Increment 系仍 unhandled。
- **B C++/SEH handler unknown**：python embed 31 支 PE、
  同分母 1,557，unknown **780→0**（GS stub 經 ILT 跳轉 644、
  組語 SEH 推定 131、GS+SEH 全形 4、FuncInfo4 嚴格推定 1）；
  scope table 138→142、FuncInfo4 4→5。歸零僅限此語料，
  不宣稱一般 PE 全可分類；try/catch 真樣本仍 0/0。
- **C API 結構/泛型參數**：結構 92→**123 個**、欄位
  648→**773**，證據等級 A103（本地 Wine 標頭機器核對）/
  B16（公開 Wine 標頭/IDL 線上核對）/C4（Microsoft Learn），
  欄位核對相符 123/不符 0、VB/C 大小差異 0；第28輪 24 個
  「僅公開文件知識」全結案。256 個 As Any 結構對應
  205→206、泛型 51→50（12 參數有變體表共 56 項，其餘 38
  本質泛型明標）。SHQUERYRBINFO 對齊差根因更正（C 端
  pack 4 總長 20 與 VB 一致，差異清零）。
- **D 新樣本**：31 支全附 GT（VB6 Native 24＋P-Code 4＋
  VB5 3），98.00% fail 7→3。MonthView+DTPicker 新編譯
  樣本取得（r29_homefinance），顏色固定偏移 +144/+148
  修復舊 GUID 錨定誤讀；零尺寸 UC 圖示框修 fail 4
  （den+4 明標）；證據 kind 擴充（label/edit/check）。
  繁中 P-Code、FlatScrollBar 新編譯樣本仍未取得；
  UC 字體/前景繼承 fail 3 未修。

## 測試

全量 74 檔 1,005 項，skipped 5（環境性），failures 0、
errors 0、bad_files 0。新測試 test_round29_a/b/c/d 共
33 項全過；舊斷言更新：test_round28_a unhandled 1→0
（RuntimeVariables 已還原）、test_round28_c 計數與 CLI
字串同步 123/773/206/50。明細
`reports/round29_tests_summary.txt`。

## 截圖

6 張（Xvfb，逐張親自看過）：專案樹原版 icon 特寫
（Depot）、.NET KeePass、.NET MahApps.Metro、
Kawai2005 designer、新樣本 r29_homefinance designer
（frmDateChooser，MonthView 網格 approx 明標）、主畫面
摘要（r25_calendar）。存
`~/workspace/your_files/vb6_decompiler_gui_round29_*.png`。

## 未解

expression tree 真樣本 RuntimeVariables/Dynamic 分母 0
（僅合成驗證）、DebugInfo/Increment 未還原；handler
unknown 歸零僅限 python embed 語料、組語 SEH 等推定明標、
try/catch 真樣本 0；API B/C 級 20 支證據為公開頁面轉錄
核對、GetTokenInformation 未涵蓋類別、本質泛型 38 參數、
SHQUERYRBINFO 未真機驗證；繁中 P-Code/FlatScrollBar
樣本未取得、MonthView 位元槽位未分離、UC 字體繼承
fail 3；Windows 真機、付費版未實測，不宣稱超越。
GitHub 仍停第二十五輪，等張書維拍板。

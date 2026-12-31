# VB6 反編譯器第二十九輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round28_gap_matrix.md`（22 項：已有 10／部分 12／未做 0）。
本輪四線皆為部分項補深，沒有任何一項誠實升「已有」。

| # | 功能 | 第28輪 | 第29輪後 | 證據 |
|---|---|---|---|---|
| 5 | .NET 反組譯/反編譯 | 部分（Try/Switch/Loop） | 部分（RuntimeVariables/Dynamic） | RuntimeVariables 兩 overload＋Dynamic/MakeDynamic（九種 C# binder）還原，形式推定明標；真樣本 5 支分母 0/0 不宣稱還原率，合成 fixture RuntimeVariables 4/5、Dynamic 14/18、Binder 16/17 完整；DebugInfo/Increment 仍 unhandled |
| 10 | API 原型 | 部分（結構/回呼） | 部分（結構證據分級/泛型變體表） | 結構 92→123 個/欄位 648→773，證據 A103/B16/C4、欄位核對 123 相符/0 不符、大小差異 0；As Any 結構對應 206、泛型 50（變體表 12 參數/56 項、38 本質泛型明標）；SHQUERYRBINFO pack 4 更正清零（未真機驗證） |
| 16 | C++ EH | 部分（FuncInfo4 壓縮 map） | 部分（handler unknown 歸零） | python embed 31 支 PE 同分母 1,557，unknown 780→0（ILT→GS stub 644、組語 SEH 推定 131、GS+SEH 全形 4、FuncInfo4 嚴格推定 1）；歸零僅限此語料；try/catch 真樣本仍 0/0 |

其餘項不變。D 線新 31 支樣本 98.00%（fail 3 未修明標）、
MonthView 新編譯樣本與顏色固定偏移修復、零尺寸 UC
圖示框，不涉矩陣升格。

## 總計（第29輪後）

22 項：**已有 10／部分 12／未做 0**（與第28輪相同）。
「未做歸零」不等於追平付費版；部分項多為子集。
付費版未實測，不宣稱超越。

## 剩餘差距（下一輪候選）

- .NET：含 dynamic expression tree 的真樣本、
  DebugInfo/Increment 系、VB late binding binder。
- Native：其他編譯器/CRT handler 變體樣本、真
  try/catch 樣本、FuncInfo4 推定項驗證。
- API：B/C 級 20 支標頭納入本地集升 A、
  GetTokenInformation 未涵蓋類別、真機編譯驗證。
- 樣本：繁中 P-Code、FlatScrollBar 編譯樣本；
  UC 構成文字字體/前景繼承（fail 3）。

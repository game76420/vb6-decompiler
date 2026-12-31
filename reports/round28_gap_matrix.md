# VB6 反編譯器第二十八輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round27_gap_matrix.md`（22 項：已有 10／部分 12／未做 0）。
本輪四線皆為部分項補深，沒有任何一項誠實升「已有」。

| # | 功能 | 第27輪 | 第28輪後 | 證據 |
|---|---|---|---|---|
| 3/16 | Native 反組譯/Tracing | 部分（EVEX 子集） | 部分（EVEX 擴充+rounding） | 合成 corpus 207 條 mnemonic/sim_supported 22/14→207/207（子集口徑非真函式覆蓋率）；embedded rounding rn/rd/ru/rz 與 SAE 模擬；rsqrt14 等近似明標；真 AVX-512 函式樣本未驗證 |
| 5 | .NET 反組譯/反編譯 | 部分（expression tree） | 部分（Try/Switch/Loop） | Try/Switch/Loop/Label/Goto 還原實作；真樣本 5 支分母 0/0 不宣稱還原率，合成 fixture Try 5/6、Switch 2/4、Loop 1/2 完整；RuntimeVariables 仍 unhandled |
| 10 | API 原型 | 部分（參數核對） | 部分（結構/回呼） | 結構 92 個/欄位 648、回呼 17 型；256 個 As Any 全分類未分類 0；68 結構 Wine 標頭核對、24 僅公開文件；SHQUERYRBINFO 對齊差明標 |
| 16 | C++ EH | 部分（FuncInfo4 未還原） | 部分（FuncInfo4 壓縮 map） | 真樣本 4 筆 map 4/4；handler unknown 796→780；BBT/EHS 等推定明標 |

其餘項不變。D 線新 19 支樣本 98.28%、假 Max 通用修復，
不涉矩陣升格。

## 總計（第28輪後）

22 項：**已有 10／部分 12／未做 0**（與第27輪相同）。
「未做歸零」不等於追平付費版；部分項多為子集。
付費版未實測，不宣稱超越。

## 剩餘差距（下一輪候選）

- .NET：expression tree 真樣本、RuntimeVariables/Dynamic、
  PropertyCustom 其餘 serializer。
- Native：真 AVX-512 樣本、handler unknown 780、
  FuncInfo4 推定項驗證。
- API：24 結構標頭核對、泛型 51 參數結構、真機編譯驗證。
- 樣本：繁中 P-Code、FlatScrollBar、MonthView 編譯樣本。

# VB6 反編譯器第二十六輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round25_gap_matrix.md`（22 項：已有 10／部分 12／未做 0）。
本輪四線皆為部分項補深，沒有任何一項誠實升「已有」。

| # | 功能 | 第25輪 | 第26輪後 | 證據 |
|---|---|---|---|---|
| 3 | Native 反組譯 | 部分 | 部分（AVX/VEX 解碼+模擬） | VEX/YMM 模擬、AES、F16C；python312.dll 線性掃描未知 0.0754%（含資料誤判口徑）；EVEX 僅偵測 |
| 5 | .NET 反組譯/反編譯 | 部分 | 部分（delegate 型別推論） | 五真樣本 delegate 宣告還原全數、建立點型別 100%、相容性 mismatch 0；外部 Invoke unknown、expression tree 未做 |
| 6 | Universal unpacker | 部分 | 部分（PECompact/NSPack 加入） | PECompact 2.x LZMA（2 真樣本，.text/.data/.secret 逐位元組 0 diff，.rdata/.reloc metadata 差異揭露）、NSPack 2.3（1 真樣本）；其他 codec/版本 detection-only |
| 10 | API 原型 | 部分 | 部分（機器稽核） | Wine 標頭比對 742/753、修正 3 支真錯誤、剩 4 項慣例差異；參數型別未逐支人工核對 |
| 11 | Fast scheme | 部分 | 部分（量化） | decompile CPU 中位加速 1.12–1.15×（2 樣本）；wall-clock 噪聲不下結論、大樣本未測 |
| 12 | 混淆器 | 部分 | 部分（語法檢查） | VB 語法/結構檢查器（非真編譯明標）：真源 51 檔 13,146 項零誤報、混淆+還原驗證通過、差分判定 |
| 16 | Tracing | 部分 | 部分（AVX/SEH） | AVX/VEX 模擬、SEH 鏈/dispatch、TEB FS/GS、.pdata/unwind 解析；EVEX、C++ EH 語意未做 |
| 17 | Analytic | 已有（VB）/.NET 部分 | 部分補深（.NET 行為分類） | 八分類呼叫點證實：KeePass 證實呼叫點 984、P/Invoke 183；規則表子集、字串僅線索 |
| 20 | WinForms/WPF 還原 | 部分 | 部分（WPF known 名稱表） | MahApps known type/property/string/serializer 還原皆 100%、XAML 未解 known 行 61.1%→0%；PropertyCustom 緊湊值未解碼、靜態資源鍵 57 處未解 |

其餘項不變。

## 總計（第26輪後）

22 項：**已有 10／部分 12／未做 0**（與第25輪相同）。
「未做歸零」不等於追平付費版；部分項多為子集。
付費版未實測，不宣稱超越。

## 剩餘差距（下一輪候選）

- .NET：PropertyCustom 解碼、靜態資源鍵成員表、
  expression tree/匿名型別、async 例外語意。
- Native：EVEX 模擬、C++ EH、完整模擬引擎、
  其他編譯器 x64 樣本。
- 殼：PECompact 非 LZMA codec、NSPack 多 block/其他版本、
  Petite 1.2。
- 其他：API 參數逐支核對、Fast 大樣本、混淆器真編譯驗證、
  變數級改名/xref 圖、繁中 P-Code/FlatScrollBar/MonthView 樣本、
  Windows 真機、付費版黑箱對照。

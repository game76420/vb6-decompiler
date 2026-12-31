# VB6 反編譯器第二十七輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round26_gap_matrix.md`（22 項：已有 10／部分 12／未做 0）。
本輪四線皆為部分項補深，沒有任何一項誠實升「已有」。

| # | 功能 | 第26輪 | 第27輪後 | 證據 |
|---|---|---|---|---|
| 3 | Native 反組譯 | 部分（AVX/VEX） | 部分（EVEX 解碼+模擬子集） | EVEX P0–P3 欄位、zmm/k 模擬子集；python 3.12 embed 31 支 PE 線性掃描 unknown 0.48%（含資料誤判上限口徑）、EVEX 支援 27/323（多為誤判/專用路徑，不作真函式覆蓋率）；真 AVX-512 函式樣本未驗證 |
| 5 | .NET 反組譯/反編譯 | 部分（delegate 推論） | 部分（expression tree 還原） | Expression 工廠呼叫鏈還原 C# lambda、complete/partial 分級；Newtonsoft netstandard2.0 工廠 72、未處理 0、lambda 7 形式還原、完整 0/7（依賴 runtime 反射變數，明標）；Try/Switch/Loop 等未還原 |
| 10 | API 原型 | 部分（機器稽核） | 部分（參數逐支核對） | 753 支全核對（Wine 標頭 742＋人工表 11）、參數 2,056 個對位 2,051、hard 修正後 0、修 MessageBoxW VB 名碰撞 1 支；慣例差異 149 項逐項列明未改；結構欄位/回呼簽章未核 |
| 12 | 混淆器 | 部分（語法檢查） | 部分（真編譯驗證路徑） | 本機 Linux 無 Wine、真編譯不可行明標；新增編譯環境檢查、編譯前清單、Windows 一鍵診斷腳本產生器（使用者以自己 VB6.EXE /make 編譯貼回報告）；真編譯結果待真機回報，未驗證不宣稱可編譯 |
| 16 | Tracing | 部分（AVX/SEH） | 部分（EVEX/C++ EH） | EVEX 模擬子集＋k 指令；C++ EH x86 FuncInfo try/catch/型別、x64 .pdata handler 分類（EH4 部分解析、scope table）；FuncInfo4 壓縮 map 未還原、handler unknown 796 筆、x64 Handler3 無真樣本 |
| 20 | WinForms/WPF 還原 | 部分（known 名稱表） | 部分（PropertyCustom/靜態資源鍵） | MahApps PropertyCustom 解碼 5,391/5,391（該樣本 4 種 serializer）、靜態成員還原 270/270、x:Static 未解 57→0；serializer 子集外未解碼明標、系統資源本身區塊偏移推定 |

其餘項不變（含 #6 Universal unpacker、#11 Fast scheme、
#17 Analytic 本輪未動）。

## 總計（第27輪後）

22 項：**已有 10／部分 12／未做 0**（與第26輪相同）。
「未做歸零」不等於追平付費版；部分項多為子集。
付費版未實測，不宣稱超越。

## 剩餘差距（下一輪候選）

- .NET：expression tree Try/Switch/Loop、PropertyCustom
  其餘 serializer、async 例外語意、匿名型別。
- Native：EVEX 子集外/rounding、FuncInfo4 壓縮 map、
  handler 身分辨識、完整模擬引擎、其他編譯器 x64 樣本。
- 殼：PECompact 非 LZMA codec、NSPack 多 block/其他版本、
  Petite 1.2。
- 其他：混淆器真編譯真機回報、API 結構欄位/回呼簽章、
  Fast 大樣本、變數級改名/xref 圖、繁中 P-Code/
  FlatScrollBar/MonthView 樣本、Windows 真機、
  付費版黑箱對照。

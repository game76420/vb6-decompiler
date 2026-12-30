# VB6 反編譯器第二十五輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱（未實測付費版，
不宣稱超越）；我們欄為實測。基底矩陣 `round24_gap_matrix.md`
（22 項：已有 10／部分 12／未做 0），本輪四線更新如下。
部分項皆為子集，逐項誠實明標，不因功能加入就升「已有」。

| # | 功能 | 第24輪 | 第25輪後 | 證據 |
|---|---|---|---|---|
| 3 | Native 反組譯 | 部分（x64 基礎） | 部分（MMX/SSE 解碼加入） | 解碼器追蹤 66/F2/F3 前綴、mm/xmm operand、未知與未模擬分開標記；真 x64 python312.dll 線性掃描未知 0.08%（基線 2.84%，含資料誤判不作覆蓋率宣稱）；AVX/VEX/EVEX 僅解長度、AES 等僅解碼 |
| 4 | Native 部分反編譯 | 部分 | 部分（不變） | IR/CFG 偽碼；非完整模擬引擎 |
| 5 | .NET 反組譯/反編譯 | 部分（結構化 C#） | 部分（async/iterator/lambda/foreach 基礎） | 狀態機識別與 await/yield 偽碼還原（推定）：Newtonsoft netstandard2.0 await 改寫 258/258、yield 31/31，殘餘 goto 609 明標；lambda/closure 清單與建立點（MahApps 283 lambda、275 有建立點）；foreach 迴圈改寫（Newtonsoft 91 迴圈）；delegate 型別推論、expression tree、async_iterator 真樣本未做 |
| 6 | Universal unpacker | 部分（大幅擴充） | 部分（Petite 2.x/MPRESS PE32+ 加入） | 新增 Petite 2.x 自動解包（真樣本 .text/.data/.secret 逐位元組 0 diff、lbop golden 區對照揭露）、MPRESS PE32+ LZMAT 自動解包（串流消耗 exact、OEP 驗證）；PECompact/NSPack 靜態定位後維持 detection-only 並回明確中文錯誤（自訂 LZMA 變體/算術編碼未驗證）；Petite 1.2、MPRESS PE32+ LZMA 未驗證 |
| 13 | HEX Editor | 部分 | 部分（不變） | 副本修補/undo-redo；完整體驗未逐項驗證 |
| 16 | Tracing | 部分（Native 第一期） | 部分（MMX/FPU/SSE＋x64 模擬基礎） | MMX 整數向量全組、SSE/SSE2 基礎＋SSE3/SSSE3/SSE4.1 常用子集、FPU 超越函數補齊（double 近似明標）；x64 模擬（REX/r8–r15/RIP 相對、Win64 參數推定、外部全 stub），真 python.exe 入口 20,000 步未支援 0（step_limit 源於 stub 回傳推定）、python312.dll DllMain 41 步 returned；AVX/AES/SEH/gs:TEB 未模擬 |
| 17 | Analytic | 已有（VB）/.NET 部分 | 不變 | .NET 行為分類未做 |
| 19 | 搜尋/xref/改名 | 部分 | 部分（不變） | 變數級改名/xref 圖未做 |
| 20 | .NET WinForms/WPF 還原 | 部分（WinForms 基礎） | 部分（真樣本證實＋WPF/BAML 基礎） | KeePass 2.57 真 WinForms：53 表單、控件 1,387、屬性 8,033、事件 757 還原，列舉命名 42.2%→94.7%，WPF 誤判修正；MahApps.Metro 真 WPF：BAML 149 文件、記錄 189,638、元素 32,296、解析錯誤 0，XAML 輸出 61.1% 行含 KnownType#（known type 名稱未對照明標）、PropertyCustom 緊湊值未解碼 |
| 21 | .NET x64 Native 反組譯 | 部分（反組譯基礎） | 部分（真 x64 樣本驗證） | 見 #3/#16；真樣本僅 Python 官方 embed 一組，其他編譯器未測 |

其餘已有項（1/2/7/8/9/10/11/12/14/15/18/22 中第24輪已有者）
與部分項（10 API 原型、11 Fast、12 混淆器）不變：
API 原型 753 支未逐支核對、Fast 未證實加速、混淆器未驗證可編譯，
維持部分明標。

## 總計（第25輪後）

22 項：**已有 10／部分 12／未做 0**（與第24輪相同）。
本輪是部分項內補深（.NET async/lambda/WPF、兩殼解包、
MMX/SSE/x64 模擬、真 WinForms/WPF/x64 樣本），沒有任何
部分項達到可誠實升「已有」的完整度：async 還原為推定偽碼
且殘餘 goto、WPF known type 未對照、PECompact/NSPack
仍 detection-only、模擬 stub 值推定。付費版未實測，
不宣稱超越。

## 剩餘差距（下一輪候選）

- .NET：WPF known type/property 名稱表、PropertyCustom 解碼、
  delegate 型別推論、.NET Analytic、async 例外語意。
- Native：AVX/VEX 模擬、完整模擬引擎、SEH/gs:TEB、
  其他編譯器 x64 樣本。
- 殼：PECompact 自訂 LZMA 變體、NSPack block codec、
  Petite 1.2/OEP/匯入重建。
- 其他：API 原型逐支核對、Fast 加速證實、混淆器編譯驗證、
  變數級改名/xref 圖、繁中 P-Code/FlatScrollBar/MonthView 樣本。

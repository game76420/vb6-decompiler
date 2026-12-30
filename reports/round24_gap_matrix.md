# VB6 反編譯器第二十四輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱（未實測付費版，
不宣稱超越）；我們欄為實測。基底矩陣 `round21_d_gap_matrix.md`
（22 項：已有 8／部分 11／未做 3），本輪四線更新如下。

| # | 功能 | 第21輪 | 第24輪後 | 證據 |
|---|---|---|---|---|
| 3 | Native 反組譯 | 部分 | 部分（x64 基礎加入） | PE32+ 解析、REX/RIP 相對、r8–r15；MMX 專門還原未做，capstone 路徑未實測 |
| 4 | Native 部分反編譯 | 部分 | 部分（不變） | IR/CFG 偽碼；非完整模擬引擎 |
| 5 | .NET 反組譯/反編譯 | 部分（metadata） | 部分（結構化 C#） | CFG 支配/迴圈還原 if/while/do/for 近似/switch/try-catch-finally/using 近似；真樣本 9,248 方法完全結構化 92.7%、goto 殘餘較直線版 −90.2%；async/iterator/lambda 未做 |
| 6 | Universal unpacker | 部分（UPX NRV2B） | 部分（大幅擴充） | UPX NRV2B/2D/2E/LZMA、ASPack、aPLib/AP32、FSG 1.31/1.33/2.0、MEW 11 雙模式、MPRESS PE32 雙 codec 自動解包（真 packed 樣本逐位元組對照 golden，IAT 差異揭露）；PECompact/Petite/NSPack/MPRESS PE32+ 僅偵測明示原因 |
| 7 | 雙反編譯方案 | 部分 | 已有（開關） | `--decompile-scheme stack\|nostack`，真樣本行數差異可量測；GUI 下拉 |
| 8 | String References 還原與編輯 | 部分（無編輯） | 已有（副本寫回） | `--string-edit/--string-replace/--string-out`，拒覆寫原檔、等長/較短補零、較長報錯、回讀驗證；GUI 編輯列 |
| 10 | API 呼叫還原 | 部分 | 部分（原型庫 753 支） | 參數名/型別/回傳/Declare 套用、呼叫行尾註解、`--api-proto`；未逐支對 MSDN 核對明標 |
| 11 | Fast scheme | 未做 | 部分（開關已有） | `--fast` 跳過 6 類分析明列；小樣本未穩定加速、未宣稱加速證實 |
| 12 | Anti-decompilation/obfuscator | 未做（僅偵測） | 部分（產生器加入） | 原始碼名稱混淆+字串 XOR/Chr$ 加密、對照表+還原驗證；不保證可編譯（無 VB6 編譯器驗證） |
| 13 | HEX Editor | 部分 | 部分（不變） | 副本修補/undo-redo；完整體驗未逐項驗證 |
| 16 | Tracing | 部分（P-Code） | 部分（Native 第一期） | x86-32 子集模擬+FPU 子集、外部全 stub、斷點/逐步；真樣本 20 程序未支援 0（已執行口徑）；x64 不模擬、stub 值推定分支可能異於真跑 |
| 17 | Analytic | 已有（VB）/.NET 部分 | 不變 | .NET 行為分類未做 |
| 19 | 搜尋/xref/改名 | 部分 | 部分（不變） | 變數級改名/xref 圖未做 |
| 20 | .NET WinForms/WPF 還原 | 未做 | 部分（WinForms 基礎） | InitializeComponent 符號執行控件樹/屬性/事件/JSON，合成 fixture 驗證、無真 WinForms 樣本；WPF/BAML 僅偵測 |
| 21 | .NET x64 Native 反組譯 | 部分（表頭） | 部分（反組譯基礎） | 見 #3；真 x64 原生樣本未測（樣本庫唯一 PE32+ 為 .NET） |

其餘已有項（1/2/9/14/15/18/22）不變。

## 總計（第24輪後）

22 項：**已有 10／部分 12／未做 0**（第21輪 8/11/3）。
「未做歸零」不等於追平付費版：部分項多為子集
（.NET 結構化 92.7%、WinForms 無真樣本、Native Tracing 子集、
三殼僅偵測、Fast 未證實加速、混淆器未驗證可編譯），
付費版未實測，不宣稱超越。

## 剩餘差距（下一輪候選）

- .NET：async/iterator 狀態機、lambda、foreach 改寫、WPF/BAML 還原、
  WinForms 真樣本、.NET Analytic。
- Native：MMX 還原、完整模擬引擎、x64 模擬與真樣本。
- 殼：PECompact/Petite/NSPack 解包、MPRESS PE32+。
- 其他：API 原型逐支核對、Fast 加速證實、混淆器編譯驗證、
  變數級改名/xref 圖、繁中 P-Code 樣本。

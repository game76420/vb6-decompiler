# VB6 反編譯器第二十五輪最終報告

日期：2026-12-31。主程式 `work/vb6_tool.py` 75,119 行，
SHA-256 `a60b4b0e187980bf3c33cef1e864e63680b72ab5a95ad52d0508c019ad03943a`。
基線第二十四輪 69,051 行（`round24_baseline/`，
SHA-256 fe5fb9d4…8d75）。四線 patch 依序套用
（A .NET、B 殼、C Native/x64、D 新樣本），皆乾淨套用
僅行號 offset、無衝突 hunk、py_compile 通過；C 線提醒的
共用面（FPU mnemonic 真名、byte operand idx>=16、stub
64 位元遮罩）已檢查舊測試並更新斷言（見測試節）。
樣本只靜態分析、絕不執行；競品僅學公開宣稱，
付費版未實測，不宣稱超越。

## 結論

競品差距 22 項矩陣：**已有 10／部分 12／未做 0**
（與第24輪相同，詳 `round25_gap_matrix.md`）。
本輪為部分項內補深，沒有部分項誠實升「已有」：
async 還原為推定偽碼、WPF known type 未對照、
PECompact/NSPack 仍 detection-only、模擬 stub 值推定，
逐項明標。

GUI 解讀率量化四模式（量測：R21 final full + R25-M1
空 Caption 選單修正；before/measureonly/drawonly 推導
方式見 `round25_final_quantify.py`，full 全 139 支實跑；
approx 不算 correct）：

| 集合 | before | measureonly | drawonly | full |
|---|---|---|---|---|
| 全 126 支 | 96.87%（120,974/3,908/0） | 96.87% | 96.87% | **96.87%**（120,974/3,908/0，分母124,882） |
| r25 新 13 支 | 99.09%（1,744/15/1，分母1,760） | 99.09%（無翻轉） | 99.09%（1,738/15/1，分母1,754） | **99.14%**（1,739/15/0，分母1,754） |
| 全 139 支 | 96.90%（122,718/3,923/1，分母126,642） | 96.90% | 96.90%（122,712/3,923/1，分母126,636） | **96.90%**（122,713/3,923/0，分母126,636） |

分母變化明標：D 線修復無表單專案捏造表單，
r25_getenvinfo 分母 6→0（去除灌分），full 全 139 支
分母較 before 少 6。量化明細 `reports/round25_final.json`。

## A 線：.NET async/iterator/lambda/foreach/WPF-BAML

- async/iterator 狀態機識別與 await/yield 偽碼還原
  （推定）：Newtonsoft netstandard2.0 108 狀態機、
  await 改寫 258/258、yield 31/31，殘餘 goto 609 明標；
  CLI `--dotnet-async/--dotnet-async-json`。
- lambda/closure 清單、DisplayClass、ldftn 建立點、
  快取欄位：MahApps 283 lambda/275 有建立點；
  CLI `--dotnet-lambda/--dotnet-lambda-json`。
  delegate 型別推論未做明標。
- foreach 迴圈改寫（Newtonsoft 91、Serilog 16 迴圈，
  推定）；完全結構化率與基線相同明標。
- WPF/BAML 基礎解析：MahApps.Metro 2.4.10 真樣本
  BAML 149 文件、記錄 189,638、元素 32,296、
  解析錯誤 0；XAML 輸出 61.1% 行含 KnownType#
  （known type 名稱未對照誠實量化）、PropertyCustom
  緊湊值未解碼；CLI `--wpf/--wpf-json`。
- KeePass 2.57 真 WinForms 證實：53 表單、控件 1,387、
  屬性 8,033、事件 757；列舉命名 42.2%→94.7%；
  WinForms/WPF 互相誤判修正。
- GUI .NET 分頁新增三檢視（async/lambda/WPF），
  真機 GUI 未驗證明標。

## B 線：殼解包擴充

- Petite 2.x 自動解包（自訂 LZ77 位元流＋unfilter＋
  relocation delta）：2.4 fixture .text/.data/.secret
  逐位元組 0 diff，lbop golden 區對照差異揭露；
  OEP 未定位、匯入不重建、Petite 1.2 detection-only。
- MPRESS PE32+ LZMAT 自動解包：串流消耗 1,137/1,137
  exact、OEP RVA 驗證；PE32+ LZMA 變體 detection-only。
- PECompact/NSPack：stage loader/block 表靜態定位後，
  payload 變體未驗證，維持 detection-only 並回
  `{ok: False}` 明確中文錯誤（不再默默回 None），
  不做假解包。
- 重建 PE 供靜態解析、不宣稱可執行。

## C 線：Native MMX/FPU/SSE＋x64 模擬

- MMX 整數向量全組、SSE/SSE2 基礎＋SSE3/SSSE3/SSE4.1
  常用子集模擬；AES/PCLMULQDQ 等僅解碼、AVX/VEX/EVEX
  僅解長度，明標子集。
- FPU 補齊：真名解碼、超越函數（fptan/fsin 等，
  double 近似明標）、fcmov、fxam、fist 捨入修正、
  BCD、環境近似。
- x64 模擬基礎：REX/r8–r15/RIP 相對、Win64 參數推定、
  外部全 stub；CLI `--x64-trace`、GUI Tracing 新增
  「Native x64」模式（點擊自動化未做明標）。
- 真 x64 Python 3.12.10 embed：python312.dll 線性掃描
  未知 0.08%（基線 2.84%，含資料誤判不作覆蓋率宣稱）；
  python.exe 入口 20,000 步未支援 0（step_limit 源於
  stub 回傳推定）、DllMain 41 步 returned。

## D 線：新樣本 13 支＋捏造表單修復＋WMP/字體

- 新真樣本 13 支（全附原始碼 GT）：基線 99.09%
  （1,744/15/1），修復後見量化表。
- 無表單專案捏造表單修復（form_count=0 回 []、
  struct_sz 白名單、data_size 守衛）：去除 6 分母灌分。
- 空 Caption 頂層選單照實繪製；量測 R25-M1 整合採納
  （cap='' 且選單列含 '' 判 correct）。
- WindowsMediaPlayer OCX blob 解析（單實例明標，
  class_appearance 維持 approx）。
- 點陣字型免小字 hinting 收縮＋字體量測修正：
  字體 MAE full 4.210px（505 筆新語料口徑，
  不與 R16 3.336px 直接比，同語料四模式見 diag）。
- 繁中 P-Code、FlatScrollBar/MonthView 新樣本仍未取得。

## 測試

全量 810 項（58 檔；discover 794＋script-style 16），
failures 0、errors 0、skipped 5（test_round17_gui 4＋
test_round3_gui 1，環境性跳過明標）；本輪新測試 67 項
（A19/B14/C22/D12）全過，整合後以主程式重跑通過。
舊斷言更新 2 處並註明證據：test_round24_b fptan 已
模擬（改測 AES 未支援）、test_round23_a Petite 自動
解包與 PECompact/NSPack 明確中文錯誤。
decompile 回歸抽驗：Kawai2005（自動解 UPX NRV2D，
6 表單還原）、r25_calendar（7 表單）、r25_getenvinfo
（僅 CoreModule.bas，無捏造表單）皆 rc=0。

## 截圖

Xvfb 實拍 6 張分開交付於 `~/workspace/your_files/`，
逐張親自看過：專案樹原版 icon 特寫（Depot）、
.NET 分頁 KeePass 真 WinForms、.NET 分頁 MahApps
真 WPF、Kawai2005 designer（Form_Main）、主畫面
r25_calendar、Tracing 分頁（模式含 Native x64；
Native 樣本 P-Code 提示對話框照實入鏡明標）。
GUI 新檢視下拉未逐一點擊自動化、Windows 真機未測。

## 打包

`~/workspace/your_files/vb6_decompiler_round25.zip`
（含工具＋雙 dll msvbvm50/60＋assets 原版 icon＋
tests＋tools＋報告；樣本/Lite/VB6 本體不打包；
大小與 SHA-256 見交付回報，避免報告內自引用雜湊）。
解壓全新資料夾實測：`--help` rc=0、新 CLI
`--x64-trace`（python.exe 5 步）、`--packer-scan`
（Petite 2.x 自動解包說明）、`--dotnet-async`
（Serilog 5 狀態機）皆 rc=0。

## 未解

.NET：WPF known type/property 名稱表、PropertyCustom
解碼、delegate 型別推論、async 例外語意、.NET Analytic；
殼：PECompact 自訂 LZMA 變體、NSPack block codec、
Petite 1.2/OEP/匯入重建；Native：AVX/VEX 模擬、
SEH/gs:TEB、其他編譯器 x64 樣本；API 原型逐支核對、
Fast 加速證實、混淆器編譯驗證、變數級改名/xref 圖、
繁中 P-Code/FlatScrollBar/MonthView 樣本；
Windows 真機 GUI、付費版未實測，不宣稱超越付費版。

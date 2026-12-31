# VB6 反編譯器第二十六輪最終報告

日期：2026-12-31。張書維指示深度繼續（還差的深度）。
四線 patch（A .NET、B 殼、C AVX/SEH、D API/Fast/混淆/
新樣本）由整合者套用至第二十五輪基線（75,119 行），
衝突逐一處理（patch 路徑格式不一、舊測試預期更新），
整合後主程式 **80,705 行**，SHA-256
`0fca67ff1ee667ac7c61ce2a8e29877c870df53256ad95572ca411ac27688aaf`。
樣本只靜態分析、絕不執行；競品只學公開宣稱，付費版
未實測，不宣稱超越。原版 icon 只進本地包、不上 GitHub。

## 結論

- 全 147 支解讀率 **96.98%**（126,515/3,941/0）、fail 0；
  全 139 支 96.90% 不變；新 8 支 **99.53%**（3,802/18/0）。
- 競品矩陣 **已有 10／部分 12／未做 0**（不變，本輪
  部分項補深，無一項誠實升「已有」），見
  `round26_gap_matrix.md`。
- 全量測試 62 檔 **875 項**：首跑 3 項失敗皆舊預期
  （AES/VEX 未支援）與新功能衝突，更新預期後重跑通過；
  test_round26_b 樣本路徑修正後 14 項全過（原 skip 11）。
  最終 failures 0、errors 0、skipped 5（環境性）。
  本輪新測試 65 項（A12+B14+C22+D17）。

## 量化四模式（approx 不算 correct）

本輪無量測口徑變更：measureonly=before、drawonly=full
（明標推導）；before 為同 SHA 快取列（round25 full＋
新 8 支 baseline 實跑），full 為整合工具全 147 支
六分片實跑。量化檔 `round26_final.json`。

| 集合 | before | full |
|---|---|---|
| 全 139 支 | 96.90%（122,713/3,923/0） | **96.90%** |
| r26 新 8 支 | 99.42%（3,798/18/4） | **99.53%**（3,802/18/0） |
| 全 147 支 | 96.98%（126,511/3,941/4） | **96.98%（fail 0）** |

整合修正：新樣本 Attendance 4 項 Line position fail
根因是斜線端點順序不代表位置（量測取主指令起點），
修法為 designer 繪製 Line 時先畫不可見 bbox hit-box
（設計器選取範圍），fail 4→0，其餘逐支不變。

## 四線內容

- **A .NET 深度**：delegate 型別推論（五真樣本宣告還原
  全數、建立點型別 100%、相容性 mismatch 0，CLI
  `--dotnet-delegate`）、WPF known type/property 名稱表
  （MahApps 還原率皆 100%、XAML 未解 known 行
  61.1%→0%）、.NET Analytic 八分類（KeePass 證實
  呼叫點 984，CLI `--dotnet-analytic`）。
- **B 殼解包**：PECompact 2.x LZMA 與 NSPack 2.3
  自動解包（真樣本逐位元組對照，.rdata/.reloc
  metadata 差異揭露）；更正第二十五輪「自訂 LZMA
  變體」結論（標準 LZMA1＋stub 覆寫還原）。
- **C AVX/SEH**：VEX/YMM 模擬、AES、F16C、SEH 鏈/
  dispatch、TEB FS/GS、.pdata/unwind 解析（CLI
  `--seh-info`）；python312.dll 線性掃描未知 0.0754%
  （含資料誤判口徑）。C 線 diag 整合時補寫。
- **D API/Fast/混淆/新樣本**：API 原型 Wine 標頭機器
  稽核 742/753、修正 3 支真錯誤；Fast decompile CPU
  加速 1.12–1.15×（2 樣本，wall-clock 不下結論）；
  VB 語法檢查器（非真編譯明標，真源 13,146 項零誤報）；
  新 8 支樣本量化。

## 未解

- .NET：PropertyCustom 緊湊值未解碼、靜態資源鍵 57 處、
  外部 delegate Invoke unknown、expression tree 未做。
- 殼：PECompact 非 LZMA codec、NSPack 多 block/其他版本、
  Petite 1.2，detection-only。
- Native：EVEX 僅偵測、C++ EH 語意未還原、SEH handler
  不執行代碼。
- API 參數型別未逐支人工核對；Fast 大樣本/wall-clock
  未證實；混淆器非真編譯驗證；反編譯產出 If/Select
  交錯（AddressOMatic）既有品質問題未修。
- 繁中 P-Code/FlatScrollBar/MonthView 樣本仍未取得；
  pd* owner-drawn 靜態上限；Windows 真機、付費版未實測。

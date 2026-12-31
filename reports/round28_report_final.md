# VB6 反編譯器第二十八輪報告

日期：2026-12-31。張書維指示：「繼續下一輪」。
基線 `round28_baseline/vb6_tool.py` 84,983 行（第27輪整合版）；
整合後主程式 `work/vb6_tool.py` **88,814 行**，
SHA-256 `7774ad8e41abe71e6acee2be352e4575d3bda4673d8ccf44a9151eb719a1c654`。
樣本只靜態分析、絕不執行；計數誠實，approx 不算 correct。

## 結論

全 **188 支**解讀率 **97.01%**（129,805/4,001/0）、fail 0；
新 19 支 **98.28%**（2,680/47/0）。競品矩陣已有 10／部分 12／
未做 0（不變，四線部分項補深，無一項誠實升「已有」）。
全量測試 972 項（skipped 5；首跑 1 項舊斷言與新功能衝突，
修正後單檔重跑全過，最終 failures 0、errors 0；新測試 51 項）。

## 量化四模式（approx 不算 correct）

本輪無量測口徑變更，measureonly=before、drawonly=full
（明標推導）；full 全 188 支六分片實跑，逐支與 before 零差異。
`reports/round28_final.json`。

| 集合 | before | full |
|---|---|---|
| 全 169 支 | 96.98%（127,125/3,954/0） | **96.98%、fail 0** |
| r28 新 19 支 | 98.28%（2,680/47/0） | **98.28%、fail 0** |
| 全 188 支 | 97.01%（129,805/4,001/0） | **97.01%、fail 0** |

## 四線

- **A .NET expression tree**：Try/TryCatchFinally/TryFault/
  Catch（含 filter when）、Switch 四 overload+SwitchCase、
  Loop/Label/Goto/Break/Continue/Return 還原。真樣本 5 支
  Try/Switch/Loop 分母皆 0/0，不宣稱真樣本還原率；合成
  fixture Try 完整 5/6、Switch 2/4、Loop 1/2。Newtonsoft
  工廠 72、未處理 0 不變。RuntimeVariables 仍 unhandled。
- **B EVEX/FuncInfo4**：合成 corpus 207 條 mnemonic/
  sim_supported 22/14→207/207（子集口徑）；permute/expand/
  compress/conflict/rotate/cvt/range/reduce/VSIB gather-scatter/
  VAES/GFNI/VNNI/BF16 等；embedded rounding rn/rd/ru/rz 與
  SAE 模擬（rsqrt14 等近似明標）。FuncInfo4 真樣本 4 筆
  map 4/4；handler unknown 796→780。
- **C API 結構/回呼**：結構 92 個/欄位 648、回呼型別 17；
  256 個 As Any 參數全分類（未分類 0）；68 結構 Wine 標頭
  機器核對、24 僅公開文件知識；大小 91 相符、
  SHQUERYRBINFO 對齊差明標。CLI `--api-struct` 等。
- **D 新樣本**：19 支全附 GT（VB6 Native 18＋P-Code 1 德文），
  98.28% fail 0。通用修復：假 Max=22514 移除（三層守衛，
  .frm 不再寫假值）、named-bag evidence kind 繪製。
  繁中 P-Code/FlatScrollBar/MonthView 編譯樣本仍未取得。

## 測試

全量 70 檔 972 項，skipped 5（環境性），首跑 failures 1
（test_round27_b 舊斷言「b=1 rounding 未模擬」與本輪功能
衝突，依證據更新；LL=3 且 b=0 形式仍未標 sim_supported），
修正後該檔重跑 15/15 全過。明細
`reports/round28_tests_summary.txt`。

## 未解

expression tree 真樣本分母 0、RuntimeVariables/Dynamic；
EVEX 真 AVX-512 函式樣本未驗證、handler unknown 780、
FuncInfo4 推定項；API 24 結構未標頭核對、泛型 51 參數、
回呼未真機編譯；繁中 P-Code/FlatScrollBar/MonthView 樣本；
Windows 真機、付費版未實測，不宣稱超越。
GitHub 仍停第二十五輪，等張書維拍板。

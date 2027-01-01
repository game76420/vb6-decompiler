# VB6 反編譯器第三十一輪競品差距矩陣更新

日期：2026-12-31。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round30_gap_matrix.md`（22 項：已有 10／部分 12／未做 0）。
本輪 E 線逐項補深 12 項「部分」，誠實升「已有」僅
#13 HEX Editor 一項。

## 總計（第31輪後）

22 項：**已有 11／部分 11／未做 0**。

## 本輪補深（E 線，詳見 round31_e_diag.md）

| # | 項目 | 判定 | 卡點（維持部分者） |
|---|---|---|---|
| 3 | Native 反組譯 | 部分 | 完整 ISA 仍子集；SHA/MOVDIRI/ENQCMD 僅解碼未模擬 |
| 4 | Native 部分反編譯 | 部分 | jump-table 已偵測；非完整模擬引擎、型別推論啟發式 |
| 5 | .NET 反組譯/反編譯 | 部分 | expression tree 工廠全表、unhandled 歸零路徑；結構化 C# 殘餘 goto、async 推定 |
| 6 | Universal unpacker | 部分 | 自動 9 類／僅偵測 6 類；WinUpack 等無真樣本不假解包 |
| 10 | API 原型 | 部分 | 753 支/24 DLL、常見抽查 66/67；全 Win32 未覆蓋、真機編譯未驗 |
| 11 | Fast scheme | 部分 | 量測 harness 已備；小樣本加速未穩定證實 |
| 12 | 混淆器 | 部分 | 強度量化已備；真編譯待 Windows 真機診斷回報 |
| 13 | HEX Editor | **已有（升格）** | selection/copy/paste/fill/replace_all/群組 undo-redo；等長覆寫為設計邊界明標 |
| 16 | Tracing | 部分 | ADOX/ADCX/GF2P8 等模擬補齊；SHA/MOVDIRI/ENQCMD 未模擬 |
| 19 | 搜尋/xref/改名 | 部分 | 程序 xref/全文搜尋/變數改名已備；xref 為敘述文字引用推定 |
| 20 | WinForms/WPF 還原 | 部分 | BAML DoubleCollection 解碼（無真實例推定明標）；其餘 serializer 未全 |
| 21 | .NET x64 Native 反組譯 | 部分 | 解碼 corpus 28/28；其他編譯器 x64 真樣本未測 |

## VB4 支援（矩陣外）

| 面向 | 狀態 | 證據 |
|---|---|---|
| VB4-32 偵測/header/表單/designer | 已有 | GT 量化見 round31_report_final.md；事件還原 253/256（剩 Grid1 OCX 空 handler 1、milltime 版本差 2） |
| VB4-32 P-Code 反組譯 | 部分 | 有效 opcode 860 入表 860、已命名 856（證實 661／推定 195／未命名 4）；推定未逐支 GT 核對 |
| VB4-32 decompile 產出 | 部分 | .vbp/.frm（事件程序體）/.bas（模組骨架+未歸屬一般程序池明標）；程序歸屬/簽名無證據不假造 |
| VB4-32 OCX ProgID/屬性 | 部分 | GT 8 實例 ProgID/幾何/Extent 8/8；MSComm 多數屬性等未還原明標 |
| VB4-16（NE/VB40016） | 部分（本輪推進） | 6 支真樣本 72 表單/1,483 控件 designer 已解析（無 GT，只報結構）；P-Code 程序體/事件未支援明標 |

競品宣稱 VB4 16/32 皆支援者為廠商宣稱、未實測；
我們 32 位元已實測、16 位元部分，差距明標。
付費版未實測，不宣稱超越。

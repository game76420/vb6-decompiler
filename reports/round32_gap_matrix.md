# VB6 反編譯器第三十二輪競品差距矩陣更新

日期：2027-01-01。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round31_gap_matrix.md`（22 項：已有 11／部分 11／未做 0）。
本輪 C 線逐項補深 11 項「部分」，誠實升「已有」僅
#11 Fast scheme 一項。

## 總計（第32輪後）

22 項：**已有 12／部分 10／未做 0**。

## 本輪補深（C 線，詳見 round32_c_diag.md）

| # | 項目 | 判定 | 證據／卡點 |
|---|---|---|---|
| 3 | Native 反組譯 | 部分 | SHA/MOVDIRI/MOVDIR64B/ENQCMD(S) 解碼更正＋模擬；完整 ISA 仍子集 |
| 4 | Native 部分反編譯 | 部分 | jump-table 新增兩形（合成 3/3）；真樣本未掃到實例、型別推論啟發式 |
| 5 | .NET 反組譯/反編譯 | 部分 | gap audit 量化 goto 殘餘；async 推定、非 ILSpy 等級 |
| 6 | Universal unpacker | 部分 | 偵測簽名擴充＋audit；自動解包仍 9 類，無真樣本不假解包 |
| 10 | API 原型 | 部分 | 753→884 支／29 DLL，候選覆蓋 98.6%；全 Win32 未覆蓋、真機編譯未驗 |
| 11 | Fast scheme | **已有（升格）** | wbloggar 839 程序交替量測加速 1.55x、輸出比對量化；小樣本噪聲明標 |
| 12 | 混淆器 | 部分 | compile readiness 彙整；真編譯待 Windows 真機 |
| 16 | Tracing | 部分 | SHA 全 block vs hashlib 全等；ENQCMD 裝置成功路徑未模擬 |
| 19 | 搜尋/xref/改名 | 部分 | xref 證據分級＋跨檔改名碰撞拒絕；非 P-Code 呼叫指令證實 |
| 20 | WinForms/WPF 還原 | 部分 | .resx 解析＋BAML serializer 表；Style/Template 未解碼 |
| 21 | .NET x64 Native 反組譯 | 部分 | corpus 16/16 解碼＋模擬；其他編譯器 x64 未測 |

## VB4 支援（矩陣外）

| 面向 | 狀態 | 證據 |
|---|---|---|
| VB4-32 偵測/header/表單/designer | 已有 | GT 量化 99.56%；事件還原 253/256 |
| VB4-32 P-Code 反組譯 | 部分 | 有效 860、命名 856（證實 851／推定 5／未命名 4，A 線逐支核對） |
| VB4-32 decompile 產出 | 部分 | .vbp/.frm/.bas；程序歸屬/簽名無證據不假造 |
| VB4-16（NE/VB40016） | 部分 | 程序列舉 1,135、事件槽位推導命名 482/794、P-Code 無損清單；opcode 命名未解 |
| VB1/2/3 NE | 僅偵測 | VB3 真樣本證實偵測，VB1/VB2 推定明標；表單/P-Code 未支援 |

競品宣稱 VB4 16/32 皆支援者為廠商宣稱、未實測。
付費版未實測，不宣稱超越。

# VB6 反編譯器第三十二輪報告

日期：2027-01-01。張書維指示「繼續下一輪」。
基線第三十一輪 94,985 行、全 244 支 97.27% fail 0、
矩陣已有 11／部分 11／未做 0。

## 結論

**全 258 支解讀率 97.27%、fail 0；新 14 支 GT 97.18%；
矩陣已有 12／部分 10／未做 0（#11 Fast 升已有）。**
主程式 94,985 → **96,398 行**，全量 **1,285 項測試全過**
（skipped 5、新測試 90 項：A7+B55+C13+D15）。

## 量化四模式（approx 不算 correct）

無量測口徑變更，measureonly=before、drawonly=full 明標
推導；before/full 六分片各 258 列實跑，
`reports/round32_final.json`（集合鍵名 all244 為沿用舊名，
實際含 r32new14 共 258 支，明標）。

| 集合 | before | full |
|---|---|---|
| 原 244 支 | 97.27% | 97.27%（逐支全等） |
| r32 新 14 支 GT | 97.18%（1,617/47/0） | 97.18%（1,617/47/0） |
| 全 258 支 | 97.27%（161,966/4,546/0） | **97.27%（161,966/4,546/0）fail 0** |

本輪改善在 opcode 證據等級、VB4-16 結構、矩陣深度與
新樣本覆蓋，GUI 分數不變不灌分。approx 主因 pd*
owner-drawn 靜態上限與 activedate102 字體 38（無文字
指令可驗，口徑保守）。

## 四線

- **A VB4 opcode 核對**：推定 195 支逐支核對，**190 支
  升級證實、5 支維持推定**（證實 661→851／推定 5／
  未命名 4，名稱與運算元長度零更動）。方法：正規化
  handler 簽名＋鄰居負對照、helper 目標映射、GT 出現
  走訪（22 支樣本）、家族格位特徵。維持推定 5 支無
  直接證據不灌分。詳見 round32_a_diag.md。
- **B VB4-16 程序體/事件**：程序列舉 0→**1,135 支**、
  P-Code 462,160 bytes、表單鏈 72/72、類別鏈 31 條
  對名、事件槽位 794 中 **482 推導命名**（明標）、
  312 未知不猜名；decompile 產 .frm 事件註解＋一般
  程序池 .bas＋pcode_listing.txt 無損清單。16 位
  opcode 命名未解，不套 32 位表假造。詳見
  round32_b_diag.md。
- **C 矩陣補深**：11 項部分逐項補深，**#11 Fast 升
  已有**（wbloggar 加速 1.55x 量測證實）；SHA/
  MOVDIRI/ENQCMD 模擬與解碼更正（enqcmd F2/enqcmds
  F3 舊版互換）、API 原型 753→884 支、.NET gap
  audit、unpacker 簽名擴充、xref 分級、.resx 解析。
  其餘 10 項維持部分明標卡點。詳見 round32_c_diag.md
  與 round32_gap_matrix.md。整合補：新 API 的 As Any
  參數 68 支分類（結構 27＋泛型 41），全 324 支分類
  完整（233 結構／91 泛型）。
- **D 新樣本**：24 支新真樣本（OCX GT 7、OCX 無 GT 7、
  簡中 Native GT 6 明標非繁中、Calculadora、VB4-32、
  VB3 NE、英文 P-Code），GT 14 支 97.18% fail 0。
  **繁中 P-Code 仍未取得**（33 查詢查證明列
  samples/SAMPLES_R32.md），VB5 真樣本亦未取得。
  新增 VB1/2/3 NE 偵測（VB3 證實、VB1/VB2 推定明標，
  只偵測不假裝解析）。詳見 round32_d_diag.md。

## 測試與回歸

全量 87 檔 1,285 項（unittest 1,230＋script-style
test_round32_b 55），failures 0、errors 0、skipped 5。
首跑舊斷言衝突 5 檔（API 753→884、Any 256→324、
VB4 證實計數、SHA/ENQCMD sim）依證據更新後重跑全過。
量化分片首跑 12 路並行 OOM 3 片，改循序補跑完成。

## 交付

`vb6_decompiler_round32.zip`（工具＋雙 dll msvbvm50/60＋
assets 原版 icon＋tests＋tools＋報告＋精簡 README 草稿
與 readme_shots 截圖；樣本不打包、原版 icon 不上
GitHub）。大小與 SHA-256 見交付訊息，解壓全新資料夾
實測 --help 正常。截圖 6 張逐張看過（樹 icon、VB4
designer、VB4-16 主畫面、新樣本 OCX designer、.NET、
VB4 主畫面）。

## 未解

VB4 opcode 推定 5／未命名 4、VB4-16 opcode 命名與
未知事件槽位 312、一般程序歸屬、繁中 P-Code 與 VB5
真樣本、hablog 大型 P-Code 效能（analyze 逾 12 分鐘
未完）、矩陣 10 項部分卡點（完整 ISA、.NET goto
殘餘、universal unpacker、混淆器真編譯待真機等）、
Windows 真機 GUI、付費版未實測不宣稱超越。
GitHub 仍停第三十輪，精簡 README＋截圖已備，等拍板
更新。

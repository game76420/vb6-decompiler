# VB6 反編譯器第三十輪完成（VB4 32 位元支援＋fail 3 修復）

日期：2026-12-31。張書維指示「增加vb4支援」「先做32位」
「Fail3請解決」。樣本只靜態分析、絕不執行；計數誠實，
approx 不算 correct；競品只學公開宣稱，付費版未實測
不宣稱超越。VB4 16 位元（VB40016/NE）本輪不做、明標排後續。

## 結論

**全 225 支（原 219＋VB4 新 6 支 GT）解讀率 97.17%、fail 0；
VB4 新 6 支 99.56%；原 219 支 97.06%→97.07%、fail 3→0。**
主程式 90,252 → **92,814 行**（SHA-256
`6f26114d951aff58e12f0baef69e0eb550ed031ca9b17741d1a26d476d8087ca`），
全量 **1,078 項測試全過**（skipped 5 環境性、新測試 73 項；
test_round30_c 為 script-style 36/36 PASS；整合後舊斷言
更新 3 處並註明證據，P-Code 檢視已接通 B 線 opcode 表）。
矩陣原 22 項已有 10／部分
12／未做 0 不變，另 VB4-32 部分、VB4-16 僅偵測。

## 量化四模式（approx 不算 correct，保守口徑）

無量測口徑變更，measureonly=before、drawonly=full 明標推導；
before/full 六分片各 225 列實跑，`reports/round30_final.json`。

| 集合 | before | full |
|---|---|---|
| 全 219 支 | 97.06%（137,266/4,150/3） | **97.07%（137,269/4,150/0）** |
| VB4 新 6 支 | 0%（分母 0，表單 0） | **99.56%（6,333/28/0）** |
| 全 225 支 | 97.06%（137,266/4,150/3） | **97.17%（143,602/4,178/0）** |

fail 3 修復恰 +3 correct、分母不變（r29_wenote font+fore、
r29_colorcontrols font），其餘 217 支逐支全等、無退步。

## 四線

- **A VB4 結構**：真樣本 4 支（3 支 GT）。header 簽名
  `81 35 54 B6`、ProjectInfo、GUITable、表單袋、控件記錄鏈
  與 TLV 差異（Caption tag=0、幾何/TabIndex tag 依類別）定案；
  GT 控件命中 95/95、類別 95/95、幾何 74/74、Caption 嚴格
  62/64（2 筆 GT 側問題明標）；YahtC 無 GT 9 表單/284 控件。
- **B VB4 P-Code**：VB40032 分派表定位（1,034 項、有效 860、
  invalid 174、入表 859、0x1B2 未解不入表）；opcode 為 WORD
  index*2，與 VB5/6 編號空間完全不同；語意命名 326/860
  （推定明標），534 支 `VB4_XXXX` 未命名；140 程序/32,057
  指令走訪未知 0、截斷 0（基線 VB5 表未知率 18.3%）；
  decompile 敘述覆蓋 67.8–81.8%（正確率未 GT 核對明標）。
- **C 事件/designer/GUI**：GT 4 支 23 表單、控件配對 789/789、
  類別 789/789、幾何 721/721、Caption 265/268、父層 789/789、
  事件名還原 **249/256（97.3%）**（基線 0）；未還原 7 支明列。
  designer 預覽、摘要/狀態列明示 VB4 32 位元；decompile 產
  .vbp/.frm（VERSION 4.00＋事件骨架），.bas 未產出明標；
  16 位元明示未支援。VB5/VB6 回歸抽驗摘要逐字一致。
- **D fail 3 修復**：UC 構成控件字體/前景繼承通用規則
  （實例明示覆寫 intrinsic、ambient 繼承、巢狀 UC 明示保留、
  Style=2 設計期顯示名稱）；全 219 支 fail 3→0、無退步。

## 交付

`vb6_decompiler_round30.zip`（工具＋雙 dll msvbvm50/60＋
assets 原版 icon＋tests＋tools＋報告；樣本/Lite/VB6 本體/
VB40032.DLL 不打包，原版 icon 不上 GitHub）。解壓全新
資料夾實測 `--help` 正常。截圖 6 張逐張看過（樹 icon、
VB4 3DMAZE/EasyC/Atomic designer、YahtC 主畫面、
Kawai2005 VB5 回歸）。

## 未解

- VB4：534 支 opcode 未命名、0x1B2、decompile 正確率未 GT
  核對、事件未還原 7 支、OCX ProgID/屬性、.bas 模組物件、
  表單 Icon/Picture blob、aSubMain 非零/MDIForm/類別模組實例、
  16 位元真樣本（僅合成 NE 偵測）。
- 葉型 UC 下拉 Style=2 設計名稱未繪（維持 approx，非 fail）。
- 繁中 P-Code／FlatScrollBar 真樣本、Windows 真機 GUI、
  付費版未實測不宣稱超越。GitHub 仍停第二十五輪，
  第二十六至三十輪未更新，等張書維拍板。

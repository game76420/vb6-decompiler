# VB6 反編譯器第三十一輪完成（VB4 opcode/.bas/OCX、新樣本、VB4-16、矩陣補深）

日期：2026-12-31。樣本只靜態分析、絕不執行；計數誠實，
approx/candidate 不算 correct；競品只學公開宣稱，付費版
未實測不宣稱超越。repo 未動（GitHub 仍停第二十五輪，
等張書維拍板）。

## 結論

**全 244 支（原 219＋VB4 6 支 GT＋C 線新 19 支）解讀率
97.27%、fail 0；矩陣已有 11／部分 11／未做 0。**
主程式 92,814 → **94,985 行**（SHA-256
`75b0046d1585710e0a66ae6a76c3016b9893685ebb9935a43550b696ef49f1a8`），
全量 **1,195 項測試全過**（83 檔、skipped 5 環境性、
failures/errors 0；新測試 test_round31_a-e 共 117 項）。
五 patch 逐一套用：A/C/E 為 a/b 路徑（-p1）、B/D 為
`vb6_tool.py`（-p0）；D 線 4 hunk 與 B 線衝突
（dataclass 欄位、.vbp ExeName16、decompile VB4-16 分支、
README 尾段）已逐一手動合併，無 .rej 殘留。

## 量化四模式（approx 不算 correct，保守口徑）

無量測口徑變更，measureonly=before、drawonly=full 明標
推導；before（基線）/full（整合版）六分片各 244 列實跑，
`reports/round31_final.json`。

| 集合 | before | full |
|---|---|---|
| 全 219 支 | 97.07%（137,269/4,150/0） | **97.07%（137,269/4,150/0）** |
| VB4 6 支 GT | 99.56%（6,333/28/0） | **99.56%（6,338/28/0）** |
| C 線新 19 支 | 98.08%（16,732/325/3） | **98.12%（16,742/321/0）** |
| 全 244 支 | 97.27%（160,334/4,503/3） | **97.27%（160,349/4,499/0）** |

分母變化明標：全集 164,840 → 164,848（+8）。VB4 +5
（圖示控件設計尺寸還原後量測項增加）、C 線 +3
（planman Timer/Caption 修復 +4、sd Caption 清除 −2、
圖示尺寸 +1 等淨計）；correct +15、approx −4、fail 3→0。
VB4-16 無 GT 不入分母，只報結構（72 表單/1,483 控件）。

整合後發現並修復的跨線交互問題（量化/截圖抓到）：
VB4 CommonDialog extent 677 換算 26px 與圖示框 32px
慣例衝突（fail 7）→ 設計尺寸下限 480 twips，extent
原值不改；formal bag 圖示控件寬高 0 → 設計尺寸還原；
VB4-16 `a.pe=None` 使 GUI HexEditorCore 崩潰停在
「分析中」→ 改讀原檔 bytes。修後 full 量化全分片重跑。

## 五線

- **A VB4 opcode/事件**：有效 860 入表 860（0x1B2=Stop
  入表，size 推定）、已命名 321→**856**（證實 661／
  推定 195／未命名 4）、舊名更正 24；事件 249→**253/256**
  （剩 Grid1 OCX 空 handler 1、milltime 版本差 2）。
  註：round30 報告「326/860」經實算為 321，不沿用灌分。
- **B .bas/OCX**：OCX ProgID 前綴根因修正，GT 8 實例
  ProgID/幾何/Extent 8/8、家族屬性 Slider 15/15、Grid 7/7；
  .bas 模組描述子定位＋未歸屬一般程序池明標產出，
  事件程序體填入 .frm；.vbp Module/Object 行（推定明標）。
- **C 新樣本 30 支**：FlatScrollBar 新實例取得
  （MapEdit 2 實例）、繁中 P-Code 仍未取得（繁中 Native
  GT den=1,265、99.45%）；VB4 Timer/Caption/DLL header
  三修復，fail 3→0。
- **D VB4-16**：NE/header/GUITable/designer 串流解析，
  6 支真樣本 72 表單/1,483 控件/1,209 記錄（無 GT）；
  P-Code/事件未支援明標；偵測強化為 modref 含 VB40016。
- **E 矩陣補深**：12 項部分逐項補深，僅 #13 HEX Editor
  升已有；新 CLI `--gap-audit`/`--api-audit`/`--proc-xref`/
  `--code-search`。矩陣 **已有 11／部分 11／未做 0**
  （`reports/round31_gap_matrix.md`）。

## 舊測試斷言更新（皆註明證據）

- test_round30_b：入表 859→860、0x1B2=Stop（A 線）。
- test_round30_c：dswin 事件 108→112、siemu 56→60（A 線）；
  frm_stub_note/readme_honest 改 .bas 已產出期望（B/D 線）。
- test_round30_a：合成 NE 改 modref 表＋部分支援訊息（D 線）。
- test_round29_a：Increment unhandled 1→0、lambda 9/7→10/6（E 線）。
- test_round31_d 新增 HexEditorCore VB4-16 回歸檢查（51 項）。

## 交付

`vb6_decompiler_round31.zip`（工具＋雙 dll msvbvm50/60＋
assets 原版 icon＋tests＋tools＋報告＋README 草稿與
readme_shots；樣本/Lite/VB40032 不打包，原版 icon 不上
GitHub）。解壓全新資料夾實測 `--help` 與 VB4 樣本 dump。
精簡 README 草稿 `reports/readme_simple_draft.md`
（嵌 `readme_shots/*.png` 4 張，公開版不用原版 icon 特寫）。
截圖 6 張逐張看過：樹 icon（Depot）、VB4 designer
（3DMAZE）、VB4-16 主畫面（NetTimer）、FlatScrollBar
designer（MapEdit）、.NET IL（KeePass）、VB4 主畫面
（Atomic，顯示已命名 856/860）。

## 未解

- VB4 opcode 未命名 4 支、推定 195 支未逐支 GT 核對；
  一般程序歸屬/程序名/簽名、Global/Type/Declare 未還原；
  MSComm 多數屬性、ProgressBar 版本差等明標。
- VB4-16 P-Code 程序體/事件、模組方法、外部控件完整
  屬性未支援；無繁中 VB4-16 樣本。
- 繁中 P-Code 真樣本、FlatScrollBar Orientation/Arrows
  分離仍未定案；approx 4,499 殘餘未逐項攻。
- Windows 真機 GUI、付費版未實測不宣稱超越。
  GitHub 仍停第二十五輪，第二十六至三十一輪未更新，
  等張書維拍板；README 草稿未動 repo。

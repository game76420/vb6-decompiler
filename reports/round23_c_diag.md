# 第二十三輪 C 線診斷：新樣本 13 支＋零控件表單整表丟棄修復

日期：2026-12-30。主程式本體 `work/vb6_tool.py` 未改
（57,545 行，SHA-256 `20ea1431…ad38`）；修復只在副本
`reports/round23_c_work/vb6_tool.py`，patch
`reports/round23_c.patch`。樣本只靜態分析、絕不執行。
量化口徑沿用第二十一輪 final full（R20＋R21-M1/M2，
approx/candidate 不算 correct），腳本
`reports/round23_c_quantify.py`，新樣本與既有集合分開報。

## 新樣本與基線

新真樣本 13 支（全附原始碼 GT，來源/雜湊見
`samples/SAMPLES_R23.md`，探測檔 `samples/_dl_r23/`）：
depot/imexport/deelname/clientserver/menuexplorer/
registryeditor/windowscanner/htmldocex/desktopexplorer/
consoleshell/connect4/agenda/pictureviewer。
與既有頂層全雜湊比對無重複；皆 VB6、0x409、Native。

優先目標仍未取得（明列未解）：繁中 P-Code、FlatScrollBar
新編譯樣本、MonthView 新編譯樣本。本輪新查管道：
GitHub repo 搜尋 MonthView/FlatScrollBar/taiwan+vb6 皆 0；
DiscMaster `"Begin MSComCtl2.MonthView" ShowWeekNumbers`
8 命中（ADC 既有、Knoton Agenda 原始碼-only、VH 與
r19_vh 同源、Chip calendar 原始碼-only、benchmain
原始碼-only）；`"Begin MSComCtl2.FlatScrollBar" LargeChange`
6 命中皆原始碼-only/商業範例。細節見 SAMPLES_R23.md。

基線（現行工具）：**1,883 correct / 15 approx / 0 fail，
分母 1,898，99.21%**（`round23_c_quantify_baseline.json`）。
逐支：depot 1072/1/0、imexport 225/0/0、deelname 141/1/0、
clientserver 61/3/0、menuexplorer 27/2/0、registryeditor
33/1/0、windowscanner 93/1/0、htmldocex 22/2/0、
desktopexplorer 46/1/0、consoleshell 33/2/0、connect4
0/0/0（分母 0，見下）、agenda 14/1/0、pictureviewer
116/0/0。

approx 15 殘餘分類（不灌分）：font 有字體無文字 7
（口徑提案待批准、歷輪未變更）、MSFlexGrid
class_appearance 6、Winsock/CommonDialog 非視覺
class_appearance 合計經 classifier 轉正後殘 2
（clientserver 3、consoleshell 1 含 font 2）。
LijstObject UC 實例 4 筆經 classifier 轉正。

## 通用根因（fail 級，量化分母外）

### 1. 零控件 Form 整表被丟棄

r23_connect4 GT：InterfaceWindow 一表單、零子控件
（遊戲全靠 Form_MouseUp/KeyDown＋AutoRedraw 繪圖）。
基線解析 forms=[]，但 GUITable form_count=1、
`recover_forms_via_guitable` 屬性袋解析完整正確
（Client 45,330,4680x3195、BorderStyle 1、ScaleMode 3、
BackColor &HFF0000、AutoRedraw/KeyPreview True、
MaxButton False，逐欄與 GT 全等）。

根因在 `recover_forms_from_binary` 接受條件：GUITable
正式路徑結果須「至少一表單有控件」或 root_kind 為
UC/PP/UD/MDI/DataReport/DataEnvironment 才採用；
零控件普通 Form 落入啟發式備援，啟發式表單名過濾
（F/frm/Form 開頭）又救不回 InterfaceWindow，整表消失。
第九輪已修無子控件 UC/PP/UD，同類問題漏了普通 Form。

修法（通用、非樣本模板）：屬性袋解出 client 幾何
（width>0 且 height>0）即屬正式證據，零控件 Form
照樣採用；無控件且無幾何的骨架仍落啟發式（原意保留）。

### 2. StartUpPosition 被 Icon 位元流假陽性覆寫

同支 GT StartUpPosition=2。屬性袋 0x46 結構掃描
（最靠近 first_ctrl）先正確定案 2，後段 0x2A 弱掃描
範圍（pos+0x120）含 Icon FRX 位元流，命中假陽性
2A 00 覆寫為 0（notes 依序 startup=2 → startup=0）。

修法：0x46 強證據（結構掃描或旗標簇）定案後，
0x2A 弱掃描不再執行；無強證據時備援行為不變。

## 修復後量測

副本量化（`round23_c_quantify_patched.json`）：
**1,883/15/0、分母 1,898、99.21%，與基線全等**。
誠實揭露：量化分母以控件項目計，零控件表單貢獻
分母 0，故 % 不變、不宣稱解讀率增益；實質修復為
表單回收 0→1（connect4 static forms [] →
[InterfaceWindow(0)]）與 StartUpPosition 0→2（GT 全等），
屬分母外正確性修復。整合輪若要計入，須先拍板
表單層級分母口徑，不得事後灌分。

回歸抽查（基線 vs 副本 forms/控件數/startup）：
r21_tw_mdb2sql、tw_EasyCal、r23_agenda 全等；
r23_connect4 僅預期差異。全量回歸待整合輪。

## 測試草稿（實際跑過）

`reports/round23_c_work/test_round23_c_draft.py` 4 項：
零控件表單不丟棄、幾何/旗標與 GT 全等、startup 不被
覆寫、agenda 正常表單不受影響。
副本工具（VB6_TOOL 指定）：4/4 OK。
基線工具：1 failure＋2 errors（表單不存在），
紅/綠對照成立。整合時移至 `tests/test_round23_c.py`。

## 未解

- 繁中 P-Code、FlatScrollBar/MonthView 新編譯樣本未取得
  （管道與排除清單見 SAMPLES_R23.md）；相關旗標
  candidate 維持，不計 correct。
- font 無文字 7 筆、MSFlexGrid/Winsock/CommonDialog
  class_appearance 殘餘為靜態上限/口徑待拍板，不放寬。
- 表單層級分母（零控件表單計分方式）待整合輪拍板。
- Windows 真機 GUI 未驗證（本線只靜態解析）。

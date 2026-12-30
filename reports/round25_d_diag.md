# 第二十五輪 D 線診斷：新樣本 13 支＋無表單捏造修復＋WMP/字體

日期：2026-12-31。主程式本體 `work/vb6_tool.py` 未改
（69,051 行，SHA-256 `fe5fb9d4…8d75`，與
`round24_baseline/` 全等）；修復只在副本
`reports/round25_d_work/vb6_tool.py`（69,158 行，SHA-256
`361cb17a…e56b`），patch `reports/round25_d.patch`
（194 行，對基線副本 `patch -p1` 實測套用、cmp 全等、
py_compile 通過）。樣本只靜態分析、絕不執行。
量化口徑沿用第二十一輪 final full（R20＋R21-M1/M2，
approx/candidate 不算 correct），腳本
`reports/round25_d_quantify.py`，新樣本與既有集合分開報。

## 新樣本與基線

新真樣本 13 支（全附原始碼 GT，來源/雜湊/授權見
`samples/SAMPLES_R25.md`，探測檔 `samples/_dl_r25/`）：
calendar/detailfinder/directorytree/ezhengyin/getenvinfo/
listprocesses/motiondetector/scrollblink/scrolllistbox/
shortcutreader/skscroll/solarsystem/vb6ball。
與既有頂層全雜湊比對無重複；皆 VB6 Native，12 支
LangID 0x409、ezhengyin 0x804（簡中）。

優先目標仍未取得（明列未解）：繁中 P-Code、FlatScrollBar
新編譯樣本、MonthView 新編譯樣本。本輪新查管道：
GitHub repo 搜尋 `vb6 calendar` 7 筆、`vb6 scrollbar`
5 筆、`vb6 taiwan` 0 筆、`vb6 chinese` 4 筆、
PeterSwinkels 194 repo 清單探測 32 支；DiscMaster deep
四查詢（MonthView/FlatScrollBar/Charset=136）皆 timeout，
未取得結果、不宣稱查無。細節見 SAMPLES_R25.md。

基線（round24 工具）：**1,744 correct / 15 approx /
1 fail，分母 1,760，99.09%**
（`round25_d_quantify_baseline.json`）。逐支：
calendar 143/0/1、detailfinder 204/5/0、directorytree
0/0/0、ezhengyin 1275/10/0、getenvinfo 6/0/0（捏造
表單灌的分母，見下）、listprocesses 0/0/0、
motiondetector 40/0/0、scrollblink 10/0/0、
scrolllistbox 5/0/0、shortcutreader 0/0/0、skscroll
48/0/0、solarsystem 5/0/0、vb6ball 8/0/0。
（逐支為 conservative 口徑，含 classifier 轉正。）

approx 15 殘餘（不灌分）：font 有字體無文字 5
（detailfinder TextBox）、ezhengyin locale 宋体未轉正
9、WindowsMediaPlayer class_appearance 1；
CommonDialog/StatusBar/Adodc class_appearance 經
classifier 轉正（ceiling 條件成立）不在殘餘內。

## 通用根因修復（4 項，皆非樣本模板）

### 1. 無表單專案被捏造表單（fail 級，量化分母外＋灌分）

r25_getenvinfo GT：僅 CoreModule、Startup="Sub Main"、
無表單，VBHeader.form_count=0。基線解析出
forms=[CoreModule(CommandButton×1)]，量化因此多出
6 correct 分母（自洽灌分）。其餘 3 支模組-only
（directorytree/listprocesses/shortcutreader）基線
正確回 []，純屬運氣。

根因：`parse_gui_table` 在 form_count=0 時硬設
count=32 讀垃圾條目，條目驗證又放行第一筆任意
struct_sz、data_size=0 亦接受；getenvinfo 第 2 槽
垃圾（index=1、data_size=0）被當真表單袋解析。
全語料掃描（`round25_d_work/scan_gui_entries.py`）：
144 檔含 VBHeader、1,048 真條目 struct_sz 全 0x50、
data_size 全 >0x5E；form_count=0 共 9 檔，其中
getenvinfo 與 vbalMDITabs6.dll 有垃圾條目。

修法：form_count<=0 直接回 []（合法無表單專案，
GUITable 應為空）；條目 struct_sz 須在白名單
(0x50/0x48/0x4C/0x54) 否則停止（含第一筆）；
data_size 須 >0x5E 且 <= 檔案長度。修後掃描：
真條目仍 1,048、form_count=0 檔條目全 0。

### 2. 空 Caption 頂層選單被 fallback 成控件名

r25_calendar frmSystemTray GT：mnuSystemTray
Caption=""（系統匣 popup 根）、子項 Show/Hide/Exit。
鏈式解碼 menu_tree roots caption="" 正確，但繪製
`caption or name` 把選單列文字捏造成 "mnuSystemTray"，
量化 fail 1 筆。修法：caption 明示空字串照實畫
（選單列 ['']），caption 缺席（None）才用名稱。
修後選單列文字正確，但量測 harness
`round10_reconcile.py` 以 `cap and cap in texts`
真值判斷，空字串永遠 fail（detail 已變
「'' 不在選單列 ['']」）。此為量測口徑問題，列
R25-M1 提案（改 `cap in texts`）交整合輪拍板，
本線不改量測、不計入 correct；若採納，full 模式
+1 correct / -1 fail（1,739/15/0，99.15%）。

### 3. WindowsMediaPlayer OCX blob 解析（新類，單例）

ezhengyin WindowsMediaPlayer1（Visible=False）基線
ocx_family=unknown、佔位框。blob 172B：LB 表頭 12B
後 VARIANT 串流 23 值（vt 3/5/8/11）與 GT .frm
屬性序逐欄全等（URL=""/rate=1.0/balance=0/
currentPosition=0/defaultFrame=""/playCount=1/
autoStart=-1/currentMarker=0/invokeURLs=-1/
baseURL=""/volume=50/mute=0/uiMode="full"/
stretchToFit=0/windowlessVideo=0/enabled=-1/
enableContextMenu=-1/fullScreen=0/SAMI 三欄空/
captioningID=""/enableErrorDialogs=0），尾 8B
_cx/_cy=767/767 與 GT 全等。新增 `_r25_parse_wmp`
（vt 序守衛、不符回 None）、繪製類別表加
WindowsMediaPlayer 黑影片區 pic（approx）、
ocx_family="unknown" 時增補 family 可覆寫。
單實例明標，class_appearance 維持 approx 不轉正，
量化 % 不變。

### 4. 點陣字型免小字 hinting 收縮（字體度量）

字體語料先修量測：舊 harness
（`round14_c/quantify.py:font_gt_rows`）把檔內第一個
BeginProperty Font 當表單字型，表單無 Font 塊時誤用
控件字型（aimSignOn 無表單字型，繼承標籤被誤判
MS Sans 粗體，GT 寬 46px vs 粗體推算 54px）。
修正量測僅取表單層 Font 塊（首個子控件 Begin 之前），
無則 VB 預設。口徑變更明標，四模式見下；語料隨
樣本增加現 505 筆（R16 為 409 筆），MAE 絕對值
不可與 R16 的 3.336px 直接比，同語料內比四模式。

修正量測下 MS Sans Serif 8.25 非粗 n=68 bias
-2.06px、粗體 n=9 bias -5.16px，系統性推算過窄；
點陣字型（.fon）advance 為固定 strike 整數像素，
本無 TrueType hinting 收縮，舊版 3% 小字收縮誤套。
修法：`vb_font_metrics` 小字收縮豁免 bitmap family
（Tahoma 等 TrueType 不變）。

## 量化（四模式）

GUI 解讀率（r25new13，量測口徑本輪未變更，
measureonly=before、drawonly=full，量測 delta=0
明標；R25-M1 提案未計入）：

| 模式 | correct/approx/fail | 分母 | correct% |
|---|---|---|---|
| before（基線工具） | 1,744/15/1 | 1,760 | 99.09 |
| measureonly | 1,744/15/1 | 1,760 | 99.09 |
| drawonly（副本工具） | 1,738/15/1 | 1,754 | 99.09 |
| full | 1,738/15/1 | 1,754 | 99.09 |

誠實揭露：% 不變，實質修復為 getenvinfo 捏造表單
消除（分母 -6、correct -6，去除灌分）與選單列
文字照實（fail 轉量測口徑問題）。既有集合回歸：
r23new13 副本重跑 1,883/15/0、分母 1,898、99.21%
與基線全等（`round25_d_work/r23_regression_patched.json`）。
全 126 支未重跑（整合輪執行），不宣稱全體數字。

字體 MAE（505 筆 AutoSize Label，
`round25_d_work/font_quantify.py/.json`）：

| 模式 | MAE px | bias | ≤2px | 未標記過時 MAE（n） |
|---|---|---|---|---|
| before（舊量測+基線） | 4.424 | -0.917 | 72.5% | 1.930（479） |
| measureonly（新量測+基線） | 4.248 | -1.200 | 74.7% | 1.804（482） |
| drawonly（舊量測+副本） | 4.376 | -0.664 | 73.9% | 1.884（479） |
| full（新量測+副本） | **4.210** | -0.878 | 75.6% | **1.779（482）** |

子集（full）：MS Sans Serif 全體 MAE 2.984→2.788、
8.25 非粗 2.206→2.074（bias -2.059→+0.191）、
8.25 粗 5.156→4.044；Tahoma 8.25 非粗不變
2.361（含 1 筆長字串離群 -27px）；行高 MAE
0.453px 不變。語料含 _dl 重複 GT 檔（歷輪口徑，
明標不刪）。

OCX 內部外觀：R16 口徑 243/289（84.1%，10 支
84 實例）本線未重算該分母，不宣稱提升。新實例
ceiling 狀態：Adodc（skscroll，Caption 解析值）
correct、StatusBar（scrollblink，Panels 解析值）
correct、WindowsMediaPlayer approx（屬性已解析、
內部繪製近似）、CommonDialog approx。MonthView/
FlatScrollBar 無新實例，candidate 維持不計 correct。

## 測試

新增 `reports/round25_d_work/test_round25_d.py`
12 項：模組-only 不捏造表單×3、正常表單不受影響、
空 Caption 選單根、點陣字型免收縮/Tahoma 保留/
GT 寬對照、WMP 合成 blob 解析/vt 不符拒絕/
ceiling 維持 approx、WMP 真樣本。副本工具
（VB6_TOOL 指定）12/12 OK；基線工具 3 failures +
3 errors，紅/綠對照成立。整合時移至
`tests/test_round25_d.py`。
既有測試抽查（副本工具）：test_round23_c 4 OK、
test_round20_c 10 OK、test_round19_c 10 OK；
test_round21_c 100s timeout 未完成（明標）。

## 未解

- 繁中 P-Code、FlatScrollBar/MonthView 新編譯樣本
  未取得（DiscMaster timeout 未查證完成）；
  MonthView 旗標順序/Appearance/StartOfWeek、
  FlatScrollBar Orientation/Arrows 分離維持 candidate。
- R25-M1 量測提案：menu_bar 空 Caption 真值判斷
  （round10_reconcile `cap and cap in texts`），
  待整合輪拍板後重算，現 fail 1 筆明標。
- 字體量測修正（form_font 表單層）待整合輪同步
  round14_c harness 與歷史 MAE 口徑重述；Tahoma
  8.25 粗體 bias -4.89px（單樣本 wbloggar n=9）
  證據不足不調係數；Felix/Perpetua Titling 形狀
  誤差維持 approx。
- WMP 單實例，屬性序待第二樣本證實；內部外觀
  approx。OCX 84.1% 分母未重算。
- calendar GT 版本差（binary 多 frmHelp/frmLargeFonts）；
  全 126 支量化與全量測試待整合輪；Windows 真機
  GUI 未驗證（本線只靜態解析）。

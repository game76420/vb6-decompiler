# VB6 反編譯器第二十輪報告（整合打包）

日期：2026-12-30。張書維指示：「繼續拉高解讀率，找更多樣本」。
樣本 exe/dll/ocx 與 VB6 本體只靜態分析不執行；誠實計數，
approx 不算 correct，口徑變更與實質修正分開計，分母口徑
（font 無文字／back／clipping 移除分母）未拍板，本輪未變更。
本輪前整合線因系統 restart 中斷，本報告為接手查證後完成：
中斷時 work/vb6_tool.py 54,804 行（SHA-256
285d6e1bd11471ed27db88a05eb3550551b365995b9eb62e06ef7c5cd9322506）
經查證完整套用（見下），量化四模式與全量測試已產出，
接手線補完 decompile 回歸、截圖、報告與打包。

查證方法：round19_baseline/vb6_tool.py（54,425 行，SHA-256
5c8247622c1f158b9e1fbf3781b6be29e7b150eedc9fa3f29e794e582595b9f6）
依序套用 reports/round20_a.patch（淨 +189 行）與
reports/round20_c.patch（淨 +131 行，路徑 a/vb6_tool.py，
於 work/ 目錄套用），得 54,745 行；與 work/vb6_tool.py
diff 為 +76/−17（淨 +59 行），逐行即 B 線 fail 繪製修復
（SSTab extent 裁切、選單頂層葉、ImageList 首圖、bevel
零尺寸夾取），無重套、無遺漏。基線→最終淨 +379 行
（+480/−101）。舊斷言更新亦查證：test_round19_a 的
ExtraCPU 改 proven 並註明 R20-M1、test_round19_c 的
Animation 改驗 autoplay=True/center=False。

## 結論先行

- **全 79 支 correct% 94.96% → 95.06%、fail 0**
  （65,961/3,499/0 → 66,029/3,431/0，分母不變 69,460）。
  增量 +68：locale 明示高度交叉 +6（ExtraCPU，量測認證據）、
  ceiling 逐實例依值驗證 +62（A 線已探查 59＋abhoym
  Adodc 3；abhoym DataGrid 3 未轉）。ceiling 轉正屬
  「依值繪製與 intrinsic 同標準」口徑落實，明標非解析
  進步，整批口徑仍待張書維確認（A 線 §4）。
- **第十九輪新 10 支 98.63% → 98.69%、fail 0**
  （16,464/229/0 → 16,475/218/0，分母 16,693，ceiling +11）。
  與既有 79 支分開報；all89（79+10）95.67% → 95.76%
  （82,425/3,728/0 → 82,504/3,649/0，分母 86,153）。
- **第二十輪新 13 支基線 98.69% → 98.75%、fail 8 → 0**
  （29,361/382/8 → 29,378/373/0，分母 29,751）。
  GT 8 支 97.77% → 97.92%（8,549/189/6 → 8,562/182/0，
  分母 8,744）；繁中無 GT 5 支 99.07% → 99.09%
  （20,812/193/2 → 20,816/191/0，分母 21,007，自洽量測
  % 偏高不可與 GT 同等解讀）。fail 8 筆全修（歸因見下）。
- **實質繪製修正（不直接計分）**：Toolbar 按鈕尺寸／
  StatusBar 面板寬／ListView 欄寬 HIMETRIC 單位修正
  （舊版放大 1.76 倍、Toolbar 畫假 overflow chevron）；
  Adodc caption 先畫導覽鈕覆蓋兩端。
- **OCX 解析定案（C 線）**：UpDown 槽序更正
  Value=+60/Min=+76（29 例 GT 全等，舊槽序使 Value>0
  的 11 例整筆解析失敗）；Animation AutoPlay/Center
  定位 +44 bit0/bit1（三實例單獨翻轉分離，第十九輪
  單例誤判更正）；1cbackup 匯入異常根因=檔案截斷
  （缺 19,080 B），Bound Import 補名後 runtime 恢復
  VB5、結構異常誤報消失。candidate 不升解析值、
  不計 correct。

## 四模式防灌水對照（保守口徑）

| 集合 | before | measureonly | drawonly | full |
|---|---|---|---|---|
| all65 | 54,619/3,370/0（94.19%） | 54,669/3,320/0（94.27%） | 54,619/3,370/0（94.19%） | 54,669/3,320/0（94.27%） |
| r17new3 | 3,045/29/0（99.06%） | 3,061/13/0（99.58%） | 3,045/29/0（99.06%） | 3,061/13/0（99.58%） |
| r18new11 | 8,297/100/0（98.81%） | 8,299/98/0（98.83%） | 8,297/100/0（98.81%） | 8,299/98/0（98.83%） |
| **all79** | **65,961/3,499/0（94.96%）** | **66,029/3,431/0（95.06%）** | **65,961/3,499/0（94.96%）** | **66,029/3,431/0（95.06%）** |
| **r19new10** | **16,464/229/0（98.63%）** | **16,475/218/0（98.69%）** | **16,464/229/0（98.63%）** | **16,475/218/0（98.69%）** |
| all89 | 82,425/3,728/0（95.67%） | 82,504/3,649/0（95.76%） | 82,425/3,728/0（95.67%） | 82,504/3,649/0（95.76%） |
| **r20new13** | **29,361/382/8（98.69%）** | **29,372/373/6（98.73%）** | **29,367/382/2（98.71%）** | **29,378/373/0（98.75%）** |
| r20gt8 | 8,549/189/6（97.77%） | 8,556/182/6（97.85%） | 8,555/189/0（97.84%） | 8,562/182/0（97.92%） |
| r20tw5 | 20,812/193/2（99.07%） | 20,816/191/0（99.09%） | 20,812/193/2（99.07%） | 20,816/191/0（99.09%） |

before 精確重現第十九輪 full（all79 94.96%、r19new10
98.63%）與 B 線新 13 支基線（98.69%、fail 8）。
measureonly 增益：R20-M1 locale 明示高度交叉 +6、
R20-M2 ceiling 逐實例 +62（all79）/+11（r19new10）/
+9（r20new13，class approx 45→36）、R20-M3 Frame 裁切
caption offset 期望修正使 WinPick4 fail 2→0（量測期望
模型修正、繪製未改，drawonly 仍 fail 2，明標歸因）。
drawonly 增益：B 線繪製修復使 r20new13 fail 8→2
（ImageList 首圖 2、SSTab extent 裁切 1、選單頂層葉 3；
餘 2 為 Frame 量測期望，measureonly/full 歸零）；
HIMETRIC/Adodc/C 線解析修正 drawonly 計分影響 0
（畫面/解析正確性修正，無新 fail）。full 同步後
102 支（79+10+13）fail 全歸零。量測端 ceiling 獨立
實作與主程式 ocx_ceiling_instance_state 逐實例交叉
比對，R20_ceiling_disagree 0 筆。量化腳本
reports/round20_final_quantify.py，結果
reports/round20_final.json（四模式逐樣本）。

新 13 支 full 逐支（保守口徑）：Tapit 508/3/0（99.41%）、
Fabrikam 34/2/0（94.44%）、VisitHosts 34/3/0（91.89%）、
DesktopCalendar 13/1/0（92.86%）、VBScroll 160/23/0
（87.43%）、VB6Tkinter 305/7/0（97.76%）、SemiVB
995/7/0（99.30%）、StealthBot 6,512/137/0（97.94%）、
NoJunk 971/4/0（99.59%）、WinPick4 3,335/162/0
（95.37%）、DialCare 6,321/0/0（100%）、ExtraCut
3,078/24/0（99.23%）、AutoISP（VB5）7,111/1/0
（99.99%）。繁中 5 支無 GT 為預覽自洽口徑。

approx 殘餘（full）：全 79 支 3,431（class_appearance
2,995、font 403、back_color 15、container_clipping 14、
caption_text 4）；r19new10 218（class 95、font 103、
clipping 17、back 3）；r20new13 373（font 280、
menu_popup 42、class 36、back 12、clipping 3）。

## A 線：approx 殘餘轉正（詳 round20_a_diag.md）

- R20-M1 locale 明示高度交叉 +6：ExtraCPU 明示新細明體
  9pt AutoSize Label 2 筆高全等 180，通用規則
  （明示 locale 9pt ≥2、明示 AutoSize ≥2、高全等 ≥2
  且比例 ≥80%）proven；繪製本已畫新細明體 9pt，
  屬量測認證據。iCode 31/EasyCal 24/1cbackup 52
  證據不足維持 approx（iCode CheckBox 高度為循環
  引用不採用）。
- R20-M2 ceiling 逐實例依值驗證：新增
  ocx_ceiling_instance_state 逐實例判定（Adodc/
  DataGrid/ProgressBar/SSTab/Slider/StatusBar/Toolbar/
  TreeView 依值者轉；MSFlexGrid 欄寬未解析、TabStrip
  頁籤寬推定、ListView View/GridLines 僅 candidate、
  ImageCombo Text 未解碼、MSComctlLib Slider 解析
  不可靠者維持 approx）。實測 all79 +62、r19new10
  +11、r20new13 +9，與預估（59～65/+11）相符。
  口徑明標：與 intrinsic glyph 同標準之口徑落實，
  整批 ceiling 轉正仍須張書維確認口徑。
- HIMETRIC 單位修正（GT 證據）：Edwina ButtonWidth
  487 HIMETRIC=18.4px（誤作 twips 32px 溢出畫假
  chevron）、面板寬合計與 _ExtentX 相符、Othello
  欄寬 2540=1 inch。修正後 5 支 Toolbar 實例按鈕
  總寬皆不溢出。DataGrid/MSFlexGrid 欄寬為 twips
  不動。
- 分母口徑提案（未實作，須拍板）：移除 font 無文字
  348/back 15/clipping 14 後 all79 分母 69,083
  （以第十九輪 full 計 95.48%）；若採行須新舊口徑
  並列一輪，與轉正增益分開揭露。

## B 線：新真樣本 13 支（詳 round20_b_diag.md）

- 新增 13 支（GT 8：Tapit/Fabrikam/VisitHosts/
  DesktopCalendar/VBScroll/VB6Tkinter/SemiVB/
  StealthBot；繁中無 GT 5：NoJunk/WinPick4/DialCare/
  ExtraCut/AutoISP VB5），來源/雜湊/授權見
  samples/SAMPLES_R20.md（樣本不打包）。樣本庫
  107 檔/106 支唯一。繁中 P-Code、FlatScrollBar、
  MonthView 新編譯樣本仍未取得，明列未解。
- fail 8 筆全修：ImageList pictures 採用（SemiVB/
  StealthBot 各 1，早期圖示分支畫首圖縮圖＋尺寸/
  數量）、SSTab extent 裁切（StealthBot ListviewTabs
  TabHeight 520>控件高 375 twips）、選單頂層葉
  （StealthBot mnuConnect/mnuDisconnect/mnuHelp，
  parent 空即頂層；GT master 與 release build493
  版本差不能 100% 排除，保留註記）、Frame 負 Top
  （WinPick4 fraP4Methods，R20-M3 量測期望修正）。
- 目標控件證據：Tapit UpDown Orientation=1 橫向
  flags 仍 0，支持 Orientation 未持久化；Fabrikam×2
  Animation AutoPlay/Center=-1 與 VisitHosts 預設
  三實例，整合後以 C 線 +44 bit0/bit1 解析
  （Fabrikam 應解出 True/True、VisitHosts
  False/False，candidate 不計 correct 維持）。
- WinPick4 locale 未 proven 造成 font approx 158，
  為 locale 證據門檻真樣本壓力點（evidence 4、
  height_exact 2/4），維持 approx 不放寬門檻。

## C 線：OCX 未定位旗標＋1cbackup（詳 round20_c_diag.md）

- UpDown（29 實例）：Value=+60、Min=+76 槽序更正
  定案（Value 0/5/8/10/50/250、Min 0/1/8/10 GT
  逐一全等）；Enabled/AutoBuddy/SyncBuddy/Wrap
  29 例 TLV/blob 不隨 GT 變異，未持久化維持 None。
  BuddyControl 名稱不可回復（僅 Dispid）。
- Animation AutoPlay/Center：+44 旗標字
  0x12344320|bits，bit0=AutoPlay、bit1=Center，
  三實例單獨翻轉分離定案；哨兵型式不符不寫入。
- MonthView：VH 第三例日期槽加強定案（Current
  38037/Max 73415/Min 18264 GT 全等，.frm 補
  Max/Min 輸出）；ShowToday/ShowWeekNumbers 三例
  仍同向、順序未分離維持 candidate；Appearance/
  StartOfWeek 無變異未定位。
- FlatScrollBar：全語料掃描無新實例，Orientation
  bit4 vs Arrows 仍未分離維持 candidate。
- 1cbackup：檔案截斷缺 19,080 B（.idata/.rsrc/
  .reloc raw 超出檔尾），Bound Import（dir 11）
  補名恢復 MSVBVM50.DLL、vb_runtime=VB5、序號
  匯入 18 筆歸正確 DLL；具名函式名/資源/重定位
  不在檔內不可回復，fname 維持 "" 不臆測。
  truncated_sections/import_truncated 誠實揭露
  （AnyLook/SetFile 亦有截斷記錄）。

## 測試與回歸

- 本輪新測試 32 項全過：A 13、C 10、整合 9
  （test_round20_a/c/final）。
- 全量測試 520 項（discover，899.4s）：
  OK（skipped=5），0 失敗（round20_tests.log）。
  第十九輪 488 項＋本輪新 32 項＝520，舊斷言
  2 項（ExtraCPU proven、Animation autoplay）
  已更新並註明 R20 依據。
- decompile 回歸：106 支（93＋r20 十三支）完整 decompile 全 exit 0（round20_regression.log，DONE fails=0 total=106；六段並行後合併，PhotoDemon 獨立一段 4,422.4s/815 檔；vbRichClient_RC6 首跑並行記憶體壓力下被 kill（-9），單獨重跑 exit 0/526 檔，明標）。
- 截圖：5 張逐張看過：專案樹原版 icon 特寫（PhotoDemon 右欄放大 2 倍，project/folder/form icon 可辨）、主畫面（PhotoDemon 框架完整＋專案樹 icon）、新樣本 designer StealthBot frmChat（選單列 Connect/Disconnect 可見、SSTab Channel/Friends/Clan 未溢出）、Toolbar HIMETRIC 特寫（Edwina 按鈕小尺寸不溢出、無假 chevron）、新樣本 designer SemiVB frmMain（ImageList 首圖可見）。檔名 vb6_decompiler_gui_round20_*.png，放 your_files/ 分開逐張。
- 解壓全新資料夾實測：--help exit 0；py_compile OK；test_round20_final 繪製類 4 項 OK；r20_tapit decompile 抽驗 exit 0（29 檔）；assets 46 檔（45 PNG＋README）齊全，vb6_tool.py 雜湊與 work/ 全等。zip 內容：工具＋雙 dll＋assets 原版 icon＋tests（41 檔）＋tools＋本報告與三線 diag/patch/量化腳本與 round20_final.json＋SAMPLES_R20.md；樣本、Lite、VB6 本體不打包。原版 icon 僅本地包、不上 GitHub。

## 未解

- 繁中 P-Code 無真樣本（新繁中 5 支全 Native，
  觀察再加強）；FlatScrollBar/MonthView 新編譯
  樣本未取得；locale 餘 iCode 31/EasyCal 24/
  1cbackup 52/WinPick4 158；font 無文字 348/
  back 15/clipping 14 分母口徑待拍板；ceiling
  轉正口徑待確認、未轉類（MSFlexGrid 欄寬、
  TabStrip 頁籤寬、ListView View/GridLines、
  ImageCombo Text、MSComctlLib Slider 解析）；
  pd* owner-drawn 靜態上限；UpDown Enabled/
  AutoBuddy/SyncBuddy/Wrap 未持久化、Orientation/
  Alignment 無變異、BuddyControl 名稱不可回復；
  MonthView 旗標順序/Appearance/StartOfWeek/
  Title 色；FlatScrollBar Orientation/Arrows 分離、
  Small/Large 順序；1cbackup 截斷部分不可回復；
  StealthBot 選單 GT 版本差保留註記；icon 格用途
  推定未在真 VB6 IDE 驗證（第十九輪）；Windows
  真機 GUI、付費版未實測，不宣稱超越付費版；
  .NET/C#、unpacker、obfuscator 三大工程仍在。
  原版 icon 僅隨本地包交付、不上 GitHub（同
  第十九輪邊界）。

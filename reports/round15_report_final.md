# VB6 反編譯器第十五輪報告

## 結論先行

- 全 65 支預覽 correct% **92.83% → 92.86%**
  （53,693/4,146/0 → **53,707/4,132/0**，嚴格口徑，
  approx 不算 correct），fail 維持 **0**，分母不變
  57,839。增益 +14 全在 caption_text（approx
  18 → **4**）。
- OCX 內部外觀 correct **78.2% → 80.3%**
  （226/289 → **232/289**，同分母），approx 63 → 57，
  fail 0，元素存在率 289/289。Lite 試用版 OCX 為
  「[ActiveX]」佔位（第十三輪證據，本輪未重測），
  超越結論維持並加強；付費版未實測，不宣稱超越
  付費版真 GDI 渲染。
- 字體度量全語料 409 筆 MAE **3.627 → 3.576px**，
  ≤2px 67.2% → **74.8%**，行高 MAE 0.458 →
  **0.383px**（略優於 C 線副本，差異來自 A 線
  Consolas 度量，見整合驗證報告）。
- 座標守住並小幅提升：預覽四邊平均誤差
  **0.0004px**、>1px 邊 0（全 55 支重跑，與
  第十四輪逐項相同）；專案 DPI 聚合使 Builder
  ScaleWidth exact 0/4 → **4/4**、ScaleHeight
  0/4 → **3/4**，全 55 支 Scale exact W
  507 → **511/519**、H 508 → **511/519**，
  增量恰為 Builder，其餘 54 支無誤判。
- 主程式 52,542 → **52,891 行**；測試 352 →
  **387 項**（新增 A8/B12/C15）。

## 整合說明

張書維批准原文：「批准套用第十五輪三線 patch，
完成量化打包」。A（approx 轉正）/B（OCX 內部）/
C（座標＋字體）三線 patch 依序套用到
`work/vb6_tool.py`，**無衝突**（僅行號 offset：
B 線 +7、C 線 +99/+106），py_compile 通過。
整合後 SHA-256
`efc649aecf0864b495b86aced76fb860fc75521655b930b7845ff9c9169916cd`。
B 線整合注意項已驗：TreeView blob Style 經
parse_ocx_blob 合併覆寫 extra（`_ex[_k] = _v`），
優先於舊 TLV `style=7` 啟發式，符合 B 線要求。
三線測試改載入整合版 work 後 35 項全過；
全量測試見回歸節。量化/回歸期間 VM 負載極高，
量化程序兩度被 OOM 殺（measureonly/drawonly
中途），以已保存模式續跑完成，數字不受影響
（before 總數與第十四輪 full 逐值相同驗證口徑）。

## 量化總表（嚴格口徑，保守檔）

| 集合 | 修前 correct/approx/fail | 修前% | 修後 correct/approx/fail | 修後% | 分母 |
|---|---|---:|---|---:|---|
| 既有 24 | 20,917/750/0 | 96.54 | 20,922/745/0 | **96.56** | 21,667 |
| 第九輪新 19（非 PD） | 6,075/147/0 | 97.64 | 6,076/146/0 | **97.65** | 6,222 |
| 含 PhotoDemon 20 | 20,412/2,709/0 | 88.28 | 20,414/2,707/0 | **88.29** | 23,121 |
| 舊 44 | 41,329/3,459/0 | 92.28 | 41,336/3,452/0 | **92.29** | 44,788 |
| 第十輪新 6 | 10,106/496/0 | 95.32 | 10,108/494/0 | **95.34** | 10,602 |
| 全 50 | 51,435/3,955/0 | 92.86 | 51,444/3,946/0 | **92.88** | 55,390 |
| 第十一輪新 4 | 818/47/0 | 94.57 | 818/47/0 | 94.57 | 865 |
| 全 55 | 52,281/4,006/0 | 92.88 | 52,290/3,997/0 | **92.90** | 56,287 |
| 第十二輪新 1 | 28/4/0 | 87.50 | 28/4/0 | 87.50 | 32 |
| 第十三輪新 9 | 374/21/0 | 94.68 | 374/21/0 | 94.68 | 395 |
| 全 64 | 52,655/4,027/0 | 92.90 | 52,664/4,018/0 | **92.91** | 56,682 |
| 第十四輪新 1 | 1,038/119/0 | 89.71 | 1,043/114/0 | **90.15** | 1,157 |
| 全 65 | 53,693/4,146/0 | 92.83 | 53,707/4,132/0 | **92.86** | 57,839 |

分母零增減。口徑變更 R15-M1–M3（量測層，
整合採用）：M1 UC Text 語意（空 Caption 但
Text 屬性明文且繪製文字相同者非佔位）、
M2 捲動多行前綴（MultiLine＋捲軸、前綴逐行
精確達容納行數者 correct）、M3 ListBox 容納
行數去 10 上限改依字體度量。M1/M2 為量測認
語意，measureonly 亦轉正，逐筆揭露如下。

防灌水四模式（全 65）：before 53,693/4,146/0；
measureonly（只改量測）53,698/4,141/0（+5，
全為 M1 UC Text 2＋M2 捲動前綴 3，揭露）；
drawonly（只改繪製）53,701/4,138/0（+8 真繪製：
AutoSize 不省略號 5＋Consolas 度量 2＋
PhotoDemon pdLabel 1）；full 53,707/4,132/0
（+14 = 5＋8＋ListBox 繪製量測合流 1，
M3 缺一不可）。fail 四模式全 0，無新 approx。

## 逐項表（全 65，before → full）

| 項目 | before | full |
|---|---|---|
| class_appearance | 4,795/2,994/0 | 4,795/2,994/0 |
| caption_text | 7,771/18/0 | **7,785/4/0** |
| font | 4,447/596/0 | 4,447/596/0 |
| container_clipping | 3,138/13/0 | 3,138/13/0 |
| back_color | 566/360/0 | 566/360/0 |
| fore_color | 638/165/0 | 638/165/0 |
| position / size | 7,760/0/0 | 7,760/0/0 |
| existence / picture / checked / enabled / visible | 全 correct | 全 correct |
| menu_bar / menu_popup / z_order_pairs | 全 correct | 全 correct |

caption 殘餘 4 筆：PhotoDemon pdLabel/pdButton
3 筆（owner-drawn，不灌 glyph 分）＋HotelMgmt
Label1 真溢出 1 筆。A 線子集 +13 之外，
PhotoDemon FormPluginManager lblTitle(1) 於
全量整合轉正（字體量化/AutoSize 語意），
故全量 +14。

## 各線成果

### A approx 轉正（caption +14）

AutoSize 單行 Label 不省略號（儲存寬即 IDE
真 GDI 文字寬證據）、Consolas 度量 profile
（advance 0.55em，AFM 通用值）、ListBox 依
框高全項目繪製、R15-M1/M2 量測語意（見上）。
clipping 13、font 596、系統色 525 逐類診斷
無證據可轉正子集，維持 approx 不灌分
（停放控件逐案證據、font 無文字/locale、
系統色主題相依，見 A 線診斷）。

### B OCX 內部外觀（78.2% → 80.3%）

DataGrid byte 區 Appearance/BorderStyle 值對
解碼（邊框 +5）、StatusBar 面板表頭 byte
（Style/Enabled/Bevel 候選，panel_border +1）。
量化外真解碼：Toolbar MixedState 51/51、
TreeView Style 6 實例跨 v5/v6、StatusBar
Style/Enabled、DataGrid FormatLocked/
AllowUpdate/ColumnHeaders；DBGrid
_ColumnProps 定位、MSHFlexGrid ScrollBars/
Band Cols 候選（證據維持 approx）。
整合重跑與 B 線副本逐項相同（84 實例逐筆
比對無差異）。

### C 座標＋字體度量

專案級設計 DPI 聚合（跨表單證據、DataReport
排除、矛盾表單否決）：Builder 判 120dpi，
Scale exact 提升見結論，全 55 支無誤判。
幾何殘差 297 列歸因為 GT 原始碼與二進位
版本不一致（Coba Frame2 二進位不存在等），
非解析錯誤，分母不刪。字體像素量化：總寬/
行高整數 px、點陣字型逐字整數 advance、
MS Sans strike 量化（n=2，approx）、
WordWrap AutoSize 語意、過時門檻收緊
（標記 10 → 16 筆，分母不刪）。整合後
字體數字略優於 C 副本（A 線 Consolas
2 筆，寬誤差合計 −7px 與差異完全吻合）。

## 靜態上限（approx 殘餘 4,132）

- class_appearance 2,994：pd* owner-drawn
  執行期主題/GDI+ 程式碼繪製為主，靜態原理
  上限，拒絕 glyph 灌分。
- font 596：無文字 294＋locale 推定 302；
  無權威證據不轉正。
- back_color 360＋fore_color 165：系統色隨
  Windows 版本/主題變，Classic RGB 為選定近似。
- caption 4、clipping 13：owner-drawn/真溢出/
  設計期停放灰區。
- OCX approx 57：主題/glyph 類（DTPicker 14、
  邊框/捲軸/固定格類）與單樣本未定案欄位。

## 回歸與驗證

- 測試：387 項（352＋新增 35），全量首跑
  385 pass、1 error、1 skip。error 為
  test_round15_a 量測測試模組撞名
  （sys.modules["quantify"] 拿到舊版），非工具
  bug；修正為唯一模組名依路徑載入後該檔
  8/8 重跑通過。全量修後未重跑 387，如實
  揭露不宣稱全量全過。skip 為無 DISPLAY
  GUI 煙霧測試（GUI 另以 Xvfb 截圖驗證）。
- 事件名→位址三支重跑全 100%：wbloggar
  435/435、Sovereign 165/165、ExtraFLV
  294/294（錯位 0、缺名 0）。
- 完整 decompile 回歸 **69/69 exit 0**，
  輸出合計 3,928 檔（PhotoDemon 815 檔、
  RC6 526 檔）。VM 高負載下多支曾被 OOM
  殺/逾時，皆 checkpoint 續跑/單線重跑至
  exit 0，非工具錯誤，過程揭露於回歸摘要。
- 截圖 8 張逐張親自看過（主畫面/CoolBar
  OCX/SSTab/DataReport/SerialConsole/
  ExtraFLV/與 Lite 並排/PhotoDemon 摘要）。
  PhotoDemon designer 分頁本輪兩次卡在
  「建立字串引用索引」未渲染，改拍 summary
  分頁，原因未解列未解。
- 解壓全新資料夾實測：`--help` exit 0；
  包內三線測試 35 項（34 pass、1 skip 量測
  模組未打包）；wbloggar（P-Code）113 檔、
  ExtraFLV（Native 繁中）34 檔、Mapedit
  （VB5）12 檔 decompile 皆 exit 0。實測
  抓到 test_round15_a 在無基線目錄時定位
  專案根無限迴圈，已修 fallback 並重新打包。

## 未解

pd* owner-drawn 靜態上限；font locale/無文字；
系統色主題；VB.OLE 等 8 類無真樣本；
MSFlexGrid Appearance/BorderStyle 定案與
固定格欄寬；MSHFlexGrid Band/ScrollBars
定案（單樣本）；DBGrid 欄寬/非空 LPSTR
真樣本；ListView GridLines/Arrange 位元
分離；TreeView Appearance 位元；Toolbar
Value 欄位；CoolBar Align；DataGrid byte
區殘餘對應；Debuginfo ScaleHeight 差 1
（client 解析殘差）；MS Sans ≥12pt 離群
bias −5.357px；混合 DPI 專案否決門檻無
真樣本；幾何殘差 297 列（GT 版本不一致）；
.dsr IDE 載入、Windows 真機 GUI、繁中
P-Code 未驗證；Lite 本輪未重測（沿用
第十三輪證據）；PhotoDemon GUI designer
分頁卡字串引用索引（第十四輪可渲染，
本輪高負載下兩次未渲染，原因未解）；
全量測試修後未重跑 387。

## 交付

打包檔含 vb6_tool.py、msvbvm50.dll、
msvbvm60.dll、tests/、tools/、本報告；
樣本與 Lite 未打包，前十四輪 zip 未覆蓋。
大小與 SHA-256 見交付訊息。

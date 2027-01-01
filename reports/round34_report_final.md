# VB6 反編譯器第三十四輪整合報告：v41 同步＋VB4-16 未知攻堅＋矩陣補深＋新樣本

日期：2027-01-01。基線 `round34_baseline/vb6_tool.py`
100,210 行（第33輪，SHA-256 `ed770f01…e1347`）→
整合版 `work/vb6_tool.py` **101,890 行**（SHA-256
`d8e529ea…5016`，整合修復後），另隨包同目錄模組
`vb16_decoder.py` **38,540 行**（v41，SHA-256
`1674ce20…a190`）+ `vb16_decoder_LICENSE.txt`（MIT）。
只靜態分析樣本、絕不執行；推定逐項明標；計數誠實，
三套量化口徑分列不混算。

## 四線整合與衝突處理

依序套用 A→B→C→D 四 patch 到 `work/`：

- A 線 v41 同步＋VB1 parse_error 修復：vb16_decoder
  v40（37,295 行）→v41（38,540 行，含本線 +142 行
  型別表/tabblob）；vb6_tool 僅 v41 標示 2 處。
  VB1 parse_error（控件 appearance 屬性串流未走完數）
  全524支 67→**0**（24 類 unknown prop 依 VBX MODEL
  PROPINFO 型別補整表；sivbLB/MhAlarm 無 MODEL 為
  推定明標、(TabSettings) tabblob 語意未解 raw 保留；
  StatusBar Caption 覆寫 bug 更正）。restored 數字
  前後相同、逐支對照零退步（all524 94.93%、desync 0）。
- B 線 VB4-16 未知 token 攻堅（+621 行）：未知
  176 種/1,998 次→**3 種/3 次**（0004/FF4A/0006，
  疑錯誤處理入口/資料，明標不猜）；6 支真樣本命名
  80,903/82,901（97.59%）→82,460/82,463（**99.996%**，
  證實 99.778%/推定 0.218%；分母變小是 operand 誤切
  消除，明列不灌水）；敘述嚴口徑 2,462/3,465
  （71.05%）→**3,290/3,465（94.95%）**；語意表
  287→409（證實 365/推定 44）、oplen 表 277→422；
  desync 0。stack_residuals 607→690 上升明標
  （size model 未定案），assembly_mismatches 923→773。
- C 線矩陣 10 項「部分」補深（+1,010 行）：**無一
  升格**，矩陣維持已有 12／部分 10／未做 0。
  Native 解碼 corpus 0/35→35/35、API 原型
  884→**1,113 支**、區段簽名 53→79、字串簽名
  22→38、jump-table 五形、resx 型別值、VB6 lint、
  xref occurrences＋自我遞迴邊、.NET goto 殘餘分類。
  更正三處舊解碼錯誤：ADCX/ADOX 前綴互換、
  WRSS/WRUSS 誤判 ADCX/ADOX、CLDEMOTE 誤置 0F38。
- D 線新真樣本 16 支（+40 行）：附 GT 7 支＋靜態
  9 支，與既有 287 支無重複；繁中 P-Code 仍未取得
  （繁中 Native OCX 1、英文 P-Code OCX 1 替代明標）。
  CRLF 換行轉換損壞偵測（Mirage 三支，只偵測不假
  修復）；.engine+.adata 未知殼提示（殼種未證實
  不指名、不假解包）。

衝突逐一處理：A/B/C 套用無衝突（僅行號 offset）；
D 線第 3 hunk（.engine 區段簽名）因 C 線同表擴充
context 改變而 FAILED，人工併入 C 線擴充表尾
（整合後區段簽名共 80），其餘 D hunk 正常套用。
整合修復三處（全量測試抓出，非放寬斷言）：
(1) source-safe 註解殘留 CJK（方法/為）：長片語
「方法真名未解（IID+vtable 為身分）」排在短片語
「真名/身分」之後先被拆開，重排長片語優先，6 支
VB4-16 樣本殘留全清。(2) C 線新增 API 中 W 版函式
字串參數 43 處型別 String（VB6 Declare 會 ANSI
轉換、寬字串錯誤）改 Long（StrPtr 慣例）。
(3) C 線新增 As Any 參數 104 處未分類，補結構
對應 47＋泛型/緩衝/陣列/不透明 57，維持全分類
不變量（428=280+148）。整合版行數
100,210+2+621+1,010+40+7（整合修復註解/分類表）
=101,890。量化 full 實跑於修復 (2)(3) 前
（SHA `76c4cdbf…a574`），該兩修復只動 API 原型/
分類表、不參與 GUI 量測路徑，明標。

## 各版本程度

見 `round34_gap_matrix.md` 逐版矩陣＋22 項競品矩陣。
摘要：VB1 部分（parse_error 清零、主集 79.33%）、
VB2/VB3 已有、VB4-16 部分（命名 99.996%、真名/
簽名/wrapper 未解）、VB4-32 部分、VB5/VB6 已有。
22 項維持已有 12／部分 10／未做 0，不灌升格；
付費版未實測，不宣稱超越。

## 量化（四模式分開報，fail 全 0）

1. 既有 258 支 GUI GT（before=第33輪整合版、
   full=本輪整合版，同集合同口徑 R21 final+R25-M1，
   approx 不算 correct；before 複用第33輪 full 實跑，
   工具 SHA 與 round34_baseline 逐位元相同
   `ed770f01…e1347`，明標；full 本輪分片 6 實跑，
   round34_final.json）：before 與 full **逐數全等**——
   correct 161,966 / approx 4,546 / fail 0 /
   分母 166,512 = **97.27%**（conservative 口徑）。
   分版 gui-split（full）：VB4-32 11支 raw 99.04%/
   conservative 99.19%、VB5 19支 99.23%/99.33%、
   VB6 228支 96.53%/96.95%，fail 全 0。
2. 新 7 支 GT（r34_*，整合版實跑 round34_new7_full.json，
   與既有 258 支分開報不混算）：correct 5,696 /
   approx 32 / fail 0 / 分母 5,728 = **99.44%**，
   與 D 線 baseline/patched 逐支全等。Diesel 分母
   z_order_pairs 佔 2,699/4,207 明標。
3. VB1/2/3 解碼器敘述口徑（無 GT，A 線全524支）：
   VB1 169支 81.14% parse_error 67→0、VB2 175支
   99.87%、VB3 180支 99.72%、desync 0；主31支
   VB1 79.33%/VB2 99.90%/VB3 100.00%。
4. VB4-16 口徑（無 GT，B 線 6 支）：命名 99.996%、
   敘述嚴口徑 94.95%、未知 3 次/3 種、desync 0
   （詳上）。

## 測試

全量 94 檔 **1,605 項、skipped 5、failures 0、
errors 0**（round34_tests_summary.txt；首跑服務
重啟中斷於 88/94，剩 6 檔＋首跑失敗 5 檔修正後
重跑 11 檔全過，摘要已註明）。
新測試 A 46/46、B 24/24、C 10/10、D 21/21（整合版
為對象全過；A/C/D 測試預設路徑已改指整合版並註明）。
舊斷言更新並註明證據：test_round26_d/27_c/28_c/
29_c API 計數（原型 884→1,113、As Any 324→428、
mapped/generic 233/91→280/148，R34 C 擴充證據）；
test_round33_b 31 條
（表大小 422/409、3A00 已證實改驗未知 0004、
6 支量化/合計/call_far 更新為 R34 B 實測，71/71
全過；source-safe 無 CJK 斷言維持原樣、靠整合
修復通過）；test_round31_e 4 處（ADCX/ADOX 前綴
對調、CLDEMOTE 編碼 0f1c00、模擬 adcx 編碼更正，
公開 opcode map 證據，15/15 全過）。
Windows 真機 GUI 未測。

## 截圖

Xvfb 6 張（逐張親看，your_files/，檔名
vb6_decompiler_gui_round34_*.png）：designer_vb1
（rodent Form1 30控件、[VB1] 樹根、狀態列 VB1
16 位元；選單標籤溢出表單框為既有繪製呈現）、
code_vb4_16（nettimer 表單原始碼＋偽 Basic 19 事件）、
designer_vb4_16（FrmNetTimer 38控件，表單左/下緣
輕微裁切為既有 Fit 呈現）、designer_diesel
（新樣本 menuForm 30控件）、tree_icons（[VB6] 專案樹
icon 特寫）、main_diesel（摘要 VB6 Native、表單 4/
控件 258）。

## 打包

`vb6_decompiler_round34.zip`（vb6_tool.py +
vb16_decoder.py + LICENSE + 雙 dll msvbvm50/60 +
assets 原版 icon + tests + tools + 四線 diag/報告/
矩陣/量化 JSON + 精簡 README 草稿/readme_shots）。
大小與 SHA-256 見交付訊息（167 檔）；解壓全新
資料夾實測：--help、Diesel/nettimer --vb-version
（VB6 Native/VB4-16）、nettimer --dump（token
4,444/命名 4,442、vb16_decoder v41 補強行）、
Mirage DataEditor --dump CRLF 損壞訊息，皆正常。

樣本不打包；原版 icon 只在本地包 assets/、不上
GitHub（README 草稿已註明）；VB1–VB4-16 runtime dll
不隨包散布，msvbvm50/60 雙 dll 隨包（既有慣例）。

## 未解

- VB1 缺 runtime 覆蓋低、程序名推定；tabblob 語意
  未解；VB2/3 缺 runtime token 層未還原；匯出 IDE
  實開未測，不宣稱可直接編譯。
- VB4-16 未知 3 次/3 種、推定語意 180 次、真名/
  歸屬/簽名 28 支、wrapper 未列舉、
  assembly_mismatches 773、stack_residuals 690。
- 矩陣 10 項卡點未除（完整 ISA、真編譯、無真樣本
  殼種、Style/Template serializer 等），無升格。
- 繁中 P-Code 未取得；AD_netadmin 殼種未證實；
  Mirage CRLF 損壞不可修復。
- Windows 真機 GUI、PyInstaller 單檔帶模組未測。

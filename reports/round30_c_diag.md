# 第三十輪 C 線診斷：VB4 32 位元事件對應、designer 預覽、GUI/CLI 整合

## 結論

VB4 32 位元（VB40032.DLL）已在副本 `reports/round30_c_work/vb6_tool.py`
完成事件/預覽/顯示層整合：4 支附 GT 樣本事件名還原 **249/256
（97.3%）**，基線為 0（找不到 VB5! header、0 表單 0 物件）。
designer 預覽沿用既有繪製，Xvfb 截圖 3 張親自看過。
16 位元（VB40016.DLL/NE）明標未支援排後續。程序體 P-Code
還原屬 B 線，本線只還原事件名與 stub 位址，不假造。

產出：`reports/round30_c.patch`（對 round30_baseline，846 行）、
`tests/test_round30_c.py`（36 PASS / 0 FAIL）、
`samples/SAMPLES_R30C.md`、截圖
`reports/round30_c_work/round30_c_*.png`（3 張）。

## 量化（分母定義明標）

GT = 樣本附帶原始碼 .frm。事件分母 = GT 中 Control_Event 且
控件存在於 GT（或 Form）的 handler 總數；stale handler
（控件已不存在）11 支另計不入分母。控件分母 = GT Begin 總數
（陣列元素逐筆計）。幾何分母 = GT 有 Left/Top/Width/Height
且 exe 控件有寬高者；Caption 分母 = GT 明示 Caption 者。

| 樣本 | 表單 | 控件配對/GT | 類別 | 幾何全等 | Caption | 父層 | 事件還原/GT |
|---|---|---|---|---|---|---|---|
| 3dmaze | 2/2 | 32/32 | 32/32 | 13/13 | 25/25 | 32/32 | 18/18 |
| easyc | 3/3 | 223/223 | 223/223 | 221/221 | 17/17 | 223/223 | 118/118（另多 1） |
| milltime | 4/4 | 98/98 | 98/98 | 95/95 | 66/66 | 98/98 | 5/7 |
| dswin | 14/14 | 436/436 | 436/436 | 392/392 | 157/160 | 436/436 | 108/113 |
| 合計 | 23/23 | 789/789 | 789/789 | 721/721 | 265/268 | 789/789 | **249/256** |

表單 Caption 與 ClientWidth/Height 23/23 全對。exe 控件總數
790，1 支無 GT 對應（dswin，疑版本差）。easyc 多還原
copiar_Click 1 支（exe 有槽位、GT .frm 無此 handler，疑
exe/原始碼版本差），不計入分子。

未還原事件 7 支：milltime Form_Activate、adelante_Click
（stub 未被任何槽位引用，走其他派發路徑，原因未解）；
dswin Dir1_Change、Dir1_LostFocus、Drive1_Change
（Dir/Drive 記錄槽位未歸屬 4 筆）、EyePiece Form_Paint
（form record 未定位到槽位）、Logs Grid1_RowColChange
（OCX 事件，無記錄證據）。

無 GT 樣本（只驗不崩潰與結構合理）：blakes7scr 表單 1/
控件 6/事件 3（未知槽位 1）、puffer 1/6/4（未知 1）、
siemu 18/139/56（未知 7、未歸屬 10）。

預覽正確率口徑 = 上表控件存在/類別/幾何/Caption/父層
（designer 預覽直接繪製這些欄位）；字體屬性經 TLV Font
條目填入 extra，GT 字體未逐筆量化，明標未驗。

## 機制（證據分級）

證實（樣本+GT 逐筆對照）：

- VB4 header：entry push 指向、簽名 `81 35 54 b6`、compiler_ver
  0x976、LangID、FormCount、GuiTable VA、四字串
  （ExeName/SavedName/HelpFile/ProjectName）。
- GuiTable 每筆 0x30 B（UUID/index/f24/stream size/stream VA）；
  form stream `FF CC 2D 00` + 記錄數 + 表單名 + Caption/
  Client 幾何 + 控件記錄鏈（token 文法、陣列旗標、選單鏈）。
- 控件 body 與 VB5/6 共用 class byte 與 TLV tag 表，差異僅
  Caption tag=0。幾何 4×i16、TabIndex/Caption/父層全對（上表）。
- runtime control records：dword 3 + GUID（E98916xx 家族，
  首位元組定類別，0x62=HScrollBar/0x6a=VScrollBar/
  0x72=Timer 經索引逐筆更正）+ idx（=串流 cidx）+ payload；
  form record GUID = GuiTable UUID 首位元組+2。
- 事件綁定：被記錄 payload 槽位引用的程序 stub
  （`B9 ecx 66 3D 33 C9 BA edx A1 .. E9 ..`）即事件 handler；
  槽位偏移依類別固定（表見程式 `VB4_EVENT_SLOTS`），由 GT
  單事件控件聚合 + stub 順序=GT 程序順序交叉驗證
  （Form 八槽：Load/Resize/Unload/GotFocus/KeyDown/
  LostFocus/MouseDown/Paint）。
- 記錄鏈分段歸屬：每表單一條鏈，以 (類別,cidx) 多重集對
  設計控件子集匹配定表單（鏈尾 ptr=0 或 form record）。

推定（明標）：FileListBox 槽位 0x2C=Click/0x30=DblClick
順序（單一樣本對）；表單屬性 tag 0x22/0x26/0x27/0x28 語意
未逐一解碼（Caption/Client 以外不讀，控件鏈以候選掃描+
整鏈驗證定位，含 Icon blob 的表單亦可解析）。

未解：未被槽位引用的事件 stub 派發路徑（milltime 3 支）；
Dir/Drive/CheckBox/OptionButton/ListBox 等類別槽位表
（無 GT 單事件實例，不猜名，報告明標未知槽位，如
Form 槽位 0x54/0x5C/0x6C/0x7C、DirListBox/DriveListBox
0x2C）；OCX 控件 ProgID/屬性（dlgColor 等以
(OCX/UserControl) 顯示）；f24、a4 物件表 count、header
u32 語意；.bas 模組物件識別；表單 Icon/Picture blob；
字體 GT 量化；siemu Form1 大表單控件類別對應（guidda
記錄類別未定）。

## GUI/CLI 整合

- 摘要/狀態列/報告明示「VB4 32 位元（VB40032.DLL）」；
  16 位元明示「VB4 16 位元（VB40016.DLL）未支援（排後續）」。
- Code 檢視：VB 可用；P-Code/Native 明示不適用原因
  （不放假內容、不做假按鈕）。
- decompile：.vbp（VB4 格式，OCX Object= 未還原不假造）、
  .frm（VERSION 4.00，設計區塊+事件簽名骨架，stub VA
  註解）；.bas 未產出、程序體未還原，README 明標。
  VB4 事件名不套 VB5/6 companion/重映射啟發式（曾加假
  Label_Click、刪 Form_Resize/Unload，已修並有測試）。
- VB5/VB6 回歸抽驗：vb5_native_aimwas（VB5）、
  r27_fontlist、r25_scrolllistbox（VB6）分析摘要與基線
  逐字一致（forms/controls/events/objects）。

## 截圖（逐張，親自看過）

- `round30_c_work/round30_c_3dmaze_frmparms.png`：
  Parameters 表單 9 控件、3 滑桿+Ok/Defaults/Cancel、
  事件清單、狀態列 VB4 標籤。
- `round30_c_work/round30_c_milltime_form1.png`：
  Form1 48 控件、Frame 巢狀、OptionButton、事件 5 支。
- `round30_c_work/round30_c_easyc_listado.png`：
  listadoform 193 控件色格、事件清單、狀態列 VB4 標籤。

## 整合注意（給主線）

patch 聚焦顯示與事件邏輯：新增 VB4 區塊（約 630 行，
`parse_vb4_header`/`analyze_vb4_into` 等）+ 偵測/標籤/
狀態列/decompile 分支小改。結構欄位以本線樣本證據為準，
與 A 線結構解析衝突時由主線裁決；B 線 opcode 接入後
程序體可填入既有 handler bodies 路徑。

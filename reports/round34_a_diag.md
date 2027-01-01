# 第三十四輪 A 線 diag：VB1 parse_error 逐類修復 + v41 同步

日期：2027-01-01。只在副本 `reports/round34_a_work/` 改，
未改 `work/` 主程式（work 與 `round34_baseline/` 兩檔
SHA-256 一致：vb6_tool `ed770f01…e1347`、vb16_decoder
`d19f3a10…c9fa`）。樣本/VBX/runtime 只靜態分析、絕不執行；
推定逐項明標；計數誠實，三套口徑分列不混算。

## 產出

| 檔案 | 說明 |
|---|---|
| `reports/round34_a_work/vb16_decoder.py` | 38,540 行，SHA-256 `1674ce20…a190`（基線 37,295 行） |
| `reports/round34_a_work/vb6_tool.py` | 100,212 行，SHA-256 `adec2bad…7569`（基線 100,210，僅 v41 標示 2 處） |
| `reports/round34_a_work/test_round34_a.py` | A 線測試 46 項全過 |
| `reports/round34_a_work/quant_r34a.json` | 全語料 524 支量化實跑（同 v41 quant 口徑） |
| `reports/round34_a.patch` | 相對 `round34_baseline/` 兩檔 unified diff，2,360 行；已驗證套用到基線副本逐位元重現 |
| `reports/round34_a_diag.md` | 本檔 |

## v41 同步盤點

- 隨包版原為 v40（37,295 行 = 原核心 37,282 + 13 行檔頭）。
- 最新核心在 `rodents_revenge_html/tools/vb1_decoder/
  vb1_decoder.py`（v41，38,385 行，SHA-256
  `9e39fcd2…e5c9`）；`vb1-decoder-repo/` 為 12/26 舊版、
  `goals/html-vb1/` 無核心。v41 比隨包版新，整檔同步
  （檔頭出處/雜湊更新為 v41），再疊本線 parse_error 修復
  （+142 行型別表/tabblob/註解與 1 行覆寫修正）。
- v41 帶來（解碼器專案 integrate_report 數字，本線量化
  驗證見下）：VB4 偽 Basic BOS 嚴口徑 77.0%→97.0%
  （舊 11 支）、同 509 支 restored 94.65%→94.87%、
  unknown/family 9/40→0/0、call_indirect 1,135→2。
  誠實降級 WEBMANIA -13、COOK4 -1 為 v41 既有明列，
  非本線造成。
- 介面相容：`analyze(exe, runtime)` 簽名未變，
  vb6_tool 路由/轉換層不需改邏輯，僅資訊字串
  `vb16_decoder v40`→`v41`。

## parse_error 定義與根因

parse_error = 控件 appearance 屬性串流循序文法未走完的
控件數（quant 口徑）。v40/v41 同 509 支皆 62、全在 VB1
（19 支樣本）；v41 全 524 支 67（新盲測 ORBITAL +5）。
逐控件擷取串流後分類，全部為 unknown prop，共 24 類：

| 類 | 控件數 | 根因 | 證據 |
|---|---:|---|---|
| SSList prop2 起全表缺 | 17 | 型別表僅 font15 | SS3D2.VBX MODEL 64 槽 |
| SSCombo prop2 起全表缺 | 7 | 型別表僅 font14 | SS3D2.VBX MODEL 60 槽 |
| InstHScroll prop1/2 | 9 | 無型別表 | INSTSCRL.VBX MODEL 22 槽 |
| SSPanel prop10 MousePointer | 5 | 缺 pid10 | SS3D.VBX MODEL std-12 |
| StatusBar prop83（假） | 3 | pid10 Caption=str 被後段覆寫成 u8，字串內容誤讀為 pid | STATUS.DLL MODEL；空 Caption 時 u8 亦走完故舊盲測未爆 |
| Frame prop11/22 | 5 | MousePointer/Tag 缺 | runtime propmap 序號；Tag 值 'header'/'footer' |
| SpinButton prop9 TabIndex | 2 | 缺 pid9 | SPIN.VBX MODEL std-20 |
| SSMenu prop4 FontName | 2 | 缺 font 槽 | SS3D3.VBX MODEL std-14，'Helv' 串流 |
| MultipleSel prop3 | 2 | 無型別表 | VBLISTBX.VBX MODEL 26 槽 |
| MhFormScroll prop1 | 2 | 無型別表 | MHFS200.VBX MODEL 22 槽 |
| MhAlarm prop2 | 2 | 無型別表、無隨包 VBX | 串流整鏈+值域，**推定** |
| MhThreed prop40/36 | 2 | VerticalFill/TextColor 缺 | MODEL 名表；值 ff 後接 ff02 幾何 |
| CommDlg prop1 | 1 | Left=geom8 錨缺 | VBDLG31.VBX MODEL |
| SSDir prop43 Caption | 1 | 缺 pid43 | SS3D2.VBX MODEL std-13 |
| SSFile prop21 DragIcon | 1 | 缺 pid21（58 Caption 同補） | SS3D2.VBX MODEL std-23/-13 |
| sivbLB prop2 | 1 | 無型別表、無隨包 VBX | 串流整鏈+值域，**推定** |
| MDIChild prop17 ControlBox | 1 | 缺 pid17 | MODEL 名表，值 0 尾段 |
| PictureBox prop44 LinkTimeout | 1 | 缺 pid44 | propmap 序號；44 u16=0 後接 45 TabStop |
| TextBox prop31 LinkTimeout | 1 | 缺 pid31 | propmap 序號，值 20 |
| ComboBox prop10 MousePointer | 1 | 缺 pid10 | propmap 序號 |
| FileListBox prop18 Hidden | 1 | 缺 pid18 | propmap 序號，值 ff |

修法：依 MODEL PROPINFO 型別補整類型別表（Boolean/Enum
=u8、Integer=u16、Long=i32、Color=color、String=str、
Picture=pic；common std -12/-13/-14/-20/-22/-23/-25/-26
同映射，多類串流共同證實），不只補首個未知 pid——
SSList/SSCombo 補表後另發現 (TabSettings) 序列化為 53B
固定區塊（首字節恆 0x35，24 例一致），以 str 讀會多吃
1B 使尾段 pid0 Name 空字串誤判 unknown；新增 `tabblob`
型別（53B raw 保留，語意未解明標）。StatusBar 修正
覆寫行（10 移出 u8 列）。

## 量化（同集合同口徑實跑）

解碼器敘述口徑（無 GT，非與原版原始碼一致率），
quant_v41.py 同腳本實跑：before = v41 本體
（quant_v41.json），after = 本線副本。

| 口徑 | 支 | parse_error before→after | restored/敘述（前後相同） | desync |
|---|---:|---:|---|---:|
| all479 | 479 | 56→**0** | 700,074/739,927=94.61% | 0 |
| all494 | 494 | 56→**0** | 713,828/753,844=94.69% | 0 |
| all509 | 509 | 62→**0** | 754,366/795,149=94.87% | 0 |
| all524 | 524 | 67→**0** | 781,675/823,416=94.93% | 0 |
| VB1（all524） | 169 | 67→**0** | 173,900/214,329=81.14% | 0 |
| VB2（all524） | 175 | 0→0 | 270,143/270,494=99.87% | 0 |
| VB3（all524） | 180 | 0→0 | 337,632/338,593=99.72% | 0 |
| main31 VB1/VB2/VB3 | 11/9/11 | 0→0 | 79.33%/99.90%/100.00% | 0 |

逐支對照 v41 quant：524 支中僅 20 支 parse_error 變化
（62+5 全清），statements/restored/partial/desyncs/
procs/forms/controls 逐數全等、errors 0——修復零退步。
VB4-16 口徑另列不混算：v41 舊 11 支 BOS 嚴口徑
1,195/1,232=97.0%（解碼器專案數字，本線未改 VB4
路徑；vb6_tool 整合測試 VB4-16 項全過見下）。

## 測試

- `test_round34_a.py` 46/46：21 條修前 parse_error 真串流
  整鏈走完、語意錨點（StatusBar Caption、SSList font/
  tabblob、SSPanel MousePointer=11）、型別表斷言 18、
  PictureBox44 尾段、v41 標記。
- 擷取的 74 條串流（含重複解析）修後 74/74 走完。
- 既有 `tests/test_round33_a.py` 以本線副本為對象（VB6_TOOL 指定）49/49 PASS、SKIP 0：VB1/2/3/4-16 路由、VB4-32/VB6 回歸、CLI 全過，v41 同步零退步。
- Windows 真機 GUI 未測。

## 未解/明標

- sivbLB、MhAlarm 型別為推定（無 MODEL，僅串流整鏈+
  值域）；語意未解。
- (TabSettings) tabblob 內部語意未解，raw 保留。
- SSList/SSCombo BackColor/ForeColor 槽已入型別表，
  appearance 顏色對映未新增（不影響 parse_ok，列後續）。
- VB2/VB3 缺 runtime、VB4 member 真名等維持 v41 明標，
  本線未動。

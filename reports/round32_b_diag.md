# 第三十二輪 B 線報告：VB4-16（NE/VB40016）程序體/事件支援推進

日期：2026-12-31。只改副本 `reports/round32_b_work/vb6_tool.py`
（94,985 → 95,448 行），未動 `work/vb6_tool.py`。產出
`reports/round32_b.patch`（570 行，a/b 路徑 -p1，已驗證套用到
`round32_baseline/vb6_tool.py` 後與副本 SHA-256 逐位元一致：
`3e5cf5fa…a705`）。樣本只靜態分析、絕不執行；無原始碼 GT，
只報結構數字，不宣稱正確率。

## 結論

VB4-16 從「表單/designer 已解析、程序體/事件未支援」推進到：
**程序 stub/描述子/ProcSize 全列舉、runtime 記錄鏈歸屬、
事件槽位對應（482 支推導命名、312 支未知槽位不猜名）、
類別鏈對名（31 鏈）、一般程序池與 P-Code word 無損清單產出**。
16 位 P-Code opcode 命名仍未解（與 32 位編碼不同），
不套用 32 位 opcode 表冒充，程序體敘述未還原，明標。

## 結構定案（6 支真樣本證據）

- **程序 stub 22 bytes**：`B9 <cx u16> 3D 33 C9 B8 <desc_off>
  BA <desc_seg 重定位 word> EA <..> 00*5`。cx=0x4000 為一般
  程序標記（對應 32 位 ecx=0x1111）：被表單事件槽位引用者
  cx 全非 0x4000；未被表單引用者恰為 cx=0x4000 集合
  （其中部分被類別方法槽位以 stub+4 入口引用）。
- **描述子/ProcSize**：描述子在 desc_seg:desc_off，ProcSize
  u16 在描述子+4，P-Code 為描述子之前 ProcSize bytes
  （與 VB4-32 同佈局）。1,135 支程序末 word 全為 0x1069
  （ExitProc 等價標記，名稱推定），邊界驗證全過。
- **runtime 記錄**：`u16 3 + GUID16 + idx u16 + f u16 +
  size u16 + next far ptr + payload[size]`。控件 GUID 家族
  與 32 位同（首位元組 0x1A+designer_class*8；Image=0xDA、
  奇數變體同類別、MenuItem=0xB3），idx=designer cidx；
  表單記錄 GUID=GUITable UUID 首 DWORD+2、idx/f=0xFFFF、
  size=0x70（與 32 位同）。next far ptr 鏈每表單一條
  （含外部控件記錄），鏈中恰一筆表單記錄定歸屬，72/72
  表單鏈成立。無槽位且不鏈結的假陽性記錄過濾
  （codead16 5 筆）。
- **事件槽位**：payload 槽位 far ptr 指向 stub，槽位偏移
  j 對應 32 位槽位 0x20+j（payload 佈局相同）。佐證：
  Form Load 槽 j=0x24 出現於 67/72 表單；CommandButton/
  Menu/Timer j=12、TextBox j=12/24/32、HScrollBar j=44 等
  與 `VB4_EVENT_SLOTS`（32 位 GT）吻合。事件名屬**推導**
  （16 位無 GT，`event_name_inferred=True` 明標），
  無對應槽位（Label/CheckBox/Image/外部控件 j=12、
  Form j=0x30 等）不猜名，計未知槽位。
- **類別鏈**：無表單記錄的鏈為類別物件鏈，記錄
  GUID=IID 資源 GUID 首 DWORD+1 可對名（45s `RGBCOLOR`、
  codead16 30 個 `*OBJ`）。方法槽位指向 stub+4
  （33 C9 入口）或屬性 thunk
  （`8B DC 36 81 47 04 2C 00 EA..`，目標未解）。
- **P-Code 編碼**：16 位 opcode 與 32 位不同——套 32 位
  opcode 表走訪約 88% 未知 word（如首 word 0x209B/0x161E/
  0x321B、末 word 0x1069）。無 VB40016.DLL 分派表證據，
  opcode 命名/指令長度未解，不假造反組譯敘述；改產出
  無損 word hex 清單 `pcode_listing.txt`。

## 量化（無 GT，結構數字）

| 樣本 | stub | 記錄 | 表單鏈 | 類別鏈 | 事件槽位 | 推導命名 | 未知槽位 | 一般程序 | P-Code bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nettimer | 30 | 46 | 2 | 0 | 26 | 21 | 5 | 4 | 25,370 |
| dblock | 42 | 49 | 3 | 0 | 26 | 23 | 3 | 16 | 13,030 |
| rolodial | 197 | 293 | 9 | 0 | 178 | 113 | 65 | 19 | 128,376 |
| 45s | 168 | 171 | 13 | 1 | 86 | 51 | 35 | 82 | 83,122 |
| pa16 | 353 | 391 | 21 | 0 | 264 | 196 | 68 | 89 | 91,298 |
| codead16 | 345 | 369 | 24 | 30 | 214 | 78 | 136 | 131 | 120,964 |
| **合計** | **1,135** | **1,319** | **72** | **31** | **794** | **482** | **312** | **341** | **462,160** |

Before：程序 0、事件名 0。After：如上。表單/控件不退步
（72 表單/1,483 控件，與第三十一輪 D 相同）。類別槽位
合計 146（stub+4 入口 64、屬性 thunk 82，皆 codead16/45s）。

## 實作接線

- 新增 `_vb4_16_scan_stubs`/`_vb4_16_scan_records`/
  `_vb4_16_attach_procs`/`_vb4_16_proc_body_lines`；
  `VBAnalysis` 新增 `vb4_16_procs`/`vb4_16_stats`。
- `analyze_vb4_16` 填 `form.extra["vb4_events"]`（含
  stub_seg/stub_off/slot/proc_size/cx、推導明標）、
  `form.event_handlers`、表單物件方法名、
  `vb4_general_procs`（cx=0x4000 池，含 referenced_by）。
- `decompile_to_source`（VB4-16）：.frm 事件程序體結構
  註解、新增 `VB4_16_GeneralProcs.bas`（未歸屬池骨架
  明標）與 `pcode_listing.txt`（全程序無損 word 清單）；
  README 更新推導/未解揭露。
- `format_report` 新增程序列舉/事件槽位/一般程序統計；
  `compile_mode_label`/`VB4_16BIT_MESSAGE`/
  `gui_code_view_availability` 更新（P-Code 檢視仍不可用，
  原因改為 opcode 命名未解並指向 listing）。

## 測試

- 新增 `tests/test_round32_b.py`：**55/55 PASS**
  （`VB6_TOOL=reports/round32_b_work/vb6_tool.py`）。
  覆蓋 6 支結構數字、表單/控件不退步、末 word、cx 分離、
  具體事件、未知槽位不猜名、類別鏈對名、decompile 產出。
- 回歸 `tests/test_round31_d.py`：**51/51 PASS**。

## 未解（明列，不假裝支援）

1. 16 位 P-Code opcode 命名/指令長度/敘述還原
   （需 VB40016.DLL 分派表或 GT 樣本；不套 32 位表）。
2. 未知事件槽位 312 支的事件名（Label/CheckBox/Option/
   Image/ListBox/ComboBox j=12、Form 0x50、外部控件槽位
   等；無 GT 不猜）。
3. 一般程序歸屬（表單私有/標準模組/類別方法同池）、
   程序名/簽名、模組名稱（PI module_count 已知、名稱
   未儲存）；類別方法名（TYPELIB 未解析）。
4. 屬性 thunk（82 支）EA 目標語意；描述子其餘欄位
   （w0/w1/w3…）語意未定案；cx 非 0x4000 值語意
   （疑 frame 大小，未定案）。
5. 外部控件完整屬性、MDIForm、繁中樣本、Windows 真機
   GUI 未測（同第三十一輪 D）。

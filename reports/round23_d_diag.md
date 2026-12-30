# VB6 反編譯器第二十三輪 D 線：PhotoDemon OOM 效能診斷與修復

樣本：`samples/r9_photodemon_PhotoDemon.exe`（9,263,104 B，Native，
536 物件／282 表單／17,476 方法）。只靜態分析、不執行樣本。
開發於 `reports/round23_d_work/vb6_tool.py` 副本，未改 `work/` 本體；
產出 `reports/round23_d.patch`（已驗證可套回原版逐位元組重現副本）。

量測環境注意：本 VM 4 核、8GB，與其他線並行，load average 一度
>30，牆鐘時間嚴重灌水；下表以 RSS 與 CPU 時間為準，牆鐘僅供參考。
本環境無 Capstone，走純 Python 反組譯路徑（`disassemble_native_simple`）。

## 根因（修前量測）

`analyze_vb6` 本身不耗記憶體：RSS 峰值 62.1MB。記憶體在
`decompile_to_source` 逐物件線性成長、永不釋放：

| 時點（修前，單獨跑） | 產出檔數 | RSS |
|---|---|---|
| analyze 完成 | 0 | 58.5MB |
| decompile 中 | 25 | 179MB |
| decompile 中 | 75 | 341MB |
| decompile 中 | 123 | 468MB |
| decompile 中 | 151 | 575MB |
| decompile 中 | 298 | 1036MB（VM 重啟中斷量測） |

約 +3.4MB／物件，外推 536 物件 >1.8GB；第二十一輪四路並行回歸
時於 151 檔被 OOM 殺（-9，1112.7s），與此斜率吻合。修前全程
未跑完（量測中 VM 重啟中斷於 298 檔／1036MB），不宣稱修前
單獨跑必然 OOM；確定的是線性成長不釋放、四路並行必爆。

逐物件保留、永不釋放的結構（靜態盤點＋堆疊取樣佐證）：

1. **`_calibrate_r8_cache`（主因之一）**：`calibrate_vtable_first_slot`
   以 `(method_names 快照 tuple, obs 計數 tuple)` 為鍵、整份 slot
   map 副本為值，無界快取於每個類別物件上。呼叫點是
   `recover_object_field_types` 的「每表單×每欄位×每類別」三重
   迴圈與表單分支的 class_slot_maps 建立，PhotoDemon 規模估計
   數十萬筆、每筆含鍵 tuple＋約 30 項 dict。
2. **`_class_slots_cache`（主因之一）**：`native_method_bodies_from_object`
   每物件各保留一份「全非表單物件 slot 表」（約 400 表×30 項），
   536 物件合計約 640 萬 dict 項。內容其實只取決於 all_objects
   方法名，與當前物件無關。
3. **無界 per-PE 快取**：`_xrefs_cache`（每方法×max_bytes 一筆）、
   `_resolve_string_va_cache`、`_litstr_cache`、`_const_pool_cache`、
   `_capstone_sizes_by_va`、`_vtable_slot_map_cache` 改名快照殘留；
   `_capstone_cache`/`_native_smart_cache` 上限 4000 筆、每筆上百
   insn dict，估計數百 MB。
4. **逐物件全量重建（時間）**：`va_to_name` 基礎表與 arity 跨物件
   名單每物件掃 all_objects 全部方法（536×17,476≈940 萬次）；
   `recover_object_field_types` 每表單重建 classes/name_freq
   （282×17,476）；`attach_fonts_from_stream` 每控件
   `data.find` 全檔掃描（只接受 0x80000 內命中、卻掃 9MB）；
   `generate_bas_source` 去重 `x not in lines` O(n²)；
   decompile 每表單複製 class/field 名單保留在物件上。

## 修法（通用、輸出等價為原則）

- calibrate 改不建表直接索引計分：slot s 在 first 下對應
  `method_names[(s-first)//4]`，與 `build_vtable_slot_map` 逐項
  等價（`(` 名稱佔槽不入表、`_2`→`Set` 轉換抽共用
  `_vtable_slot_name`）；只對最佳 first 建一次表。刪除無界快取。
- `_class_slots` 改 pe 共享一份；`va_to_name` 基礎表（classish/
  formish 兩版）與 arity 名單改 pe 共享、逐物件複製覆寫。
  失效鍵含 rename 版本號：`rename_procs_from_strings` 真改名時
  bump，確保模組改名後與原逐物件重建內容（含 va_to_name 鍵序）
  一致；arity 自身獨有名稱不填 0 的原語意以擁有者計數校正保留。
- `recover_object_field_types`：classes/name_freq 基礎表 pe 共享
  （自身排除以頻率校正，含同名物件一併排除的原口徑）、名稱權重
  `(name, fr)` 有界快取、hit 計數併入主迴圈（浮點加法順序不變）。
- 無界快取全部有界化（超限清空重算）：xrefs 8000、resolve_string
  20000、litstr 20000、const_pool 2048、capstone_sizes 4000、
  vtable_slot_map 32；capstone/smart 上限 4000→1500。
- `attach_fonts_from_stream` find 範圍截斷至 0x80000+len(needle)
  （原接受條件即 i≤0x80000，結果等價）。
- class/field 名單共享同一 list；`generate_bas_source` 去重改
  set 鏡像（順序與去重語意不變）。

已知行為差異（非輸出內容）：同一 analysis 物件重複 decompile 時，
原版部分 per-object 快取（class_slots 等）會沿用首次建表時的
舊方法名，修後共享快取在改名後重建、反映新名；單次 decompile
輸出與原版一致（下節驗證）。快取有界化在超限時重算，僅影響速度。

## 驗證

- 新測試 `reports/round23_d_work/test_round23_d.py` 11 項全過：
  calibrate 與修前邏輯隨機等價 300 組、無 `_calibrate_r8_cache`
  殘留、三種快取有界、attach_fonts 界外不配對、bas 去重、
  共享快取鍵數/物件不保留 class_slots、改名 bump 版本並重建、
  arity 自身獨有名不填 0。
- 輸出逐檔一致：
  - `r21_kcalc.exe`：產出樹 27 檔 `diff -rq` 全等。
  - `b_Othello.exe`（41 物件）：產出樹 93 檔全等；峰值 RSS
    311.5MB→186.9MB（-40%），decompile 牆鐘 114.2s→101.7s
    （並行負載下，僅供參考）。
  - PhotoDemon：修前量測產出的 298 檔，在修後完整產出中
    298/298 逐位元組相同（SHA-256 比對）。

## 修前／修後數字（PhotoDemon，--dump+decompile+evidence 等價路徑）

| | 修前 | 修後 |
|---|---|---|
| 結果 | 298 檔時 RSS 1036MB 仍線性成長（量測被 VM 重啟中斷）；第 21 輪四路並行於 151 檔 OOM -9 | **exit 0 完成**，decompile 寫出 795 檔（目錄共 815 檔含 .frx/evidence） |
| 峰值 RSS | >1036MB（未完成，外推 >1.8GB） | **242.3MB**（ru_maxrss；取樣峰值 237.6MB） |
| 同進度對照 | 298 檔／1036MB | 298 檔／約 230MB |
| analyze RSS | 58.5MB | 57.2MB（不變，analyze 本非瓶頸） |
| CPU 時間 | 298 檔時約 105s | 全程約 3 分鐘（程序 CPU；牆鐘 2347s 為多線並行灌水，不作效能宣稱） |

目標「<2GB 且 exit 0 完成」達成，峰值約為上限的 1/8。
剩餘熱點（修後堆疊取樣）：純 Python 反組譯
（`disassemble_native_simple`，本環境無 Capstone）與
`collect_me_field_vtable_calls`／`recover_native_simple_method`
為 CPU 主力，屬時間而非記憶體問題；RSS 於約 200 檔後平坦
（約 232MB），無線性成長。

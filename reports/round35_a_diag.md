# 第三十五輪 A 線診斷：VB1/VB2/VB3 缺 runtime 內建 operand 長度表 + tabblob 語意補深

日期：2027-01-01（Asia/Taipei）
範圍：只在 `reports/round35_a_work/` 工作副本修改；未改 `work/` 本體，未改 `original/`。
靜態分析邊界：樣本、VBX、runtime 只靜態讀取/模擬，未執行任何 exe/dll/ocx/VBX；未隨包散布 runtime dll 本體，只內嵌 operand 長度數字。

## 結論

1. VB1/VB2/VB3 缺 runtime 時，改以解碼器內建 operand 長度表解碼 token/P-Code；全 524 支同語料、同口徑量化，缺 runtime 改後與有 runtime 改後逐支完全一致（12 個量化欄位 0 支不同），desync 全 0。
2. SSList/SSCombo `(TabSettings)` tabblob 已由 raw 保留提升為語意解碼：TabScale、TabCharacter、TabPos(i)、TabType(i) 可匯出設計行，raw hex 仍保留；Indent 偏移與最大 tab 容量仍明標推定/未解。
3. T&C40 舊版 SS3D2 的 SSList prop64 以 i32 variant 整鏈走完才採，6 例 parse_error 消除；prop64 真名未解，不命名、不入主表。
4. 有 runtime 路徑零退步：改後有 runtime 與第三十四輪 A 量化共同欄位（statements/restored/partial/desyncs/procs/forms/controls）逐支 0 支不同。

## 基線與產出

| 檔案 | 基線 | 改後工作副本 |
|---|---:|---:|
| `vb6_tool.py` | 101,890 行，SHA-256 `d8e529ea97f1a7ba61eb731a12f26008ca678dc28254cece0f10dda107a25016` | 101,899 行，SHA-256 `1be367b20cf1cd3bb71f9569c14244f1763fd682d831dd2671a2764602bc738d` |
| `vb16_decoder.py` | 38,540 行，SHA-256 `1674ce200fd3bee115cf657618fa688c63e39307a5464dcd5762c45ddc97a190` | 39,109 行，SHA-256 `0588ee02caf5d8f23929af7ab7a5632b64eabb47bd01d99b9fcbe0e8ddba66f1` |

產出：

- `reports/round35_a.patch`：722 行、48,484 B；對 `work/` 基線（`round35_baseline/` 與 `work/` 逐位元相同）diff，含 `vb6_tool.py` 與 `vb16_decoder.py`。
- `tests/test_round35_a.py`：57/57 PASS（以工作副本環境變數實跑，SKIP 0）。
- 量化原始結果：`reports/round35_a_work/quant_before_without.json`、`quant_after_without.json`、`quant_after_with.json`；腳本 `quant_r35a.py`。

Patch 驗證：複製基線兩檔到暫存目錄，`patch -p1 < reports/round35_a.patch` 後與工作副本 `cmp` 逐位元相同，輸出 `PATCH_VERIFY_OK`。

## 缺 runtime：證據與作法

### 修前根因

- VB1 `decode_proc()` 在 `handlers=None` 時只認 `INLINE_TOKENS` 與 `OPLEN_OVERRIDE`，其餘 operand 長度未知即 desync。
- VB2/VB3 `_vb23_decode_segment()` 在 `handler is None` 時直接回傳空 token 層，程序/敘述/事件歸零。
- VB4-16 已有 `_VB4_OPLEN_EMBEDDED` 前例：以 runtime 靜態模擬產生 embedded oplen 表。本輪比照此先例，不散布 runtime dll。

### Token 普查（有 runtime，524 支）

語料清單同第三十四輪 A `quant_r34a.json` 的 524 支；runtime 靜態檔為 VB1 `vbrun100.dll`、VB2 `VBRUN200.DLL`、VB3 `VBRUN300.DLL`。

| 版本 | 樣本 | tokens | distinct token | procs | desync | interpreter segment |
|---|---:|---:|---:|---:|---:|---:|
| VB1 | 169 | 1,190,049 | 1,233 | 12,969 | 0 | 19,339 B，NEXT 樣式 259 處 |
| VB2 | 175 | 1,825,908 | 900 | 19,263 | 0 | 31,112 B，NEXT 樣式 332 處 |
| VB3 | 180 | 2,396,821 | 921 | 21,976 | 0 | 35,428 B，NEXT 樣式 339 處 |
| 合計 | 524 | 5,412,778 | — | 54,208 | 0 | — |

Embedded 表涵蓋「實際觀察 token ∪ 既有語意/override/inline 鍵」：

| 版本 | observed | 語意表鍵 | union 入表 | observed 不在語意表 | 語意表未 observed |
|---|---:|---:|---:|---:|---:|
| VB1 | 1,233 | 548 | 1,263 | 715 | 30 |
| VB2 | 900 | 945 | 946 | 1 | 46 |
| VB3 | 921 | 988 | 993 | 5 | 72 |
| 合計 | — | — | 3,202 | — | — |

作法：

- `_EMBEDDED_OPLEN` 依 oplen 分組、可讀列出 token；`_EmbeddedOplenHandler` 介面同既有 handler。
- 特殊形同有 runtime 路徑優先序：VB1 inline/override；VB2/VB3 string/jumptable/override。
- 表外 token 不猜：VB1 回 `None`、VB2/VB3 回 `-1`，呼叫端逐程序 desync 並明標 partial。
- 只在「缺 runtime/未指定/路徑不存在」時 fallback embedded；使用者指定配錯版或不可解析 runtime 時維持不使用、不退回 embedded，避免掩蓋指定錯誤檔案。
- `vb6_tool.py` 同步明標：`runtime_found=False`，降級訊息寫「缺 dll runtime：以解碼器內建 operand 長度表解碼……表外 token 逐程序 desync 明標 partial；程序名/控件類別推定處逐項明標」，不冒充找到 runtime。

明標推定/限制：

- VB1 有 113 種 observed token 位於 interpreter segment 之外，合計 206 次，範圍 `0x4e18`–`0xffe6`，多為 init/資料程序的資料 word 被當 token 解碼；其 oplen=0 是有 runtime 模擬器越界回退值，非 handler 證實。入表只為與有 runtime 行為一致，程式註解已明標。
- VB1 奇數/負 oplen token（`0x0836=1`、`0x0c23=1`、`0x1882=-1`、`0x372c=3`）鏡像有 runtime 行為，不自行修正。
- 新樣本家族若出現表外 token，仍會 desync/partial；這是誠實降級，不是完整 runtime 等價宣稱。

## 量化：before/after 同語料同口徑

口徑：解碼器敘述口徑，`restored / pseudo_statements`；無 ground truth，不是與原版原始碼一致率。分母為各列 statements。`parse_error` 本輪腳本計 VB1 controls 與 VB2/VB3 control_records 的 appearance parse_error；第三十四輪 A 舊腳本只有效計 VB1，因此全語料 parse_error 不可直接與舊 `0` 比較。VB1 parse_error 本輪仍為 0。

### 全 524 支

| 情境 | statements（分母） | restored | restored % | partial | desyncs | procs | tokens | known | events | calls_named | forms | controls | parse_error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 修前缺 runtime | 520 | 0 | 0.00% | 0 | 15,589 | 12,969 | 12,969 | 12,969 | 0 | 0 | 3,760 | 70,781 | 1,464 |
| 改後缺 runtime | 823,416 | 781,675 | 94.93% | 1,473 | 0 | 54,208 | 5,412,778 | 5,412,559 | 30,465 | 73,449 | 3,760 | 70,781 | 1,458 |
| 改後有 runtime | 823,416 | 781,675 | 94.93% | 1,473 | 0 | 54,208 | 5,412,778 | 5,412,559 | 30,465 | 73,449 | 3,760 | 70,781 | 1,458 |

逐支確認：改後缺 runtime vs 改後有 runtime，524 支在 statements/restored/partial/desyncs/procs/tokens/known/events/calls_named/forms/controls/parse_error 12 欄位 0 支不同；524/524 `embedded=True`。改後有 runtime vs 第三十四輪 A 有 runtime，共同欄位 statements/restored/partial/desyncs/procs/forms/controls 逐支 0 支不同，零退步。

### 分版（缺 runtime before → after）

| 版本 | 樣本 | statements | restored | restored % | desyncs | procs | tokens | events | parse_error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| VB1 before | 169 | 520 | 0 | 0.00% | 12,449 | 12,969 | 12,969 | 0 | 0 |
| VB1 after | 169 | 214,329 | 173,900 | 81.14% | 0 | 12,969 | 1,190,049 | 0 | 0 |
| VB2 before | 175 | 0 | 0 | —（分母 0） | 1,522 | 0 | 0 | 0 | 272 |
| VB2 after | 175 | 270,494 | 270,143 | 99.87% | 0 | 19,263 | 1,825,908 | 14,507 | 266 |
| VB3 before | 180 | 0 | 0 | —（分母 0） | 1,618 | 0 | 0 | 0 | 1,192 |
| VB3 after | 180 | 338,593 | 337,632 | 99.72% | 0 | 21,976 | 2,396,821 | 15,958 | 1,192 |

### 主 31 支（缺 runtime before → after）

| 範圍 | 樣本 | statements | restored | restored % | desyncs | procs | tokens | events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 主31 before | 31 | 30 | 0 | 0.00% | 1,383 | 1,301 | 1,301 | 0 |
| 主31 after | 31 | 46,496 | 42,402 | 91.19% | 0 | 2,507 | 291,368 | 854 |
| 主11 VB1 before | 11 | 30 | 0 | 0.00% | 1,271 | 1,301 | 1,301 | 0 |
| 主11 VB1 after | 11 | 19,773 | 15,686 | 79.33% | 0 | 1,301 | 108,621 | 0 |
| 主9 VB2 after | 9 | 6,834 | 6,827 | 99.90% | 0 | 436 | 41,785 | 255 |
| 主11 VB3 after | 11 | 19,889 | 19,889 | 100.00% | 0 | 770 | 140,962 | 599 |

程序名/事件推定改善的量化面：缺 runtime 時 events 由 0 → 30,465、calls_named 由 0 → 73,449、VB2/VB3 procs 由 0 → 41,239（19,263+21,976）。程序名與控件類別本身的推定分級未因 embedded 表消失，仍逐項明標。

## tabblob：證據與作法

### 普查

全 524 支只有 8 支含 SSList/SSCombo，共 67 個控件實例、15 種不同 blob：

| 版本 | SSList | SSCombo | 合計 |
|---|---:|---:|---:|
| VB1 | 17 | 7 | 24 |
| VB2 | 22 | 18 | 40 |
| VB3 | 1 | 2 | 3 |
| 合計 | 40 | 27 | 67 |

67/67 都有 tabblob，首 u16 皆為 53，屬性串流整鏈可走完（T&C40 6 例需 prop64 variant，見下）。鄰近 TabScale/TabCharacter/Indent/TabPos/TabType 個別屬性槽在 67 例中皆未另外儲存，資料只在 `(TabSettings)` blob 內。

預設 blob 52 例：`35000109` 後接全零至 53 bytes。非預設例：TabPos 非零值 13 組嚴格遞增；TabType 值僅 0/1 且與 TabPos 逐項對齊，含全 Soft 與首項 Soft、其餘 Hard 例；最多 7 項。

### SS3D2.VBX 靜態字串證據

只靜態讀字串，未執行。關鍵字串：

- `TabType must be either 0 (Soft) or 1 (Hard)`
- `TabPos must be between 0 and 32767`
- `Indent must be between 0 and 500`
- TabScale 枚舉：`0 - No Tabs`、`1 - Avg. Char.`、`2 - Pixels`、`3 - Twips`
- TabType 枚舉：`0 - Soft`、`1 - Hard`
- MODEL 名序含 `(TabSettings)`、`TabScale`、`TabCharacter`、`Indent`、`TabPos`、`TabType`。

### 推定結構（已實作）

| offset | 欄位 | 證據/分級 |
|---:|---|---|
| 0 | u16 總長（含自身 2B） | 67/67 = 53 且整鏈走完；以 str 讀長度會多吃 1B |
| 2 | u8 `TabScale` | 值 1/2/3；scale=1 時 TabPos 為 5..102 小整數（Avg. Char.），scale=3 唯一例 TabPos=2300（Twips），scale=2 唯一例無 TabPos（Pixels 僅枚舉+單位合理性） |
| 3 | u16 `TabCharacter` | 值 9 Tab、44 `,`、58 `:`、126 `~`、236、237；型別表同槽 u16 |
| 5 | u16 `Indent` | 推定：67/67 皆 0，無非零例；位置由 MODEL 序與 TabPos 起點 offset 7 反推 |
| 7 起 | i16 `TabPos` 陣列 | 非零嚴格遞增；值域字串 0..32767 |
| 39 起 | u8 `TabType` 陣列 | 值僅 0/1，與 TabPos 對齊 |

容量未解：TabPos 區至 TabType 起點 32B = 16 槽，TabType 區至 blob 尾 14 槽；可能是 16+14 槽，也可能是各 14 槽加 4B 保留。67 例最多 7 項，無法區分，不宣稱最大 tab 數。entries 以 TabPos 尾零裁剪計數；TabPos=0 本身合法，尾零與未設定無法區分，已明標。

實作：

- `_decode_tabblob(blob)` 回傳 size、tab_scale/name、tab_character/char、indent 與 `indent_confidence`、tab_pos_slots、tab_type_slots、entries、capacity 未解說明。
- `_fp_parse_props_once()` 的 tabblob 分支讀首 u16 總長；合理範圍 7..4096 且不越串流尾才消費，否則 honest parse fail，不退回固定 53 硬吃。值形狀 `("tabblob", raw_hex, decoded_dict)`，raw 保留。
- `_exp_prop_lines()` 匯出 `TabScale`、`TabCharacter`、非零時 `Indent`（明標 offset inferred）、逐項 `TabPos(i)`/`TabType(i)`，並保留 `(TabSettings) raw` hex 註解；統計 `resolved_by_kind["tabsettings_decoded"]` 分開計，不計入 restored 灌分。

量化（67 實例）：entries 合計 37 項；匯出行合計 275 行；67/67 計 `exported_named` 與 `resolved_props` 各 1（以單一 tabblob prop 為分母，不與敘述 restored 混算）。

### SSList prop64 variant

T&C40（VB2）6 個 SSList 修前 `unknown VBX:SSList prop 64`；其 SS3D2.VBX 為 72,720 B 舊版，與 BONDS 版 89,408 B 不同版。串流尾為 `3f 00`（Case=0）後接 `40 <i32>` 再接 `ff0d` 事件尾，值 3/9/14/21/22/22。新增 `_FP_PROP_VARIANTS["VBX:SSList"]=[{64:"i32"}]`：主表走不完才試、整鏈走完才採並明標 `VARIANT`；prop64 真名未解，不命名、不入主表。全語料 parse_error 因此 1,464 → 1,458（T&C40 42 → 36，其餘逐支不變）。

## 測試

- 新測試 `tests/test_round35_a.py`：57/57 PASS、SKIP 0（`VB16_DECODER`/`VB6_TOOL` 指向工作副本）。涵蓋 tabblob 預設/逗號/全 Soft/首項 Soft/Twips/Pixels/7 項、異常 size、匯出行與統計、prop64 variant、embedded 表計數與全表 operand_len、未知 token、缺 runtime/配錯/不可解析、VB1/VB2/VB3 真樣本有/無 runtime totals 等價、vb6_tool 降級訊息與方法數。
- 既有 `tests/test_round34_a.py`：46 PASS / 0 FAIL（工作副本解碼器）。
- 既有 `tests/test_round33_a.py`：46/49 PASS，3 FAIL 皆為舊缺 runtime 斷言需整合更新，不是退步：
  - `vb2_nort_degraded`：舊斷言要求含「未支援」；新訊息為 embedded 明標。
  - `vb2_nort_no_methods`：舊斷言要求方法數 0；新行為 HANGEM 缺 runtime 方法數 28，與有 runtime 相同。
  - `vb3_boomjam_degraded`：舊斷言要求 errors 含「VB3」與「未支援」；新訊息為 embedded 明標，方法數 1。
  整合時應更新這 3 條斷言為 embedded 行為，不可為了舊斷言保留錯誤訊息或壓掉方法還原。
- `py_compile`：工作副本兩檔與新測試皆通過。

## 未解事項

1. Embedded 表外 token：新樣本家族變體仍 desync/partial；需新證據擴表，不猜 oplen。
2. VB1 超出 interpreter segment 的 113 種 token oplen=0 為 simulation fallback，非 handler 證實。
3. tabblob `Indent` offset 5 為推定（67 例皆 0）；最大 tab 容量未解（16+14 槽 vs 14 槽+4B 保留）；TabPos 尾零與未設定無法區分；scale=2 Pixels 無非空 TabPos 例。
4. SSList prop64 真名未解；只保留 i32 值與 VARIANT 明標。
5. 程序名/控件類別推定分級未消失；embedded 只補 operand 長度，不證實名稱。
6. VB2/VB3 control_records parse_error 仍有 1,458（VB2 266、VB3 1,192；本輪計數口徑含 VB2/VB3，VB1 為 0），非本輪 tabblob/缺 runtime 範圍，未宣稱歸零。
7. Windows 真機 GUI 未測；IDE 實開匯出專案未測。真機/IDE 驗證需張書維在 Windows 實測。

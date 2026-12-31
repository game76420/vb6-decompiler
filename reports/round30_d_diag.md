# 第三十輪 D 線診斷：UC 構成繪製字體/前景繼承（第二十九輪 fail 3 修復）＋第三十輪量化腳本

日期：2026-12-31。張書維指示「Fail3請解決」：第二十九輪
UC 字體/前景繼承 fail 3 本輪修到 fail 0，量化證明。
主程式本體 `work/vb6_tool.py` 未改；修復只在副本
`reports/round30_d_work/vb6_tool.py`（90,383 行，SHA-256
`3734b507…e3bb`），patch `reports/round30_d.patch`
（224 行，SHA-256 `bffc6332…afd`，對 `round30_baseline/`
`patch -p1` 實測套用、cmp 全等）。基線
`round30_baseline/vb6_tool.py` 90,252 行 SHA-256
`dbe86208…a24`。樣本只靜態分析、絕不執行；計數誠實，
approx 不算 correct，不改量測口徑。

## 結論

- fail 3 → **0**：r29_wenote ucDTPicker1 font＋fore_color
  2 例、r29_colorcontrols ColorSelector1 font 1 例全修。
  兩支先行量化（R21 final full＋R25-M1 同口徑）：
  wenote 492/4/2 → **494/4/0**（den=498 不變）；
  colorcontrols 401/49/1 → **402/49/0**（den=451 不變）。
  correct +3 恰為 fail 轉正，無 den 變化、無其他 item 變化。
- 全 219 支 before/after 逐支對照見 §3（before 為
  round29_final.json full 列：工具 SHA 與 round30_baseline
  全等、同量測實跑快取；after 為副本六分片實跑）。

## 1. GT 證據與繼承規則定案

fail 根因（round29_d_diag §4）：構成控件以自身設計字體
繪製，實例 Font/ForeColor 未傳播。逐構成控件類別查 GT
原始碼（samples/r29_wenote_source、r29_colorcontrols_source）：

- **ucDTPicker**（.ctl）：Font/ForeColor/BackColor 以
  `MappingInfo=txtInput` 映射至 intrinsic TextBox
  txtInput；`UserControl_ReadProperties` 以屬性袋
  `txtInput.ForeColor=ReadProperty("ForeColor",…)`、
  `Set txtInput.Font=ReadProperty("Font",Ambient.Font)`
  覆寫 txtInput 設計值（MS Sans Serif 8.25、ForeColor
  &H00F9894D）。實例 ucDTPicker1 明示微软雅黑 9.75、
  ForeColor 4210752（#404040），故構成文字應以實例值繪製。
- **LabelW/ComboBoxW/CheckBoxW**（Unicode UC）：ReadProperties
  `Set PropFont=.ReadProperty("Font",Nothing)`，Nothing 時
  `Set PropFont=Ambient.Font`；WriteProperties 只在與
  Ambient 不同時寫出。→ 巢狀 UC 構成控件無明示 Font 時
  繼承 ambient（容器 UC 的 Font），明示者保留。
  ColorSelector 定義 root Font=Segoe UI 9，實例
  ColorSelector1 無 Font 屬性；構成 lblMode 明示
  Segoe UI 7.2（保留，繪製 7），cboColorSystem 無明示
  Font → 繼承 Segoe UI 9。
- **ComboBoxW Style=2**（DropDownList）：設計模式
  （Ambient.UserMode=False）加入 `Ambient.DisplayName`
  項目並選取，設計期顯示構成控件名稱；intrinsic
  ComboBox 預設 Text=Name 同語意。舊版下拉 glyph 不含
  ComboBoxW 後綴且無文字，ColorSelector 表面唯一文字
  只剩 lblMode 7.2，命中不了定義字體清單 Segoe UI 9。

通用規則（只看屬性真值與構成控件類別，不看樣本名）：
(a) 實例明示 Font/ForeColor 覆寫 intrinsic 文字構成
控件（TextBox/Label/ComboBox/ListBox/CommandButton/
CheckBox/OptionButton/Frame）——MappingInfo 映射目標
的通用形狀；(b) 無明示字體/前景的構成控件繼承 ambient
（實例明示值優先，其次 UC 定義 root Font/ForeColor，
R19 ambient 規則擴充至 root）；(c) 巢狀 UC 明示
字體/前景保留，並作為其構成控件的 ambient 遞迴；
實例明示值穿透無明示巢狀 UC；(d) 構成下拉
ComboBox/ComboBoxW Style=2 無文字時設計期顯示名稱，
下拉 glyph 含 ComboBoxW 後綴。

收窄紀錄：葉型 UC 下拉實例（非構成控件）Style=2 顯示
名稱曾實作，量化造成 caption_text correct→approx 4 例
退步（den+4 font approx），已移除、維持舊行為明標；
構成控件下拉名稱不新增量測項、無退步。

## 2. 修改範圍

只動 UC 構成繪製（`_draw_uc_kids` ambient 參數遞迴＋
下拉 glyph 後綴），不動解析、不動量測。90,252 →
90,383 行（+131，含註解）。

## 3. 全 219 支量化 before/after

口徑 R21 final full＋R25-M1，approx 不算 correct
（conservative 列：correct 含 classifier cons 469）。
before：`round29_final.json` full 列，工具 SHA-256
`dbe86208…a24` 與 round30_baseline 全等、同量測實跑
快取（明標，非本線重跑全量）；after：副本六分片實跑
（`round30_d_work/quantify_full_s0..5.json`，1+43+43+
43+44+45=219 支）。合併結果
`round30_d_work/quantify_merged.json`（round30 量化
腳本 merge 產出，before 分片檔由 round29 列依同分片
規則拆分）。

| 集合 | before | after（副本） |
|---|---|---|
| 全 219 支 | 137,266/4,150/**3**，den=141,419，97.06% | **137,269/4,150/0**，den=141,419，**97.07%** |

逐支對照：219 支中僅 2 支有差異，恰為 fail 轉正，
其餘 217 支 correct/approx/fail/den/cons 全等，
無退步、den 不變：

- r29_wenote 492/4/2 → 494/4/0（font +1、fore_color +1）
- r29_colorcontrols 401/49/1 → 402/49/0（font +1）

after fail 清單為空。

## 4. 第三十輪量化腳本

`reports/round30_final_quantify.py`：沿用 R21 final
full＋R25-M1 口徑，集合 all219＋vb4new 分開報
（VB4 樣本清單整合時填 `VB4_SPECS` 或
`reports/round30_vb4_specs.json`，格式
`[{"label","binary","gt"}]`，另報 all219_vb4 合計；
label 與 all219 重複會 assert）。before/full 兩模式
shard 實跑＋merge；本輪無量測口徑變更，
measureonly=before、drawonly=full 明標推導不另列。
基線驗證：`shard --mode before --shard 1 --only
r29_wenote` 以基線實跑，結果 492/4/2 den=498 與
round29_final 同支列全等（`quantify_before_validate.json`）；
merge 以 before/after 分片檔實跑產出 §3 合併 JSON，
VB4 清單為空時 vb4new 不列、all219_vb4=all219。

## Tests

`tests/test_round30_d.py` 7 項（副本實跑，unittest）：
真樣本 wenote（txtInput 文字微软雅黑 10/#404040）、
colorcontrols（cboColorSystem Segoe UI 9＋Mode: 保留 7）、
合成實例覆寫 intrinsic、root ambient 繼承、巢狀 UC
明示保留、Style≠2 不顯示名稱、量化腳本集合介面。
全 7 項實跑通過（68s；初跑 harness 缺系統色常數
1 項 error，補 AnnAssign 常數抽取後全過）。

## 交付檔

- `reports/round30_d.patch`（224 行，對 round30_baseline，
  a/vb6_tool.py b/vb6_tool.py）
- `reports/round30_d_diag.md`（本檔）
- `reports/round30_final_quantify.py`（第三十輪量化，
  VB4 介面待整合填清單）
- `tests/test_round30_d.py`（7 項）
- `reports/round30_d_work/`（副本、apply_patch.py、
  量化 JSON/log）

## 未解

- 葉型 UC 下拉實例 Style=2 設計名稱未繪（量化退步
  收窄，維持 approx，非 fail）。
- 實例 Font 映射至 owner-drawn 表面或非 intrinsic
  構成控件的 UC 無靜態證據區分，規則 (a) 為
  MappingInfo 通用形狀推定；全 219 支量化無退步
  為其驗證邊界，VB4 新樣本待整合量化再驗。
- Windows 真機/GUI、付費版未實測。

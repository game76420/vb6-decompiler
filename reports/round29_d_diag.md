# 第二十九輪 D 線診斷：新樣本 31 支（P-Code 4＋VB5 3＋MonthView 新實例）＋MonthView 顏色誤讀修復＋零尺寸 UC 圖示框

日期：2026-12-31。主程式本體 `work/vb6_tool.py` 未改
（88,814 行，SHA-256 `7774ad8e…a654`，與
`round29_baseline/` 全等）；修復只在副本
`reports/round29_d_work/vb6_tool.py`（88,843 行，SHA-256
`8bd9a40586c677f22c42d1ef4826142cc995bc4a8a7c7a88d1f2a7ebc4f579f2`），
patch `reports/round29_d.patch`（96 行，SHA-256
`e8feb8bb3ca73d452451ccae38661e62463f3704ff1a3e6ca27088cceaa43468`，
對基線副本 `patch -p1` 實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行；不下載破解/付費軟體本體；
競品 repo（HexIDE、VBLens、vb6-recovery 等）只見搜尋
結果、未看核心、未取樣本。

## 結論

- 新真樣本 **31 支**（全附原始碼 GT；VB6 Native 24＋
  VB6 P-Code 4＋VB5 3，與既有 193 支全雜湊無重複），
  清單/來源/雜湊/授權見 `samples/SAMPLES_R29.md`。
  分母與既有集合分開報。探測 397 repo、60 包有
  exe+GT、靜態探測 99 支二進位。
- 量化（R21 final full＋R25-M1，approx/candidate 不算
  correct）：before（基線）**7457/145/7、den=7609、
  98.00%**；full（副本）**7461/149/3、den=7613、
  98.00%**。fail 7→3（零尺寸 UC 圖示框修 4 例）；
  den+4/approx+4 為圖示框「UC」文字指令新增量測項，
  明標不灌分；correct+4 為 size 轉正。
- **MonthView 新編譯樣本取得**（r29_homefinance，
  含 DTPicker/DataGrid/DataCombo），推翻舊顏色讀法
  並修復（§2）。繁中 P-Code、FlatScrollBar 新編譯
  樣本**仍未取得**（查證見 SAMPLES_R29.md）。

## 1. 新樣本與量化

來源重點：ahmadalibaloch/home-finance-vb6（MonthView/
DTPicker）、EduardoVB/ColorControls（Unicode UC 全組）、
JoseMLiza/ucJLAnchor、antoniolosada/EscrutinioML
（西文 P-Code 2）、cyberzilla/czSocket（P-Code 1）、
xonoer 大摆锤（簡中 P-Code）、crazyurus/font-setting
與 sysdzw/WeNote（charset 134）、VBGAMER45/cPopMenu
（VB5 全組）、mika76/vb6-modernizr、Steema/TeeMaps、
Gagniuc 三支、Rizky 三支等。逐支數字見
SAMPLES_R29.md 表格。

approx 145 殘餘主因：未知 OCX 佔位框（LabelW 17、
TextBoxW 7、ucList 6、ComboBoxW 4、PopMenu 4 等）、
locale 預設字體推定宋体 9.0 未轉正 29（charset 134
樣本無明示字體控件）、有字體無文字指令 30、OCX
內部近似繪製（DataGrid 11、DataCombo 6 等）。
fail 7：零尺寸 UC size 4（已修）、UC 字體/前景 3
（未修，§4）。

## 2. OCX 內部：MonthView 顏色固定偏移（通用根因）

HomeFinance MonthView1 GT：ForeColor=65535、
BackColor=-2147483633、MonthBackColor=8421376、
TitleBackColor=49344、TrailingForeColor=33023、
MaxSelCount=366、Appearance=0、ShowToday=0、
MultiSelect=-1、MonthColumns=4、MonthRows=3、
CurrentDate=39183。四實例（ADC/Scheduler/VH/
HomeFinance）blob 逐 dword 對照：

- **Fore/BackColor 為固定 +144/+148**（四例 GT 全等）。
  舊法 GUID 錨定 gi-24/gi-20 在三色非預設時誤讀
  MonthBack/TitleBack（HomeFinance 舊解析 fore=
  8421376、back=49344，皆錯；量化未爆 fail 是因
  fore/back 項目未涵蓋該控件，明標）。改固定偏移。
- +152 起若非結束標記 0xBDECDE1F，+156/+160/+164
  依序 MonthBack/TitleBack/TrailingForeColor
  （單實例 GT 全等，列 candidate 不升解析值）。
- +120 高字 MaxSelCount：366（GT 明示）對其餘三例
  7（預設），兩值定案升 `max_sel_count`。
- +36 旗標 HomeFinance 0x9A1 對 Scheduler 0x888
  差 bits 0/3/5/8，GT 差異含 Appearance 0/1、
  MultiSelect、MonthColumns/Rows 等多項同向，
  無法分離；ShowToday/ShowWeekNumbers 仍雙 False，
  位元順序維持 candidate。Appearance/StartOfWeek
  仍未定位（StartOfWeek GT 為垃圾值慣例）。

## 3. 零尺寸 UC 圖示框＋證據 kind 擴充

1. **零尺寸 UC size fail 4 例**（czSocket×3、
   EyeDropper×1）：GT 無 Width/Height
   （InvisibleAtRuntime），定義含 Label/Image 構成
   控件時舊版走子控件分支畫 0x0。修法：kind=uc
   且 w=h=0 且無 caption/text 一律 32px 圖示框
   （不看 surface kids）。fail 4→0。
2. **證據 kind 擴充**（只看屬性鍵、非類別名，
   ColorControls GT 核對）：caption+autosize→label
   （LabelW 17 例）、maxlength→edit（TextBoxW
   7 例）、caption+value+style→check（CheckBoxW
   1 例）。caption 單獨（CommandButtonW）、style
   單獨（ComboBoxW）不判定。class_appearance
   量測口徑不變，仍 approx，不宣稱 % 提升。

## 4. 字體度量

- charset 134（GB2312）新證據：fontsetting GT
  21 例、WeNote 22 例，解析字體名/字級/charset
  與 GT 對照（測試含 charset134 實例）；微软雅黑
  9.75、宋体 9 等。locale 預設宋体推定 29 筆
  量測維持 approx 未轉正，不硬湊。
- 未修 fail 3：ColorSelector1 UC 文字字體未命中
  定義清單（Segoe UI 9）、ucDTPicker1 期望實例
  字體微软雅黑 9.75 與 ForeColor #404040 未套用
  （構成控件以自身字體繪製，實例 Font/ForeColor
  未傳播至構成文字）。通用修法需動 UC 構成繪製
  字體繼承，影響面大，本線不做、明標未解。
- 字體 MAE 口徑本線未重跑，不宣稱改善。

## Tests

- 新增 `tests/test_round29_d.py` 9 項（副本執行，
  unittest）：MonthView 合成 blob 三色/無三色、
  真樣本 HomeFinance、證據 kind 三組＋歧義不判定、
  P-Code 4 支、VB5、charset134、零尺寸 UC。
  全 9 項實跑全過（104s）。
- 量化腳本 `round29_d_work/quantify_r29.py`（沿用
  round28 口徑與 harness），baseline/patched JSON
  存 work 目錄。

## 交付檔

- `reports/round29_d.patch`（96 行，對 round29_baseline，
  路徑 a/vb6_tool.py b/vb6_tool.py）
- `reports/round29_d_diag.md`（本檔）
- `tests/test_round29_d.py`（9 項）
- `samples/SAMPLES_R29.md`＋`samples/r29_*.exe|ocx|dll`
  （31 支）＋`samples/r29_*_source/`（GT）
- `reports/round29_d_work/`（副本、量化 JSON、搜尋/
  下載/探測紀錄 search*.json/dl_meta.json/probe.json、
  安裝/量化腳本）

整合提示：quantify_r29.py SPECS 已指向 samples/，
整合者把 r29new31 併入全量集合時分母約 +7613
（patched 口徑）；MonthView 顏色修復影響既有
ADC/Scheduler/VH 解析值不變（固定偏移與舊錨定
同值），僅三色非預設實例更正。

## 未解

- 繁中 P-Code、FlatScrollBar 新編譯樣本未取得；
  MonthView ShowToday/ShowWeekNumbers 位元順序、
  Appearance/StartOfWeek、MonthColumns/Rows 槽位
  未分離（+124=13、+32=40 僅單例 raw）。
- UC 構成文字字體/前景繼承 fail 3（ColorSelector、
  ucDTPicker），未修。
- ComboBoxW/CommandButtonW/PopMenu/ucList 等
  證據不足維持佔位框；字體 MAE 未重跑；
  Windows 真機/GUI、付費版未實測。

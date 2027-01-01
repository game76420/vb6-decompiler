# 第三十一輪 C 線診斷：新真樣本 30 支（FlatScrollBar 取得、繁中 P-Code 未取得）＋VB4 Timer/Caption/DLL 三修復

日期：2026-12-31。主程式本體 `work/vb6_tool.py` 未改
（92,814 行，SHA-256 `6f26114d…7ca`，與 `round31_baseline/`
全等）；修復只在副本 `reports/round31_c_work/vb6_tool.py`
（SHA-256 `3e0dc306fdf3214c75617e601f65d478a2797d3212e87e632418a4e9b7a65b25`），
patch `reports/round31_c.patch`（81 行，SHA-256
`b4cf39f521208bb8841c3896c197513c31c87736342b78327b05f5dcfbe846cf`，
對基線副本 `patch -p1` 實測套用、cmp 全等、py_compile 通過）。
樣本只靜態分析、絕不執行；不下載破解/付費軟體本體；
競品 repo（HexIDE 等）只見搜尋結果、未下載未看核心。

## 結論

- 新真樣本 **30 支**（與既有 231 支全雜湊無重複），清單/來源/
  雜湊/授權見 `samples/SAMPLES_R31.md`。附 GT 量化 18 支
  ＋bitvectr（VB4 DLL 無表單 den=0）＋無 GT 靜態 9 支
  ＋VB4-16 附 GT 2 支（只偵測）。探測規模：GitHub repo 搜尋
  36 查詢、code search 10 查詢、候選 64 repo 下載探測、
  DiscMaster Tech Arsenal 3 basic/ 11 包。
- 量化（R21 final full＋R25-M1，approx/candidate 不算
  correct）：baseline **16732/325/3、den=17060、98.08%**；
  patched **16741/321/0、den=17062、98.12%**。fail 3→0。
  分母 +2（planman +4、sd −2，Caption 垃圾清除後量測項
  增減，明標不灌分）。r31c_nightmare 4.48MB 超前輪 3MB
  探測上限，不進分母、列靜態（52 表單/6062 控件）。
- **FlatScrollBar 新編譯樣本取得**（r31c_mapedit 2 實例）；
  **繁中 P-Code 仍未取得**（查證見 SAMPLES_R31.md，替代為
  繁中 Native GT r31c_cdiubeatup den=1265、99.45%）。

## 1. FlatScrollBar 新實例（wavesoft/glorylands MapEdit）

- vScroll1：解析 Min=0/Max=1/Value=0/Appearance=1、幾何
  3900/0/255/1455，與 GT 同名控件逐值全等（GT Orientation
  為垃圾值 1179648，慣例明標）。Appearance=1 為新值域實例
  （舊三例 1/2/2）。
- scrlValue：Max=32767、Appearance=1、Small/Large candidate
  [10,1]；GT 較舊版為 scrlAtt（Max=100、LargeChange=10、
  Value=100），版本差明標，不作 GT 全等宣稱。candidate
  [10,1] 與舊版 LargeChange=10 同向，順序仍未定案。
- 兩實例皆垂直、Orientation candidate 0；Orientation/Arrows
  分離仍需橫向實例，未解維持 candidate。
- PSC 17 個 FlatScrollBar 候選 repo 全原始碼-only（明列於
  SAMPLES_R31.md 排除節）。

## 2. fail 3 根因與修復（通用規則，非樣本專用）

1. **VB4 Timer 幾何未解析**（planman Timer1 position+size
   fail）：cls11 不在 `_VB4_GEO_TAG`，Left/Top/Interval
   全 0。原始記錄解碼：tag7=Left i32、tag8=Top i32、
   FF03=Interval i32，PlanMan（3840/600/1）與 SD
   （1680/720/1000）GT 兩實例逐值全等。修法：cls11 專用
   tag 解析＋設計尺寸 480×480 圖示慣例。planman
   318/19/2 den339 → 326/17/0 den343。
2. **VB4 Caption tag0 誤讀 OCX blob**（sd prgWork
   caption_text fail）：字節掃描在外部控件 blob 內找到
   巧合 tag0，讀出含控制字元的垃圾 Caption（SSPanel/
   Image/Timer 亦同）。修法：Caption 候選須
   `_is_printable_text` 且非 `_caption_garbage`，拒絕後
   繼續掃描；真 Caption（©、西文）不誤殺（測試含）。
   sd 250/14/1 den265 → 251/12/0 den263。SSPanel 真
   Caption（PlanMan/Logan SDC）在 blob 內未還原，維持
   approx 不冒充。
3. **VB4 OLE DLL header 定位**（bitvectr 簽名驗證失敗）：
   DLL 入口為 DllMain wrapper，push header VA 不在首指令；
   header 本體合法（字串 BITVECTR/Project1、表 VA 全在
   映像內）。修法：`parse_vb4_header_dict` 掃入口 32B 內
   push imm32 並驗簽名（與 `find_vb4_header_offset` 同法）。
   bitvectr 正確解析 project_name=Project1、0 表單
   （類別模組 DLL，GT FRM 為測試表單不在 DLL 內，den=0）。

## 3. 回歸

- 舊 VB4 GT 6 支（r30c_easyc/milltime/dswin、r30a_atomic/
  3dmaze/ezftp）：baseline 6333/28/0 den6361 → patched
  6334/28/0 den6362（3dmaze +1 correct/den+1，Caption
  項轉正），無退步、fail 維持 0。
- 新樣本其餘 16 支 patched 與 baseline 逐支全等。
- 無 GT 靜態 9 支解析不崩潰（VB4 align32/copycode/
  codead32/pa32project/easyrg32、VB5 certify、VB6 OCX
  exlimiter/bpmcontrol、nightmare）。

## 4. 未解

- 繁中 P-Code 真樣本仍未取得（本輪查證過程見
  SAMPLES_R31.md）；繁中 Native 已有 den1265 GT。
- FlatScrollBar Orientation/Arrows 分離、Small/LargeChange
  順序：新實例皆垂直，未定案維持 candidate。
- VB4 大專案表單解析率：planman 8/31、sd 6/23 表單
  （GT 表單多於 exe 內表單，版本差與解析缺口未分離，
  明標）；copycode 13/15、codead32 22/22、pa32 21/21。
- VB4-16 附 GT 2 支只偵測（NE 解析排後續）。
- approx 321 殘餘主因：sfe 未知 OCX/字體推定、vbman
  demos locale 字體推定（0x804）、SSPanel 等未知類別
  佔位框。未逐項攻，誠實列出。
- 下載大包 dreamd（64.6MB）/glorylands（47.9MB）zip
  雜湊記錄後已刪除省空間，來源 URL＋SHA-256 在
  SAMPLES_R31.md，可重下驗證；其餘留 `samples/_dl_r31c/`。

## Tests

- 新增 `tests/test_round31_c.py` 18 項（script-style，
  預設指 C 線副本，`VB6_TOOL` 可改指整合版）：FlatScrollBar
  2 實例、繁中 cdiu、VB4 Timer 兩 GT、Caption 垃圾過濾
  ＋真 Caption 保留、VB4 DLL header、VB4-16 偵測、
  無 GT 靜態 5 支。實跑 **18/18 PASS**。
- 量化腳本 `reports/round31_c_work/quantify_r31.py`
  （沿用 R29 口徑 harness），baseline/patched JSON 與
  VB4 回歸 JSON 存 work 目錄。

# 第三十三輪 C 線診斷：樣本盤點與分版本量化口徑/基線

日期：2027-01-01。只靜態分析、絕不執行樣本；未改
`work/vb6_tool.py`（本線只新增 reports/ 下四檔）。

產出：

- `reports/round33_c_samples.md`（+ `.json` 全雜湊）：819 支盤點
- `reports/round33_quantify_versions.py`：inventory / baseline /
  gui-split 三模式量化腳本
- `reports/round33_quantify_versions_baseline.json`：基線實跑逐支
- `reports/round33_gui_split.json`：round32 GUI 量化分版拆分

## 1. 樣本盤點（819 支，路徑去重；雜湊重複 2 組）

版本判定：NE module reference 表 / PE import 目錄正式匯入的
runtime 名（VBRUN100/200/300、VB40016、VB40032、MSVBVM50/60）；
僅 2 支匯入表被加殼遮蔽退回字串掃描、明標推定
（r19_tw_1cbackup=VB5、tw_EasyCal=VB6）。

| 版本 | 樣本 | 有 GT（原始碼） | 無 GT | 來源 |
|---|---:|---:|---:|---|
| VB1 | 165 | 0 | 165 | 解碼器語料（quant_v40 plan） |
| VB2 | 170 | 0 | 170 | 解碼器語料 |
| VB3 | 175 | 0 | 175 | 解碼器語料 174 + r32_boomjam_vb3 |
| VB4-16 | 31 | 2 | 29 | old11 + v39/v40 blind 各 6 + r31d 6 + r31c_vb4dde 2（GT） |
| VB4-32 | 22 | 13 | 9 | vb6_decompiler/samples |
| VB5 | 20 | 12 | 8 | vb6_decompiler/samples |
| VB6 | 236 | 209 | 27 | vb6_decompiler/samples |

雜湊重複 2 組（同檔多路徑，量化只計一次）：
Kr00l_VBCCR18.OCX = b_VBCCR18.OCX；
r30a_3dmaze.exe = r30c_3dmaze.exe。
逐支版本/大小/SHA-256（md 列前 16 碼、json 全碼）/判定證據/
GT/來源見 `round33_c_samples.md`。解碼器語料逐支 archive 來源
（identifier/URL/zip 雜湊）在各輪 `work_v*/{e,f}_blind/sources.json`，
盤點表列 group+路徑不重抄。

## 2. 分版本量化口徑（與既有 GUI 量化相容、不同口徑不混算）

三套口徑分開報，**不合成單一「全版本解讀率」**：

- **A. GUI GT 口徑（VB4-32/VB5/VB6）**：沿用 round21 final full
  + R25-M1（`round32_final_quantify.py`）。分母 = 量測項總數
  （逐控件 existence/position/size/caption/font/color/
  class_appearance、z_order_pairs 等），correct/approx/fail
  三分，approx/candidate 不算 correct。raw 與 conservative
  （classifier_cons 移入 correct）並列，同 round32 定義。
  無 GT 樣本不進分母，只報結構數字。
- **B. 解碼器敘述口徑（VB1/2/3，無 GT）**：restored /
  pseudo_statements（BOS 切敘述、偽 Basic 嚴格還原句/總敘述句）。
  VB1 另報 Strict-A 同分母與可執行分母。附 desync（token 流
  失步次數，0 = 每程序 token 對齊到底）、token 未知率
  (tokens−known)/tokens、表單/控件/程序數。無 GT，
  **不是與原版原始碼一致率**，不可宣稱正確率。
- **C. VB4-16 口徑（無 GT，另列不與 B 混算）**：thunk
  resolved/thunks、token 語意證實/推定/未知、proven_oplen/
  tokens、desync、偽 Basic BOS restored/statements 與 sub
  敘述、wrapper 程序三組分開報（分母不同）。

整合後工具跑法：`round33_quantify_versions.py baseline
--tool <整合工具>` 要求工具提供 `analyze(exe, runtime) -> dict`
（含 `totals`）介面，同集合同口徑實跑；未提供時腳本明標
未量測並以非零碼結束，不假裝。GUI 口徑整合後仍走
`round32_final_quantify.py`，再以本腳本 `gui-split` 分版。

## 3. 基線數字

### 3.1 VB1/2/3（解碼器核心直接實跑，vb1_decoder.py
SHA-256 df871c01…391c，errors 0）

主集 main31 實跑與 quant_v40 逐數吻合（VB2 99.88%、VB3 100%）：

| 版本 | 支 | 表單 | 控件 | 程序 | token | token未知 | desync | restored/敘述 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| VB1 | 11 | 77 | 1,345（記錄） | 1,301/1,301 | 108,621 | 0（0%） | 0 | 15,686/19,773 = 79.33% |
| VB2 | 9 | 47 | 719 | 436/436 | 41,785 | 0（0%） | 0 | 6,826/6,834 = 99.88% |
| VB3 | 11 | 49 | 1,032 | 770/770 | 140,962 | 0（0%） | 0 | 19,889/19,889 = 100.00% |

VB1 Strict-A：同分母 14,369/19,773 = 72.67%；
可執行分母 14,369/15,686 = 91.60%（雙口徑並列，不混算）。

全語料 509 支引用 quant_v40（同解碼器、main31 實跑吻合為證；
`baseline --full509` 可全量重跑）：VB1 165 支
172,713/212,729 = 81.19%、VB2 170 支 268,799/269,228 = 99.84%、
VB3 174 支 311,085/313,192 = 99.33%，desync 全 0，
表單 1,053/1,345/1,288、控件 16,603/31,612/21,313、
程序 12,808/19,114/20,835，parse_error 62（全在 VB1）。

### 3.2 VB4-16（29 支實跑：old11+v39blind6+v40blind6+r31d6，errors 0）

| 指標 | 數字 |
|---|---|
| 表單 / 控件 / 程序(thunk) | 204 / 3,697 / 2,252 |
| thunk resolved | 2,215/2,252 = 98.36%（未解 37） |
| token | 172,344；語意證實 167,781（97.35%）/推定 2,384/未知 2,179（1.264%） |
| proven_oplen | 172,274/172,344（推定長度 70） |
| desync | 0 |
| 偽 Basic BOS | 3,779/5,272 = 71.68% |
| 偽 Basic sub 敘述 | 18,800/23,170 = 81.14%（另口徑） |
| wrapper 程序 | 1,356 支、BOS 2,841/4,065（另列） |
| 事件綁定命名證實 | 1,248/1,248 |

分組：old11 BOS 949/1,232=77.0%、v39blind 339/531=63.9%、
v40blind 113/179=63.1%、r31d（vb6 專案樣本、首次以解碼器跑）
2,378/3,330=71.4%，r31d 表單 72/控件 1,483 與
SAMPLES_R31D.md 結構數字吻合（交叉驗證）。
r31c_vb4dde 2 支附 GT 未跑（只偵測定位，GT 可作後續
VB4-16 唯一 GT 對照，建議整合輪納入）。

### 3.3 VB4-32/VB5/VB6（round32_final.json 258 支拆分引用）

分版依二進位靜態 import 判定（256 支 PE import 證實、
2 支字串推定）；三版分母合計 166,512、conservative correct
合計 161,966，與 round32 全集逐數吻合。

| 版本 | 支 | correct/approx/fail（raw） | raw% | conservative% |
|---|---:|---|---:|---:|
| VB4-32 | 11 | 7,097/69/0 den=7,166 | 99.04 | 99.19 |
| VB5 | 19 | 15,405/120/0 den=15,525 | 99.23 | 99.33 |
| VB6 | 228 | 138,834/4,987/0 den=143,821 | 96.53 | 96.95 |
| 合計 | 258 | 161,336/5,176/0 den=166,512 | 96.89 | 97.27 |

註：round32_final.json `sets_note` 寫 all244 為舊敘述，
實際 rows 258 支（219+vb4 6+r31c 19+r32new 14），本拆分以
rows 實數為準。VB4-32 量化集 11 支（盤點 22 支中附 GT 者
13 支、去重後 11 支進分母）；VB5 19/20、VB6 228/236 進分母，
其餘無 GT 或 den=0 不進分母（明標非灌分）。

## 4. 未解/建議（給整合線）

- 整合工具須提供 `analyze(exe,runtime)->{totals,...}` 相容
  介面（或 shim），本腳本 baseline 才能同口徑量整合版；
  目前 vb6_tool.py 只有 analyze_vb6，NE 路徑介面未定。
- VB1-3/VB4-16 無 GT（除 vb4dde 2 支），敘述口徑不可與
  GUI GT 口徑平均或相加；對外報表須三表分列。
- VB4-16 未解 thunk 37、語意未知 2,179（1.264%）為整合後
  第一優先量化追蹤項；r31d 6 支已可作 vb6 專案內回歸集。

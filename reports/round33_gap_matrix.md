# VB6 反編譯器第三十三輪差距矩陣：VB1–VB6 覆蓋

日期：2027-01-01。競品欄為 VB Decompiler 廠商公開宣稱
（未實測付費版，不宣稱超越）；我們欄為實測。基底
`round32_gap_matrix.md`（22 項：已有 12／部分 10／未做 0，
本輪未改該 22 項判定）。本輪主軸：VB1–VB4-16 從
「僅偵測/部分」推進到核心整合，逐版程度如下。
三套量化口徑分列不混算（C 線口徑）：GUI GT 口徑
（VB4-32/5/6）、解碼器敘述口徑（VB1/2/3，無 GT，
不是與原版原始碼一致率）、VB4-16 口徑（無 GT）。

## VB1–VB6 逐版覆蓋矩陣

| 版本 | 偵測 | 表單/控件 designer | 程序/事件 | 偽 Basic | 反組譯檢視 | decompile 匯出 | 量化（分口徑） | 程度 |
|---|---|---|---|---|---|---|---|---|
| VB1 (VBRUN100) | 已有（NE 正式匯入） | 已有（vb16_decoder 轉換） | 已有（事件推定明標） | 已有（partial 明標） | 未支援明標 | .vbp/.frm/.frx/.bas | 解碼器口徑主11支 restored 79.33%（Strict-A 72.67%/可執行 91.60% 雙口徑）；全165支 81.19%，desync 0 | 部分（缺 runtime 覆蓋低明標；程序名推定） |
| VB2 (VBRUN200) | 已有 | 已有 | 已有（程序名推定明標） | 已有 | 未支援明標 | .MAK+.FRM/.FRX/.BAS+.vbp骨架明標 | 主9支 99.88%；全170支 99.84%，desync 0 | 已有（缺 runtime 只切分表單/控件降級明標） |
| VB3 (VBRUN300) | 已有 | 已有 | 已有（程序名推定明標） | 已有 | 未支援明標 | .MAK+.FRM/.FRX/.BAS+.vbp骨架明標 | 主11支 100.00%；全174支 99.33%，desync 0 | 已有（缺 runtime 降級明標） |
| VB4-16 (VB40016) | 已有 | 已有（GUITable/designer） | 已有（1,135 支列舉、事件槽位推導 482/794） | 已有（B 線 stack 偽 Basic + A 線解碼器容器） | 已有（逐 token opcode 反組譯） | .vbp/.frm/.bas+pcode_listing+pseudo_basic+解碼器子目錄 | B 線6支 token 命名 97.59%（證實96.18/推定1.41）、敘述嚴口徑71.05%；C 線29支 thunk 98.36%、BOS 71.68%（另口徑不混算） | 部分（未知 token 2.41%、真名/簽名28支未解、wrapper 未列舉） |
| VB4-32 (VB40032) | 已有 | 已有 | 已有 | 部分 | 已有（命名856/860） | .vbp/.frm/.bas | GUI GT 口徑 99.04% raw/99.19% conservative（11支） | 部分（程序歸屬/簽名無證據不假造） |
| VB5 (MSVBVM50) | 已有 | 已有 | 已有 | 部分 | 已有 | .vbp/.frm/.bas/.cls | GUI GT 99.23%/99.33%（19支） | 已有（Native 部分反編譯為啟發式） |
| VB6 (MSVBVM60) | 已有 | 已有 | 已有 | 部分 | 已有 | .vbp/.frm/.bas/.cls | GUI GT 96.53%/96.95%（228支） | 已有（Native/.NET 部分，見22項矩陣） |

## 本輪變化（相對第32輪）

- VB1/2/3：「僅偵測」→ 核心整合（A 線 vb16_decoder
  同目錄模組隨包、MIT LICENSE 附帶；缺模組/runtime
  降級明標不崩潰）。
- VB4-16：「opcode 命名未解」→ 命名 97.59%/反組譯/
  偽 Basic（B 線，VB40016 handler 證據；未知
  UNKNOWN_XXXX 明標不猜）。
- GUI/CLI 七版版本明示、--vb-version、designer
  fallback 虛線近似框（D 線）。
- 分版本量化口徑與 819 支盤點（C 線）。

## 未解（誠實明標）

- VB1 parse_error 62（全語料口徑）；VB2/3 缺 runtime
  token 層未還原；VB1–3 程序名/控件類別推定處明標，
  IDE 實開未測，不宣稱可直接編譯。
- VB4-16 未知 token 全域176種、方法/成員/變數真名、
  一般程序歸屬、簽名未解28支、wrapper 程序未列舉、
  assembly_mismatches 923/stack_residuals 607。
- 繁中 P-Code 樣本未取得；Windows 真機 GUI 未測
  （Xvfb 截圖驗證）。
- 22 項競品矩陣維持已有12/部分10/未做0（本輪未攻，
  不灌升格）；付費版未實測，不宣稱超越。

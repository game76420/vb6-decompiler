# 第三十四輪 B 線報告：VB4-16 未知 token 176 種攻堅

日期：2027-01-01。只改副本 `reports/round34_b_work/vb6_tool.py`
（100,210 → 100,831 行），未動 `work/`。產出
`reports/round34_b.patch`（768 行，a/b 路徑 -p1，已驗證套用到
`round34_baseline/vb6_tool.py` 後與副本逐位元一致，副本
SHA-256 `f5b955f6…53f8b`）與 `tests/test_round34_b.py`
（24/24 PASS）。樣本與 VB40016.DLL 只靜態分析、絕不執行；
無原始碼 GT，只報結構/命名數字，不宣稱正確率。未打包。

## 結論

未知 token **176 種 / 1,998 次 → 3 種 / 3 次**（0004/FF4A/
0006，各 1 次，皆在 1077 之後，疑似錯誤處理入口/資料，
明標不猜）。6 支真樣本：token 82,901 → 82,463（分母變小
是 operand 不再被誤切為 token，見下，不灌水）、命名
80,903（97.59%）→ **82,460（99.996%：證實 82,280 /
99.778%、推定 180 / 0.218%）**、proven-oplen 98.43% →
99.998%、敘述嚴口徑 restored 2,462/3,465（71.05%）→
**3,290/3,465（94.95%）**、子敘述 10,313/13,645（75.58%）
→ 11,139/11,368（97.99%）、desync 0。語意表 287
（證實 253/推定 34）→ 409（365/44）；oplen 表 277 → 422。

## 根因與證據（逐支）

176 種未知分三類，逐支盤點留存
`round34_b_work/unknown_before.txt`、`sim_unknown.txt`、
`handlers_unknown.txt`、`handlers2.txt`：

1. **解碼器 v41 A 已證實、主工具未同步（48 種 / 1,030 次）**：
   同專案 vb1_decoder 第四十一輪 A 以 VB40016 seg4 handler
   靜態反組譯證實的語意表（359 項）比主工具多 72 項、
   升級 27 項（dispatch late-bound 家族、variant_bool_local、
   ReDim、For Long、Byte/Float member、runtime_push 等）。
   本線機械移植該 update 區塊＋輔助表（SET_OBJ/
   VARIANT_ASSIGN/RUNTIME_CALLS/BINOP_SIZE/CONVERT_SIZE/
   DISPATCH 12 形狀）＋render 分支。誠實降級 3 支：
   13B4/460D/45D4 在解碼器註解自承「推定不計」卻標證實，
   本線改推定。
2. **真 handler 未命名（47 種 / 356 次）**：本線逐支反組譯
   VB40016 seg4 handler 分類 42 種（第一批）＋oplen 補表後
   浮現的 8 種（第二批：3CA6/1AA5/1CF8/175B/360D/22DD/
   2C16/476B）。例：17C3/17D9 CByte 範圍檢查、203A/3709/
   37EE/2B89 Byte load、20B9/3781/2C16 Byte store、
   25A7/25B8/25EA For/Next Variant（type dispatch tail
   add si,6 定 oplen4）、2395/23EA For/Next Long Step、
   22DD/22F3 For/Next Byte、4163 param_prep array
   （110c bounds+114b scale，oplen0）、14CC branch_variant。
   證實=handler 直接支持 stack effect+operand+操作；
   helper/member 身分未解者推定明標，不計 restored。
3. **非 handler 碎片（81 種 / 612 次）**：0000/0001/0006 與
   ASCII 字串碎片（646E='nd'、6120='a ' 等）不是 handler
   入口，是前一 token oplen 未知被 DP 推定 tiling 誤切的
   operand。根因修法：以 embedded oplen 表同一產製法
   （handler SI 符號模擬，VB40016 seg4 靜態）補 138 項
   oplen（3A00/3A2C oplen2、2D15/2DB6 dispatch oplen6、
   2D69 oplen8 等），另 8 項 tail 反組譯定案。補表後
   碎片被 operand 吸收，token 總數 82,901→82,463。
   ASCII 碎片不命名（測試斷言 2065/646E 仍 None）。

附帶修正（解碼器 v41 A 證據）：For/Next 分支目標
pos+8→pos+6（舊差 2）、Resume 目標 pos+4→pos+2、
On Error Resume Next 證實、branch_helper 3B4C/3B8C
渲染、BOS label、lit_var_typed 3344/3349 值渲染、
set_obj/variant_assign 新 shape。source-safe ASCII 對照
補 9 條（dispatch 真名未解、物件參數準備等）。

## 量化（6 支真樣本，無 GT，同口徑）

口徑同第三十三輪 B：token=DP tiling 指令；命名=語意表
有名稱（證實/推定分計）；proven-oplen=operand 長度來自
embedded oplen/ret 表；敘述嚴口徑=BOS 切分、段內非 BOS
token 全 proven-oplen 且語意證實、渲染未 mark_bad 才計
restored。分母變化明列：token 減少 438 是 operand 誤切
消除，非刪除樣本；敘述分母 3,465 不變。

| 樣本 | token 前→後 | 命名後（證實/推定） | 未知前→後 | distinct 未知後 | 敘述 restored 前→後 |
|---|---|---|---|---|---|
| nettimer | 4,465→4,444 | 4,442（4,420/22） | 94→2 | 2 | 76/124→110/124 |
| dblock | 2,410→2,383 | 2,383（2,376/7） | 55→0 | 0 | 101/124→119/124 |
| rolodial | 19,817→19,695 | 19,695（19,655/40） | 620→0 | 0 | 528/739→692/739 |
| 45s | 15,414→15,398 | 15,398（15,377/21） | 127→0 | 0 | 113/196→184/196 |
| pa16 | 18,857→18,725 | 18,724（18,675/49） | 669→1 | 1 | 610/816→776/816 |
| codead16 | 21,938→21,818 | 21,818（21,777/41） | 433→0 | 0 | 1,034/1,466→1,409/1,466 |
| **合計** | **82,901→82,463** | **82,460（82,280/180）** | **1,998→3** | **全域 176→3** | **2,462→3,290 / 3,465** |

- 結構化：If 1,093→1,422（Else 246→293）、For/Next
  39→232、Select 28→38、Do 2→6；保留 GoTo 561→480、
  If-GoTo 708→392（For 目標修正＋dispatch 渲染所致）。
- call_far 2,586→2,588（import 1,842→1,844、native 744）；
  method 3,020、vtable IID 4,854→4,855（tiling 修正後
  多解出 2 支 call_far，非灌水，明列）。
- 診斷：assembly_mismatches 923→773、stack_residuals
  607→690（上升明標：新渲染分支 stack 尺寸模型未定案，
  不否決 restored，同既有口徑；待後續輪攻 size model）。
- 程序 1,135、desync 0、簽名未解 28 支不變。

## 真名/歸屬

member/method 真名仍未解（同解碼器 v41 B 結論：runtime
seg50 名表與 vtable slot 序對應未證實，不猜名）。本線
推進的是歸屬身分：dispatch 家族（2D58/2D69/2DF2/2F9D/
3029 等 12 形狀）現渲染為
`current_obj.member_<desc>(args) ' late-bound dispatch，
member 真名未解`，descriptor operand 身分保留；
variant_bool_local/runtime_* helper 身分未解明標。
IID 身分證實（解碼器 v41 B 的表單描述子鏈法）未移植，
屬後續輪（需主工具表單描述子對應接線）。

## 測試與整合注意

- 新增 `tests/test_round34_b.py` 24/24 PASS（表本體、
  降級、ASCII 不命名、6 支量化、desync 0）。
- `tests/test_round33_b.py` 對副本 40 PASS / 31 FAIL，
  失敗全為本輪取代的舊斷言（表大小 277/287、3A00 未知
  合成案例、6 支舊量化、call_far 合計、source-safe 已
  修復待整合重跑確認），整合時需更新該檔斷言並註明
  R34 B 證據。Windows 真機 GUI 未測。

## 未解（明列）

1. 未知 token 3 次/3 種（0004/FF4A/0006，皆在 1077 後；
   1077 handler fallthrough 1083 讀 [si]，串流 operand
   卻是下一 token，疑錯誤處理入口/資料，無證據不猜）。
2. 推定語意 180 次（44 種表項）：helper/member 身分、
   For Variant/Byte 渲染、param_prep 形狀等，待 GT 或
   更多 handler 證據。
3. member/method/變數真名、一般程序歸屬、簽名未解
   28 支、wrapper 未列舉（同前輪，未在本線範圍）。
4. stack_residuals 690 上升、assembly_mismatches 773：
   size model 填充規則未定案。
5. 繁中 P-Code 樣本、Windows 真機 GUI 未測。

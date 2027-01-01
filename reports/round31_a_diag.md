# 第三十一輪 A 線診斷：VB4-32 opcode 命名與事件未還原 7 支

日期：2026-12-31  
基線：`round31_baseline/vb6_tool.py`（SHA-256 `6f26114d951aff58e12f0baef69e0eb550ed031ca9b17741d1a26d476d8087ca`）  
副本：`reports/round31_a_work/vb6_tool.py`（未修改 `work/vb6_tool.py`）  
Patch：`reports/round31_a.patch`  
測試：`tests/test_round31_a.py`（9/9 PASS）

VB40032.DLL 與所有樣本 exe/dll 均只做靜態分析，未執行、未載入。

## 結論

| 項目 | 基線實算 | 本輪 | 變化 |
|---|---:|---:|---:|
| VB4 有效 opcode | 860 | 860 | — |
| 入表 opcode | 859 | 860 | +1（`0x1B2=Stop`） |
| 已命名 | 321 | **856** | **+535** |
| 證實 | —（基線未分級） | **661** | — |
| 推定 | — | **195** | — |
| 未命名 | 539（含未入表 `0x1B2`） | **4** | -535 |
| 舊名更正 | — | **24** | 見下表 |
| GT 事件還原 | 249/256 | **253/256** | +4 |

重要數字落差：round30 報告與程式訊息寫「已命名 326/860」，但基線
`_PCODE_TABLE_VB4_RAW` 逐行實算只有 **321** 支非 `VB4_XXXX` 名稱。
本輪前後比較以實算 321 為準，不沿用 326 灌分；程式訊息已改為
由 `vb4_opcode_name_counts()` 動態計算。

## Opcode 命名方法與證據

### 單調序列對齊

VB4 有效 opcode 序列與 VB5 FB–FF 有效 opcode 序列順序對應：
初期 VB4 index 約等於 VB5 FB 第二位元組，之後因 VB5 插入新
opcode（VarBool 比較、Record/UDT、RaiseEvent、Assert 等）逐步
漂移，約 `0x180` 後多數為 VB5 unified index = VB4 op + 272。

本輪以無名稱 anchor 的單調序列對齊驗證，避免循環論證：

- A 序列：VB4 有效 860 支（含 `0x1B2`）。
- B 序列：VB5 unified 256–1331 有效 889 支。
- Handler 相似度：以工具內建 x86 decoder 靜態 CFG walk
  VB40032.DLL 與 msvbvm50.dll handler，正規化 dispatch tail、
  大位址與 direct call/jump target 後，以 token sequence
  `SequenceMatcher.ratio()` 計分；operand 長度相容性納入
  match score，gap 代表 VB4-only 或 VB5 插入。
- 對齊結果：850 pairs；基線已知命名 321 支中 314 支被配對，
  其中 **279 支與基線名稱完全相同**。其餘 mismatch 多為基線
  粗名/錯名（本輪更正 24 支）、VB4 特有編碼（LitSmallI2、
  LitStrInline）或通用名保留（ExitProc、Bos）。
- 相似度分布（850 pairs）：`>=0.9` 247、`0.7–0.9` 434、
  `0.5–0.7` 110、`<0.5` 59。低相似度不必然錯配：例如
  ImpAdCall 家族 VB4 handler 簡化為 `call *(%esi)`、VB5 有
  import 查表與 stack check，已知錨點 `0x312 ImpAdCallI4`
  exact 但 sim 僅 0.138，證明家族位置與鄰近 anchor 必須一併看。

### 證據分級（程式內 `VB4_OPCODE_EVIDENCE`）

- **證實（661）**：對齊 sim `>=0.7` 且 operand 長度相同；
  或 handler/GT 直接證據（LitSmallI2_0..10、LitStrInline、
  ExitProc、Bos、ParmAry1St、CVec2Var、`0x401/0x402`
  StAryMove/StAryCopy handler 結構等）。
- **推定（195）**：sim `<0.7`、operand 編碼長度不同
  （如 ImpAd/LateMem/VCall/New/CastAd 家族 VB4 多一 WORD）、
  或主要靠家族位置與鄰近 anchor 支持。推定名稱已入表供
  反組譯/反編譯使用，但不宣稱逐支 GT 核對。
- **未命名（4）**：`0x0E3`、`0x2EF`、`0x3F9`、`0x406`，
  明標 `VB4_XXXX`，不猜名。

### 不採對齊名的例外

- `0x149–0x153 LitSmallI2_0..10`：VB4 特有小整數編碼，
  對齊強配 CStr2Uni 等（sim 0.22–0.40），保留原名。
- `0x3AF LitStrInline`：VB4 inline UTF-16 字串，保留原名。
- `0x15E ExitProc`：對齊 VB5 `ExitProcHresult`（sim 0.897），
  但 VB4 所有程序共用此結束 opcode，保留通用名。
- `0x1B4 Bos` / `0x400 Bos`：兩者 handler VA 與 size 完全
  相同；`0x400` 依 handler 相同證據命名 Bos（分級推定，
  因對齊位置為 LargeBos、別名成因未解）。
- `0x3B6 LitVarStrInline`：對齊 VB5 `LitVarStr`（sim 0.105），
  但 VB4 handler 設定 Variant 型別 8、指標指向 inline
  UTF-16 資料，樣本字串可直接讀出，故命名
  `LitVarStrInline` 並補 decompile/simulator 處理，分級推定。
- `0x260 MemLdUI1`：VB5 表名 `MemLdUI1h%` 正規化為
  `MemLdUI1`。
- `0x407 Ary1LdRfVargParam`：尾段對齊 `ZeroRetValVar`
  sim 0.167 不可靠，保留原名。
- `0x406`：對齊 `ZeroRetVal` sim 0.400，handler 僅寫 0 到
  stack byte，證據不足，列未命名。

### `0x1B2=Stop` 入表

對齊位置 `0x1B1 Error -> FCC1 Error`、`0x1B2 -> FCC2 Stop`、
`0x1B3 Erase -> FCC3 Erase`，前後 anchor 完美；VB4 handler
跳至 helper，結構與 VB5 Stop helper 相似（push 0x30、call、
push 0x9c68、call error helper）。名稱證據強，size=2 為推定
（handler 不回 dispatch，長度不影響執行，但走訪需要）。
分級：推定。

### 舊名更正 24 支

| Opcode | 基線名 | 本輪名 | sim / 證據 |
|---|---|---|---|
| 056 | LeI2 | LtI2 | 0.889 |
| 084 | AddR8 | AddR4 | 0.800 |
| 10F | CI4I2 | CI4UI1 | 0.889 |
| 18B | Ary1LdRf | Ary1LdPr | 0.769 |
| 1B8 | Error | End | 0.833；milltime salir_Click 本體與 GT `End` 一致 |
| 1D6 | ILdRf | FLdRfVar | 0.800 |
| 1D9 | FLdR4 | FLdFPR4 | 0.750 |
| 1DC | ILdRf | FLdRfVar | 0.800 |
| 1E4 | FStCy | FStR8 | 0.800 |
| 20C | FLdI4 | FLdR4 | 0.750 |
| 21E | IStDargAdFunc | IStDargUnkFunc | 0.660 |
| 264 | MemLdI4 | MemLdR8 | 0.600 |
| 274 | MemStI4 | MemStCy | 0.600 |
| 2BE | ExitForCollObj | ExitForAryVar | 0.513 |
| 308 | VCallAd | VCallStr | 0.714 |
| 388 | LateIdCall | LateMemCall | 0.755 |
| 389 | LateIdLdVar | LateMemLdVar | 0.778 |
| 38A | LateIdCallLdVar | LateMemCallLdVar | 0.750 |
| 38B | LateIdSt | LateMemSt | 0.744 |
| 38D | LateIdStAd | LateMemStAd | 0.711 |
| 3A2 | FFreeStr | FFreeVar | 0.960 |
| 3A3 | FFreeVar | FFreeStr | 0.917 |
| 3AD | LitR8 | LitR8FP | 0.857 |
| 401 | StAryCopy | StAryMove | handler 結構同 VB5 StAryMove |

註：`0x388–0x38D` 與 `0x390–0x395` 原本同名 LateId*；
對齊顯示前組為 LateMem 家族（operand 較 LateId 組小一 WORD，
與 VB5 LateMem/LateId 差異一致），後組才是 LateId。

### 樣本走訪與反編譯覆蓋

四支 VB4 樣本 140 程序、32,057 指令：未知 0、邊界 exact
140/140，與基線相同（長度表未改，僅加 `0x1B2`）。
已命名指令覆蓋率由基線 67.8–81.8% 提升至四支皆 100%
（樣本未使用未命名 4 支）；decompile 註解行大幅下降：

| 樣本 | 指令 | 基線未命名指令 | 本輪未命名指令 | 基線註解行 | 本輪註解行 |
|---|---:|---:|---:|---:|---:|
| 3DMAZE.EXE | 17,997 | 3,996 | 0 | 4,953 | 3,678 |
| CALENDAR.EXE | 6,085 | 1,957 | 0 | 1,873 | 861 |
| FTP.EXE | 1,548 | 357 | 0 | 546 | 295 |
| SUBMARINE.EXE | 6,427 | 1,167 | 0 | 1,556 | 1,160 |

正確率未逐支 GT 核對；推定 195 支仍可能有型別寬度變體
同名或家族內錯位，須以 GT 程序上下文抽查持續驗證。

## 事件未還原 7 支逐支結果

### 1–3. dswin Dir1_Change / Dir1_LostFocus / Drive1_Change：已修

根因：`VB4_GUID_CLASS` 把 Dir/Drive 寫反。Designer class
DriveListBox=16、DirListBox=17、FileListBox=18，runtime GUID
首位元組公式 `0x1A + class*8` 得 Drive=`0x9A`、Dir=`0xA2`、
File=`0xAA`。修正 GUID 對應並新增槽位：

- `DriveListBox 0x2C = Change`
- `DirListBox 0x2C = Change`
- `DirListBox 0x4C = LostFocus`

證據：dswin 單一樣本 GT 控件索引、stub VA 順序與 GT 程序
順序、程序大小（Drive1_Change 含 On Error 最大）交叉驗證；
槽位證據樣本數為 1，明標。

### 4. dswin EyePiece Form_Paint：已修

根因：form record GUID 是 GuiTable UUID **首 DWORD +2（含進位）**，
不是首位元組 +2。EyePiece UUID `fe6112ad...`，record GUID
`006212ad...`，舊比對漏歸屬。修正為
`u32(guid,0) == (u32(uuid,0)+2) & 0xFFFFFFFF and guid[4:]==uuid[4:]`。
此通用修正亦使無 GT 樣本 siemu 事件 56 -> 60、未知槽位
7 -> 5、未歸屬槽位 10 -> 8。

### 5–6. milltime Form_Activate / adelante_Click：GT/exe 版本差，不假造

GT 為 `0.00331 Alpha`，exe 字串為 `0.00330 Alpha`；GT
Form_Activate 字串在 exe 中不存在，adelante 控件存在但 record
槽位為空，Form record 無 Activate 槽。未引用 3 支 stub 皆
`ecx=0x1111`、ProcSize=2、僅 ExitProc 空程序，非空本體不在
exe 內。判定版本差，不列已還原。

### 7. dswin Logs Grid1_RowColChange：仍未解（OCX 空 handler）

GT 本體為空；Grid1 為 `MSGrid.Grid` OCX，不在 intrinsic
record 掃描範圍。dswin 有 1 支未綁定空 stub
（`ecx=0x1111`、ProcSize=2），但無證據唯一歸屬
Grid1_RowColChange，不猜名。

### 通用訊息修正

分析訊息新增未引用 stub 分類：`ecx=0x1111` 未綁定事件數與
空程序（ProcSize=2）數，明示不猜事件名。全部 VB4 樣本驗證：
被事件槽位引用的 stub 從不為 `ecx=0x1111`（siemu 2 支被引用
空程序 ecx 非 0x1111 除外之一般情形），`ecx=0x1111` 為未綁定
一般/空程序標記。

### 事件數字

| 樣本 | 基線事件 | 本輪事件 | 未知槽位 | 未歸屬槽位 |
|---|---:|---:|---:|---:|
| 3dmaze | 18 | 18 | 0 | 0 |
| easyc | 119 | 119 | 0 | 0 |
| milltime | 5 | 5 | 0 | 0 |
| dswin | 108 | **112** | 0 | **0**（基線 4） |
| blakes7（無 GT） | 3 | 3 | 1 | 0 |
| puffer（無 GT） | 4 | 4 | 1 | 0 |
| siemu（無 GT） | 56 | **60** | 5（基線 7） | 8（基線 10） |

GT 分母口徑：原始 GT 253/256（98.8%）；剩餘 3 支中
milltime 2 支屬 GT/exe 版本差（exe 無本體），Grid1 1 支屬
OCX 空 handler 未綁定。若排除版本差 2 支，為 253/254，
唯一未還原為 Grid1_RowColChange。

## 測試

- 新測試 `tests/test_round31_a.py`：**9/9 PASS**（opcode 計數/
  分級、Stop、代表性更正、LitVarStrInline 合成、四樣本走訪、
  dswin/milltime/siemu 事件、VB5/VB6 回歸）。
- 既有 `tests/test_round30_b.py` 以副本執行：12/13 PASS，
  唯一失敗為舊斷言 `len(ops)==859`（本輪入表 860），整合時
  需更新該斷言；未修改既有測試。
- 既有 `tests/test_round30_c.py` 以副本執行：34/36 PASS，
  失敗為 dswin 事件舊預期 108（本輪 112）與 siemu 舊預期
  56（本輪 60），整合時需更新；未修改既有測試。
- VB5/VB6 opcode 表計數不變（1146/1166），VB6 反組譯抽驗不變。
- Windows 真機 GUI 未測；VB4 16 位元仍不做。

## 未解

- Opcode 未命名 4 支：`0x0E3`（ConcatVar 形、helper 不同）、
  `0x2EF`（frame 槽 + 間接 call，疑 DestructOFrame 變體但
  operand/handler 不符）、`0x3F9`（pop/push deref）、
  `0x406`（疑 ZeroRetVal，證據不足）。
- 推定 195 支未逐支 GT 核對，型別寬度變體可能同名/錯位。
- `0x1B2 Stop` size=2 為推定；`0x400 Bos` 別名成因未解。
- Dir/Drive 事件槽位證據僅 dswin 單一樣本。
- Grid1_RowColChange OCX 事件綁定未還原；milltime 2 支為
  版本差，exe 內無本體。
- siemu 仍有未知槽位 5、未歸屬槽位 8（無 GT，不猜名）。

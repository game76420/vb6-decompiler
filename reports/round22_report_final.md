# VB6 反編譯器第二十二輪報告：Kawai 四支 VB5 無法解析診斷＋自動解 UPX/ASPack

張書維上傳 Kawai2002/2003/2004/2005 四支 exe 問「這幾個 VB5 為什麼無法解析」，
並追加指示「幫我加入可以自動解 upx」。本輪診斷根因並修復：解析時偵測到
UPX/ASPack 自動靜態解包再解析，GUI 與 CLI 都自動，狀態列/輸出明示已自動
解包與格式；解包失敗給明確中文錯誤。樣本只靜態分析、絕不執行。

## 根因（逐支）

四支都是 VB5（import MSVBVM50.DLL、VB5! 表頭、vb5cht.dll、LangID 0x404
繁中），不是 VB5 解析能力問題，是全部加了殼、原 VB 結構被壓縮隱藏：

| 檔案 | 殼 | 格式 | 修前結果 |
|---|---|---|---|
| Kawai2002.exe（726,016 B） | ASPack（.aspack/.adata） | 自訂 LZ77+Huffman | 找不到 VBHeader、表單 0 |
| Kawai2003.exe（1,152,000 B） | UPX 1.23 | NRV2D、filter 0x16 | 找不到 VBHeader、表單 0 |
| Kawai2004.exe（309,760 B） | UPX 1.23 | NRV2D、filter 0x26 cto=5 | 找不到 VBHeader、表單 0 |
| Kawai2005.EXE（508,416 B） | UPX 1.23 | NRV2D、filter 0x26 cto=103 | 找不到 VBHeader、表單 0 |

第二十一輪 Unpacker 第一期只支援 UPX NRV2B，三支 Kawai 是 NRV2D
（method 5）僅偵測；ASPack 亦僅偵測。且解包未串接解析流程，
使用者需手動先解。

## 修法

- **NRV2D 解壓**（method 5）：雙步 gamma offset、length 首 bit 藏於
  offset 低位、offset>0x500 length+1。三支真樣本驗證：解壓長度與
  header u_len 全等、Adler-32 與 u_adler/c_adler 全等（逐位元組驗證）。
- **LZMA**（method 14）：props 2 bytes + raw LZMA1，長度驗證。
  NRV2E（method 8）尚未實作，失敗明示中文錯誤與替代做法。
- **filter 還原**：0x16 CT32 BE（Kawai2003 還原 6,340 組）、
  0x26 CTO32 cto marker（2004 還原 543 組、2005 還原 469 組），
  另支援 0x11–0x19/0x24/0x25/0x36/0x46；未知 filter 明示錯誤。
  還原公式以 call 目標落在函數序言（55 8B/FF 25）計數驗證
  （delta=1 時序言命中 122/108/186，delta=0/4/5 皆 0）。
- **原 PE 重建**：映像尾端 last4 定位原 PE header、區段內容依
  VA 定位、匯入表依 UPX import list 重建（DLL 名偏移相對加殼檔
  import directory、IAT 還原、名稱區不足時擴大 import 區段 raw
  且 RVA 不變）。重定位表內容 UPX 已清空未重建（偏好基址解析
  不受影響，notes 明標）。
- **ASPack 解包**：自訂 LZ77 + canonical Huffman（MSB-first、
  757 符號字母表、MRU 距離快取、E8/E9 還原 5,002 組），
  stub 三重簽名把關，簽名不符明示未支援（不宣稱通用 ASPack）。
  詳見 `kawai_diag/aspack_diag.md`。
- **自動串接**：`analyze_vb6` 解析前偵測 UPX（UPX* 區段+pack
  header）/ASPack（.aspack 區段）自動解包，GUI 狀態列與摘要、
  CLI 輸出明示「已自動解 UPX（NRV2D、filter 0x26）後解析」等；
  失敗明示中文錯誤並續解析加殼檔本身，不默默失敗。
  `--unpack-out` 改輸出重建 PE；`--packer-scan` 支援文案更新。

## 解析結果（修後，四支全通）

| 檔案 | 專案 | 表單 | 控件總數 | 物件/方法 | MSVBVM50 匯入 |
|---|---|---|---|---|---|
| Kawai2002 | Project1 | 4（Form_Main/Form_Table/Form_Explain/Form_Author） | 63 | 6 物件、56 方法 | 89 |
| Kawai2003 | Project1 | 2（Form_Main/Form_Table） | 42 | 4 物件、81 方法 | 89 |
| Kawai2004 | Kawai2004 | 1（Form_Main，控件 0 為原設計） | 0 | 3 物件、67 方法 | 85 |
| Kawai2005 | Project1 | 6（Form_Main/Form_Option/Form_Chance/Form_Table/Form_Team/Form_Rule） | 110 | 8 物件、76 方法 | 98 |

四支皆判定 VB5、繁中（vb5cht.dll、0x404）。Kawai2004 decompile
實測產出 .vbp/.frm/.bas 與圖片資源，Form_Main Caption
「Kawai2004 Demo」。

## 測試

- 新增 `tests/test_round22_auto_unpack.py` 11 項：NRV2D literal/
  match 解碼、截斷錯誤、filter 0x16/0x26 還原、未知 filter 錯誤、
  合成 UPX PE 自動解包＋匯入重建、analyze 自動路徑明示、
  NRV2E 中文錯誤、非加殼不誤觸、ASPack 簽名不符錯誤。
- 既有 `test_round21_d.py` 更新：LZMA 由 detection-only 改為
  已支援（壞串流誠實錯誤）、fixture Adler 欄位補正。
- 全量測試結果見交付回報（回歸不退步）。

## 未解/邊界

- NRV2E 未實作（明示錯誤）；ASPack 僅驗證此 stub 變體一支，
  其他版本簽名不符明示未支援；重定位表不重建（解析不受影響）；
  重建 PE 供靜態解析、不宣稱可執行；Windows 真機 GUI 未驗證。

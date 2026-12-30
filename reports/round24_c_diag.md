# VB6 反編譯器第 24 輪 C 線診斷報告

## 範圍與基線

- 基線：`round23_baseline/vb6_tool.py`，60,058 行，SHA-256 `d0d6d1fc88f70745f4b14e0b56ca5f5324051e9064c97832e85493baf31fbca1`。
- 工作副本：`reports/round24_c_work/vb6_tool.py`，61,275 行（淨增 1,217 行），SHA-256 `bece49a0356507407b743026ba18c656d4d9efd6830186da7fccff214d4d11e8`。
- Patch：`reports/round24_c.patch`（1,404 行、64,249 B、16 個 hunk），只含 `vb6_tool.py` 差異，不含樣本 binary。
- 測試：`tests/test_round24_c.py`（25 項）。
- `work/vb6_tool.py` 未修改，SHA-256 與基線相同（`d0d6d1fc…`）。

## 樣本來源與安全邊界

- 真加殼樣本來自公開 GitHub 專案 `unipacker/unipacker`（unpackme 與 lbop20 各殼變體、golden 模擬 dump）與 `1ndahous3/pe-packers-collection`（benign fixture `basic_x86.exe` 的各殼 packed 版與 internals 筆記），下載於 `reports/round24_c_work/samples_dl/`。
- 全部樣本只做靜態分析，絕不執行；避開明顯惡意樣本（如 FSG Lab、ASPack honeypot/WannaCry、VMProtect 樣本）。
- 未取得/未執行任何 packer 工具，未自產加殼 VB 樣本；驗證以公開真 packed 樣本、golden dump 與未加殼 fixture 對照。無 VB 專屬加殼樣本，VB analyze 串接為結構/路徑驗證，不宣稱已在加殼 VB 程式實證。

主要樣本（大小 B / SHA-256 前 16 碼）：

| 樣本 | 大小 | SHA-256 前綴 |
|---|---:|---|
| fsg133_dulek.exe | 160,432 | 31889f7e66102544 |
| fsg131_dulek.exe | 160,480 | 28bdbc5f42684648 |
| lbop20_mew.exe | 34,185 | 42e83208184d5ef0 |
| lbop20_mpress.exe | 35,840 | 3b72ae100898d89f |
| unpackme32_mpress.exe | 8,192 | 218d5569194ee018 |
| lbop20_pecompact.exe | 37,888 | 6c14db84244c3adc |
| lbop20_petite.exe | 39,252 | 8d281444d3306d2e |
| ppc/basic_x86.exe（未加殼對照） | 4,608 | 875787be19b82323 |
| ppc/fsg133_packed.exe | 1,664 | 68722535ebb2c44a |
| ppc/fsg20_packed.exe | 1,554 | b234c47083e459ab |
| ppc/mew11_packed.exe | 1,526 | 94ffcbfa1a94bd58 |
| ppc/mpress219_packed.exe | 3,072 | 2e088036d231d507 |
| ppc/mpress127_packed.exe | 3,072 | 1a0a218a0744a71b |
| ppc/mpress219_x64_packed.exe | 3,072 | 3b7165f0787d0172 |
| ppc/nspack23_packed.exe | 4,124 | c820bce452bca87f |
| ppc/pecompact279_packed.exe | 6,144 | 4ff66c6621cb6352 |
| ppc/petite24_packed.exe | 3,346 | 4a81f74fe9168663 |
| ppc/petite12_packed.exe | 8,835 | 8219f5d264fb2fc3 |

## 實作：3 種殼真自動解包（串接 analyze / auto_unpack_packed / --unpack-out）

共同重建原則：重建 PE 供靜態解析、不宣稱可執行；保留加殼檔區段佈局（原區段已被殼合併者不假裝還原原名，垃圾區段名改重建標籤並揭露）；import/certificate/reloc/bound/delay 目錄清零並揭露（原匯入描述子已被殼以自訂清單取代，IAT 與名稱字串保留在映像內）；resource/TLS 沿用加殼檔值；OEP 定位不到時 EP 沿用加殼值並揭露。簽名符合但變體未驗證/解包失敗時回 `{ok: False, packer, error}` 明示，不默默當未加殼。

### FSG 1.31 / 1.33 / 2.0（aPLib 多 block）

- 偵測修正：簽名在 COFF TimeDateStamp 欄 `FSG!`（基線漏檢，區段名為空/殘骸）。
- 1.33：header 參數表（函式表/首目的/首來源 VA）+ dword block 表（>1 為下一目的-1、0 後跟目的 VA、1 結束）。
- 1.31：stub immediate（block 表/首目的/首來源）+ word block 表（>2 為 `(word-2)<<12`、1 後跟 dword 目的、2 結束）。
- 2.0：header stub popa 暫存器表（edi 目的/esi 來源/ebp import 清單/ebx 函式表，OEP 在 `[ebx+0xC]`），單 block。
- aPLib 既有 codec 補 `_return_consumed` 供多 block 串接（`aplib_decompress_ex`）。
- 驗證（逐位元組對 golden）：1.33 與 1.31 各 5 block，前 4 block 與 golden 完全相同（258,920 + 3,419 + 18,344 + 14,643 B）；最後 import block 4,795/5,149 B 相同，354 B 差異為 golden 內 import fix/IAT 已填值。串流消耗恰止於 stub 起點（1.33 檔案偏移 0x271B4、1.31 0x271B0）。OEP RVA 0x40300（stub `0F84 rel32` 掃描）。
- fixture 驗證：ppc FSG 1.33（OEP 0x11B0）與 2.0（單 block 16,384 B，OEP 0x11B0）解出，basic fixture `.text` 1,024/1,024 B 相同；`.rdata`/`.reloc` 差異為 IAT/import 區與殼覆寫區（逐段差異範圍已查，非解壓錯誤）。

### MEW 11 SE（aPPack aPLib + LZMA 兩模式）

- 偵測修正：區段 raw 名以 `MEW\0` 開頭（後接 stub 殘骸，基線漏檢）；stub 在 header 0x154 簽名驗證，參數表（getbit/OEP/首目的 VA）。
- aPPack 模式：aPLib block 串，每 block 後跟下一目的 VA dword，0 結束。fixture 5 block 全解，OEP 0x11B0，basic `.text` 1,024/1,024 B 相同。
- LZMA 模式（lbop20）：aPLib 先解 import 塊（1,118 B，與 golden 逐位元組相同）與第二階段 loader（1,335 B，相同），其後 LZMA block 表（probs VA、[size, dst, packed, props byte, raw LZMA1 串流]、size=0 結束），參數 lc=4/lp=0/pb=2（loader 常數）。主 block 75,890 B 與 golden 75,698 B 相同，192 B 差異全在 IAT 區（golden 為已解析位址、解出為零）。OEP 0x1252。無需 E8/E9 特殊 transform（此樣本）。

### MPRESS PE32（LZMAT + LZMA 兩 codec + E8/E9 unfilter）

- `.MPRESS1` 表頭：u16 解壓頁數、u32 壓縮大小；EP stub 簽名 + codec 分支簽名辨識。
- LZMA（lbop20）：串流前 2 bytes props 分拆（lc=stream[1]、lp=stream[0]&0xF、pb=stream[0]>>4），raw LZMA1 解出 90,112 B；E8/E9 unfilter 還原 1,032 組後與 golden 88,934/90,112 B 相同，剩餘差異在 import fix/IAT 區。OEP 0x1252。
- LZMAT（unpackme32、ppc 2.19/1.27）：解碼器依 stub 逐指令轉寫（tag byte MSB 先出、nibble 對齊旗標、offset 依輸出長度 <0x881 分級、12-bit length 與 0x10110 未壓縮 dword 區塊標記）。unpackme32 解出 24,576 B（串流消耗 2,723/2,723 B），unfilter 還原 69 組後與 golden 24,163/24,576 B 相同，差異在 import fix/IAT 區，OEP 0x1110。ppc 2.19/1.27 各解出 20,480 B（消耗 1,150/1,150、1,223/1,223 B），OEP 0x11B0；與 basic 對照差異在 fix code 覆寫的 `.text` 尾段、`.rdata` IAT 與 `.reloc` 區。
- OEP 鏈：`.MPRESS2` 內 jmp → fix entry（映像內）→ 掃描 fix code 末端 `popa; jmp OEP` 逐段簽名驗證（fix entry 的 jmp 為 runtime 才寫入，靜態映像內不存在，已查證）。
- PE32+（ppc x64 fixture）與 .NET 變體：明示僅偵測（stub/unfilter 未驗證），不假裝支援。

### analyze 串接驗證

`analyze_vb6` 對 FSG 1.33 / MEW LZMA / MPRESS LZMA 加殼檔自動解包後解析，`unpack_info` 與 `[info]` 訊息明示方法、block、OEP（非 VB 樣本，未宣稱 VB 結構還原）。`--packer-scan`、`--unpack-out` CLI 實測通過；僅偵測殼 `--unpack-out` 回非零並印明示原因（修正原先誤報 UPX 錯誤與一處 KeyError）。

## 維持 detection-only（真樣本已查證，明示原因）

- PECompact（lbop20、2.79 fixture）：SEH 觸發 staged decoder（entry stub → SEH → 解壓主 loader → 重建），codec 可鏈（FFCE/aPLib/LZMA 等）且 loader 本身再壓縮，私有 import/reloc metadata 未必用標準 PE 佈局；aPLib codec 已實作，但 staged loader 佈局未逐版驗證。
- Petite（lbop20、1.2、2.4 fixture）：2.x 自訂 LZ77 位元流 + import mangling/call-jump fixup，版本/level 變體多，位元流未逐版驗證。
- NSPack（2.3 fixture）：偵測修正新增無點區段名 `nsp0/nsp1/nsp2`（基線漏檢）；LZMA 系 codec 但串流參數/佈局藏 stub、區段 raw 可指向 header/重疊，未逐版驗證。
- 未知 FSG/MEW/MPRESS stub 變體、MPRESS PE32+/.NET：僅偵測並明示。
- 附帶發現（非本輪回歸）：lbop20 ASPack 變體基線即解包失敗（stub 區段表未定位），本輪未改、維持明示錯誤。

## 字串編輯寫回

- CLI：`--string-edit OFFSET:TEXT`（可重複，OFFSET 十進位或 0x）、`--string-replace OLD=NEW`（可重複，取代全部出現處）、`--string-out FILE`（必填，拒覆寫原檔，含同路徑/samefile 檢查）、`--string-encoding {auto,ansi,utf16le}`（預設 auto）。
- 語意：新字串編碼後不得長於原字串容量（offset 編輯容量為既有字串長度、不含終止符；replace 容量為舊字串編碼長度），較短補零、終止符保留；較長、找不到舊字串、offset 非字串起點/無終止符（8,192 B 上限）皆明確報錯且不寫出半成品。寫回只到副本，寫後回讀逐處驗證，報告改動處數與每處 offset/編碼/舊→新/容量。
- ANSI 編碼為 cp950/Big5（繁中系統 codepage，ASCII 子集相同）；無法 cp950 編碼時報錯並建議 utf16le。auto 模式 replace 同時搜 ANSI 與 UTF-16LE；offset auto 以 UTF-16LE 形狀（奇位零連續）判定，中文 UTF-16LE（奇位非零）與 cp950 形狀歧義、不猜，需明示 `--string-encoding utf16le`（測試已覆蓋）。
- GUI：字串引用分頁新增編輯列（選取字串自動帶入、等長/較短補零、較長報錯、「寫回副本另存」存檔對話框、拒覆寫原檔、回讀驗證訊息）；若目前分析的是自動解包映像，訊息明示副本為解包後 PE 編輯版。GUI 僅語法/邏輯驗證，Windows 真機未驗證。

## 測試結果（誠實計數）

- 新增 `tests/test_round24_c.py`：25 項全過（合成 codec/偵測/字串編輯/CLI 19 項 + 真樣本 6 項；真樣本缺席時自動 skip）。
- 回歸：`tests/test_round22_auto_unpack.py` 11 項全過；`tests/test_round23_a.py` 13 項全過。
- CLI smoke：字串 replace/edit 成功路徑、較長報錯（rc=1）、缺 `--string-out`（rc=2）、拒覆寫原檔（rc=1）、FSG/NSPack `--packer-scan`、MPRESS `--unpack-out`、PECompact `--unpack-out` 明示僅偵測（rc=1）。

## 未解/未驗證事項

1. PECompact staged loader、Petite 自訂位元流、NSPack loader/codec：僅偵測，未解包。
2. MPRESS PE32+/.NET、未知 FSG/MEW/MPRESS stub 變體：僅偵測。
3. 重建 PE 不宣稱可執行；原區段佈局/名稱、匯入描述子未完整還原（目錄清零揭露，IAT 內容保留）。
4. 無 VB 專屬加殼樣本、未自產加殼（packer 工具未取得/未執行）；加殼 VB 程式 analyze 還原品質未實證。
5. GUI 字串編輯 Windows 真機未驗證；字串 auto 編碼判定對中文 UTF-16LE 需明示 encoding。
6. lbop20 ASPack 變體維持基線解包失敗（明示錯誤，非本輪範圍）。

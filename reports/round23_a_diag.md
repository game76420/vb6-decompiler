# VB6 反編譯器第二十三輪 A 線（解包擴充）診斷

基線：`round22_baseline/vb6_tool.py`（57,545 行，SHA-256
`20ea14315a282af8569ab4d005253ebd55f8135da2953e9f8a323c4ac7d3ad38`）。
開發副本：`reports/round23_a_work/vb6_tool.py`（57,902 行，
SHA-256 `85cd24ec0eeab4e530b44d36cc2b2482f948ee5a1c73eae15dfa6a3e98065c7c`），
`work/` 本體未動。產出 patch：`reports/round23_a.patch`
（668 行，SHA-256
`d610f0feed9eb0f2144166a2bafb8e827279ffd239d833718cc58c07afd85328`；
已驗證套用到基線副本後與開發副本逐位元組相同）。
樣本只靜態分析、絕不執行。

## 1. UPX NRV2E 靜態解壓（完成，真樣本驗證）

- 新增 `upx_nrv2e_decompress(stream, out_len, bits=32)`：
  offset 編碼與 NRV2D 相同（雙步 gamma、m<3 重用上一
  offset、v=((m-3)<<8)+byte、offset=v//2+1、length 首 bit
  藏於 v 低位、offset>0x500 時 length+1）；length 方案為
  NRV2E 專屬：首 bit=1 → length=1+bit（複製 2–3 B）；
  首 bit=0 且次 bit=1 → length=3+bit（複製 4–5 B）；
  否則 length=2+bit 後 gamma 擴展再 +3（複製 ≥6 B）；
  最後 length+=1+(offset>0x500)。
- `unpack_upx_static` 分派 method 8/9/10，自動解包路徑
  （`auto_unpack_packed` → `analyze_vb6`）與 CLI
  `--unpack-out` 均支援，狀態文案明示 NRV2E；filter 還原
  與原 PE 重建沿用第二十二輪路徑。截斷/offset 越界/
  gamma 異常 raise 中文 ValueError，Adler-32 雙驗證把關。
- **真樣本驗證（非合成）**：既有樣本
  `samples/r20_tw_extracut.exe`（1,810,432 B，SHA-256
  `d405d8cd52285408a7cd3664c8252b01682fc2b3c1ddc82402a53b58033a113a`）
  內嵌一支 UPX NRV2E 壓縮檔：pack header @0x113D90
  （表頭檢查碼 sum%251 相符）、method 8、filter 0x26
  cto=18、c_len=61,117、u_len=4,224,200、
  u_file_size=131,127。解壓結果長度 4,224,200 與 u_len
  全等，Adler-32 `0x5593B6A3` 與 u_adler 全等（壓縮串流
  Adler `0x5242B2E1` 亦與 c_adler 全等），解壓映像
  SHA-256
  `aa9c2712a440cf3a4f51cba35beaa78fe6c314a26f8e22d2b38a9abfe5f80fd9`。
  即逐位元組正確（Adler 全等為證據）。
- 同檔另內嵌兩支 NRV2B（@0x157790、@0x1A890C，表頭
  檢查碼與 c_adler 均相符），佐證該檔為內嵌壓縮檔集合。
- 附帶修正偵測文案：本體無 UPX 區段但檔案深處有 UPX
  表頭時，`detect_packers` 明標「疑似內嵌壓縮檔，不自動
  解包本體；串流解壓本身已支援」，不再誤宣稱自動解包
  （extracut 本體即此情形，CLI `--packer-scan` 已實測）。
  `parse_upx_header` 新增 `bits` 與 `header_checksum_ok`
  欄位（僅揭露不拒絕，合成 fixture 不受影響）。

## 2. NRV 寬度變體（完成，合成驗證）

- UPX method 對照查證：2/3/4=NRV2B、5/6/7=NRV2D、
  8/9/10=NRV2E，各組為 32-bit LE / 8-bit / 16-bit LE
  bit buffer；14=LZMA；11–13（CL1B）未使用、15–17
  （DEFLATE/Zstd/bzip2）保留未使用，不猜解法。
- 抽出共用 `_nrv_bitreader(stream, bits, tag)`，
  NRV2B/2D 加 `bits` 參數（預設 32，既有呼叫不變），
  method 3/4/6/7/9/10 以前表頭解析直接拒絕，現全支援。
- 合成驗證：9 種 method 各以對應寬度 literal 串流組
  合成 UPX PE，`unpack_upx_static` 解壓映像逐位元組
  相等；NRV2E 合成編碼器往返覆蓋 literal、新 offset、
  重用 offset、copy 長度 2/3/4/5/6/7/8/20/100、遠
  offset 1400/1290（>0x500 加成），8/16/32-bit 三寬度
  全過。標明：寬度變體與 match 路徑為合成驗證，
  NRV2E 32-bit 另有上節真樣本驗證。

## 3. 其他殼評估與 aPLib/AP32（codec 完成，殼本體僅偵測）

樣本庫靜態掃描（`samples/` 全部檔案搜殼簽名字串）：
除 UPX（extracut、Couthelper400）與既有 ASPack 外，
**無 MPRESS/PECompact/FSG/MEW/Petite/NSPack/AP32
真樣本**（MEW/petite 字串命中皆為一般文字誤報）。
無真樣本即無法驗證 stub 佈局（壓縮串流起點、原大小、
匯入重建方式），硬做即假功能，故：

| 殼 | codec 查證 | 本輪狀態 |
|---|---|---|
| FSG | aPLib | codec 已實作；本體僅偵測（AP32 路徑除外） |
| MEW | aPLib | 同上 |
| WinUpack（.upx0/.upx1） | aPLib | 同上；新增區段簽名偵測 |
| PECompact | 多 CODEC 可鏈（預設 FFCE，另 aPLib/JCALG1/LZMA/BriefLZ/加密），loader 再壓縮 | aPLib codec 已實作；本體僅偵測 |
| MPRESS | LZMAT（小檔）/LZMA（大檔），匯入表銷毀需 stub 提示重建 | 僅偵測 |
| Petite | 自訂 LZ77 位元流+匯入 mangling/call-jump fixup，版本/level 變體多 | 僅偵測；新增無點 `petite` 區段名 |
| NSPack | LZMA 系，參數藏 stub | 僅偵測 |
| ASPack | 第二十二輪已完成（已驗證 stub 變體） | 不變 |

- 新增 `aplib_decompress`（0=literal、10=normal match
  gamma offset/length 與距離 length 調整、110=short
  match/結束、111=4-bit 單 byte；context 重用 offset）、
  `parse_ap32_header`、`unpack_ap32_static`（AP32 24 B
  標頭、packed/orig CRC32 雙驗證）、`find_ap32_blobs`
  （雙 CRC 通過才列入，隨機 AP32 字串不算證據）。
- 自動路徑：aPLib 系殼區段（.fsg/.mew/.upx0/.upx1/
  PEC2/PECompact2/.pec1/.pec2）內含雙 CRC 驗證通過的
  AP32 blob 且解出合法 PE 時，`auto_unpack_packed`
  自動解包並明標「殼本體 stub 佈局未驗證，僅 AP32
  標頭路徑」；無 AP32 時回 None 不猜 raw 串流起點，
  `--packer-scan` 逐殼明標 detection-only 原因。
  CLI `--unpack-out` 亦接此路徑。
- 驗證為合成編碼器往返（標明合成）：literal、normal
  match（off<128/128–1279/≥1280 三段 length 調整）、
  重用 offset、short match、111 單 byte 與 0x00、
  AP32 往返與 CRC 損壞拒絕、.mew 區段 AP32 自動解包
  合成 PE。真 FSG/MEW 樣本驗證未做（無樣本）。

## 4. 測試

新測試草稿 `reports/round23_a_work/test_round23_a.py`
（SHA-256
`1ad038f68650fedfe5adc967c47136c0706237e1eec20f15e7dae8b11549a8a9`），
實際跑過：**13 項全 PASS**（含真樣本 NRV2E Adler
驗證；樣本缺席時該項 skip）。

既有回歸（以 `VB6_TOOL` 指向開發副本）：
- `tests/test_round21_d.py`：20 項全 PASS。
- `tests/test_round22_auto_unpack.py`：11 項中 10 PASS，
  唯一失敗為 `test_nrv2e_clear_error`——該斷言前提是
  「NRV2E 未實作應報錯」，本輪實作後合成 NRV2E 檔
  正確解包成功，斷言已過時。**整合者須更新該測試**
  （改斷言 ok 且 info 含 NRV2E，或改測未知 method
  錯誤），非程式退步。

## 未解/邊界

- NRV2E 8/16-bit、NRV2B/2D 8/16-bit：合成驗證，
  無真樣本（PE 實務多為 32-bit）。
- aPLib codec：合成驗證；FSG/MEW/WinUpack/PECompact
  本體（raw aPLib 串流起點、匯入重建）無真樣本，
  維持 detection-only，拿到真樣本後可比照 ASPack
  以 stub 簽名把關實作。
- MPRESS（LZMAT/LZMA）、Petite、NSPack：僅偵測，
  原因已寫入 `detect_packers` 輸出與上表。
- UPX method 11–13/15–17：未使用/保留，不支援並
  明示錯誤；未知 filter 維持明示錯誤（不變）。
- 重建 PE 供靜態解析、不宣稱可執行；重定位表不重建
  （不變）；Windows 真機 GUI 未驗證。

# 第二十五輪 B 線診斷：殼解包擴充（PECompact / Petite / NSPack / MPRESS PE32+）

## 基線與工作副本

- 基線：`round24_baseline/vb6_tool.py`，69,051 行，SHA-256 `fe5fb9d4063539ac2e9b5aa0483dc8c3350e51d5035691e5ed30cf20652e8d75`
- 工作副本：`reports/round25_b_work/vb6_tool.py`，69,485 行，SHA-256 `8ce9ae9f13a6300cfad2c6da3e87841cbc06f0683d51d73e7ce828605b479410`
- `work/vb6_tool.py` 未修改（雜湊與基線相同，已驗證）。
- Patch：`reports/round25_b.patch`（577 行，僅 `vb6_tool.py`，不含樣本二進位）。
- 新增測試：`reports/round25_b_work/test_round25_b.py`，14 項全過。
- 安全邊界：所有樣本只靜態分析（反組譯、位元流轉寫），絕不執行樣本或加殼工具。

## 樣本來源與雜湊

沿用第二十四輪 C 已取得的公開真樣本（`reports/round24_c_work/samples_dl/`），複製至 `reports/round25_b_work/samples/`：

- 公開 GitHub `unipacker/unipacker`：lbop20 各殼變體與 golden 模擬 dump。
- 公開 GitHub `1ndahous3/pe-packers-collection`：良性 fixture `basic_x86.exe` 的各殼 packed 變體與 internals 筆記。
- 未取得或執行任何加殼工具，未自製 packed VB 樣本，避開明顯惡意樣本。

| 樣本 | 大小 | SHA-256 |
|---|---:|---|
| basic_x86.exe | 4,608 | 875787be19b823237f4f587a149a456f424727a79575776366fc62a62a37ce37 |
| lbop20_pecompact.exe | 37,888 | 6c14db84244c3adc39a7cbf61c4719a8320a9a4c7394deee8b6ba4200a29e0ac |
| lbop20_petite.exe | 39,252 | 8d281444d3306d2e450066284ee0920a7606171f2021988d42f958a210ddd550 |
| gold_petite.bin | 163,840 | f7b49c1b8a44740058fa7c9fca9d911c4cc023ced39eb726a9945a9dcc417765 |
| pecompact279_packed.exe | 6,144 | 4ff66c6621cb63521e73a4feb8b4059020bc86bb34426ca9ecc2f43da1d3f62e |
| petite24_packed.exe | 3,346 | 4a81f74fe916866342fd160ade8fb4eedfeaaaa16bfad528c378aac89858710b |
| petite12_packed.exe | 8,835 | 8219f5d264fb2fc3d5fa631644d4bd64d7171cdd96d41d80454a1e3686b48834 |
| nspack23_packed.exe | 4,124 | c820bce452bca87fc224ebc2bac5085dc5cb6f1ea69f6d0aa1d8e61425cf5dc2 |
| mpress219_x64_packed.exe | 3,072 | 3b7165f0787d0172192514768246dc3bd8dfec5d4ac683561eda2f42c38c6791 |

## 每殼結果（誠實計數）

### Petite 2.x：實質完成（自動解包）

- 演算法證據：stage1 EP stub 靜態反組譯轉寫自訂 LZ77 位元流 decoder
  （literal 與剩餘長度低 byte XOR、tag dword 交錯、MSB-first 位元讀取、
  標準 aPLib gamma、match offset 負值編碼、長度依距離 bonus；
  小模式 5 bit/門檻 928/16288，大模式 8 bit/門檻 1280/32000）。
- stage2 block 表（0x15 B/項）逐 block 解壓；E8/E9/0F8x unfilter 的
  marker byte 由 stage2 常數解析（2.4 樣本 marker 0x00、lbop 樣本 0x07，
  不硬編）；relocation delta 串流還原（位元組交換後加 image base）。
- 驗證（逐位元組）：
  - Petite 2.4 fixture：stage2 941 B、串流消耗 830 B（exact）；
    5 blocks 消耗 33/24/60/170/483 B；unfilter 9 組；relocation 21 項/30 B。
    對照 `basic_x86.exe`：`.text` 0 diff/809、`.data` 0 diff/86、
    `.secret` 0 diff/512；`.rdata` 219 diff/578（匯入 mangling/debug
    目錄變形，fixture 字串已還原）；`.reloc` 49 diff/60
    （delta 串流非原 PE reloc 目錄）。
  - lbop20：stage2 920 B、消耗 803 B（exact）；4 blocks；
    unfilter 1,038 組；relocation 1,675 項/1,804 B（exact）。
    對照 golden dump：0x13000–0x15000 區 0 diff/8,192；
    0x1000–0xD000 區 486 diff/49,152；0xD000–0x13000 區 1,149 diff/24,576；
    全映像前 0x18000 共 6,455 diff/98,304。golden 為解包後記憶體 dump，
    含匯入解析與執行期初始化值，不宣稱全映像逐位元組相同。
- 未解/揭露：匯入為自訂表（可能 mangling），import 目錄清零不重建；
  OEP 未由 packed 資料定位，EP 沿用加殼檔值；重建 PE 供靜態解析、
  不宣稱可執行。Petite 1.2 stub 佈局不同，維持 detection-only 明示。

### MPRESS PE32+：實質完成（LZMAT 變體自動解包）

- 演算法證據：x64 EP stub 簽名驗證（push 暫存器、lea 表、lodsw 頁數）；
  `.MPRESS1` 表頭 u16 頁數+u32 壓縮大小，串流為既有 LZMAT codec；
  x64 unfilter 依 stub 轉寫（FF15/FF25、8D05/8D0D、E8/E9 disp32 還原）。
- 驗證：MPRESS 2.19 x64 樣本解壓 24,576 B、串流消耗 1,137/1,137 B（exact）；
  unfilter 27 組；OEP RVA 0x141A（.MPRESS2 fix entry jmp 驗證）；
  映像含 `pe-fixture:basic-exe:ok` 與 `PE_SECRET_BLOCK` 標記。
  無 x64 原始 fixture 可逐位元組對照，不宣稱與原檔逐位元組相同。
- 未解/揭露：PE32+ LZMA 變體未驗證，維持 detection-only 明示；
  import/reloc 目錄清零揭露；重建 PE 不宣稱可執行。

### PECompact：部分完成，維持 detection-only

- 已靜態定位（驗證項）：EP SEH stub→handler→參數表；aPLib 解壓主 loader
  （2.79 樣本輸出 5,756 B/消耗 2,901 B；lbop 輸出 9,824 B/消耗 2,886 B）；
  loader metadata 結構與 block 表格式（decompress/move/unfilter entries、
  OEP RVA 欄位、匯入/reloc RVA 欄位）。
- 未解原因：payload 為 PECompact 自訂 LZMA 變體。串流頭為 u32 解壓大小+
  props byte（lc2/lp0/pb0）+dict 大小，loader 內含 LZMA 機率模型 decoder，
  但標準 LZMA 解碼器（Python lzma，含全部 lc/lp/pb 組合與 dict 大小）
  於串流中段報 corrupt（2.79 樣本輸出約 675 B 處、lbop 約 816 B 處；
  前段輸出與原 `.text` 相符，僅 E8/E9 filtered 位移差異）。
  變體細節（機率更新/rep match/字典初值）未驗證，不做假解包。
- 行為：`auto_unpack_packed` 對 PECompact 簽名回 `{ok: False}` 中文錯誤
  明示上述原因，不再默默回 None。

### NSPack：部分完成，維持 detection-only

- 已靜態定位（驗證項）：`nsp0` raw 指向 header 的 EP 跳轉技巧、
  `nsp1` loader 入口、參數表位置、aPLib 變體 stage2 decoder 轉寫
  （gamma/offset/literal-run 語意逐項對照 stub）。
- 未解原因：stage2 block codec 為算術編碼系，參數表佈局與 block 格式
  未逐版驗證，且區段 raw 指向 header/重疊、原區段邊界遺失，
  不做假解包。
- 行為：`auto_unpack_packed` 對 nsp 區段回 `{ok: False}` 中文錯誤明示原因。

## 整合

- `auto_unpack_packed`：新增 Petite（petite/.petite 區段）自動解包；
  MPRESS PE32+ LZMAT 自動解包；PECompact/NSPack 強簽名回明確中文錯誤。
  開檔解析（`analyze_vb6`）與 `--packer-scan`/`--unpack-out` 沿用既有
  串接，明示格式/方法或 detection-only 原因。
- `_R23_PACKER_UNPACK_NOTES` 四殼說明更新為本輪實證結論。
- 未加殼檔（basic_x86.exe）不誤判，`auto_unpack_packed` 回 None（已測）。

## 測試

- 新增 `reports/round25_b_work/test_round25_b.py`：14 項全過
  （Petite stage2/block、逐位元組區段、lbop golden 區、1.2 detection-only、
  decoder 截斷錯誤、auto 串接；MPRESS x64 解包/OEP/unfilter/auto；
  PECompact/NSPack detection-only、未加殼不誤判、說明文字；CLI packer-scan）。
- 回歸：`test_round24_c` + `test_round22_auto_unpack` + `test_round23_a`
  共 49 項，48 過、1 失敗。失敗項
  `test_other_packers_detection_only_with_reason` 為第二十三輪舊預期
  （Petite/PECompact/NSPack 僅偵測且 auto 回 None），本輪行為已刻意變更
  （Petite 自動解包、強簽名回明確錯誤），合併時需同步更新該測試預期；
  非本輪程式錯誤。

## 未解清單

1. PECompact payload 自訂 LZMA 變體細節未驗證（detection-only）。
2. NSPack stage2 block codec 與參數表佈局未驗證（detection-only）。
3. Petite 1.2、MPRESS PE32+ LZMA 變體未驗證（detection-only）。
4. Petite OEP 未定位、匯入表不重建；MPRESS x64 無原始 fixture 逐位元組對照。
5. 重建 PE 皆供靜態解析，不宣稱可執行；Windows 真機/GUI 未測。

# 第二十六輪 B 線診斷：PECompact 與 NSPack 自動解包

## 結論

- PECompact 2.x LZMA codec：自動解包完成（真樣本 2 支驗證）。
  第二十五輪「自訂 LZMA 變體」結論更正：payload 是標準
  LZMA1，中段 corrupt 根因是 EP stub 覆寫壓縮串流中段
  0x23 B；原 bytes 存於 PEC_HOST_INFO 指向的 RVA，loader
  解碼前還原。還原後完整解出。
- NSPack 2.3：自動解包完成（真樣本 1 支驗證）。stage1 為
  aPLib 變體（gamma 固定 g==2 重用 offset），stage2 為
  LZMA wrapper，payload 為標準 LZMA1。
- 其他 PECompact CODEC plug-in（FFCE/aPLib/JCALG1/BriefLZ
  等）、NSPack 多 block/其他版本/PE32+：未驗證，維持
  detection-only 明示，不做假解包。
- 樣本只靜態分析，絕不執行；未執行任何加殼工具。
- work 本體未修改（SHA-256 仍為基線
  `a60b4b0e187980bf3c33cef1e864e63680b72ab5a95ad52d0508c019ad03943a`，
  75,119 行）。開發副本 75,762 行。

## 樣本（沿用第二十四、二十五輪公開真樣本）

| 樣本 | 大小 | SHA-256 | 來源 |
|---|---:|---|---|
| basic_x86.exe | 4,608 B | `875787be19b823237f4f587a149a456f424727a79575776366fc62a62a37ce37` | GitHub `1ndahous3/pe-packers-collection` 良性 fixture |
| pecompact279_packed.exe | 6,144 B | `4ff66c6621cb63521e73a4feb8b4059020bc86bb34426ca9ecc2f43da1d3f62e` | 同上，PECompact 2.79 packed 變體 |
| lbop20_pecompact.exe | 37,888 B | `6c14db84244c3adc39a7cbf61c4719a8320a9a4c7394deee8b6ba4200a29e0ac` | GitHub `unipacker/unipacker` lbop20 PECompact 變體 |
| nspack23_packed.exe | 4,124 B | `c820bce452bca87fc224ebc2bac5085dc5cb6f1ea69f6d0aa1d8e61425cf5dc2` | GitHub `1ndahous3/pe-packers-collection`，NSPack 2.3 packed 變體 |

樣本複本在 `reports/round26_b_work/samples/`；patch 不含
樣本二進位。

## PECompact 證據與實作

路徑：EP SEH stub 簽名（`mov eax,handlerVA; push eax;
push fs:[0]; mov fs:[0],esp; xor eax,eax; mov [eax],ecx;
push eax`，push opcode 0x50 兼作 `PECompact2\0` 首字）→
handler lea 定位參數表（9 dword：loader aPLib 來源 RVA、
解壓大小、入口偏移、decoder RVA、VirtualAlloc/Free 指標、
image base、LoadLibraryA/GetProcAddress 指標）→既有
`aplib_decompress_ex` 解主 loader（長度與參數表對照）→
loader 入口前 delta 定位 PEC_HOST_INFO（struct 0x50 B，
OEP、decoder 數、工作記憶體、decoder 陣列偏移、block 數、
stub RVA、原 bytes RVA、new-entry flag）→PEC_BLOCK 陣列
（0x1C B/項：dst、src、size、解壓大小、flags/extra、
checksum/overkill、decoder index）。

- Decoder 識別：decoder 區含 LZMA prob 數常數
  `0x300<<(lc+lp)+0x736` 簽名才解；不符回 detection-only
  （其他 codec 未驗證）。
- 還原覆寫：new-entry flag != 1 且原 bytes RVA 非零時，
  複製 0x23 B 回 stub RVA（2.79：0x609F→0x11B0；
  lbop：0x1726F→0x1252）。
- Encoded block（flags 0x10）：串流頭 u32 解壓大小、
  u8 props（lc+9*lp+45*pb）、u32 dict，其後標準 LZMA1。
  overkill 非零變體未驗證、拒絕。
- Merged block（flags 0x02）：經暫存搬移、來源清零，
  順序與 loader 相同。
- Preprocessed block（flags 0x08）：E8/E9 unfilter 逐指令
  轉寫（marker 由 extra 低/高 byte 分 E8/E9；shr ax,8;
  rol eax,16; xchg al,ah; eax-=opcode 偏移），checksum
  累加掃描 byte 與每組 dword，與 block checksum 對照。
  flags 0x200 word-write 變體未驗證、拒絕。
- OEP 取 host info；重建 PE 供靜態解析，不宣稱可執行。
  匯入/reloc 為自訂表，目錄清零並揭露，不重建。

驗證：

| 項目 | 2.79 fixture | lbop20 |
|---|---|---|
| 主 loader | 5,756 B（消耗 2,901 B） | 9,824 B（消耗 2,886 B） |
| OEP RVA | 0x11B0 | 0x1252 |
| block 數 | 6 | 5 |
| payload | 2,039 B，props 2，dict 0x10000 | 73,743 B，props 2，dict 0x20000 |
| unfilter | 9 組，checksum 0xC25F374F 對照通過 | 1,024 組，checksum 0xCF4A97AB 對照通過 |

2.79 與 basic fixture 逐位元組對照：`.text` 0/0x329 diff、
`.data` 0/0x56、`.secret` 0/0x200；`.rdata` 20/0x242、
`.reloc` 39/0x3C diff，源於 PECompact 自訂匯入/reloc
metadata 變形，不宣稱全映像逐位元組相同。

## NSPack 證據與實作

路徑：nsp 區段→loader 入口簽名（pushfd/pushad/call+0/
pop ebp；簽名在 nsp0 raw 重疊區重複出現，以參數表
loader 入口欄位逐一驗證取真入口）→參數表（入口前
0x178 B）→call/pop+imm 定位 stage2 來源→aPLib 變體
解壓 stage2→stage2 LZMA wrapper 簽名（props<0xE1、
prob 常數 0x300/0xE6C）→payload block 表（首 dword 非零
為多 block，未驗證拒絕）→payload 13 B header（props、
dict、inSize、outSize）標準 LZMA1→E8/E9 unfilter
（組數/marker 由參數表給定；減數基準為 operand 偏移，
與 PECompact 的 opcode 偏移不同，皆逐指令轉寫）→OEP
由 loader 尾端 popad/popfd/jmp rel32 定位。

- Stage1 aPLib 變體與既有 `aplib_decompress` 差異：
  normal match gamma 固定等於 2 重用上一 offset（無
  context 區分），offset=(gamma-3)<<8|byte，length=
  gamma 加距離 bonus（<128 或 >=32000 時 +2、>=1280
  時 +1）；gamma loop 為標準式（inc 只執行一次）。
- 驗證：stage2 1,792 B、串流消耗 1,340 B，消耗終點恰為
  payload block 表起點；payload props 93（lc3/lp0/pb2）、
  dict 0x200000、解壓 0x5000 B 至 RVA 0x1000；unfilter
  9 組與參數表對照通過；OEP RVA 0x11B0。
- 與 basic fixture 逐位元組對照：`.text` 0/0x329 diff、
  `.data` 0/0x56、`.secret` 0/0x200；`.rdata` 105/0x242、
  `.reloc` 54/0x3C diff，源於 NSPack 自訂匯入/reloc 表
  （IAT 清零、名稱字串移至 reloc 區），不宣稱相同。
- 重建 PE 沿用加殼檔區段表（原區段邊界遺失，揭露），
  import/reloc 目錄清零，供靜態解析、不宣稱可執行。

## 串接與揭露

- `auto_unpack_packed`：nsp 區段與 PECompact 簽名改走
  新解包函式；成功回 `{ok: True, packer, method,
  pe_data, notes, info}`，未驗證變體/失敗回
  `{ok: False, packer, error: 明確中文原因}`；未加殼
  basic fixture 回 None，不誤判。
- `_R23_PACKER_UNPACK_NOTES` 與 `_r25_*_error` fallback
  已更新支援範圍敘述（已驗證變體自動解包、其他變體
  detection-only）。

## Tests

- 新增 `reports/round26_b_work/test_round26_b.py` 14 項
  全過（PECompact loader/block、逐位元組、lbop、auto
  串接、變異 stub detection-only；NSPack stage2/payload、
  逐位元組、auto 串接、截斷、變異參數表；basic 不誤判、
  notes、壞 props、CLI `--packer-scan` 兩殼）。
- 回歸：round22 auto unpack、round23 A、round24 C 共
  49 項，修正 notes 敘述後 round23 A 通過；round25 B
  27 項中 2 項失敗，皆為舊預期「PECompact/NSPack
  detection-only」與本輪新行為衝突（整合時須更新
  `tests/test_round25_b.py` 該兩項預期），非功能回歸。
- patch 乾淨套用到基線副本、結果與開發副本逐位元組
  相同、`py_compile` 通過。

## 交付檔

- `reports/round26_b.patch`（730 行，SHA-256
  `3faac4921c830db39d44b7df732bb5fefdabb550f710aa8ec3e18260ae834580`；
  只含 `work/vb6_tool.py` 變更）
- `reports/round26_b_diag.md`（本檔）
- `reports/round26_b_work/`（開發副本、tests、樣本複本）

## 未解

- PECompact 非 LZMA codec（FFCE/aPLib/JCALG1/BriefLZ
  等 plug-in）、overkill 非零、word-write preprocessed
  block、extra block data、new-entry flag=1 佈局、PE32+
  變體：未以真樣本驗證，detection-only。
- NSPack 多 block、其他版本、PE32+/.NET 變體未驗證，
  detection-only；EP header 重疊跳轉未完全解釋（實作
  不依賴執行 EP）。
- 兩殼匯入/reloc 自訂表不重建目錄；重建 PE 供靜態解析，
  不宣稱可執行。Windows 真機/GUI 未測。
- 整合時須更新 `tests/test_round25_b.py` 兩項舊預期。

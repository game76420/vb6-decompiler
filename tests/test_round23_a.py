#!/usr/bin/env python3
# 第二十三輪 A（解包擴充）測試草稿：
# - UPX NRV2E（method 8/9/10）靜態解壓：合成編碼器往返
#   （literal/新 offset/重用 offset/短中長 length/遠 offset）
#   + 真樣本 r20_tw_extracut.exe 內嵌 NRV2E 串流 Adler 驗證
#   （樣本存在才跑，只靜態讀取不執行）。
# - NRV2B/2D/2E 8/16/32-bit 寬度變體（method 2-10）。
# - aPLib codec + AP32（CRC32 雙驗證）合成往返與自動路徑；
#   FSG/MEW/PECompact/MPRESS/Petite/NSPack 本體維持
#   detection-only 並附原因（無真樣本不假裝解包）。
#   第二十五輪 B：Petite 2.x/MPRESS PE32+ 已自動解包，
#   PECompact/NSPack 明確中文錯誤，見下方測試註解。
# 執行：VB6_TOOL=reports/round23_a_work/vb6_tool.py \
#       python3 reports/round23_a_work/test_round23_a.py
import binascii
import hashlib
import importlib.util
import os
import struct
import sys
import unittest
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r23a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r23a"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class NrvBitWriter:
    """NRV bit writer：word 小端、MSB 先出（8/16/32-bit）。"""

    def __init__(self, bits=32):
        self.bits = bits
        self.width = bits // 8
        self.stream = bytearray()
        self.word_off = None
        self.bits_left = 0
        self.word = 0

    def bit(self, b):
        if self.bits_left == 0:
            self.word_off = len(self.stream)
            self.stream += b"\0" * self.width
            self.bits_left = self.bits
            self.word = 0
        self.bits_left -= 1
        if b:
            self.word |= 1 << self.bits_left
        self.stream[self.word_off:self.word_off + self.width] = \
            self.word.to_bytes(self.width, "little")

    def byte(self, b):
        self.stream.append(b)

    def literal(self, b):
        self.bit(1)
        self.byte(b)


def _encode_m_bits(m):
    """NRV2D/2E offset gamma（雙步）編碼：BFS 找位元序列。"""
    # state: (value, phase) phase0=待 m=2m+bit，phase1=待結束判斷
    from collections import deque
    q = deque([(1, 0, [])])
    seen = {(1, 0)}
    while q:
        val, phase, bits = q.popleft()
        if len(bits) > 64:
            continue
        for b in (0, 1):
            if phase == 0:
                nv, nphase = val * 2 + b, 1
            elif b == 1:
                if val == m:
                    return bits + [b]
                continue
            else:
                # 次 bit=0：m=(m-1)*2+下一 bit，合併兩 bit
                for b2 in (0, 1):
                    nv = (val - 1) * 2 + b2
                    if nv > m * 2 + 2 or (nv, 0) in seen:
                        continue
                    seen.add((nv, 0))
                    q.append((nv, 0, bits + [b, b2]))
                continue
            if nv > m * 2 + 2 or (nv, nphase) in seen:
                continue
            seen.add((nv, nphase))
            q.append((nv, nphase, bits + [b]))
    raise AssertionError(f"m={m} 無編碼")


class Nrv2eEncoder:
    def __init__(self, bits=32):
        self.w = NrvBitWriter(bits)
        self.out = bytearray()
        self.last_off = 1

    def literal(self, data):
        for b in data:
            self.w.literal(b)
            self.out.append(b)

    def _length_bits(self, length_val):
        """回傳 (len_bit, 後續 bits)；length_val=copy-1-遠距加成。"""
        if length_val in (1, 2):
            return 1, [length_val - 1]
        if length_val in (3, 4):
            return 0, [1, length_val - 3]
        pre = length_val - 3
        assert pre >= 2
        rem = bin(pre)[3:]  # 去掉 MSB 與次高位? 見下
        # decoder: length=2+bit0; while not bit: length=2*length+bit
        # pre 二進位去掉 MSB 後的位元依序為 bit0, 下一值位元...
        bits = []
        digits = bin(pre)[2:]
        rest = digits[1:]
        bits.append(int(rest[0]))
        for d in rest[1:]:
            bits.append(0)          # continue
            bits.append(int(d))
        bits.append(1)              # terminate
        return 0, [0] + bits        # elif 判斷 bit=0

    def match(self, off, copy_len, reuse=False):
        length_val = copy_len - 1 - (1 if off > 0x500 else 0)
        assert length_val >= 1
        len_bit, rest = self._length_bits(length_val)
        self.w.bit(0)
        if reuse:
            assert off == self.last_off
            for b in _encode_m_bits(2):
                self.w.bit(b)
            self.w.bit(len_bit)
        else:
            v = 2 * (off - 1) + (1 - len_bit)
            m = v // 256 + 3
            for b in _encode_m_bits(m):
                self.w.bit(b)
            self.w.byte(v % 256)
            self.last_off = off
        for b in rest:
            self.w.bit(b)
        for _ in range(copy_len):
            self.out.append(self.out[-off])

    def stream(self):
        return bytes(self.w.stream)


def make_pe(sections, entry_rva=0x1000, dirs=None):
    hdr_size = 0x200
    dos = bytearray(hdr_size)
    dos[:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x80)
    pe = 0x80
    dos[pe:pe + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", dos, pe + 4, 0x14C,
                     len(sections), 0, 0, 0, 0xE0, 0x0102)
    opt = pe + 24
    struct.pack_into("<H", dos, opt, 0x10B)
    struct.pack_into("<I", dos, opt + 16, entry_rva)
    struct.pack_into("<I", dos, opt + 28, 0x400000)
    struct.pack_into("<II", dos, opt + 32, 0x1000, 0x200)
    struct.pack_into("<I", dos, opt + 56, 0x6000)
    struct.pack_into("<I", dos, opt + 60, hdr_size)
    struct.pack_into("<I", dos, opt + 92, 16)
    for idx, (rva, size) in (dirs or {}).items():
        struct.pack_into("<II", dos, opt + 96 + idx * 8, rva, size)
    body = bytearray()
    sec = opt + 0xE0
    for i, (name, vsize, va, content) in enumerate(sections):
        raw_ptr = hdr_size + len(body) if content else 0
        o = sec + i * 40
        dos[o:o + 8] = name.encode()[:8].ljust(8, b"\0")
        struct.pack_into("<IIII", dos, o + 8, vsize, va,
                         len(content), raw_ptr)
        body.extend(content)
        body.extend(b"\0" * ((-len(body)) % 0x200))
    return bytes(dos) + bytes(body)


def make_upx_packed(method, stream, image):
    upx_hdr = b"UPX!" + bytes([13, 9, method, 7]) + struct.pack(
        "<IIIII", zlib.adler32(image) & 0xFFFFFFFF,
        zlib.adler32(stream) & 0xFFFFFFFF,
        len(image), len(stream), 0x2400) + bytes([0, 0, 0, 0])
    return make_pe([
        ("UPX0", 0x2000, 0x1000, b""),
        ("UPX1", 0x2000, 0x3000, upx_hdr + stream),
    ], entry_rva=0x3000)


def literal_stream(data, bits):
    w = NrvBitWriter(bits)
    for b in data:
        w.literal(b)
    return bytes(w.stream)


class TestNRV2E(unittest.TestCase):
    def test_literal_roundtrip_all_widths(self):
        data = bytes(range(256)) * 3
        for bits in (8, 16, 32):
            out = M.upx_nrv2e_decompress(
                literal_stream(data, bits), len(data), bits)
            self.assertEqual(out, data, bits)

    def test_match_roundtrip_lengths_and_reuse(self):
        for bits in (8, 16, 32):
            enc = Nrv2eEncoder(bits)
            enc.literal(b"ABCDEFGH")
            for copy_len in (2, 3, 4, 5, 6, 7, 8, 20, 100):
                enc.match(8, copy_len)
                enc.match(8, copy_len, reuse=True)
            enc.literal(b"xyz")
            enc.match(3, 9)
            out = M.upx_nrv2e_decompress(
                enc.stream(), len(enc.out), bits)
            self.assertEqual(out, bytes(enc.out), bits)

    def test_far_offset_bonus(self):
        enc = Nrv2eEncoder(32)
        enc.literal(bytes((i * 7) & 0xFF for i in range(1500)))
        enc.match(1400, 10)          # off > 0x500，length+1
        enc.match(1400, 3, reuse=True)
        enc.match(1290, 6)
        out = M.upx_nrv2e_decompress(
            enc.stream(), len(enc.out), 32)
        self.assertEqual(out, bytes(enc.out))

    def test_truncated_and_bad_offset(self):
        with self.assertRaises(ValueError):
            M.upx_nrv2e_decompress(b"\xff\xff", 100)
        enc = Nrv2eEncoder(32)
        enc.literal(b"AB")
        # 手工塞 offset 超出已解壓的 match
        w = enc.w
        w.bit(0)
        for b in _encode_m_bits(3):
            w.bit(b)
        w.byte(200)                  # v=200 -> off=101 > 2
        w.bit(0)
        with self.assertRaises(ValueError):
            M.upx_nrv2e_decompress(enc.stream(), 50)

    def test_real_sample_embedded_nrv2e(self):
        sample = ROOT / "samples" / "r20_tw_extracut.exe"
        if not sample.exists():
            self.skipTest("真樣本不在此環境")
        data = sample.read_bytes()
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "d405d8cd52285408a7cd3664c8252b01682fc2b3c1ddc82402"
            "a53b58033a113a")
        hdr = M.parse_upx_header(data)
        self.assertEqual(hdr["method"], 8)
        self.assertEqual(hdr["method_name"], "NRV2E")
        self.assertTrue(hdr["header_checksum_ok"])
        stream = data[hdr["stream_offset"]:
                      hdr["stream_offset"] + hdr["c_len"]]
        self.assertEqual(zlib.adler32(stream) & 0xFFFFFFFF,
                         hdr["c_adler"])
        image = M.upx_nrv2e_decompress(stream, hdr["u_len"])
        self.assertEqual(len(image), hdr["u_len"])
        self.assertEqual(zlib.adler32(image) & 0xFFFFFFFF,
                         hdr["u_adler"])
        # 本體無 UPX 區段：偵測須明標內嵌、不宣稱自動解本體
        r = M.detect_packers(data)
        self.assertIn("內嵌", r["unpack_support"])


class TestNrvWidthVariants(unittest.TestCase):
    def test_all_methods_literal_via_unpack(self):
        image = bytearray(0x800)
        image[:4] = b"\x55\x8b\xec\x83"
        image = bytes(image)
        for method, bits in [(2, 32), (3, 8), (4, 16),
                             (5, 32), (6, 8), (7, 16),
                             (8, 32), (9, 8), (10, 16)]:
            stream = literal_stream(image, bits)
            packed = make_upx_packed(method, stream, image)
            hdr = M.parse_upx_header(packed)
            self.assertEqual(hdr["bits"], bits, method)
            un = M.unpack_upx_static(packed)
            self.assertTrue(un["ok"], (method, un.get("error")))
            self.assertEqual(un["image"], image, method)

    def test_nrv2e_auto_unpack_path(self):
        # 合成 UPX PE（NRV2E literal 串流）走 auto_unpack
        image = bytearray(0x2000)
        image[0:4] = b"\x55\x8b\xec\x83"
        imp_list_off = len(image)
        image += struct.pack("<II", 0x40, 0x1040)
        image += b"\x01TestFunc\0\x00"
        image += struct.pack("<I", 0)
        pe_off = len(image)
        hdr = bytearray(248 + 2 * 40)
        hdr[0:4] = b"PE\0\0"
        struct.pack_into("<H", hdr, 6, 2)
        struct.pack_into("<H", hdr, 20, 224)
        opt = 24
        struct.pack_into("<H", hdr, opt, 0x10B)
        struct.pack_into("<I", hdr, opt + 4, 0x1000)
        struct.pack_into("<I", hdr, opt + 16, 0x1000)
        struct.pack_into("<I", hdr, opt + 20, 0x1000)
        struct.pack_into("<I", hdr, opt + 28, 0x400000)
        struct.pack_into("<I", hdr, opt + 56, 0x3000)
        struct.pack_into("<I", hdr, opt + 60, 0x400)
        struct.pack_into("<II", hdr, opt + 96 + 8, 0x2000, 0x28)
        struct.pack_into("<I", hdr, opt + 92, 16)
        for i, (name, vs, va, rs, rp) in enumerate([
                (b".text", 0x1000, 0x1000, 0x1000, 0x400),
                (b".idata", 0x1000, 0x2000, 0x1000, 0x1400)]):
            o = 248 + i * 40
            hdr[o:o + 8] = name.ljust(8, b"\0")
            struct.pack_into("<IIII", hdr, o + 8, vs, va, rs, rp)
        image += hdr
        image += struct.pack("<I", imp_list_off)
        image += struct.pack("<I", 0)
        image += struct.pack("<I", pe_off)
        image = bytes(image)
        stream = literal_stream(image, 32)
        upx_hdr = b"UPX!" + bytes([13, 9, 8, 7]) + struct.pack(
            "<IIIII", zlib.adler32(image) & 0xFFFFFFFF,
            zlib.adler32(stream) & 0xFFFFFFFF,
            len(image), len(stream), 0x2400) + bytes([0, 0, 0, 0])
        rsrc = bytearray(0x200)
        rsrc[0x40:0x40 + 13] = b"MSVBVM50.DLL\0"
        packed = make_pe([
            ("UPX0", 0x2000, 0x1000, b""),
            ("UPX1", 0x2000, 0x3000, upx_hdr + stream),
            (".rsrc", 0x1000, 0x8000, bytes(rsrc)),
        ], entry_rva=0x3000, dirs={1: (0x8000, 0x9C)})
        un = M.auto_unpack_packed(packed)
        self.assertIsNotNone(un)
        self.assertTrue(un["ok"], un)
        self.assertIn("NRV2E", un["info"])
        pe = M.parse_pe(un["pe_data"])
        self.assertIn("MSVBVM50.DLL", dict(pe.imports))


class ApEncoder:
    """aPLib 合成編碼器（tag byte MSB 先出）。"""

    def __init__(self, first):
        self.stream = bytearray([first])
        self.out = bytearray([first])
        self.tag_off = None
        self.tag_bits = 0
        self.last_off = 0
        self.last_was_match = False

    def bit(self, b):
        if self.tag_bits == 0:
            self.tag_off = len(self.stream)
            self.stream.append(0)
            self.tag_bits = 8
        self.tag_bits -= 1
        if b:
            self.stream[self.tag_off] |= 1 << self.tag_bits

    def byte(self, b):
        self.stream.append(b)

    def gamma(self, v):
        assert v >= 2
        rest = bin(v)[2:][1:]  # 去 MSB 後位元（v=2->0,4->00）
        for i, d in enumerate(rest):
            self.bit(int(d))
            self.bit(1 if i < len(rest) - 1 else 0)

    def literal(self, data):
        for b in data:
            self.bit(0)
            self.byte(b)
            self.out.append(b)
            self.last_was_match = False

    def match(self, off, copy_len, reuse=False):
        self.bit(1)
        self.bit(0)
        context = 1 if self.last_was_match else 2
        if reuse:
            assert off == self.last_off
            self.gamma(context if context >= 2 else 2) \
                if context == 2 else self._gamma_one()
            self.gamma(copy_len)
        else:
            g = context + 1 + (off >> 8)
            self.gamma(g)
            self.byte(off & 0xFF)
            adj = 2 if (off >= 32000 or off < 128) else \
                (1 if off >= 1280 else 0)
            self.gamma(copy_len - adj)
            self.last_off = off
        for _ in range(copy_len):
            self.out.append(self.out[-off])
        self.last_was_match = True

    def _gamma_one(self):
        # context=1 時 gamma 值 1 不可編（gamma>=2）；
        # 實務上 match 後重用以 g=1 表示——見 decoder：
        # g==context(1) 需 gamma 解出 1，但 gamma 最小 2，
        # 故此路徑不存在，測試不使用。
        raise AssertionError("context=1 reuse 不可編")

    def short_match(self, off, copy_len):
        assert 1 <= off <= 127 and copy_len in (2, 3)
        self.bit(1); self.bit(1); self.bit(0)
        self.byte((off << 1) | (copy_len - 2))
        self.last_off = off
        for _ in range(copy_len):
            self.out.append(self.out[-off])
        self.last_was_match = True

    def single(self, off):
        self.bit(1); self.bit(1); self.bit(1)
        for i in (3, 2, 1, 0):
            self.bit((off >> i) & 1)
        self.out.append(0 if off == 0 else self.out[-off])
        self.last_was_match = False

    def end(self):
        self.bit(1); self.bit(1); self.bit(0)
        self.byte(0)
        return bytes(self.stream)


class TestAplib(unittest.TestCase):
    def test_roundtrip_ops(self):
        enc = ApEncoder(ord("M"))
        enc.literal(b"Z\x90\x00ABCD")
        enc.match(4, 12)             # off<128, adj+2
        enc.literal(b"!")
        enc.match(4, 6, reuse=True)  # literal 後 context=2
        enc.short_match(5, 3)
        enc.single(3)
        enc.single(0)                # 輸出 0x00
        enc.literal(bytes(range(200)))
        enc.match(150, 30)           # 128<=off<1280, adj 0
        stream = enc.end()
        out = M.aplib_decompress(stream)
        self.assertEqual(out, bytes(enc.out))
        out2 = M.aplib_decompress(stream, len(enc.out))
        self.assertEqual(out2, bytes(enc.out))

    def test_far_offsets(self):
        enc = ApEncoder(65)
        enc.literal(bytes((i * 13) & 0xFF for i in range(2000)))
        enc.match(1500, 40)          # >=1280 adj+1
        stream = enc.end()
        self.assertEqual(M.aplib_decompress(stream),
                         bytes(enc.out))

    def test_truncated_and_bad(self):
        with self.assertRaises(ValueError):
            M.aplib_decompress(b"")
        with self.assertRaises(ValueError):
            M.aplib_decompress(b"M\x00")  # literal 缺 byte
        enc = ApEncoder(65)
        enc.literal(b"B")
        enc.short_match(2, 2)
        stream = enc.end()
        with self.assertRaises(ValueError):
            M.aplib_decompress(stream, 9999)

    def test_ap32_roundtrip_and_crc(self):
        enc = ApEncoder(ord("M"))
        enc.literal(b"Z hello hello hello")
        enc.match(6, 12)
        stream = enc.end()
        orig = bytes(enc.out)
        blob = b"AP32" + struct.pack(
            "<IIIII", 24, len(stream),
            binascii.crc32(stream) & 0xFFFFFFFF, len(orig),
            binascii.crc32(orig) & 0xFFFFFFFF) + stream
        un = M.unpack_ap32_static(blob)
        self.assertTrue(un["ok"], un)
        self.assertEqual(un["data"], orig)
        bad = bytearray(blob)
        bad[-1] ^= 0xFF
        self.assertFalse(M.unpack_ap32_static(bytes(bad))["ok"])
        self.assertEqual(M.find_ap32_blobs(b"xx" + blob)[0]["data"],
                         orig)
        self.assertEqual(M.find_ap32_blobs(b"AP32garbage"), [])

    def test_ap32_auto_unpack_mew_section(self):
        inner = make_pe([(".text", 0x1000, 0x1000,
                          b"\x90" * 0x200)])
        enc = ApEncoder(inner[0])
        enc.literal(inner[1:200])
        # 其餘以 literal 補齊（合成驗證，不求壓縮率）
        enc.literal(inner[200:])
        stream = enc.end()
        blob = b"AP32" + struct.pack(
            "<IIIII", 24, len(stream),
            binascii.crc32(stream) & 0xFFFFFFFF, len(inner),
            binascii.crc32(inner) & 0xFFFFFFFF) + stream
        packed = make_pe([
            (".text", 0x1000, 0x1000, b""),
            (".mew", 0x2000, 0x2000, blob),
        ], entry_rva=0x2000)
        un = M.auto_unpack_packed(packed)
        self.assertIsNotNone(un)
        self.assertTrue(un["ok"], un)
        self.assertEqual(un["pe_data"], inner)
        self.assertIn("AP32", un["info"])


class TestDetectionOnlyHonesty(unittest.TestCase):
    def test_other_packers_detection_only_with_reason(self):
        # 第二十五輪 B 更新（證據：round25_b_diag 真樣本逐位元組
        # 對照）：Petite 2.x 已自動解包、MPRESS PE32+ LZMAT 已
        # 自動解包；PECompact/NSPack 維持 detection-only 且
        # auto_unpack_packed 回 {ok: False} 中文錯誤（不再回
        # None 默默略過）；合成 Petite 區段 stub 非 2.x 佈局亦
        # 回 {ok: False} 明示僅偵測，不假裝解包。
        # (區段, 殼名, 說明關鍵字, auto 行為: none/error)
        cases = [(".MPRESS1", "MPRESS", "LZMAT", "none"),
                 ("PEC2", "PECompact", "LZMA", "error"),
                 (".fsg", "FSG", "aPLib", "none"),
                 (".mew", "MEW", "aPLib", "none"),
                 (".petite", "Petite", "自動解包", "error"),
                 ("petite", "Petite", "自動解包", "error"),
                 (".nsp0", "NSPack", "detection-only", "error"),
                 (".upx0", "WinUpack", "aPLib", "none")]
        for sec, packer, needle, auto in cases:
            data = make_pe([(sec, 0x1000, 0x1000,
                             b"\x90" * 0x200)])
            r = M.detect_packers(data)
            self.assertEqual(r["signatures"][0]["packer"],
                             packer, sec)
            self.assertIn(needle, r["unpack_support"], sec)
            un = M.auto_unpack_packed(data)
            if auto == "none":
                # 無可驗證解包路徑時不假裝自動解包
                self.assertIsNone(un, sec)
            else:
                self.assertIsNotNone(un, sec)
                self.assertFalse(un["ok"], sec)
                self.assertEqual(un["packer"], packer, sec)
                self.assertIn("僅偵測", un["error"], sec)


if __name__ == "__main__":
    unittest.main(verbosity=2)

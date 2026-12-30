#!/usr/bin/env python3
# 第二十二輪（Kawai 診斷）：UPX/ASPack 自動解包。
# NRV2D 解壓、filter 0x16/0x26 還原、解析前自動解包路徑
# （合成 UPX PE，literal-only NRV2D 串流）、失敗中文錯誤。
# 真樣本 Kawai2003/2004/2005（NRV2D）與 Kawai2002（ASPack）
# 已於 kawai_diag 手工驗證（Adler-32 全等、表單/控件量化），
# 樣本不進測試包。
import importlib.util
import os
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r22", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r22"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class BitWriter:
    """模擬 NRV le32 bit reader 消耗順序的編碼器。"""

    def __init__(self):
        self.stream = bytearray()
        self.word_off = None
        self.bits_left = 0
        self.word = 0

    def bit(self, b):
        if self.bits_left == 0:
            self.word_off = len(self.stream)
            self.stream += b"\0\0\0\0"
            self.bits_left = 32
            self.word = 0
        self.bits_left -= 1
        if b:
            self.word |= 1 << self.bits_left
        struct.pack_into("<I", self.stream, self.word_off,
                         self.word)

    def byte(self, b):
        self.stream.append(b)

    def literal(self, b):
        self.bit(1)
        self.byte(b)


def nrv2d_literal_stream(data: bytes) -> bytes:
    w = BitWriter()
    for b in data:
        w.literal(b)
    return bytes(w.stream)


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


def make_upx_packed(method=5):
    # 原映像：.text(0x1000) + .idata(0x2000) + import list
    # + 原 PE header 區塊 + last4
    image = bytearray(0x2000)
    image[0:4] = b"\x55\x8b\xec\x83"
    imp_list_off = len(image)
    # DLL 名偏移相對加殼檔 import directory 檔案偏移（見下）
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
    struct.pack_into("<I", hdr, opt + 4, 0x1000)   # code size
    struct.pack_into("<I", hdr, opt + 16, 0x1000)  # entry
    struct.pack_into("<I", hdr, opt + 20, 0x1000)  # base code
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
    stream = nrv2d_literal_stream(bytes(image))
    upx_hdr = b"UPX!" + bytes([12, 9, method, 7]) + struct.pack(
        "<IIIII", zlib.adler32(bytes(image)) & 0xFFFFFFFF,
        zlib.adler32(stream) & 0xFFFFFFFF,
        len(image), len(stream), 0x2400) + bytes([0, 0, 0, 0])
    # .rsrc 內容：import directory + DLL 名（偏移 0x40）
    rsrc = bytearray(0x200)
    rsrc[0x40:0x40 + 13] = b"MSVBVM50.DLL\0"
    packed = make_pe([
        ("UPX0", 0x2000, 0x1000, b""),
        ("UPX1", 0x2000, 0x3000, upx_hdr + stream),
        (".rsrc", 0x1000, 0x8000, bytes(rsrc)),
    ], entry_rva=0x3000, dirs={1: (0x8000, 0x9C)})
    return packed


class TestNRV2D(unittest.TestCase):
    def test_literal_roundtrip(self):
        data = bytes(range(256)) * 3
        out = M.upx_nrv2d_decompress(
            nrv2d_literal_stream(data), len(data))
        self.assertEqual(out, data)

    def test_match_decode(self):
        w = BitWriter()
        for b in b"ABCD":
            w.literal(b)
        w.bit(0)          # match
        w.bit(1)          # m=3
        w.bit(1)          # gamma 結束
        w.byte(7)         # v=7 -> off=4, length 首 bit 0
        w.bit(1)          # length=1 -> +1 = 2
        out = M.upx_nrv2d_decompress(bytes(w.stream), 6)
        self.assertEqual(out, b"ABCDAB")

    def test_truncated_raises(self):
        with self.assertRaises(ValueError):
            M.upx_nrv2d_decompress(b"\xff\xff", 100)


class TestUnfilter(unittest.TestCase):
    def test_filter_26_cto(self):
        # E8 + cto=5 marker, BE target=0x5000105? 目標偏移
        # target = cto<<24 + 0x100, opcode at 0x10
        buf = bytearray(0x200)
        buf[0x10] = 0xE8
        struct.pack_into(">I", buf, 0x11, (5 << 24) + 0x100)
        out, n = M.upx_unfilter(bytes(buf), 0x26, 5, 0, 0x200)
        self.assertEqual(n, 1)
        disp = struct.unpack_from("<i", out, 0x11)[0]
        self.assertEqual(0x10 + 1 + disp, 0x100)  # val=目標+4

    def test_filter_16_be(self):
        buf = bytearray(0x200)
        buf[0x20] = 0xE9
        # filtered BE = disp + opcode_offset; disp=0x50
        struct.pack_into(">I", buf, 0x21, 0x50 + 0x20 + 1)
        out, n = M.upx_unfilter(bytes(buf), 0x16, 0, 0, 0x200)
        self.assertEqual(n, 1)
        self.assertEqual(
            struct.unpack_from("<i", out, 0x21)[0], 0x50)

    def test_unknown_filter_raises(self):
        with self.assertRaises(ValueError):
            M.upx_unfilter(b"\0" * 64, 0x7F, 0, 0, 64)


class TestAutoUnpack(unittest.TestCase):
    def test_upx_auto_unpack_and_imports(self):
        packed = make_upx_packed()
        un = M.auto_unpack_packed(packed)
        self.assertIsNotNone(un)
        self.assertTrue(un["ok"], un)
        self.assertIn("NRV2D", un["info"])
        pe = M.parse_pe(un["pe_data"])
        dlls = dict(pe.imports)
        self.assertIn("MSVBVM50.DLL", dlls)
        self.assertIn("TestFunc", dlls["MSVBVM50.DLL"])

    def test_analyze_auto_path(self):
        packed = make_upx_packed()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "packed.exe"
            p.write_bytes(packed)
            a = M.analyze_vb6(str(p))
        self.assertIn("已自動解 UPX", a.unpack_info)
        self.assertIn("NRV2D", a.unpack_info)
        self.assertTrue(any("已自動解 UPX" in e
                            for e in a.errors))

    def test_nrv2e_now_supported(self):
        # 第二十三輪 NRV2E 已實作：合成檔正確解包成功
        packed = make_upx_packed(method=8)
        un = M.auto_unpack_packed(packed)
        self.assertTrue(un["ok"], un.get("error"))

    def test_non_packed_none(self):
        plain = make_pe([(".text", 0x1000, 0x1000,
                          b"\x90" * 0x200)])
        self.assertIsNone(M.auto_unpack_packed(plain))

    def test_aspack_signature_mismatch_error(self):
        fake = make_pe([
            (".text", 0x1000, 0x1000, b"\0" * 0x200),
            (".aspack", 0x1000, 0x2000, b"\0" * 0x200),
            (".adata", 0x1000, 0x3000, b""),
        ], entry_rva=0x2000)
        un = M.auto_unpack_packed(fake)
        self.assertIsNotNone(un)
        self.assertFalse(un["ok"])
        self.assertTrue(un["error"])


if __name__ == "__main__":
    unittest.main()

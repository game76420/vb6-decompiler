#!/usr/bin/env python3
# 第二十四輪 C 測試：FSG/MEW/MPRESS 靜態解包＋字串編輯寫回。
# 合成測試自包含；真樣本存在才跑（只靜態讀取、絕不執行）。
# 執行：VB6_TOOL=reports/round24_c_work/vb6_tool.py \
#       python3 tests/test_round24_c.py
import importlib.util
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round24_c_work" / "samples_dl"


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r24c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r24c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def aplib_literal(payload: bytes) -> bytes:
    """literal-only aPLib 串流（首 byte 原樣、0=literal、
    110+0x00 結束），tag byte 交錯位置依解碼器讀序。"""
    out = bytearray(payload[:1])
    tag_pos = None
    bits_left = 0

    def bit(b):
        nonlocal tag_pos, bits_left
        if bits_left == 0:
            tag_pos = len(out)
            out.append(0)
            bits_left = 8
        bits_left -= 1
        if b:
            out[tag_pos] |= 1 << bits_left

    for b in payload[1:]:
        bit(0)
        out.append(b)
    bit(1)
    bit(1)
    bit(0)
    out.append(0)
    return bytes(out)


def make_pe(sections, entry=0x1000, is64=False, timestamp=b"\0\0\0\0",
            size_of_image=0x8000, file_size=0x800):
    """最小 PE32/PE32+ 表頭（偵測/解包合成測試用）。"""
    e = 0x80
    opt_size = 0xF0 if is64 else 0xE0
    data = bytearray(file_size)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, e)
    data[e:e + 4] = b"PE\0\0"
    struct.pack_into("<H", data, e + 4, 0x8664 if is64 else 0x14C)
    struct.pack_into("<H", data, e + 6, len(sections))
    data[e + 8:e + 12] = timestamp
    struct.pack_into("<H", data, e + 20, opt_size)
    opt = e + 24
    struct.pack_into("<H", data, opt, 0x20B if is64 else 0x10B)
    struct.pack_into("<I", data, opt + 16, entry)
    if is64:
        struct.pack_into("<Q", data, opt + 24, 0x140000000)
        struct.pack_into("<I", data, opt + 108, 16)
    else:
        struct.pack_into("<I", data, opt + 28, 0x400000)
        struct.pack_into("<I", data, opt + 92, 16)
    struct.pack_into("<I", data, opt + 32, 0x1000)
    struct.pack_into("<I", data, opt + 36, 0x200)
    struct.pack_into("<I", data, opt + 56, size_of_image)
    struct.pack_into("<I", data, opt + 60, 0x200)
    sec_off = opt + opt_size
    for i, (name, va, vsize, raw_ptr, raw_size) in enumerate(sections):
        o = sec_off + i * 40
        raw_name = name if isinstance(name, bytes) else name.encode()
        data[o:o + 8] = raw_name[:8].ljust(8, b"\0")
        struct.pack_into("<IIII", data, o + 8, vsize, va,
                         raw_size, raw_ptr)
        struct.pack_into("<I", data, o + 36, 0xE0000060)
    return data


class TestCodecs(unittest.TestCase):
    def test_aplib_literal_consumed(self):
        payload = b"Hello, aPLib world!"
        stream = aplib_literal(payload) + b"TRAIL"
        out, cons = M.aplib_decompress_ex(stream)
        self.assertEqual(out, payload)
        self.assertEqual(cons, len(stream) - 5)

    def test_lzmat_literal(self):
        payload = b"ABCDEFGHI"
        stream = payload[:1] + b"\0" + payload[1:]
        out, cons = M.lzmat_decompress_ex(stream, len(payload))
        self.assertEqual(out, payload)
        self.assertEqual(cons, len(stream))

    def test_lzmat_truncated_raises(self):
        with self.assertRaises(ValueError):
            M.lzmat_decompress(b"A\0BC", 100)

    def test_mpress_unfilter(self):
        data = bytearray(0x2000)
        data[0] = 0xE8
        struct.pack_into("<i", data, 1, 0x100)   # 正值編碼
        data[0x10] = 0xE9
        struct.pack_into("<i", data, 0x11, -0x20)  # 不還原
        data[0x20] = 0xE8
        struct.pack_into("<i", data, 0x21, -1)   # 負值回繞編碼
        out, count = M.mpress_unfilter_e8e9(bytes(data))
        self.assertEqual(count, 2)
        self.assertEqual(struct.unpack_from("<i", out, 1)[0], 0xFF)
        self.assertEqual(struct.unpack_from("<i", out, 0x11)[0], -0x20)
        # limit=0x1000, ebx=0x21: -1+0x21+0x1000-0x21=0xFFF
        self.assertEqual(struct.unpack_from("<i", out, 0x21)[0], 0xFFF)


class TestDetectionSynthetic(unittest.TestCase):
    def test_fsg_timestamp(self):
        data = bytes(make_pe([(b"\0" * 8, 0x1000, 0x1000, 0x200, 0x200)],
                             timestamp=b"FSG!"))
        r = M.detect_packers(data)
        self.assertIn("FSG", r["verdict"])
        self.assertIn("自動解包", r["unpack_support"])

    def test_mew_section_name(self):
        data = bytes(make_pe([(b"MEW\0stub", 0x1000, 0x1000, 0x200, 0x200)]))
        r = M.detect_packers(data)
        self.assertIn("MEW", r["verdict"])

    def test_nspack_no_dot(self):
        data = bytes(make_pe([("nsp0", 0x1000, 0x5000, 0x200, 0x100),
                              ("nsp1", 0x6000, 0x2000, 0x400, 0x200)]))
        r = M.detect_packers(data)
        self.assertIn("NSPack", r["verdict"])
        self.assertIn("僅偵測", r["unpack_support"])

    def test_pecompact_petite_detection_only(self):
        for name, packer in ((".pec1", "PECompact"), ("petite", "Petite")):
            data = bytes(make_pe([(name, 0x1000, 0x1000, 0x200, 0x200)]))
            r = M.detect_packers(data)
            self.assertIn(packer, r["verdict"], name)
            self.assertIn("僅偵測", r["unpack_support"], name)

    def test_mpress_x64_detection_only(self):
        data = bytes(make_pe([(".MPRESS1", 0x1000, 0x1000, 0x200, 0x200),
                              (".MPRESS2", 0x2000, 0x1000, 0x400, 0x200)],
                             is64=True))
        un = M.unpack_mpress_static(data)
        self.assertFalse(un["ok"])
        self.assertIn("PE32+", un["error"])


class TestStringEdit(unittest.TestCase):
    def setUp(self):
        self.data = (b"MZ" + b"\0" * 100 + b"HelloWorld\0"
                     + b"HelloWorld\0"
                     + "你好世界".encode("utf-16le") + b"\0\0"
                     + "測試字串".encode("cp950") + b"\0")

    def test_parse_specs(self):
        self.assertEqual(M.parse_string_edit_spec("0x10:a:b"), (16, "a:b"))
        self.assertEqual(M.parse_string_replace_spec("a=b=c"), ("a", "b=c"))
        with self.assertRaises(ValueError):
            M.parse_string_edit_spec("nocolon")
        with self.assertRaises(ValueError):
            M.parse_string_replace_spec("=new")

    def test_offset_ansi_shorter_padded(self):
        off = self.data.find(b"HelloWorld")
        out, changes = M.apply_string_edits(self.data, edits=[(off, "Hi")])
        self.assertEqual(len(changes), 1)
        self.assertEqual(out[off:off + 11], b"Hi" + b"\0" * 9)
        self.assertEqual(len(out), len(self.data))

    def test_offset_utf16le(self):
        off = self.data.find("你好世界".encode("utf-16le"))
        out, changes = M.apply_string_edits(
            self.data, edits=[(off, "您好")], encoding="utf16le")
        self.assertEqual(changes[0]["encoding"], "utf16le")
        self.assertEqual(out[off:off + 10],
                         "您好".encode("utf-16le") + b"\0" * 6)

    def test_offset_utf16le_ascii_auto(self):
        data = b"\0\0" + "HelloWorld".encode("utf-16le") + b"\0\0"
        out, changes = M.apply_string_edits(data, edits=[(2, "Hi")])
        self.assertEqual(changes[0]["encoding"], "utf16le")

    def test_replace_all_both_encodings(self):
        data = (b"HelloWorld\0" + "HelloWorld".encode("utf-16le")
                + b"\0\0")
        out, changes = M.apply_string_edits(
            data, replaces=[("HelloWorld", "Hi")])
        self.assertEqual(len(changes), 2)
        self.assertEqual({c["encoding"] for c in changes},
                         {"ansi", "utf16le"})

    def test_replace_cp950(self):
        out, changes = M.apply_string_edits(
            self.data, replaces=[("測試字串", "新字")])
        self.assertEqual(len(changes), 1)
        self.assertIn("新字".encode("cp950"), out)

    def test_longer_rejected(self):
        with self.assertRaises(ValueError):
            M.apply_string_edits(
                self.data, replaces=[("HelloWorld", "HelloWorld!")])
        off = self.data.find(b"HelloWorld")
        with self.assertRaises(ValueError):
            M.apply_string_edits(self.data, edits=[(off, "HelloWorld!")])

    def test_not_found_and_bad_offset(self):
        with self.assertRaises(ValueError):
            M.apply_string_edits(self.data, replaces=[("不存在", "x")])
        with self.assertRaises(ValueError):
            M.apply_string_edits(self.data, edits=[(2, "x")])  # 零 byte

    def test_write_copy_verify_refuse_original(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.bin"
            out = Path(td) / "out.bin"
            src.write_bytes(self.data)
            res = M.write_string_edit_file(
                str(src), str(out), replaces=[("HelloWorld", "Hi")])
            self.assertTrue(res["verified"])
            self.assertEqual(len(res["changes"]), 2)
            self.assertEqual(src.read_bytes(), self.data)
            with self.assertRaises(ValueError):
                M.write_string_edit_file(
                    str(src), str(src), replaces=[("HelloWorld", "Hi")])
            with self.assertRaises(ValueError):
                M.write_string_edit_file(
                    str(src), "", replaces=[("HelloWorld", "Hi")])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.bin"
            out = Path(td) / "out.bin"
            src.write_bytes(self.data)
            r = subprocess.run(
                [sys.executable, str(TOOL), str(src),
                 "--string-replace", "HelloWorld=Hi",
                 "--string-out", str(out)],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("共 2 處", r.stdout)
            r2 = subprocess.run(
                [sys.executable, str(TOOL), str(src),
                 "--string-replace", "HelloWorld=Hi"],
                capture_output=True, text=True, timeout=120)
            self.assertNotEqual(r2.returncode, 0)


@unittest.skipUnless(SAMPLES.is_dir(), "真樣本未下載（samples_dl 不存在）")
class TestRealSamples(unittest.TestCase):
    """真加殼樣本靜態解包（絕不執行）；golden 為 unipacker
    模擬 dump，差異應僅 import fix/IAT 區。"""

    def unpack(self, rel, fn):
        data = (SAMPLES / rel).read_bytes()
        un = fn(data)
        self.assertTrue(un["ok"], un.get("error"))
        hdr = M.parse_pe_header_raw(un["pe_data"])
        self.assertGreater(len(hdr["sections"]), 0)
        return un

    def test_fsg133_golden(self):
        un = self.unpack("fsg133_dulek.exe", M.unpack_fsg_static)
        self.assertEqual(un["oep_rva"], 0x40300)
        gold = (SAMPLES / "gold_fsg133.bin").read_bytes()
        for b in un["blocks"][:-1]:
            blk = un["image"][b["dest_rva"]:
                              b["dest_rva"] + b["unpacked_size"]]
            self.assertEqual(blk, gold[b["dest_rva"]:
                                       b["dest_rva"] + b["unpacked_size"]])

    def test_fsg131_and_20(self):
        un = self.unpack("fsg131_dulek.exe", M.unpack_fsg_static)
        self.assertEqual(un["oep_rva"], 0x40300)
        un = self.unpack("ppc/fsg20_packed.exe", M.unpack_fsg_static)
        self.assertEqual(un["oep_rva"], 0x11B0)

    def test_mew_both_modes(self):
        un = self.unpack("ppc/mew11_packed.exe", M.unpack_mew_static)
        self.assertIn("aPPack", un["method"])
        un = self.unpack("lbop20_mew.exe", M.unpack_mew_static)
        self.assertIn("LZMA", un["method"])
        self.assertEqual(un["oep_rva"], 0x1252)

    def test_mpress_both_codecs(self):
        un = self.unpack("lbop20_mpress.exe", M.unpack_mpress_static)
        self.assertIn("LZMA", un["method"])
        self.assertEqual(un["oep_rva"], 0x1252)
        un = self.unpack("unpackme32_mpress.exe", M.unpack_mpress_static)
        self.assertIn("LZMAT", un["method"])
        self.assertEqual(un["oep_rva"], 0x1110)
        for rel in ("ppc/mpress219_packed.exe",
                    "ppc/mpress127_packed.exe"):
            un = self.unpack(rel, M.unpack_mpress_static)
            self.assertEqual(un["oep_rva"], 0x11B0)

    def test_detection_only_samples(self):
        for rel, packer in (
                ("lbop20_pecompact.exe", "PECompact"),
                ("ppc/pecompact279_packed.exe", "PECompact"),
                ("lbop20_petite.exe", "Petite"),
                ("ppc/petite24_packed.exe", "Petite"),
                ("ppc/nspack23_packed.exe", "NSPack")):
            r = M.detect_packers((SAMPLES / rel).read_bytes())
            self.assertIn(packer, r["verdict"], rel)
            self.assertIn("僅偵測", r["unpack_support"], rel)

    def test_auto_unpack_flow(self):
        for rel in ("fsg133_dulek.exe", "lbop20_mew.exe",
                    "lbop20_mpress.exe"):
            a = M.auto_unpack_packed((SAMPLES / rel).read_bytes())
            self.assertTrue(a and a["ok"], rel)
            self.assertTrue(a["pe_data"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

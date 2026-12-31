# 第二十六輪 B 測試：PECompact 2.x LZMA codec 與
# NSPack 2.3 自動解包。
# 真樣本只靜態分析、絕不執行；樣本缺失時 skip。
import importlib.util
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.environ.get("VB6_TOOL") or os.path.join(HERE, "vb6_tool.py")
SAMPLES = os.path.join(HERE, "samples")
if not os.path.isdir(SAMPLES):
    SAMPLES = os.path.join(os.path.dirname(HERE), "reports",
                           "round26_b_work", "samples")

_spec = importlib.util.spec_from_file_location("vb6_r26b", TOOL)
vb6 = importlib.util.module_from_spec(_spec)
sys.modules["vb6_r26b"] = vb6
_spec.loader.exec_module(vb6)


def sample(name):
    path = os.path.join(SAMPLES, name)
    if not os.path.exists(path):
        raise unittest.SkipTest(f"樣本缺失: {name}")
    with open(path, "rb") as f:
        return f.read()


def section_diff(img, basic, va, vs, rp):
    return sum(1 for i in range(vs) if img[va + i] != basic[rp + i])


class TestPecompact(unittest.TestCase):
    def test_279_loader_and_blocks(self):
        r = vb6.unpack_pecompact_static(
            sample("pecompact279_packed.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["method"], "PECompact 2.x LZMA")
        self.assertEqual(r["oep_rva"], 0x11B0)
        self.assertEqual(r["loader_size"], 5756)
        self.assertEqual(r["loader_consumed"], 2901)
        self.assertEqual(len(r["blocks"]), 5)

    def test_279_byte_exact_sections(self):
        r = vb6.unpack_pecompact_static(
            sample("pecompact279_packed.exe"))
        basic = sample("basic_x86.exe")
        img = r["image"]
        for va, vs, rp in [(0x1000, 0x329, 0x400),
                           (0x3000, 0x56, 0xC00),
                           (0x4000, 0x200, 0xE00)]:
            self.assertEqual(img[va:va + vs], basic[rp:rp + vs],
                             f"VA 0x{va:X} 應逐位元組相同")
        # .rdata/.reloc 為自訂匯入/reloc 表變形，
        # 不宣稱相同（揭露），差異數固定對照
        self.assertEqual(
            section_diff(img, basic, 0x2000, 0x242, 0x800), 20)
        self.assertEqual(
            section_diff(img, basic, 0x5000, 0x3C, 0x1000), 39)

    def test_lbop_unpack(self):
        r = vb6.unpack_pecompact_static(
            sample("lbop20_pecompact.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["oep_rva"], 0x1252)
        self.assertEqual(r["loader_size"], 9824)
        self.assertEqual(r["loader_consumed"], 2886)
        self.assertTrue(any("checksum 0xCF4A97AB" in n
                            for n in r["notes"]))

    def test_pecompact_auto_unpack(self):
        for name in ("pecompact279_packed.exe",
                     "lbop20_pecompact.exe"):
            r = vb6.auto_unpack_packed(sample(name))
            self.assertTrue(r["ok"], r.get("error"))
            self.assertEqual(r["packer"], "PECompact")
            self.assertEqual(r["pe_data"][:2], b"MZ")

    def test_pecompact_mutated_stub_detection_only(self):
        data = bytearray(sample("pecompact279_packed.exe"))
        # EP stub 首 byte 損壞 → 非已驗證佈局，僅偵測
        hdr = vb6.parse_pe_header_raw(bytes(data))
        off = vb6._r24_rva_to_off(hdr, bytes(data),
                                  hdr["entry_rva"])
        data[off] = 0x90
        r = vb6.unpack_pecompact_static(bytes(data))
        self.assertFalse(r["ok"])
        self.assertIn("僅偵測", r["error"])


class TestNspack(unittest.TestCase):
    def test_stage2_and_payload(self):
        r = vb6.unpack_nspack_static(
            sample("nspack23_packed.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["method"], "NSPack 2.3 LZMA")
        self.assertEqual(r["oep_rva"], 0x11B0)
        self.assertEqual(r["stage2_size"], 1792)
        self.assertEqual(r["stage2_consumed"], 1340)
        self.assertEqual(r["unfilter_count"], 9)
        self.assertEqual(r["blocks"][0]["unpacked_size"],
                         0x5000)

    def test_byte_exact_sections(self):
        r = vb6.unpack_nspack_static(
            sample("nspack23_packed.exe"))
        basic = sample("basic_x86.exe")
        img = r["image"]
        for va, vs, rp in [(0x1000, 0x329, 0x400),
                           (0x3000, 0x56, 0xC00),
                           (0x4000, 0x200, 0xE00)]:
            self.assertEqual(img[va:va + vs], basic[rp:rp + vs],
                             f"VA 0x{va:X} 應逐位元組相同")
        self.assertEqual(
            section_diff(img, basic, 0x2000, 0x242, 0x800), 105)
        self.assertEqual(
            section_diff(img, basic, 0x5000, 0x3C, 0x1000), 54)

    def test_nspack_auto_unpack(self):
        r = vb6.auto_unpack_packed(sample("nspack23_packed.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["packer"], "NSPack")
        self.assertEqual(r["pe_data"][:2], b"MZ")

    def test_nspack_aplib_variant_truncated(self):
        with self.assertRaises(ValueError):
            vb6._r26_nsp_aplib_decompress(b"\x00")

    def test_nspack_mutated_loader_detection_only(self):
        data = bytearray(sample("nspack23_packed.exe"))
        # 損壞參數表 loader 入口欄位（nsp1 raw 0x200、
        # 參數表 RVA 0x6000、欄位偏移 0x10）
        data[0x200 + 0x10] ^= 0xFF
        r = vb6.unpack_nspack_static(bytes(data))
        self.assertFalse(r["ok"])
        self.assertIn("僅偵測", r["error"])


class TestCommon(unittest.TestCase):
    def test_basic_not_packed(self):
        self.assertIsNone(
            vb6.auto_unpack_packed(sample("basic_x86.exe")))

    def test_detect_notes_updated(self):
        notes = vb6._R23_PACKER_UNPACK_NOTES
        self.assertIn("自動解包", notes["PECompact"])
        self.assertIn("自動解包", notes["NSPack"])
        self.assertIn("僅偵測", notes["PECompact"])
        self.assertIn("僅偵測", notes["NSPack"])

    def test_lzma1_bad_props(self):
        with self.assertRaises(ValueError):
            vb6._r26_lzma1_decompress(b"\x00" * 16, 16, 225,
                                      0x10000)

    def test_cli_packer_scan(self):
        for name, label in (("pecompact279_packed.exe",
                             "PECompact"),
                            ("nspack23_packed.exe", "NSPack")):
            path = os.path.join(SAMPLES, name)
            if not os.path.exists(path):
                self.skipTest("樣本缺失")
            out = subprocess.run(
                [sys.executable, TOOL, "--packer-scan", path],
                capture_output=True, text=True, timeout=180)
            self.assertIn(label, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()

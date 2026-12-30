# 第二十五輪 B 測試：Petite 2.x / MPRESS PE32+ 自動解包，
# PECompact / NSPack detection-only 明示。
# 真樣本只靜態分析、絕不執行；樣本缺失時 skip。
import hashlib
import importlib.util
import os
import struct
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# 第二十五輪整合：tests/ 下預設整合版 work/ 與 B 線樣本目錄；
# 在 round25_b_work/ 內執行時維持原相對路徑。
_ROOT = os.path.dirname(HERE) if os.path.basename(HERE) == "tests" else None
TOOL = os.environ.get("VB6_TOOL") or (
    os.path.join(_ROOT, "work", "vb6_tool.py") if _ROOT
    else os.path.join(HERE, "vb6_tool.py"))
SAMPLES = (os.path.join(_ROOT, "reports", "round25_b_work", "samples")
           if _ROOT else os.path.join(HERE, "samples"))

_spec = importlib.util.spec_from_file_location("vb6_r25b", TOOL)
vb6 = importlib.util.module_from_spec(_spec)
sys.modules["vb6_r25b"] = vb6
_spec.loader.exec_module(vb6)


def sample(name):
    path = os.path.join(SAMPLES, name)
    if not os.path.exists(path):
        raise unittest.SkipTest(f"樣本缺失: {name}")
    with open(path, "rb") as f:
        return f.read()


class TestPetite(unittest.TestCase):
    def test_petite24_stage2_and_blocks(self):
        r = vb6.unpack_petite_static(sample("petite24_packed.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["stage2_size"], 0x3AD)
        self.assertEqual(r["stage2_consumed"], 830)
        self.assertEqual(len(r["blocks"]), 5)
        self.assertEqual(
            [b["dest_rva"] for b in r["blocks"]],
            [0x5000, 0x4000, 0x3000, 0x2000, 0x1000])

    def test_petite24_byte_exact_sections(self):
        r = vb6.unpack_petite_static(sample("petite24_packed.exe"))
        basic = sample("basic_x86.exe")
        img = r["image"]
        for va, vs, rp in [(0x1000, 0x329, 0x400),
                           (0x3000, 0x56, 0xC00),
                           (0x4000, 0x200, 0xE00)]:
            self.assertEqual(img[va:va + vs], basic[rp:rp + vs],
                             f"VA 0x{va:X} 應逐位元組相同")
        # .rdata 含匯入 mangling，不宣稱相同，但 fixture
        # 字串應還原
        self.assertIn(b"pe-fixture:basic-exe:ok", img)

    def test_petite_lbop_golden_region(self):
        r = vb6.unpack_petite_static(sample("lbop20_petite.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["stage2_consumed"], 803)
        gold = sample("gold_petite.bin")
        img = r["image"]
        self.assertEqual(img[0x13000:0x15000],
                         gold[0x13000:0x15000])
        diff = sum(1 for i in range(0x18000)
                   if gold[i] != img[i])
        self.assertLess(diff, 7000)

    def test_petite12_detection_only(self):
        r = vb6.unpack_petite_static(sample("petite12_packed.exe"))
        self.assertFalse(r["ok"])
        self.assertIn("僅偵測", r["error"])

    def test_petite_decoder_truncated(self):
        with self.assertRaises(ValueError):
            vb6.petite_decompress(b"\x00\x01", 100)

    def test_petite_auto_unpack(self):
        r = vb6.auto_unpack_packed(sample("petite24_packed.exe"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["packer"], "Petite")
        self.assertTrue(r["pe_data"][:2] == b"MZ")


class TestMpress64(unittest.TestCase):
    def test_mpress_x64_unpack(self):
        r = vb6.unpack_mpress_static(
            sample("mpress219_x64_packed.exe"))
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["method"], "MPRESS PE32+ LZMAT")
        self.assertEqual(r["oep_rva"], 0x141A)
        self.assertEqual(r["blocks"][0]["consumed_bytes"], 1137)
        self.assertIn(b"pe-fixture:basic-exe:ok", r["image"])
        self.assertIn(b"PE_SECRET_BLOCK", r["image"])

    def test_mpress_x64_unfilter_count(self):
        blob = bytearray(0x2000)
        out, n = vb6.mpress_unfilter_e8e9_64(bytes(blob))
        self.assertEqual(n, 0)
        self.assertEqual(len(out), 0x2000)

    def test_mpress_x64_auto_unpack(self):
        r = vb6.auto_unpack_packed(
            sample("mpress219_x64_packed.exe"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["packer"], "MPRESS")


class TestDetectionOnly(unittest.TestCase):
    def test_pecompact_detection_only(self):
        for name in ("pecompact279_packed.exe",
                     "lbop20_pecompact.exe"):
            r = vb6.auto_unpack_packed(sample(name))
            self.assertFalse(r["ok"])
            self.assertEqual(r["packer"], "PECompact")
            self.assertIn("僅偵測", r["error"])
            self.assertIn("LZMA", r["error"])

    def test_nspack_detection_only(self):
        r = vb6.auto_unpack_packed(sample("nspack23_packed.exe"))
        self.assertFalse(r["ok"])
        self.assertEqual(r["packer"], "NSPack")
        self.assertIn("僅偵測", r["error"])

    def test_basic_not_packed(self):
        self.assertIsNone(
            vb6.auto_unpack_packed(sample("basic_x86.exe")))

    def test_detect_notes_updated(self):
        notes = vb6._R23_PACKER_UNPACK_NOTES
        self.assertIn("自動解包", notes["Petite"])
        self.assertIn("PE32+", notes["MPRESS"])
        self.assertIn("僅偵測", notes["PECompact"])
        self.assertIn("僅偵測", notes["NSPack"])


class TestCli(unittest.TestCase):
    def test_cli_packer_scan(self):
        path = os.path.join(SAMPLES, "petite24_packed.exe")
        if not os.path.exists(path):
            self.skipTest("樣本缺失")
        out = subprocess.run(
            [sys.executable, TOOL, "--packer-scan", path],
            capture_output=True, text=True, timeout=120)
        self.assertIn("Petite", out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()

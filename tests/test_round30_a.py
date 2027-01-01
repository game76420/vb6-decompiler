#!/usr/bin/env python3
# 第三十輪 A 線：VB4 32 位元（VB40032.DLL/PE）支援。
# 真樣本 4 支（samples/r30a_*，來源與雜湊見
# samples/SAMPLES_R30A.md）：3DMAZE/EzFTP/Atomic 附原始碼 GT、
# YahtC 無 GT。覆蓋 runtime 偵測、VB4 header/ProjectInfo、
# 外部元件、表單/designer stream（控件類別/名稱/幾何/Caption）、
# VB4 16 位元 NE 只偵測明示未支援（合成）、VB5/VB6 回歸抽驗。
# 只靜態分析，不執行樣本。
# 執行：python3 tests/test_round30_a.py
# 整合後以 VB6_TOOL=work/vb6_tool.py 執行。
import importlib.util
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round30_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round30_a_work" / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r30a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r30a"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def analyze(name):
    return M.analyze_vb6(str(SAMPLES / name))


class TestVB4Detection(unittest.TestCase):
    def test_runtime_detect(self):
        for name in ("r30a_3dmaze.exe", "r30a_ezftp.exe",
                     "r30a_atomic.exe", "r30a_yahtc.exe"):
            pe = M.parse_pe((SAMPLES / name).read_bytes())
            self.assertEqual(M.detect_vb_runtime_version(pe), "VB4",
                             name)
            dlls = [d.upper() for d, _ in pe.imports]
            self.assertIn("VB40032.DLL", dlls, name)

    def test_analyze_no_crash_and_label(self):
        a = analyze("r30a_atomic.exe")
        self.assertEqual(a.vb_runtime, "VB4")
        self.assertIn("VB4 32 位元", M.compile_mode_label(a))
        # 整合後 B 線 VB4 opcode 表已支援（原 A 線未支援明標
        # 已由整合訊息取代，證據見 round30_b_diag）
        self.assertTrue(any("VB4 P-Code" in e and "opcode" in e
                            for e in a.errors))

    def test_vb4_16bit_ne_detect_only(self):
        # 第三十一輪 D 更新：偵測強化為 NE module reference
        # 含 VB40016（6 支真樣本證據，round31_d_diag），舊版
        # 只放字串的合成檔不再判 VB4-16；VB4-16 已部分支援
        # （表單解析），不再斷言「尚未支援」。
        def synthetic_ne(module_name):
            data = bytearray(0x800)
            data[0:2] = b"MZ"
            struct.pack_into("<I", data, 0x3C, 0x400)
            e = 0x400
            data[e:e + 2] = b"NE"
            struct.pack_into("<H", data, e + 0x1C, 1)
            struct.pack_into("<H", data, e + 0x1E, 1)
            struct.pack_into("<H", data, e + 0x22, 0x40)
            struct.pack_into("<H", data, e + 0x24, 0x48)
            struct.pack_into("<H", data, e + 0x26, 0x4C)
            struct.pack_into("<H", data, e + 0x28, 0x50)
            struct.pack_into("<H", data, e + 0x2A, 0x60)
            struct.pack_into("<H", data, e + 0x32, 4)
            struct.pack_into("<4H", data, e + 0x40, 0x60, 0x10,
                             0x1C10, 0)
            struct.pack_into("<H", data, e + 0x50, 0)
            name = module_name.encode()
            data[e + 0x60] = len(name)
            data[e + 0x61:e + 0x61 + len(name)] = name
            return bytes(data)

        self.assertTrue(M.detect_vb4_16bit(synthetic_ne("VB40016")))
        fake = bytearray(synthetic_ne("KERNEL"))
        fake[0x700:0x707] = b"VB40016"
        self.assertFalse(M.detect_vb4_16bit(bytes(fake)))
        with tempfile.NamedTemporaryFile(suffix=".exe",
                                         delete=False) as f:
            f.write(synthetic_ne("VB40016"))
            path = f.name
        try:
            a = M.analyze_vb6(path)
        finally:
            os.unlink(path)
        self.assertEqual(a.vb_runtime, "VB4-16")
        self.assertEqual(a.forms, [])
        self.assertTrue(any("VB4 16 位元" in e for e in a.errors))
        self.assertFalse(any("尚未支援，排後續" in e
                             for e in a.errors))

    def test_ne_without_vb40016_not_vb4(self):
        data = bytearray(0x200)
        data[:2] = b"MZ"
        struct.pack_into("<I", data, 0x3C, 0x80)
        data[0x80:0x82] = b"NE"
        self.assertFalse(M.detect_vb4_16bit(bytes(data)))


class TestVB4Header(unittest.TestCase):
    def test_atomic_header(self):
        a = analyze("r30a_atomic.exe")
        h = a.vb4_header
        self.assertIsNotNone(h)
        self.assertEqual(h.signature, bytes([0x81, 0x35, 0x54, 0xB6]))
        self.assertEqual(h.language_id, 0x409)
        self.assertEqual(h.sub_main_va, 0)
        self.assertEqual(h.form_count, 1)
        self.assertEqual(h.external_count, 2)
        self.assertEqual(h.exe_name, "atomic")
        self.assertEqual(h.project_name, "Project1")
        self.assertEqual(a.project_name, "Project1")
        pi = a.vb4_project
        self.assertEqual(pi.module_count, 1)   # GT: Module1 (misc.bas)
        self.assertEqual(pi.form_count, 1)
        self.assertEqual(
            [(e["file"], e["progid"]) for e in a.vb4_external],
            [("COMCTL32.OCX", "ComctlLib.Slider"),
             ("MSCOMM32.OCX", "MSCommLib.MSComm")])

    def test_3dmaze_header(self):
        a = analyze("r30a_3dmaze.exe")
        h = a.vb4_header
        self.assertEqual((h.form_count, h.external_count), (2, 1))
        self.assertEqual(h.exe_name, "3dmaze")
        self.assertEqual(h.project_title, "3DMaze")
        self.assertEqual(h.project_name, "Project1")
        self.assertEqual(a.vb4_external[0]["progid"],
                         "MSComDlg.CommonDialog")
        self.assertEqual(a.vb4_project.module_count, 0)

    def test_ezftp_header(self):
        a = analyze("r30a_ezftp.exe")
        h = a.vb4_header
        self.assertEqual((h.form_count, h.external_count), (3, 2))
        self.assertEqual(h.project_name, "FTP")
        self.assertEqual(h.project_title, "Easy FTP OLE Demo")
        self.assertEqual([e["progid"] for e in a.vb4_external],
                         ["EZFTPLib.EZFTP", "ComctlLib.ProgressBar"])

    def test_yahtc_header(self):
        a = analyze("r30a_yahtc.exe")
        h = a.vb4_header
        self.assertEqual((h.form_count, h.external_count), (9, 5))
        self.assertEqual(h.project_name, "Yahtc")
        self.assertIn("YahtC32", a.vb4_project.project_path)
        self.assertEqual(len(a.forms), 9)
        self.assertEqual(sum(len(f.controls) for f in a.forms), 284)


class TestVB4Forms(unittest.TestCase):
    def test_atomic_form_vs_gt(self):
        a = analyze("r30a_atomic.exe")
        self.assertEqual(len(a.forms), 1)
        f = a.forms[0]
        self.assertEqual(f.name, "MainForm")
        self.assertEqual((f.client_left, f.client_top,
                          f.client_width, f.client_height),
                         (1320, 1575, 6750, 6105))
        self.assertEqual(f.border_style, 3)
        self.assertEqual(f.font_name, "System")
        self.assertEqual(f.font_weight, 700)
        self.assertAlmostEqual(f.font_size, 9.75)
        self.assertEqual(len(f.controls), 21)
        by_name = {c.name: c for c in f.controls}
        about = by_name["AboutBtn"]
        self.assertEqual(about.class_name, "CommandButton")
        self.assertEqual(about.caption, "&About")
        self.assertEqual((about.left, about.top,
                          about.width, about.height),
                         (4080, 5640, 1215, 375))
        self.assertEqual(about.tab_index, 18)
        frame = by_name["Frame1"]
        self.assertEqual(frame.caption, "Settings")
        child = by_name["DaylightSavingsCheckBox"]
        self.assertEqual(child.parent, "Frame1")
        slider = by_name["QuitSlider"]
        self.assertEqual(slider.class_name, "ComctlLib.Slider")

    def test_ezftp_forms_vs_gt(self):
        a = analyze("r30a_ezftp.exe")
        self.assertEqual([f.name for f in a.forms],
                         ["FTPLogin", "Main", "AboutBox"])
        self.assertEqual([f.caption for f in a.forms],
                         ["FTP Login", "Easy FTP OLE Control Demo",
                          "About Easy FTP OLE Control"])
        self.assertEqual([len(f.controls) for f in a.forms],
                         [11, 24, 7])
        ole = [c for c in a.forms[2].controls if c.name == "OLE1"][0]
        self.assertEqual(ole.class_name, "OLE")
        self.assertEqual((ole.left, ole.top, ole.width, ole.height),
                         (3660, 120, 615, 555))

    def test_3dmaze_menus_and_scrollbars(self):
        a = analyze("r30a_3dmaze.exe")
        self.assertEqual([f.name for f in a.forms],
                         ["frm3DMaze", "frmParms"])
        menus = [c for c in a.forms[0].controls
                 if c.class_name == "Menu"]
        self.assertEqual(len(menus), 17)
        self.assertEqual(menus[0].caption, "&Action")
        items = [c for c in menus if c.name == "mnuActionItem"]
        self.assertEqual([c.index for c in items], [0, 1, 2, 3, 4])
        self.assertEqual(items[1].caption, "&Solve")
        hsb = [c for c in a.forms[1].controls
               if c.name == "hsbAbsWallLength"][0]
        self.assertEqual(hsb.class_name, "HScrollBar")
        self.assertEqual((hsb.left, hsb.top, hsb.width, hsb.height),
                         (2160, 120, 3372, 252))

    def test_frm_generation(self):
        a = analyze("r30a_atomic.exe")
        frm = M.generate_frm_source(a.forms[0])
        self.assertIn("Begin VB.Form MainForm", frm)
        self.assertIn('Caption         =   "&About"', frm)
        self.assertIn("Begin VB.Frame Frame1", frm)

    def test_report_contains_vb4(self):
        a = analyze("r30a_3dmaze.exe")
        report = M.format_report(a)
        self.assertIn("VB4 Header（32 位元）", report)
        self.assertIn("MSComDlg.CommonDialog", report)


class TestVB4SyntheticBag(unittest.TestCase):
    def test_minimal_bag(self):
        # 合成表單袋：名稱 F1、Caption Hi、幾何、一個 CommandButton
        bag = bytearray()
        bag += b"\xff\xcc\x2d\x00" + b"\x00" * 5
        bag += struct.pack("<I", 0)          # stream size @+9
        bag += b"\x00"                       # cId @+13
        bag += struct.pack("<H", 2) + b"F1\x00" + bytes([13])
        bag += bytes([0]) + struct.pack("<H", 2) + b"Hi\x00"
        bag += bytes([5]) + struct.pack("<4i", 10, 20, 3000, 2000)
        # 控件記錄：FF 01 size cId name 00 cType caption geo tab
        body = bytes([4, 0]) + struct.pack("<H", 2) + b"OK\x00"
        body += bytes([4]) + struct.pack("<4h", 100, 200, 900, 300)
        body += b"\xff" + bytes([0x11]) + struct.pack("<H", 0)
        name = b"Command1"
        rec_core = bytes([1]) + struct.pack("<H", len(name)) \
            + name + b"\x00" + body
        size = 4 + len(rec_core) + 1
        bag += b"\xff\x01" + struct.pack("<I", size) + rec_core
        bag += b"\xff\x04"
        form = M.parse_vb4_form_bag(bytes(bag))
        self.assertIsNotNone(form)
        self.assertEqual(form.name, "F1")
        self.assertEqual(form.caption, "Hi")
        self.assertEqual((form.client_width, form.client_height),
                         (3000, 2000))
        self.assertEqual(len(form.controls), 1)
        c = form.controls[0]
        self.assertEqual((c.class_name, c.caption), ("CommandButton", "OK"))
        self.assertEqual((c.left, c.top, c.width, c.height),
                         (100, 200, 900, 300))

    def test_bad_bag_returns_none(self):
        self.assertIsNone(M.parse_vb4_form_bag(b"\x00" * 64))
        self.assertIsNone(M.parse_vb4_form_bag(b""))


class TestVB5VB6Regression(unittest.TestCase):
    def test_vb5_sample_still_vb5(self):
        p = SAMPLES / "vb5_native_Mapedit.exe"
        if not p.exists():
            self.skipTest("VB5 樣本不在")
        a = M.analyze_vb6(str(p))
        self.assertEqual(a.vb_runtime, "VB5")
        self.assertIsNotNone(a.vb_header)
        self.assertGreater(len(a.forms), 0)

    def test_vb6_sample_still_vb6(self):
        p = SAMPLES / "b_Othello.exe"
        if not p.exists():
            self.skipTest("VB6 樣本不在")
        a = M.analyze_vb6(str(p))
        self.assertEqual(a.vb_runtime, "VB6")
        self.assertIsNotNone(a.vb_header)
        self.assertGreater(len(a.forms), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

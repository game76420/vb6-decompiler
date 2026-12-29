#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二輪 B 線測試：designer 辨識/匯出、DBGrid 家族、Bindings、
顏色字面值、GUI Designers 分組。合成案例為主，樣本僅靜態 analyze；
樣本缺失時 skip。絕不執行任何 exe/dll。"""
import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r12b", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r12b"] = m
spec.loader.exec_module(m)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class DesignerClassify(unittest.TestCase):
    def test_type_flags(self):
        self.assertEqual(m.classify_object_kind("X", 0x01018083, []),
                         "Designer")
        self.assertEqual(m.classify_object_kind("X", 0x03018083, []),
                         "Designer")
        self.assertEqual(m.classify_object_kind("frmX", 0x00018083, []),
                         "Form")
        self.assertEqual(
            m.designer_kind_from_type_flags(0x01018083), "DataReport")
        self.assertEqual(
            m.designer_kind_from_type_flags(0x03018083),
            "DataEnvironment")
        self.assertEqual(m.designer_kind_from_type_flags(0x18083), "")

    def test_negative_bags(self):
        # 非 designer / 截斷 bag 不誤判、優雅失敗
        self.assertIsNone(m.parse_designer_bag(b"", b""))
        self.assertIsNone(m.parse_designer_bag(b"\x00" * 200, b"\x00" * 16))
        uuid = bytes.fromhex("66c62a64b4aad011849400a0c90dc8a9")
        self.assertIsNone(m.parse_designer_bag(b"\x00" * 200, uuid))


class ColorLiteral(unittest.TestCase):
    def test_masked(self):
        # 系統色有號值不得產出 &H-7FFFFFFB& 非法形式
        self.assertEqual(m.vb_color_literal(-2147483643), "&H80000005&")
        self.assertEqual(m.vb_color_literal(-2147483640), "&H80000008&")
        self.assertEqual(m.vb_color_literal(16777215), "&H00FFFFFF&")
        self.assertEqual(m.vb_color_literal(0), "&H00000000&")


class DbGridFamily(unittest.TestCase):
    def test_dbgrid_no_extent(self):
        blob = (b"LB" + struct.pack("<HI", 13, 20)
                + b"\xfe\xff\x00\x00" + b"\x00" * 16)
        out = m.parse_ocx_blob("MSDBGrid.DBGrid", blob)
        self.assertEqual(out["ocx_family"], "dbgrid_lb13")
        self.assertIsNone(out["extent_x"])
        self.assertTrue(out["no_extent"])

    def test_bindings_chunk(self):
        chunk = m.make_bindings_chunk("Data1", 9)
        self.assertEqual(len(chunk), 20)
        self.assertEqual(chunk[:4], bytes.fromhex("c6fa0100"))
        self.assertEqual(struct.unpack_from("<I", chunk, 4)[0], 9)
        self.assertIn(b"Data1", chunk)


class GuiGroups(unittest.TestCase):
    def test_designers_group(self):
        self.assertIn("Designers", m.GUI_PROJECT_GROUPS)
        obj = m.VBObject(index=0, name="DataReport1", method_count=0,
                         method_names=[], object_info_va=0,
                         object_type_hint="Class", proc_code_vas=[],
                         file_offset=0, type_flags=0x01018083)
        self.assertEqual(m.gui_object_group(obj), "Designers")


class SampleDesigner(unittest.TestCase):
    def test_coba_decompile(self):
        p = SAMPLES / "r11_ardianto_Coba.exe"
        if not p.exists():
            raise unittest.SkipTest("樣本缺失")
        a = m.analyze_vb6(str(p))
        designers = [f for f in a.forms if m.is_designer_root(f)]
        self.assertEqual(len(designers), 2)
        with tempfile.TemporaryDirectory() as td:
            m.decompile_to_source(a, td)
            names = {x.name for x in Path(td).iterdir()}
        self.assertIn("DataReport1.dsr", names)
        self.assertIn("DataReport1.dsx", names)
        self.assertIn("DataEnvironment1.dsr", names)
        self.assertIn("DataEnvironment1.dsx", names)
        self.assertNotIn("DataReport1.frm", names)
        self.assertNotIn("DataReport1.cls", names)
        self.assertNotIn("DataEnvironment1.frm", names)
        self.assertNotIn("DataEnvironment1.cls", names)
        self.assertFalse(any("MSDBRPTR" in n or "MSDERUN" in n
                             for n in names))

    def test_dblist_bindings(self):
        p = SAMPLES / "r12_rizky_DBList.exe"
        if not p.exists():
            raise unittest.SkipTest("樣本缺失")
        a = m.analyze_vb6(str(p))
        ctrls = {c.name: c for c in a.forms[0].controls}
        self.assertEqual(ctrls["DBGrid1"].extra["ocx_family"],
                         "dbgrid_lb13")
        self.assertEqual(ctrls["DBCombo1"].extra["style"], 2)
        self.assertEqual(ctrls["DBCombo1"].extra["text"], "DBCombo1")
        self.assertEqual(ctrls["DBList1"].extra["back_color"],
                         -2147483643)
        with tempfile.TemporaryDirectory() as td:
            m.decompile_to_source(a, td)
            frm = (Path(td) / "Form1.frm").read_text(
                encoding="cp1252", errors="replace")
        self.assertEqual(frm.count("Bindings"), 3)
        self.assertNotIn("&H-", frm)


if __name__ == "__main__":
    unittest.main()

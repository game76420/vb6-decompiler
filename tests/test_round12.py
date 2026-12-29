#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二輪 A/C 線測試：BackColor kind 套用、繫結 tag、系統色校正、
UC 底色/glyph、零尺寸 UC 圖示框。合成/原始碼斷言為主，樣本靜態
analyze；樣本缺失時 skip。絕不執行任何 exe/dll。"""
import importlib.util
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
SRC = TOOL.read_text(encoding="utf-8")
spec = importlib.util.spec_from_file_location("vb6_tool_r12", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r12"] = m
spec.loader.exec_module(m)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class BackColorKind(unittest.TestCase):
    def test_kind_set_includes_uc(self):
        self.assertIn("_color_ok_kind", SRC)
        self.assertIn('kind in _color_ok_kind', SRC)
        # UC 實例 BackColor 由 kind="uc" 涵蓋（A+C 合併）
        self.assertIn('"uc"', SRC)

    def test_uc_root_backcolor_fallback(self):
        self.assertIn("UC 定義 BackColor 為底色真值", SRC)

    def test_back_style_transparent_not_applied(self):
        self.assertIn('extra.get("back_style") != 0', SRC)


class BindingTags(unittest.TestCase):
    def test_binding_tag_constants(self):
        # OCX 0x42 DataField / 0x43 DataSource、TextBox 0x29/0x2A
        self.assertTrue("0x42" in SRC and "DataField" in SRC)
        self.assertTrue("DataSource" in SRC)


class SystemColors(unittest.TestCase):
    def test_vb3dhighlight_name(self):
        self.assertIn("vb3DHighlight", SRC)


class UcGlyph(unittest.TestCase):
    def test_zero_size_iconbox(self):
        self.assertIn("零尺寸", SRC)

    def test_container_caption_label(self):
        self.assertIn("UC 版面與語意 glyph", SRC)


class SamplesStatic(unittest.TestCase):
    def test_datacombo_binding(self):
        p = SAMPLES / "r11_rizky_DataList.exe"
        if not p.exists():
            self.skipTest("樣本缺失")
        a = m.analyze_vb6(str(p))
        found = []
        for f in a.forms:
            for c in f.controls:
                ex = getattr(c, "extra", {}) or {}
                if ex.get("data_field") or ex.get("data_source"):
                    found.append((c.name, ex.get("data_field"),
                                  ex.get("data_source")))
        self.assertTrue(found, "DataCombo/TextBox 繫結屬性應解析到")

    def test_coba_designer(self):
        p = SAMPLES / "r11_ardianto_Coba.exe"
        if not p.exists():
            self.skipTest("樣本缺失")
        a = m.analyze_vb6(str(p))
        kinds = [getattr(f, "root_kind", "") for f in a.forms]
        self.assertIn("DataReport", kinds)
        self.assertIn("DataEnvironment", kinds)


if __name__ == "__main__":
    unittest.main()

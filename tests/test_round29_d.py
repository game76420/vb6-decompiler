# -*- coding: utf-8 -*-
"""第二十九輪 D 線測試：MonthView 顏色固定偏移/三色 candidate/
MaxSelCount、證據 kind 擴充（label/edit/check）、零尺寸 UC
圖示框、P-Code/charset134 新樣本。證據 r29 新樣本 GT。
執行：VB6_TOOL=reports/round29_d_work/vb6_tool.py python3 -m pytest tests/test_round29_d.py
整合後預設讀 work/vb6_tool.py。
"""
import importlib.util
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
while not os.path.isdir(os.path.join(ROOT, "samples")) and \
        os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
TOOL = os.environ.get("VB6_TOOL") or (
    os.path.join(HERE, "vb6_tool.py")
    if os.path.exists(os.path.join(HERE, "vb6_tool.py"))
    else os.path.join(ROOT, "work", "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r29d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r29d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def monthview_blob(fore, back, extra_colors=None, max_sel=7):
    b = bytearray(220)
    b[0:2] = b"LB"
    struct.pack_into("<i", b, 120, max_sel << 16)
    struct.pack_into("<i", b, 144, fore)
    struct.pack_into("<i", b, 148, back)
    if extra_colors:
        struct.pack_into("<iii", b, 156, *extra_colors)
        struct.pack_into("<I", b, 168, 0xBDECDE1F)
    else:
        struct.pack_into("<I", b, 156, 0xBDECDE1F)
    return bytes(b)


class TestMonthView(unittest.TestCase):
    def test_fore_back_fixed_offset_with_extra_colors(self):
        # HomeFinance GT: Fore=65535 Back=-2147483633
        # MonthBack=8421376 TitleBack=49344 Trailing=33023
        out = M._r18_parse_monthview(monthview_blob(
            65535, -2147483633, (8421376, 49344, 33023), 366))
        self.assertEqual(out["fore_color"], 65535)
        self.assertEqual(out["back_color"], -2147483633)
        self.assertEqual(out["month_back_color_candidate"], 8421376)
        self.assertEqual(out["title_back_color_candidate"], 49344)
        self.assertEqual(out["trailing_fore_color_candidate"], 33023)
        self.assertEqual(out["max_sel_count"], 366)

    def test_no_extra_colors_no_candidate(self):
        out = M._r18_parse_monthview(monthview_blob(
            -2147483630, -2147483633))
        self.assertEqual(out["fore_color"], -2147483630)
        self.assertNotIn("month_back_color_candidate", out)
        self.assertEqual(out["max_sel_count"], 7)

    def test_real_homefinance(self):
        a = M.analyze_vb6(os.path.join(
            ROOT, "samples", "r29_homefinance.exe"))
        mv = [c for f in a.forms for c in f.controls
              if "MonthView" in (c.class_name or "")]
        self.assertEqual(len(mv), 1)
        ex = mv[0].extra
        self.assertEqual(ex["fore_color"], 65535)
        self.assertEqual(ex["back_color"], -2147483633)
        self.assertEqual(ex["max_sel_count"], 366)
        self.assertEqual(ex["current_date"], 39183)


class TestEvidenceKindR29(unittest.TestCase):
    def test_label_edit_check(self):
        self.assertEqual(M._r28_evidence_kind(
            {"caption": "x", "autosize": True}), "label")
        self.assertEqual(M._r28_evidence_kind(
            {"maxlength": 10, "allowonlynumbers": True}), "edit")
        self.assertEqual(M._r28_evidence_kind(
            {"caption": "x", "value": 1, "style": 0}), "check")

    def test_ambiguous_no_kind(self):
        # caption 單獨（button/frame 混淆）、style 單獨（combo）
        self.assertIsNone(M._r28_evidence_kind({"caption": "x"}))
        self.assertIsNone(M._r28_evidence_kind({"style": 1}))
        self.assertIsNone(M._r28_evidence_kind(
            {"_extentx": 847, "_extenty": 847}))


class TestNewSamples(unittest.TestCase):
    def test_pcode_samples(self):
        for name in ("r29_resultados.exe", "r29_horario.exe",
                     "r29_dabai.exe", "r29_czdownloader.exe"):
            a = M.analyze_vb6(os.path.join(ROOT, "samples", name))
            self.assertFalse(a.project_info.is_native, name)
            self.assertTrue(a.forms, name)

    def test_vb5_samples(self):
        a = M.analyze_vb6(os.path.join(
            ROOT, "samples", "r29_pmenutst.exe"))
        self.assertEqual(a.vb_runtime, "VB5")
        self.assertTrue(a.forms)

    def test_charset134_font(self):
        a = M.analyze_vb6(os.path.join(
            ROOT, "samples", "r29_fontsetting.exe"))
        fonts = [(c.extra.get("font_name"), c.extra.get("font_charset"))
                 for f in a.forms for c in f.controls
                 if c.extra.get("font_charset") == 134]
        self.assertTrue(fonts)

    def test_zero_size_uc_instance(self):
        a = M.analyze_vb6(os.path.join(
            ROOT, "samples", "r29_czsocketdemo.exe"))
        cz = [c for f in a.forms for c in f.controls
              if c.name == "czSocket1"]
        self.assertEqual(len(cz), 1)
        self.assertEqual((cz[0].width or 0, cz[0].height or 0), (0, 0))
        # 定義存在（繪製層零尺寸圖示框的前提）
        self.assertIn("czSocket", [f.name for f in a.forms])


if __name__ == "__main__":
    unittest.main()

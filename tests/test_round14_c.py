# -*- coding: utf-8 -*-
"""第十四輪 C 線測試：座標（DPI 推定/Align docking）＋
字體度量（family profile/CJK 半形/粗斜體/過時偵測）。
執行: python3 -m pytest test_round14_c.py 或 python3 test_round14_c.py
"""
import importlib.util
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_TOOL = (os.path.join(os.path.dirname(HERE), "work", "vb6_tool.py")
         if os.path.basename(HERE) == "tests"
         else os.path.join(HERE, "vb6_tool.py"))
spec = importlib.util.spec_from_file_location("vt_r14c", _TOOL)
vt = importlib.util.module_from_spec(spec)
sys.modules["vt_r14c"] = vt
spec.loader.exec_module(vt)


def fake_form(client_w=9660, client_h=6000, scale_mode=3,
              values=None):
    form = types.SimpleNamespace(
        client_width=client_w, client_height=client_h,
        scale_mode=scale_mode, scale_left=None, scale_top=None,
        scale_width=None, scale_height=None, controls=[])
    for v in values or []:
        form.controls.append(types.SimpleNamespace(
            class_name="VB.Label", left=v, top=v, width=v,
            height=v, extra={}))
    return form


class TestDesignDpi(unittest.TestCase):
    def test_120dpi_strong_evidence(self):
        # 幾何多為 12 的倍數且非 15 的倍數（120dpi 量化）
        vals = [132, 264, 396, 528, 660, 792, 924, 1056, 1188,
                1452, 1716, 1980, 2244, 2508, 2772]
        form = fake_form(values=vals)
        est = vt.design_dpi_estimate(form)
        self.assertEqual(est["dpi"], 120)
        self.assertEqual(est["twips_per_px"], 12.0)
        self.assertEqual(est["evidence"], "approx")
        sv = vt.frm_scale_values(form)
        self.assertAlmostEqual(sv["ScaleWidth"], 9660 / 12)

    def test_96dpi_default_no_false_positive(self):
        vals = [150, 300, 450, 600, 750, 900, 1050, 1200,
                1350, 1500, 1650, 1800, 1950, 2100, 2250]
        form = fake_form(client_w=9600, values=vals)
        est = vt.design_dpi_estimate(form)
        self.assertEqual(est["dpi"], 96)
        sv = vt.frm_scale_values(form)
        self.assertAlmostEqual(sv["ScaleWidth"], 9600 / 15)

    def test_few_values_stays_96(self):
        form = fake_form(values=[120, 240])
        self.assertEqual(vt.design_dpi_estimate(form)["dpi"], 96)

    def test_pixel_div_param(self):
        sv = vt.scale_values_for(3, 9660, 6000,
                                 pixel_twips_per_px=12.0)
        self.assertAlmostEqual(sv["ScaleWidth"], 805.0)
        sv96 = vt.scale_values_for(3, 9660, 6000)
        self.assertAlmostEqual(sv96["ScaleWidth"], 644.0)


class TestAlignDocking(unittest.TestCase):
    def test_top_bottom_left_right(self):
        self.assertEqual(
            vt.align_docked_geometry(1, 100, 100, 500, 300,
                                     6000, 4000),
            (0, 0, 6000, 300))
        self.assertEqual(
            vt.align_docked_geometry(2, 100, 100, 500, 300,
                                     6000, 4000),
            (0, 3700, 6000, 300))
        self.assertEqual(
            vt.align_docked_geometry(3, 100, 100, 500, 300,
                                     6000, 4000),
            (0, 0, 500, 4000))
        self.assertEqual(
            vt.align_docked_geometry(4, 100, 100, 500, 300,
                                     6000, 4000),
            (5500, 0, 500, 4000))

    def test_occupied_and_none(self):
        # 先停靠 Top 300 後，Left 停靠避開已佔區
        self.assertEqual(
            vt.align_docked_geometry(3, 0, 0, 500, 300,
                                     6000, 4000,
                                     occupied=(300, 0, 0, 0)),
            (0, 300, 500, 3700))
        self.assertEqual(
            vt.align_docked_geometry(0, 1, 2, 3, 4, 6000, 4000),
            (1, 2, 3, 4))
        self.assertEqual(
            vt.align_docked_geometry(1, 1, 2, 3, 4, None, None),
            (1, 2, 3, 4))


class TestFontProfiles(unittest.TestCase):
    def test_titling_wider_than_serif_default(self):
        w_felix = vt.vb_text_width_px("Student Login",
                                      "Felix Titling", 20.25,
                                      italic=True)
        w_times = vt.vb_text_width_px("Student Login",
                                      "Times New Roman", 20.25,
                                      italic=True)
        self.assertGreater(w_felix, w_times * 1.25)

    def test_sitka_line_height(self):
        m = vt.vb_font_metrics("Sitka Text", 14.25, bold=True)
        # 第十六輪 C 校正：1.46 同時滿足 GT 12pt=23px、14.25pt=28px
        self.assertAlmostEqual(m["line_height_em"], 1.46)
        self.assertEqual(m["profile"], "sitka")

    def test_cjk_ascii_half_em_including_space(self):
        # 宋体 9pt：空格/ASCII 一律 0.5em=90twips（GT 校正）
        self.assertAlmostEqual(
            vt.vb_text_width_twips(" ", "宋体", 9), 90)
        self.assertAlmostEqual(
            vt.vb_text_width_twips("--  在线用户  --", "宋体", 9),
            97 * 15, delta=15)
        self.assertAlmostEqual(
            vt.vb_text_width_twips("無棋局", "宋体", 9), 540)

    def test_cjk_bold_wider_mono_bold_same(self):
        self.assertGreater(
            vt.vb_text_width_px("提交用户资料", "宋体", 9, True),
            vt.vb_text_width_px("提交用户资料", "宋体", 9, False))
        self.assertAlmostEqual(
            vt.vb_text_width_px("abc", "Courier New", 9, True),
            vt.vb_text_width_px("abc", "Courier New", 9, False))

    def test_small_bold_extra_and_italic(self):
        m = vt.vb_font_metrics("Tahoma", 8.25, bold=True)
        self.assertGreater(m["bold_scale"], 1.10)
        m12 = vt.vb_font_metrics("Tahoma", 12, bold=True)
        self.assertAlmostEqual(m12["bold_scale"], 1.10)
        # 第十六輪回歸更新錨點：小字級收縮 2%->3%（C 線
        # 量化校正）後 "Account"@8.25 原始寬 38.55/39.32px
        # 整數捨入同為 39，italic +2% 本身仍在（family_scale
        # 0.97->0.9894）；改較長字串驗證斜體較寬語意不變。
        self.assertGreater(
            vt.vb_text_width_px("AccountAccount", "Tahoma", 8.25,
                                italic=True),
            vt.vb_text_width_px("AccountAccount", "Tahoma", 8.25))

    def test_ms_sans_bold_profile(self):
        m = vt.vb_font_metrics("MS Sans Serif", 12, bold=True)
        self.assertAlmostEqual(m["bold_scale"], 1.16)

    def test_unknown_family_approx(self):
        m = vt.vb_font_metrics("Dabble(eval)", 15.75, bold=True)
        self.assertEqual(m["evidence"], "approx")
        self.assertIsNone(m["profile"])


class TestStaleCheck(unittest.TestCase):
    def test_multiline_height_flagged(self):
        chk = vt.vb_autosize_stale_check(
            "Note: leave blank to restore default. Placeholders "
            "are between braces (do not modify).",
            332 * 15, 720, "Segoe UI", 9)
        self.assertTrue(chk["suspect"])
        self.assertIn("multiline_height", chk["reasons"])

    def test_normal_autosize_not_flagged(self):
        w, h = vt.vb_autosize_label_twips("無連接", "宋体", 9)
        chk = vt.vb_autosize_stale_check("無連接", w, h,
                                         "宋体", 9)
        self.assertFalse(chk["suspect"])

    def test_width_outlier_flagged(self):
        chk = vt.vb_autosize_stale_check(
            "Search ID", 99 * 15, 285, "Arial", 12, bold=True)
        self.assertTrue(chk["suspect"])
        self.assertIn("width_ratio_outlier", chk["reasons"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

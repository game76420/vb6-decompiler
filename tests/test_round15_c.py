# -*- coding: utf-8 -*-
"""第十五輪 C 線測試：專案級設計 DPI 聚合、Pixel Scale 整數、
字體像素量化（總寬/行高/點陣逐字 advance/strike）、
WordWrap AutoSize、過時門檻收緊。
執行: python3 -m pytest test_round15_c.py 或 python3 test_round15_c.py
載入順序：reports/round15_c 副本（本線交付）→ work/（整合後）。"""
import importlib.util
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.dirname(HERE)
_CANDIDATES = [
    os.path.join(_BASE, "work", "vb6_tool.py"),
    os.path.join(_BASE, "vb6_tool.py"),
    os.path.join(_BASE, "reports", "round15_c", "vb6_tool.py"),
    os.path.join(HERE, "vb6_tool.py"),
]
_TOOL = next(p for p in _CANDIDATES if os.path.exists(p))
spec = importlib.util.spec_from_file_location("vt_r15c", _TOOL)
vt = importlib.util.module_from_spec(spec)
sys.modules["vt_r15c"] = vt
spec.loader.exec_module(vt)


def fake_form(name="F", client_w=9660, client_h=6675, values=None,
              root_kind="Form", scale_mode=3):
    form = types.SimpleNamespace(
        name=name, root_kind=root_kind,
        client_width=client_w, client_height=client_h,
        scale_mode=scale_mode, scale_left=None, scale_top=None,
        scale_width=None, scale_height=None, controls=[])
    for v in values or []:
        form.controls.append(types.SimpleNamespace(
            class_name="VB.Label", left=v, top=v, width=v,
            height=v, extra={}))
    return form


# 120dpi 量化值（12 倍數、非 15 倍數為主）
VALS_120 = [132, 264, 396, 528, 660, 792, 924, 1056, 1188,
            1452, 1716, 1980, 2244, 2508, 2772]
VALS_96 = [150, 300, 450, 600, 750, 900, 1050, 1200,
           1350, 1500, 1650, 1800, 1950, 2100, 2250]


class TestProjectDpi(unittest.TestCase):
    def test_sparse_forms_use_project_aggregate(self):
        # Builder 型：稀疏表單僅 client 值，聚合後判 120dpi
        dense = fake_form("Dense", 7920, 4065, VALS_120)
        sparse = fake_form("Sparse", 9660, 6675, [])
        est = vt.apply_project_dpi([dense, sparse])
        self.assertEqual(est["dpi"], 120)
        self.assertEqual(est["confidence"], "strong")
        self.assertEqual(vt.design_dpi_estimate(sparse)["dpi"], 120)
        self.assertEqual(
            vt.design_dpi_estimate(sparse)["confidence"], "project")
        sv = vt.frm_scale_values(sparse)
        self.assertEqual(sv["ScaleWidth"], 805.0)   # 9660/12
        self.assertEqual(sv["ScaleHeight"], 556.0)  # round(6675/12)

    def test_single_client_counterexample_no_veto(self):
        # client 高含外框量化（7605=633*12+9）單一反例不否決
        dense = fake_form("Dense", 7920, 4065, VALS_120)
        sparse = fake_form("Sparse", 12240, 7605, [])
        vt.apply_project_dpi([dense, sparse])
        self.assertEqual(vt.design_dpi_estimate(sparse)["dpi"], 120)

    def test_contradicting_form_vetoed(self):
        # 混合 DPI：96dpi 表單幾何值多、反例大量，不套專案推定
        dense120 = fake_form("A", 7920, 4065, VALS_120 * 2)
        form96 = fake_form("B", 9600, 6000, VALS_96)
        vt.apply_project_dpi([dense120, form96])
        self.assertEqual(vt.design_dpi_estimate(form96)["dpi"], 96)

    def test_96_project_no_injection_effect(self):
        forms = [fake_form("A", 9600, 6000, VALS_96),
                 fake_form("B", 9600, 6000, VALS_96)]
        est = vt.apply_project_dpi(forms)
        self.assertEqual(est["dpi"], 96)
        for f in forms:
            self.assertEqual(vt.design_dpi_estimate(f)["dpi"], 96)
            self.assertEqual(vt.frm_scale_values(f)["ScaleWidth"],
                             640.0)

    def test_datareport_excluded_from_pool(self):
        # DataReport 幾何值不納入聚合（單位不同）
        report = fake_form("R", 11445, 6405, VALS_120 * 3,
                           root_kind="DataReport", scale_mode=None)
        plain = fake_form("F", 9600, 6000, VALS_96)
        est = vt.project_dpi_estimate([report, plain])
        self.assertEqual(est["dpi"], 96)
        self.assertEqual(est["n_forms"], 1)

    def test_pixel_scale_integer_rounding(self):
        sv = vt.scale_values_for(3, 7920, 4065,
                                 pixel_twips_per_px=12.0)
        self.assertEqual(sv["ScaleWidth"], 660.0)
        self.assertEqual(sv["ScaleHeight"], 339.0)  # 338.75 捨入
        # 非 Pixel 模式不捨入
        sv2 = vt.scale_values_for(6, 7920, 4065)  # mm
        self.assertNotEqual(sv2["ScaleWidth"],
                            round(sv2["ScaleWidth"]))

    def test_dpi_cache_consistent(self):
        form = fake_form("F", 7920, 4065, VALS_120)
        first = vt.design_dpi_estimate(form)
        second = vt.design_dpi_estimate(form)
        self.assertEqual(first, second)
        self.assertEqual(first["dpi"], 120)


class TestFontQuantization(unittest.TestCase):
    def test_total_width_integer_px(self):
        w = vt.vb_text_width_px("Account", "Tahoma", 8.25)
        self.assertEqual(w, round(w))
        w2 = vt.vb_text_width_twips("Account", "Tahoma", 8.25)
        self.assertEqual(w2 % 15, 0)

    def test_bitmap_per_char_advance(self):
        m = vt.vb_font_metrics("MS Sans Serif", 12, bold=True)
        self.assertTrue(m["bitmap_font"])
        # GT：'Pengarang' MS Sans 12 粗體寬 88px
        self.assertEqual(
            vt.vb_text_width_px("Pengarang", "MS Sans Serif", 12,
                                bold=True), 88.0)
        self.assertFalse(
            vt.vb_font_metrics("Courier New", 12)["bitmap_font"])
        self.assertFalse(
            vt.vb_font_metrics("Tahoma", 12)["bitmap_font"])

    def test_ms_sans_strike_snap(self):
        m = vt.vb_font_metrics("MS Sans Serif", 13.5)
        self.assertAlmostEqual(m["strike_ratio"], 14.0 / 13.5)
        # GT：13.5pt 行高 24px；strike 量化+捨入後 23px（原 22）
        self.assertEqual(m["line_height_px"], 23.0)
        # exact strike 與差距大者不套用
        self.assertEqual(
            vt.vb_font_metrics("MS Sans Serif", 12)["strike_ratio"],
            1.0)
        self.assertEqual(
            vt.vb_font_metrics("MS Sans Serif", 15)["strike_ratio"],
            1.0)
        self.assertEqual(
            vt.vb_font_metrics("Tahoma", 13.5)["strike_ratio"], 1.0)

    def test_line_height_integer_px(self):
        for fam, size in (("Tahoma", 8.25), ("MS Sans Serif", 12),
                          ("宋体", 9), ("Sitka Text", 14.25)):
            lh = vt.vb_font_metrics(fam, size)["line_height_px"]
            self.assertEqual(lh, round(lh), (fam, size, lh))
        # GT：MS Sans 12pt 行高 20px、8.25pt 13px
        self.assertEqual(
            vt.vb_font_metrics("MS Sans Serif", 12)
            ["line_height_px"], 20.0)
        self.assertEqual(
            vt.vb_font_metrics("MS Sans Serif", 8.25)
            ["line_height_px"], 13.0)

    def test_cjk_exactness_kept(self):
        self.assertEqual(vt.vb_text_width_twips("無棋局", "宋体", 9),
                         540)
        self.assertEqual(vt.vb_text_width_twips(" ", "宋体", 9), 90)


class TestWordWrapAutosize(unittest.TestCase):
    CAP = ("Note: leave blank to restore default. Placeholders "
           "are between braces (do not modify). Use valid HTM "
           "code, it won't be validated.")

    def test_wordwrap_keeps_width_grows_height(self):
        w, h = vt.vb_autosize_label_twips(
            self.CAP, "Segoe UI", 9, word_wrap=True,
            wrap_width_twips=4980)
        self.assertEqual(w, 4980)
        lh = vt.vb_font_metrics("Segoe UI", 9)["line_height_twips"]
        self.assertGreaterEqual(h, 2 * lh)  # GT 高 720 twips
        self.assertLessEqual(h, 5 * lh)

    def test_wordwrap_not_stale(self):
        chk = vt.vb_autosize_stale_check(
            self.CAP, 4980, 720, "Segoe UI", 9, word_wrap=True)
        self.assertFalse(chk["suspect"])
        # 未宣告 WordWrap 時維持第十四輪標記行為
        chk2 = vt.vb_autosize_stale_check(
            self.CAP, 4980, 720, "Segoe UI", 9)
        self.assertTrue(chk2["suspect"])
        self.assertIn("multiline_height", chk2["reasons"])

    def test_stale_threshold_tightened(self):
        # GT 新標記例：'NIP' MS Sans 12 粗體 gt 38px pred 30px
        chk = vt.vb_autosize_stale_check(
            "NIP", 38 * 15, 300, "MS Sans Serif", 12, bold=True)
        self.assertTrue(chk["suspect"])
        self.assertIn("width_ratio_outlier", chk["reasons"])
        # 正常筆不誤標：'Pengarang' gt=pred=88px
        chk2 = vt.vb_autosize_stale_check(
            "Pengarang", 88 * 15, 300, "MS Sans Serif", 12,
            bold=True)
        self.assertFalse(chk2["suspect"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

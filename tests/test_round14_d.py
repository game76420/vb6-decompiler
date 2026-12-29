# -*- coding: utf-8 -*-
"""第十四輪 D 線測試：OCX flags/值區解碼與繪製真值。
樣本只靜態分析不執行。"""
import os
import struct
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = (os.path.dirname(_HERE) if os.path.basename(_HERE) == "tests"
        else os.path.dirname(os.path.dirname(_HERE)))
sys.path.insert(0, os.path.join(BASE, "work")
                if os.path.basename(_HERE) == "tests" else _HERE)
import vb6_tool as vt  # noqa: E402


def msflex_blob(kw=None):
    b = bytearray(240)
    b[0:2] = b"LB"
    vals = {36: 2, 40: 2, 44: 1, 48: 1, 56: -2147483643,
            60: -2147483640, 64: -2147483633, 68: -2147483630,
            72: -2147483635, 76: -2147483634, 80: 16777215,
            84: 12632256, 88: 0, 96: 1, 100: 1, 104: 0,
            108: 1, 116: 0, 120: 65537, 124: 65536,
            128: 0x00030002}
    vals.update(kw or {})
    for off, v in vals.items():
        struct.pack_into("<i", b, off, v)
    return bytes(b)


class TestMSFlexGridDecode(unittest.TestCase):
    def test_defaults(self):
        out = vt._r11_parse_msflexgrid(msflex_blob())
        self.assertEqual(out["grid_color"], 12632256)
        self.assertEqual(out["grid_lines"], 1)
        self.assertEqual(out["scroll_bars"], 3)
        self.assertEqual(out["focus_rect"], 1)
        self.assertFalse(out["scroll_track"])

    def test_variants(self):
        # Fg2 型：ScrollTrack/FocusRect2/GridLines2/ScrollBars0
        out = vt._r11_parse_msflexgrid(msflex_blob(
            {104: -1, 120: 65538, 124: 131072, 128: 2,
               84: 0, 44: 0, 48: 0}))
        self.assertTrue(out["scroll_track"])
        self.assertEqual(out["focus_rect"], 2)
        self.assertEqual(out["grid_lines"], 2)
        self.assertEqual(out["scroll_bars"], 0)
        self.assertEqual(out["grid_color"], 0)
        self.assertEqual(out["fixed_rows"], 0)

    def test_fill_and_textstyle(self):
        out = vt._r11_parse_msflexgrid(msflex_blob(
            {124: 65537, 116: 65536}))
        self.assertEqual(out["fill_style"], 1)
        self.assertEqual(out["text_style_fixed"], 1)


class TestListViewFlags(unittest.TestCase):
    def blob(self, flags):
        b = bytearray(64)
        struct.pack_into("<i", b, 44, flags)
        return bytes(b)

    def test_hide_and_wrap(self):
        # lvwSound / lvwPlayList / lvwOnline 實測 flags
        snd = vt._r11_parse_listview_flags(self.blob(100907))
        self.assertTrue(snd["hide_column_headers"])
        self.assertTrue(snd["label_wrap"])
        play = vt._r11_parse_listview_flags(self.blob(34851))
        self.assertTrue(play["hide_column_headers"])
        self.assertFalse(play["label_wrap"])
        onl = vt._r11_parse_listview_flags(self.blob(426531))
        self.assertFalse(onl["hide_column_headers"])
        self.assertTrue(onl["label_wrap"])


class TestDBGridValues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a = vt.analyze_vb6(os.path.join(
            BASE, "samples/r12_rizky_DBList.exe"))
        cls.extra = next(
            c.extra for f in a.forms for c in f.controls
            if (c.class_name or "").endswith("DBGrid"))

    def test_grid_values(self):
        e = self.extra
        self.assertEqual(e["appearance"], 1)
        self.assertEqual(e["border_style"], 1)
        self.assertTrue(e["column_headers"])
        self.assertEqual(e["back_color"], 16777215)
        self.assertEqual(e["caption"], "")
        self.assertEqual(e["scroll_bars"], 4)
        self.assertTrue(e["record_selectors"])
        self.assertEqual(e["grid_columns"],
                         [{"caption": "", "data_field": ""}] * 2)

    def test_extent_himetric(self):
        grid = self.extra["dbgrid_values"]["DBGrid1"]
        # 3195x1935 twips -> himetric 5636x3413
        self.assertEqual(grid["_ExtentX"], 5636)
        self.assertEqual(grid["_ExtentY"], 3413)


class TestToolbarMask(unittest.TestCase):
    def test_coolbar(self):
        a = vt.analyze_vb6(os.path.join(
            BASE, "samples/r13_rizky_CoolBar.exe"))
        btns = next(c.extra["buttons"] for f in a.forms
                    for c in f.controls
                    if (c.class_name or "").endswith("Toolbar"))
        self.assertEqual(len(btns), 8)
        self.assertEqual(btns[0]["caption"], "Back")
        self.assertEqual(btns[0]["tag"], "Back")
        self.assertEqual(btns[0]["image_index"], 1)
        self.assertEqual(btns[5]["style"], 3)
        self.assertEqual(btns[7]["caption"], "Search")

    def test_proficiency_menus(self):
        a = vt.analyze_vb6(os.path.join(
            BASE, "samples/r11_anjanesh_ProficiencyTest.exe"))
        btns = next(c.extra["buttons"] for f in a.forms
                    for c in f.controls
                    if (c.class_name or "").endswith("Toolbar"))
        self.assertEqual(len(btns), 22)
        self.assertEqual(btns[0]["key"], "New")
        self.assertEqual(btns[0]["image_key"], "NewLab")
        self.assertEqual(btns[0]["style"], 5)
        self.assertEqual(btns[0]["button_menus"],
                         [{"text": "Add Existing Lab",
                           "key": "ExistingLab"}])


class TestGridPlan(unittest.TestCase):
    def roles(self, plan, role):
        return [p for p in plan if p["role"] == role]

    def test_fixed_rows_zero_no_fixed_cell(self):
        plan = vt.ocx_internal_draw_plan(
            "MSFlexGrid",
            {"fixed_rows": 0, "fixed_cols": 0, "rows": 2,
             "cols": 2, "grid_lines": 1, "grid_color": 0,
             "scroll_bars": 3, "back_color": -2147483643},
            0, 0, 300, 200)
        self.assertEqual(self.roles(plan, "fixed_cell"), [])
        self.assertTrue(self.roles(plan, "gridline_v"))
        self.assertTrue(all(
            p["evidence"] == "parsed"
            for p in self.roles(plan, "gridline_v")))
        self.assertTrue(all(
            p["evidence"] == "parsed"
            for p in self.roles(plan, "scrollbar_track")))

    def test_scroll_bars_zero_and_gridlines_zero(self):
        plan = vt.ocx_internal_draw_plan(
            "MSFlexGrid",
            {"fixed_rows": 1, "fixed_cols": 1, "rows": 3,
             "cols": 2, "grid_lines": 0, "scroll_bars": 0},
            0, 0, 300, 200)
        self.assertEqual(self.roles(plan, "gridline_v"), [])
        self.assertEqual(self.roles(plan, "scrollbar_track"), [])
        self.assertTrue(self.roles(plan, "fixed_cell"))

    def test_datagrid_row_height_points(self):
        plan = vt.ocx_internal_draw_plan(
            "DataGrid",
            {"column_count": 2, "head_lines": 2.0,
             "row_height": 15.0,
             "grid_columns": [
                 {"caption": "A", "data_field": "A",
                  "width": 1500.0},
                 {"caption": "B", "data_field": "B",
                  "width": 1500.0}]},
            0, 0, 300, 200)
        cells = self.roles(plan, "fixed_cell")
        self.assertTrue(cells)
        # HeadLines2 * 15pt = 40px 高
        self.assertAlmostEqual(
            cells[0]["coords"][3] - cells[0]["coords"][1],
            40.0, places=1)
        self.assertTrue(all(p["evidence"] == "parsed"
                            for p in cells))

    def test_dbgrid_border_parsed(self):
        plan = vt.ocx_internal_draw_plan(
            "DBGrid",
            {"border_style": 1, "appearance": 1,
             "back_color": 16777215, "scroll_bars": 4,
             "record_selectors": True,
             "row_divider_style": 2, "column_count": 2,
             "grid_columns": [{"caption": "",
                               "data_field": ""}] * 2},
            0, 0, 300, 200)
        self.assertTrue(all(
            p["evidence"] == "parsed"
            for p in self.roles(plan, "border_sunken")))
        self.assertTrue(all(
            p["evidence"] == "parsed"
            for p in self.roles(plan, "scrollbar_track")))

    def test_listview_header_parsed(self):
        plan = vt.ocx_internal_draw_plan(
            "ListView",
            {"hide_column_headers": False,
             "lv_columns": [{"text": "A", "key": "",
                             "width": 2540}]},
            0, 0, 300, 200)
        hdr = self.roles(plan, "header")
        self.assertTrue(hdr)
        self.assertEqual(hdr[0]["evidence"], "parsed")

    def test_toolbar_pressed_and_dropdown(self):
        plan = vt.ocx_internal_draw_plan(
            "Toolbar",
            {"button_width": 609, "button_height": 582,
             "buttons": [
                 {"caption": "B", "key": "B", "style": 2,
                  "image_index": 0, "value": 1},
                 {"caption": "", "key": "N", "style": 5,
                  "image_index": 0}]},
            0, 0, 300, 40)
        self.assertTrue(self.roles(plan,
                                   "button_pressed_border"))
        self.assertTrue(self.roles(plan,
                                   "button_dropdown_glyph"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

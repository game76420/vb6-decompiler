# -*- coding: utf-8 -*-
"""第十三輪 E 線測試：OCX 內部繪製計畫 + 字體度量。
執行：python3 reports/round13_e/test_round13_e.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"work"))
import vb6_tool as vt  # noqa: E402


def roles(prims):
    return {p["role"] for p in prims}


class TestFontMetrics(unittest.TestCase):
    def test_cjk_fullwidth_exact(self):
        # GT：宋体 9pt 每 CJK 字 180 twips、12pt 240 twips
        self.assertAlmostEqual(
            vt.vb_text_width_twips("無棋局", "宋体", 9), 540)
        self.assertAlmostEqual(
            vt.vb_text_width_twips("用戶名", "宋体", 12), 720)
        self.assertAlmostEqual(
            vt.vb_text_width_twips("新細明體", "新細明體", 9), 720)

    def test_cjk_ascii_half_em(self):
        # GT：宋体 9pt 數字/冒號 90 twips
        self.assertAlmostEqual(
            vt.vb_text_width_twips("0", "宋体", 9), 90)
        self.assertAlmostEqual(
            vt.vb_text_width_twips("--:--", "宋体", 9), 450)

    def test_latin_proportional(self):
        w_i = vt.vb_text_width_px("iiii", "Tahoma", 8.25)
        w_m = vt.vb_text_width_px("mmmm", "Tahoma", 8.25)
        self.assertLess(w_i, w_m / 2)

    def test_bold_wider(self):
        self.assertGreater(
            vt.vb_text_width_px("Account", "Tahoma", 8.25, True),
            vt.vb_text_width_px("Account", "Tahoma", 8.25, False)
            * 1.05)

    def test_mnemonic_strip(self):
        self.assertAlmostEqual(
            vt.vb_text_width_px("文件(&F):", "宋体", 9,
                                strip_mnemonic=True),
            vt.vb_text_width_twips("文件(F):", "宋体", 9) / 15)

    def test_line_height_cjk(self):
        m = vt.vb_font_metrics("新細明體", 9)
        self.assertAlmostEqual(m["line_height_twips"], 180)
        m2 = vt.vb_font_metrics("MS Sans Serif", 8.25)
        self.assertGreater(m2["line_height_px"], m2["em_px"])

    def test_wrap_cjk_and_latin(self):
        lines = vt.vb_wrap_text("這是一個很長的中文句子需要換行",
                                60, "新細明體", 9)
        self.assertGreater(len(lines), 1)
        for ln in lines:
            self.assertLessEqual(
                vt.vb_text_width_px(ln, "新細明體", 9), 60.1)
        lines2 = vt.vb_wrap_text("hello world foo bar", 50,
                                 "Tahoma", 8.25)
        self.assertGreater(len(lines2), 1)

    def test_clip(self):
        s = vt.vb_clip_text("abcdefghij", 20, "Tahoma", 8.25)
        self.assertLess(len(s), 10)
        self.assertLessEqual(
            vt.vb_text_width_px(s, "Tahoma", 8.25), 20.1)

    def test_autosize(self):
        w, h = vt.vb_autosize_label_twips("無連接", "宋体", 9)
        self.assertAlmostEqual(w, 540)
        self.assertAlmostEqual(h, 180)


class TestOcxPlan(unittest.TestCase):
    def test_listview_header_grid_scrollbar(self):
        extra = {"lv_columns": [
            {"text": "名稱", "key": "a", "width": 3000},
            {"text": "大小", "key": "b", "width": 1500}],
            "arrange_or_gridlines_candidate_bits": [16]}
        prims = vt.ocx_internal_draw_plan(
            "ListView", extra, 0, 0, 400, 200)
        r = roles(prims)
        self.assertTrue({"header", "header_cell", "header_text",
                         "gridline_v", "gridline_h",
                         "scrollbar_track", "border_sunken"} <= r)
        # 格線證據 approx（flags 未定案），表頭文字 parsed
        self.assertTrue(all(p["evidence"] == "approx"
                            for p in prims
                            if p["role"].startswith("gridline")))
        self.assertTrue(all(p["evidence"] == "parsed"
                            for p in prims
                            if p["role"] == "header_text"))

    def test_treeview_empty_no_fake_nodes(self):
        prims = vt.ocx_internal_draw_plan(
            "TreeView", {"indentation": 618}, 0, 0, 300, 200)
        self.assertNotIn("node_text", roles(prims))

    def test_treeview_nodes(self):
        extra = {"indentation": 285, "nodes": [
            {"text": "根", "level": 0, "has_children": True,
             "expanded": True},
            {"text": "子", "level": 1}]}
        prims = vt.ocx_internal_draw_plan(
            "TreeView", extra, 0, 0, 300, 200)
        r = roles(prims)
        self.assertTrue({"node_text", "expand_box", "node_line"}
                        <= r)

    def test_toolbar_icons_separator(self):
        extra = {"buttons": [
            {"caption": "開啟", "style": 0, "image_index": 1},
            {"caption": "", "style": 3, "image_index": 0},
            {"caption": "儲存", "style": 0, "image_index": 2}]}
        prims = vt.ocx_internal_draw_plan(
            "Toolbar", extra, 0, 0, 400, 40,
            sibling_images=[(b"x", None), (b"y", None)])
        r = roles(prims)
        self.assertTrue({"button", "button_icon", "button_text",
                         "separator"} <= r)

    def test_statusbar_panels_grip(self):
        extra = {"panels": [{"text": "就緒", "width": 3000},
                            {"text": "", "width": 1500}]}
        prims = vt.ocx_internal_draw_plan(
            "StatusBar", extra, 0, 0, 500, 24)
        r = roles(prims)
        self.assertTrue({"panel", "panel_border", "panel_text",
                         "size_grip"} <= r)

    def test_sstab_selected(self):
        extra = {"tab_captions": ["一般", "進階"], "tabs": 2,
                 "curr_tab": 1, "tabs_per_row": 2,
                 "tab_height": 300}
        prims = vt.ocx_internal_draw_plan(
            "SSTab", extra, 0, 0, 400, 300)
        self.assertIn("tab_selected", roles(prims))
        self.assertIn("tab_text", roles(prims))

    def test_tabstrip_width_by_metrics(self):
        extra = {"tab_captions": ["基本资料", "详细资料"],
                 "tabs": 2, "curr_tab": 0}
        prims = vt.ocx_internal_draw_plan(
            "TabStrip", extra, 0, 0, 400, 300,
            font=("宋体", 9, False))
        tabs = [p for p in prims if p["role"].startswith("tab")
                and p["kind"] == "polygon"]
        self.assertEqual(len(tabs), 2)
        w0 = max(tabs[0]["coords"][::2]) - min(tabs[0]["coords"][::2])
        # 4 CJK 字 @9pt = 48px + padding 16 = 64
        self.assertAlmostEqual(w0, 64, delta=2)

    def test_flexgrid_fixed_gridlines(self):
        extra = {"rows": 10, "cols": 4, "fixed_rows": 1,
                 "fixed_cols": 1, "back_color_fixed": 0xC0C0C0}
        prims = vt.ocx_internal_draw_plan(
            "MSFlexGrid", extra, 0, 0, 480, 300)
        r = roles(prims)
        self.assertTrue({"fixed_cell", "fixed_col", "gridline_v",
                         "gridline_h", "scrollbar_track"} <= r)

    def test_datagrid_header_selector(self):
        extra = {"column_count": 2, "row_height": 17.0,  # r14 D: RowHeight 單位 point 非 twips
                 "grid_columns": [
                     {"caption": "編號", "width": 1200},
                     {"caption": "名稱", "width": 2400}]}
        prims = vt.ocx_internal_draw_plan(
            "DataGrid", extra, 0, 0, 480, 300)
        r = roles(prims)
        self.assertTrue({"fixed_cell", "header_text",
                         "record_selector", "gridline_h"} <= r)

    def test_slider_ticks_thumb(self):
        extra = {"min": 0, "max": 10, "value": 5,
                 "tickfrequency": 1}
        prims = vt.ocx_internal_draw_plan(
            "Slider", extra, 0, 0, 300, 40)
        r = roles(prims)
        self.assertTrue({"track", "thumb", "tick"} <= r)
        self.assertEqual(
            sum(1 for p in prims if p["role"] == "tick"), 11)

    def test_progress_blocks(self):
        extra = {"min": 0, "max": 100, "value": 50}
        prims = vt.ocx_internal_draw_plan(
            "ProgressBar", extra, 0, 0, 300, 24)
        blocks = [p for p in prims
                  if p["role"] == "progress_block"]
        self.assertGreater(len(blocks), 3)
        self.assertLess(max(p["coords"][2] for p in blocks), 200)

    def test_updown(self):
        prims = vt.ocx_internal_draw_plan(
            "UpDown", {}, 0, 0, 20, 40)
        self.assertTrue({"spin_up", "spin_down", "spin_glyph"}
                        <= roles(prims))

    def test_imagelist_thumb(self):
        extra = {"ocx_pictures": [b"BM...."], "num_images": 5,
                 "image_width": 16, "image_height": 16}
        prims = vt.ocx_internal_draw_plan(
            "ImageList", extra, 0, 0, 32, 32)
        self.assertIn("imagelist_thumb", roles(prims))
        self.assertIn("imagelist_count", roles(prims))

    def test_commondialog_preview(self):
        prims = vt.ocx_internal_draw_plan(
            "CommonDialog", {"dialog_title": "開啟"}, 0, 0, 48, 48)
        self.assertIn("dialog_preview", roles(prims))

    def test_richtext_scrollbar_wrap(self):
        extra = {"text": "第一行文字\n第二行", "scrollbars": 2}
        prims = vt.ocx_internal_draw_plan(
            "RichTextBox", extra, 0, 0, 300, 150,
            font=("新細明體", 9, False))
        r = roles(prims)
        self.assertIn("rich_text", r)
        self.assertIn("scrollbar_track", r)

    def test_plan_within_bbox(self):
        for cls, extra in (
                ("ListView", {"lv_columns": [
                    {"text": "a", "width": 9000}]}),
                ("MSFlexGrid", {"rows": 5, "cols": 8,
                                "fixed_rows": 1,
                                "fixed_cols": 1}),
                ("Toolbar", {"buttons": [
                    {"caption": "x" * 30, "style": 0,
                     "image_index": 0}] * 10})):
            prims = vt.ocx_internal_draw_plan(
                cls, extra, 10, 10, 300, 150)
            for p in prims:
                if p["kind"] in ("rect", "polygon", "line"):
                    xs = p["coords"][::2]
                    ys = p["coords"][1::2]
                    self.assertGreaterEqual(min(xs), 9.9, (cls, p))
                    self.assertLessEqual(max(xs), 310.1, (cls, p))
                    self.assertGreaterEqual(min(ys), 9.9, (cls, p))
                    self.assertLessEqual(max(ys), 160.1, (cls, p))


if __name__ == "__main__":
    unittest.main(verbosity=2)

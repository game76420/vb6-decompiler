# -*- coding: utf-8 -*-
"""第十五輪 B 線測試：OCX 內部外觀再推。

合成 blob 單元測試（不執行樣本、不跑 analyze）：
StatusBar 面板 Style/Enabled/Bevel、Toolbar MixedState、
TreeView Style、DataGrid byte 區、MSHFlexGrid 候選、
DBGrid LPSTR/_ColumnProps、繪製計畫證據分級。"""
import importlib.util
import os
import struct
import sys
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _cand in (os.path.join(BASE, "work", "vb6_tool.py"),
              os.path.join(BASE, "vb6_tool.py"),
              os.path.join(BASE, "reports", "round15_b", "vb6_tool.py")):
    if os.path.exists(_cand):
        _spec = importlib.util.spec_from_file_location(
            "vb6_tool_r15b", _cand)
        vt = importlib.util.module_from_spec(_spec)
        sys.modules["vb6_tool_r15b"] = vt
        _spec.loader.exec_module(vt)
        break
else:  # pragma: no cover
    raise RuntimeError("vb6_tool.py not found")


def u32(v):
    return struct.pack("<I", v & 0xFFFFFFFF)


def len_utf16(s):
    return u32(len(s)) + s.encode("utf-16-le")


class TestStatusBarPanels(unittest.TestCase):
    def _blob(self):
        # 兩面板：Style5/Enabled、Style1/Enabled=False
        b = bytearray(80)
        for hdr, width, texts in (
                (0xA5, 1411, [(2, "6:06")]),
                (0x21, 970, [(2, "CAPS")])):
            mask = 0
            for bit, _t in texts:
                mask |= bit
            b += bytes([hdr]) + b"\x04\x00\x00"
            b += u32(width) + u32(width) + u32(mask)
            for _bit, t in texts:
                b += len_utf16(t)
        b += bytes(56)  # 字型區尾
        return bytes(b)

    def test_panel_style_enabled_bevel(self):
        panels = vt._ocx_statusbar_panels(self._blob())
        self.assertEqual(len(panels), 2)
        self.assertEqual(panels[0]["style"], 5)
        self.assertTrue(panels[0]["enabled"])
        self.assertEqual(panels[0]["bevel_candidate"], 1)
        self.assertEqual(panels[1]["style"], 1)
        self.assertFalse(panels[1]["enabled"])

    def test_panel_border_parsed(self):
        extra = {"panels": [{"text": "A", "width": 1500,
                             "min_width": 1500, "style": 0,
                             "enabled": True,
                             "bevel_candidate": 1}]}
        plan = vt.ocx_internal_draw_plan(
            "StatusBar", extra, 0, 0, 300, 24)
        borders = [p for p in plan
                   if p["role"] == "panel_border"]
        self.assertTrue(borders)
        self.assertTrue(all(p["evidence"] == "parsed"
                            for p in borders))


class TestToolbarMixedState(unittest.TestCase):
    def _blob(self):
        b = bytearray(b"\xff" * 64)
        # 按鈕1 MixedState=True Separator、按鈕2 一般
        for raw0, style, mask, fields in (
                (0x07, 3, 0, []),
                (0x03, 0, 2, ["New"])):
            b += u32(raw0) + struct.pack("<HH", 0, style)
            b += u32(0) + struct.pack("<f", 0.0) + u32(mask)
            for f in fields:
                b += len_utf16(f)
            b += len_utf16("")  # 尾字串
        return bytes(b)

    def test_mixed_state_bit2(self):
        btns = vt._ocx_toolbar_buttons(self._blob())
        self.assertEqual(len(btns), 2)
        self.assertTrue(btns[0]["mixed_state"])
        self.assertFalse(btns[1]["mixed_state"])

    def test_mixed_placeholder_not_pressed(self):
        extra = {"buttons": [{"caption": "", "style": 4,
                              "width": 1200,
                              "mixed_state": True,
                              "image_index": 0}]}
        plan = vt.ocx_internal_draw_plan(
            "Toolbar", extra, 0, 0, 200, 30)
        self.assertFalse([p for p in plan if p["role"] ==
                          "button_pressed_border"])


class TestTreeViewStyle(unittest.TestCase):
    def test_style_bits(self):
        for low, style in ((61, 7), (121, 6), (188, 7),
                           (40, 2), (228, 1)):
            b = bytearray(64)
            struct.pack_into("<I", b, 36, low)
            struct.pack_into("<i", b, 40, 529)
            out = vt._r11_parse_treeview_flags(bytes(b))
            self.assertEqual(out["style"], style)

    def test_plan_style_no_lines(self):
        extra = {"style": 1, "indentation": 285,
                 "nodes": [{"text": "a", "level": 1,
                            "has_children": True,
                            "expanded": False}]}
        plan = vt.ocx_internal_draw_plan(
            "TreeView", extra, 0, 0, 200, 100)
        roles = {p["role"] for p in plan}
        self.assertNotIn("node_line", roles)
        self.assertNotIn("expand_box", roles)


class TestDataGridBytes(unittest.TestCase):
    def _blob(self, hb):
        b = bytearray(200)
        struct.pack_into("<i", b, 36, 2)          # ColumnCount
        struct.pack_into("<f", b, 48, 1.0)        # HeadLines
        struct.pack_into("<f", b, 52, 15.0)       # RowHeight
        b[60:76] = bytes(hb)
        return bytes(b)

    def test_byte_fields(self):
        hb = [1, 1, 2, 0, 255, 255, 1, 1, 1, 0, 0, 1,
              0, 0, 0, 0]
        out = vt._r11_parse_datagrid(self._blob(hb))
        self.assertEqual(out["appearance"], 1)
        self.assertEqual(out["border_style"], 1)
        self.assertTrue(out["column_headers"])
        self.assertTrue(out["format_locked"])
        self.assertFalse(out["allow_update"])

    def test_plan_border_parsed_and_flat(self):
        plan = vt.ocx_internal_draw_plan(
            "DataGrid",
            {"appearance": 1, "border_style": 1,
             "column_count": 2, "row_height": 15.0},
            0, 0, 300, 150)
        borders = [p for p in plan
                   if p["role"] == "border_sunken"]
        self.assertTrue(all(p["evidence"] == "parsed"
                            for p in borders))
        plan = vt.ocx_internal_draw_plan(
            "DataGrid",
            {"appearance": 0, "border_style": 1,
             "column_count": 2, "row_height": 15.0},
            0, 0, 300, 150)
        borders = [p for p in plan
                   if p["role"] == "border_sunken"]
        self.assertEqual(len(borders), 1)
        self.assertEqual(borders[0]["evidence"], "approx")


class TestMSHFlexCandidate(unittest.TestCase):
    def test_scroll_bars_candidate_approx(self):
        extra = {"cols": 2, "rows_candidate": 2,
                 "fixed_rows_candidate": 1,
                 "fixed_cols_candidate": 1,
                 "scroll_bars_candidate": 3}
        plan = vt.ocx_internal_draw_plan(
            "MSHFlexGrid", extra, 0, 0, 300, 170)
        tracks = [p for p in plan
                  if p["role"] == "scrollbar_track"]
        self.assertEqual(len(tracks), 2)  # 水平+垂直
        self.assertTrue(all(p["evidence"] == "approx"
                            for p in tracks))


class TestDBGridVariant(unittest.TestCase):
    def test_lpstr_nonempty_inferred(self):
        blob = u32(30) + u32(3) + b"AB\x00\x00"
        val, vtype = vt._dbgrid_variant(blob, 0, len(blob))
        self.assertEqual(val, "AB")
        self.assertEqual(vtype, 30)

    def test_lpstr_empty(self):
        blob = u32(30) + u32(1) + u32(0)
        val, _ = vt._dbgrid_variant(blob, 0, len(blob))
        self.assertEqual(val, "")

    def test_column_props(self):
        payload = b"BigRed\x01\x01" + bytes(32)
        blob = u32(65) + u32(len(payload)) + payload
        val, vtype = vt._dbgrid_variant(blob, 0, len(blob))
        self.assertEqual(vtype, 65)
        self.assertEqual(val["column_props_len"], len(payload))
        self.assertIn("BigRed", val["style_names"])


if __name__ == "__main__":
    unittest.main()

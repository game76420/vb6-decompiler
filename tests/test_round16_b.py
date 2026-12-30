# -*- coding: utf-8 -*-
"""第十六輪 B 線測試：OCX 內部外觀再推。

合成 blob 單元測試（不執行樣本、不跑 analyze）：
MSFlexGrid 表頭欄序解碼（Appearance/BorderStyle/
HighLight/GridLinesFixed 修正）、MSHFlexGrid 候選、
DataGrid RowDividerStyle 候選、ListView/TreeView
候選位元、DTPicker CustomFormat、Toolbar
Enabled/Visible 候選、DBGrid _ColumnProps 記錄、
繪製證據分級（邊框 parsed、固定格 approx）。"""
import importlib.util
import os
import struct
import sys
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _cand in (os.path.join(BASE, "reports", "round16_b",
                           "vb6_tool.py"),
              os.path.join(BASE, "work", "vb6_tool.py"),
              os.path.join(BASE, "vb6_tool.py")):
    if os.path.exists(_cand):
        _spec = importlib.util.spec_from_file_location(
            "vb6_tool_r16b", _cand)
        vt = importlib.util.module_from_spec(_spec)
        sys.modules["vb6_tool_r16b"] = vt
        _spec.loader.exec_module(vt)
        break
else:  # pragma: no cover
    raise RuntimeError("vb6_tool.py not found")


def u32(v):
    return struct.pack("<I", v & 0xFFFFFFFF)


def len_utf16(s):
    return u32(len(s)) + s.encode("utf-16-le")


class TestMSFlexGridHeader(unittest.TestCase):
    def _blob(self):
        b = bytearray(220)
        b[0:2] = b"LB"
        vals = {36: 2, 40: 2, 44: 1, 48: 1, 52: 0,
                92: 0, 96: 1, 100: 1, 104: 0, 108: 1,
                112: 0, 116: 0, 120: 65537, 124: 65536,
                128: 196610, 132: 0, 136: 0, 140: 65537,
                144: 65536, 148: 0}
        for off, v in vals.items():
            struct.pack_into("<I", b, off, v)
        return bytes(b)

    def test_header_fields(self):
        out = vt._r11_parse_msflexgrid(self._blob())
        self.assertEqual(out["appearance"], 1)
        self.assertEqual(out["border_style"], 1)
        self.assertEqual(out["high_light"], 1)
        self.assertEqual(out["grid_lines_fixed"], 2)
        self.assertEqual(out["scroll_bars"], 3)
        self.assertEqual(out["allow_user_resizing"], 0)
        self.assertTrue(out["redraw"])
        self.assertTrue(out["allow_big_selection"])
        self.assertEqual(out["default_col_width_candidate"],
                         960)

    def test_border_parsed_fixed_approx(self):
        extra = {"appearance": 1, "border_style": 1,
                 "rows": 2, "cols": 2, "fixed_rows": 1,
                 "fixed_cols": 1, "grid_lines": 1,
                 "scroll_bars": 3,
                 "default_col_width_candidate": 960}
        plan = vt.ocx_internal_draw_plan(
            "MSFlexGrid", extra, 0, 0, 400, 200)
        borders = [p for p in plan
                   if p["role"] == "border_sunken"]
        self.assertTrue(borders)
        self.assertTrue(all(p["evidence"] == "parsed"
                            for p in borders))
        fixed = [p for p in plan
                 if p["role"] == "fixed_cell"]
        self.assertTrue(fixed)
        self.assertTrue(all(p["evidence"] == "approx"
                            for p in fixed))
        # 預設欄寬 960 twips = 64px，不均分撐滿
        self.assertAlmostEqual(
            fixed[0]["coords"][2] - fixed[0]["coords"][0],
            64.0)


class TestMSHFlexCandidate(unittest.TestCase):
    def test_candidates(self):
        b = bytearray(342)
        b[0:2] = b"LB"
        for off, v in {36: 2, 40: 2, 44: 1, 48: 1,
                       56: 1, 116: 65537, 120: 65536,
                       124: 2, 128: 3, 132: 0,
                       168: 2}.items():
            struct.pack_into("<I", b, off, v)
        out = vt._r12_parse_mshflexgrid(bytes(b))
        self.assertEqual(out["grid_lines_fixed_candidate"], 2)
        self.assertEqual(out["scroll_bars_candidate"], 3)
        self.assertNotIn("scroll_bars", out)
        self.assertNotIn("appearance", out)


class TestDataGridByte62(unittest.TestCase):
    def test_row_divider_candidate(self):
        b = bytearray(200)
        struct.pack_into("<i", b, 36, 2)
        struct.pack_into("<f", b, 48, 1.0)
        struct.pack_into("<f", b, 52, 15.0)
        b[60:76] = bytes([1, 1, 2, 0, 1, 255, 1, 1, 1, 1,
                          0, 1, 0, 0, 0, 0])
        out = vt._r11_parse_datagrid(bytes(b))
        self.assertEqual(out["row_divider_style_candidate"], 2)
        self.assertNotIn("scroll_bars", out)
        self.assertTrue(out["record_selectors_candidate"])


class TestListTreeCandidates(unittest.TestCase):
    def test_listview_bits(self):
        b = bytearray(64)
        struct.pack_into("<I", b, 44, 0x18A7B)
        out = vt._r11_parse_listview_flags(bytes(b))
        self.assertTrue(out["full_row_select_candidate"])
        self.assertTrue(
            out["border_appearance_candidate_bit15"])
        self.assertEqual(
            out["arrange_or_gridlines_candidate_bits"],
            [3, 16])

    def test_treeview_checkboxes_candidate(self):
        for b44, want in ((200, False), (201, True)):
            b = bytearray(64)
            struct.pack_into("<I", b, 36, 188)
            struct.pack_into("<i", b, 40, 529)
            b[44] = b44
            struct.pack_into("<i", b, 48, 12345)
            out = vt._r11_parse_treeview_flags(bytes(b))
            self.assertEqual(out["checkboxes_candidate"],
                             want)
        # v5 版式（+48 stream 標記）不套用
        b = bytearray(64)
        struct.pack_into("<I", b, 36, 40)
        b[44] = 1
        struct.pack_into("<i", b, 48, -1412567295)
        out = vt._r11_parse_treeview_flags(bytes(b))
        self.assertNotIn("checkboxes_candidate", out)


class TestDTPickerCustomFormat(unittest.TestCase):
    def test_custom_format_string(self):
        b = bytearray(68)
        b[0:2] = b"LB"
        blob = bytes(b) + len_utf16("dd MMM yyyy")
        out = vt._r11_parse_dtpicker(blob)
        self.assertEqual(out["custom_format"], "dd MMM yyyy")
        self.assertEqual(out["format_candidate"], 3)

    def test_no_format_candidate_without_string(self):
        b = bytearray(136)
        b[0:2] = b"LB"
        struct.pack_into("<I", b, 40, 0x20003)
        out = vt._r11_parse_dtpicker(bytes(b))
        self.assertNotIn("format_candidate", out)
        self.assertEqual(out["header40_low_raw"], 3)


class TestToolbarCandidates(unittest.TestCase):
    def test_enabled_visible_candidate(self):
        b = bytearray(b"\xff" * 64)
        b += u32(0x03) + struct.pack("<HH", 1, 0)
        b += u32(0) + struct.pack("<f", 0.0) + u32(2)
        b += len_utf16("New") + len_utf16("")
        btns = vt._ocx_toolbar_buttons(bytes(b))
        self.assertEqual(len(btns), 1)
        self.assertTrue(btns[0]["enabled_candidate"])
        self.assertTrue(btns[0]["visible_candidate"])
        self.assertNotIn("value", btns[0])


class TestDBGridColumnPropsRecords(unittest.TestCase):
    def test_records_candidate(self):
        payload = b"BigRed\x01\x01" + u32(4) + u32(1305) \
            + u32(2725) + bytes(16)
        blob = u32(65) + u32(len(payload)) + payload
        val, vtype = vt._dbgrid_variant(blob, 0, len(blob))
        self.assertEqual(vtype, 65)
        self.assertIn(
            {"dispid_candidate": 1305, "value": 2725},
            val["records_candidate"])


if __name__ == "__main__":
    unittest.main()

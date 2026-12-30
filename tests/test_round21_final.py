#!/usr/bin/env python3
# 第二十一輪整合測試：A/C/D 去重裁決。
# Slider 統一解析器（C 槽序命名 +80 TextPosition、A v5
# 版式、SelLength candidate）、ListView flags 超集、
# ceiling 擴充、D gap-scan 入口存在。樣本只靜態分析。
import importlib.util
import os
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r21final", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r21final"] = mod
    spec.loader.exec_module(mod)
    return mod


def slider_blob(version=6, overrides=None):
    vals = {32: 28, 36: 0, 40: 5, 44: 1, 48: 0, 52: 100,
            56: 65536, 60: 50, 64: 0, 68: 3, 72: 5,
            76: 50, 80: 1, 84: -1412567295}
    vals.update(overrides or {})
    b = bytearray(124)
    struct.pack_into("<I", b, 28, version << 16)
    for off, v in vals.items():
        struct.pack_into("<i", b, off, v)
    return bytes(b)


class TestRound21Final(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_slider_unified_v6_text_position(self):
        out = self.mod._r21_parse_slider(slider_blob())
        self.assertEqual(
            (out["value"], out["sel_start"],
             out["text_position"], out["tick_style"]),
            (50, 50, 1, 3))
        # SelLength 無變異維持 candidate，不升解析值
        self.assertNotIn("sel_length", out)
        self.assertEqual(out["sel_length_candidate"], 0)
        self.assertNotIn("orientation", out)

    def test_slider_unified_v5_real_layout(self):
        # vcepack 真 blob：+68=0/+72=1/+76=0/哨兵+80
        out = self.mod._r21_parse_slider(slider_blob(
            version=5, overrides={40: 1, 52: 5, 60: 0, 68: 0,
                          72: 1, 76: 0, 80: -1412567295,
                          84: 327680})[:120])
        self.assertEqual(
            (out["large_change"], out["max"], out["value"],
             out["tick_frequency"]), (1, 5, 0, 1))
        self.assertNotIn("text_position", out)

    def test_slider_reject_bad_sentinel_and_tickstyle(self):
        self.assertEqual(self.mod._r21_parse_slider(
            slider_blob(overrides={84: 0})), {})
        self.assertEqual(self.mod._r21_parse_slider(
            slider_blob(overrides={68: 9})), {})

    def test_listview_flags_superset(self):
        # ActiveTools lvwFiles flags_raw=41635，GT View=3
        b = bytearray(64)
        struct.pack_into("<i", b, 44, 41635)
        out = self.mod._r11_parse_listview_flags(bytes(b))
        self.assertEqual(out["view"], 3)
        for k in ("arrange", "label_edit", "sorted",
                  "sort_order", "label_wrap", "hide_selection",
                  "hide_column_headers", "full_row_select",
                  "grid_lines", "sort_key", "ole_drag_mode"):
            self.assertIn(k, out)

    def test_ceiling_r21_expansion(self):
        m = self.mod.ocx_ceiling_instance_state
        self.assertEqual(m("Adodc", {
            "caption": "", "caption_slot_present": True})[0],
            "correct")
        self.assertEqual(m("DataGrid", {
            "grid_columns": [], "column_count": 2,
            "column_widths": [1514.8, 1514.8]})[0], "correct")
        self.assertEqual(m("TabStrip", {
            "tab_captions": ["a"], "num_tabs": 1,
            "tab_min_width": 1000, "multi_row": False})[0],
            "correct")
        # 未轉類維持 approx（不灌分）
        self.assertEqual(m("MSFlexGrid", {})[0], "approx")
        self.assertEqual(m("ImageCombo", {})[0], "approx")

    def test_gap_scan_entrypoints(self):
        for name in ("detect_packers", "unpack_upx_static",
                     "detect_obfuscation",
                     "parse_dotnet_metadata"):
            self.assertTrue(callable(getattr(self.mod, name)),
                            name)

    def test_menu_context_roots(self):
        from types import SimpleNamespace
        c = SimpleNamespace(name="mnuFile", parent=None,
                            extra={"visible": False})
        roots = self.mod.menu_context_roots([c])
        self.assertEqual([r.name for r in roots], ["mnuFile"])


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# 第二十一輪 A 線：approx 殘餘轉正（menu_popup 不可見根、
# MSComctlLib/ComctlLib Slider blob 定案、ListView flags
# 定案、TabStrip TabMinWidth/NumTabs/MultiRow 定案、
# DataGrid 空 Caption 欄位、Adodc 空 Caption 槽）。
# 整合前以 VB6_TOOL=reports/round21_a_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py。
import importlib.util
import os
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))  # 交付包版面：根目錄
SAMPLES = ROOT / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r21a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r21a"] = mod
    spec.loader.exec_module(mod)
    return mod


def _menu(name, visible, depth=None, parent=""):
    ex = {"visible": visible}
    if depth is not None:
        ex["menu_depth"] = depth
    if parent:
        ex["parent"] = parent
    return SimpleNamespace(name=name, parent=parent or None,
                           extra=ex)


def _slider_blob(large=5, small=1, mn=0, mx=10, sel_start=0,
                 sel_length=0, tick_style=0, tick_freq=1, val=0,
                 version=6, header36=0, garbage56=0):
    # 整合裁決（R21）：+60/+76 Value/SelStart 成對恆等
    # 順序未分離，採 C 線命名 +60 Value/+76 SelStart；
    # 哨兵 0xABCDEF01 在 v6 +84／v5 +80（47 真 blob 全有）。
    # 原 A 線 builder（+60 SelStart/+76 Value、無哨兵）
    # 依此更新，斷言值不變。
    b = bytearray(124)
    b[8:12] = bytes([0x21, 0x43, 0x34, 0x12])
    struct.pack_into("<I", b, 28, version << 16)
    for off, v in ((32, 28), (36, header36), (40, large),
                   (44, small), (48, mn), (52, mx),
                   (56, garbage56), (60, val),
                   (64, sel_length), (68, tick_style),
                   (72, tick_freq), (76, sel_start),
                   (84 if version == 6 else 80, -1412567295)):
        struct.pack_into("<i", b, off, v)
    return bytes(b)


def _tabstrip_blob(flags=3, min_width=1000, num_tabs=2,
                   tabs=(("基本資料", "tabBasic"),
                         ("詳細資料", "tabDetail"))):
    b = bytearray(92)
    struct.pack_into("<i", b, 36, flags)
    struct.pack_into("<i", b, 48, min_width)
    struct.pack_into("<i", b, 88, num_tabs)
    for cap, key in tabs:
        b += struct.pack("<I", 0x03)
        for s in (cap, key):
            b += struct.pack("<I", len(s))
            b += s.encode("utf-16-le")
    return bytes(b)


class TestRound21AMenuRoots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_depth0_invisible_is_root(self):
        c = _menu("mnuCtx", False, depth=0)
        self.assertEqual(self.mod.menu_context_roots([c]), [c])

    def test_no_depth_empty_parent_invisible_is_root(self):
        # StealthBot frmChat 型：未鏈式解碼、parent 鏈完整
        c = _menu("mnuCtx", False)
        self.assertEqual(self.mod.menu_context_roots([c]), [c])

    def test_depth_positive_not_root(self):
        c = _menu("mnuSub", False, depth=1)
        self.assertEqual(self.mod.menu_context_roots([c]), [])

    def test_child_with_parent_not_root(self):
        c = _menu("mnuSub", False, parent="mnuCtx")
        self.assertEqual(self.mod.menu_context_roots([c]), [])

    def test_visible_root_excluded(self):
        c = _menu("mnuFile", True, depth=0)
        self.assertEqual(self.mod.menu_context_roots([c]), [])


class TestRound21ASlider(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_parse_vh_type(self):
        # sliderVert 型：Max=100/SelStart=50/TickFreq=5/Value=50
        out = self.mod._r21_parse_slider(_slider_blob(
            mx=100, sel_start=50, tick_freq=5, val=50,
            garbage56=65536))
        self.assertEqual(out["min"], 0)
        self.assertEqual(out["max"], 100)
        self.assertEqual(out["value"], 50)
        self.assertEqual(out["tick_frequency"], 5)
        self.assertEqual(out["sel_start"], 50)

    def test_parse_negative_and_tickstyle3(self):
        # sliderType Min=-1/Max=5/Value=-1；CharZoom TickStyle=3
        out = self.mod._r21_parse_slider(_slider_blob(
            mn=-1, mx=5, val=-1))
        self.assertEqual((out["min"], out["max"], out["value"]),
                         (-1, 5, -1))
        out = self.mod._r21_parse_slider(_slider_blob(
            mn=10, mx=1000, sel_start=10, tick_style=3, val=100))
        self.assertEqual(out["tick_style"], 3)

    def test_parse_v5_and_small_change(self):
        # vcepack ComctlLib v5 LargeChange=1/Max=5；
        # hwss sldVol SmallChange=5/Max=255
        out = self.mod._r21_parse_slider(_slider_blob(
            large=1, mx=5, version=5)[:120])
        self.assertEqual((out["large_change"], out["max"]), (1, 5))
        out = self.mod._r21_parse_slider(_slider_blob(
            small=5, mx=255))
        self.assertEqual((out["small_change"], out["max"]),
                         (5, 255))

    def test_reject_invalid(self):
        self.assertEqual(self.mod._r21_parse_slider(b"\x00" * 124),
                         {})
        # Value 超出 Min..Max 不採用
        self.assertEqual(self.mod._r21_parse_slider(
            _slider_blob(mx=10, val=99)), {})
        self.assertEqual(self.mod._r21_parse_slider(
            _slider_blob(tick_style=9)), {})

    def test_tick_style_draw(self):
        plan = self.mod.ocx_internal_draw_plan(
            "Slider", {"min": 10, "max": 1000, "value": 100,
                       "tick_frequency": 1, "tick_style": 3},
            0, 0, 200, 30)
        self.assertFalse([p for p in plan
                          if p["role"] == "tick"])
        plan = self.mod.ocx_internal_draw_plan(
            "Slider", {"min": 0, "max": 100, "value": 50,
                       "tick_frequency": 5, "tick_style": 1},
            0, 0, 200, 30)
        ticks = [p for p in plan if p["role"] == "tick"]
        self.assertTrue(ticks)
        # TickStyle=1 只有上刻度（y 小於中線）
        self.assertTrue(all(p["coords"][3] < 15 for p in ticks))

    def test_ceiling(self):
        st, _ = self.mod.ocx_ceiling_instance_state(
            "Slider", {"min": 0, "max": 100, "value": 50})
        self.assertEqual(st, "correct")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "Slider", {"max": 100, "tick_frequency": 10})
        self.assertEqual(st, "approx")


class TestRound21AListView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def _flags(self, view=3, arrange=0, label_wrap=True,
               hide_sel=False, hide_hdr=False, grid=False):
        fl = view | (arrange << 2)
        if label_wrap:
            fl |= 1 << 9
        if hide_sel:
            fl |= 1 << 10
        if hide_hdr:
            fl |= 1 << 11
        if grid:
            fl |= 1 << 16
        b = bytearray(64)
        struct.pack_into("<I", b, 44, fl)
        return self.mod._r11_parse_listview_flags(bytes(b))

    def test_flags_separation(self):
        out = self._flags(view=0, arrange=1)
        self.assertEqual((out["view"], out["arrange"]), (0, 1))
        out = self._flags(view=1, arrange=2, hide_sel=True,
                          grid=True)
        self.assertEqual((out["view"], out["arrange"]), (1, 2))
        self.assertTrue(out["hide_selection"])
        self.assertTrue(out["grid_lines"])
        out = self._flags(view=3, hide_hdr=True)
        self.assertTrue(out["hide_column_headers"])
        self.assertFalse(out["grid_lines"])

    def _report_extra(self, **kw):
        ex = {"view": 3, "num_columns": 2,
              "hide_column_headers": False,
              "grid_lines": True,
              "lv_columns": [
                  {"text": "名稱", "key": "name",
                   "width": 2540, "alignment_raw": 0},
                  {"text": "", "key": "hidden",
                   "width": 0, "alignment_raw": 0}]}
        ex.update(kw)
        return ex

    def test_ceiling_report_correct(self):
        st, _ = self.mod.ocx_ceiling_instance_state(
            "ListView", self._report_extra())
        self.assertEqual(st, "correct")

    def test_ceiling_non_report_approx(self):
        st, _ = self.mod.ocx_ceiling_instance_state(
            "ListView", self._report_extra(view=0))
        self.assertEqual(st, "approx")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "ListView", self._report_extra(lv_columns=[]))
        self.assertEqual(st, "approx")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "ListView", {})
        self.assertEqual(st, "approx")

    def test_draw_hidden_column_and_empty_text(self):
        plan = self.mod.ocx_internal_draw_plan(
            "ListView", self._report_extra(), 0, 0, 300, 120)
        texts = [p.get("text") for p in plan
                 if p["role"] == "header_text"]
        # Text 真值顯示、Key 不顯示、Width=0 隱藏欄不畫
        self.assertEqual(texts, ["名稱"])
        self.assertTrue([p for p in plan
                         if p["role"].startswith("gridline")])

    def test_draw_non_report_no_header(self):
        plan = self.mod.ocx_internal_draw_plan(
            "ListView", self._report_extra(view=1), 0, 0, 300, 120)
        self.assertFalse([p for p in plan
                          if p["role"] == "header_text"])


class TestRound21ATabStrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_parse_min_width_num_tabs_multirow(self):
        # pdfcreator 型 TabMinWidth=884；MultiRow bit0
        out = self.mod._r11_parse_tabstrip_v2(_tabstrip_blob(
            flags=3, min_width=884, num_tabs=2))
        self.assertEqual(out["tab_min_width"], 884)
        self.assertEqual(out["num_tabs"], 2)
        self.assertTrue(out["multi_row"])
        self.assertEqual(out["tab_captions"],
                         ["基本資料", "詳細資料"])
        out = self.mod._r11_parse_tabstrip_v2(_tabstrip_blob(
            flags=2, min_width=1000, num_tabs=2))
        self.assertFalse(out["multi_row"])

    def test_parse_empty_single_tab(self):
        # ProficiencyTest TabStrip1：NumTabs=1、Caption 缺席
        out = self.mod._r11_parse_tabstrip_v2(_tabstrip_blob(
            flags=3, num_tabs=1, tabs=()))
        self.assertEqual(out["num_tabs"], 1)
        self.assertEqual(out["tab_captions"], [])

    def test_ceiling(self):
        st, _ = self.mod.ocx_ceiling_instance_state(
            "TabStrip", {"num_tabs": 2,
                         "tab_captions": ["a", "b"],
                         "tab_min_width": 884,
                         "multi_row": True})
        self.assertEqual(st, "correct")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "TabStrip", {"num_tabs": 1, "tab_captions": [],
                         "tab_min_width": 1000,
                         "multi_row": True})
        self.assertEqual(st, "correct")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "TabStrip", {"tab_captions": ["a"]})
        self.assertEqual(st, "approx")

    def test_draw_min_width_not_height(self):
        # TabMinWidth=1500 twips=100px 下限；頁籤高依字體
        # 不得為 1000/15=66px
        plan = self.mod.ocx_internal_draw_plan(
            "TabStrip", {"tabs": 2, "num_tabs": 2,
                         "tab_captions": ["a", "b"],
                         "tab_min_width": 1500,
                         "multi_row": False},
            0, 0, 300, 120)
        tabs = [p for p in plan
                if p["role"] in ("tab", "tab_selected")]
        self.assertEqual(len(tabs), 2)
        xs = tabs[0]["coords"][::2]
        ys = tabs[0]["coords"][1::2]
        self.assertGreaterEqual(max(xs) - min(xs), 99)
        self.assertLess(max(ys) - min(ys), 30)

    def test_draw_multirow_wraps(self):
        plan = self.mod.ocx_internal_draw_plan(
            "TabStrip", {"tabs": 4, "num_tabs": 4,
                         "tab_captions": ["a", "b", "c", "d"],
                         "tab_min_width": 1500,
                         "multi_row": True},
            0, 0, 220, 160)
        tabs = [p for p in plan
                if p["role"] in ("tab", "tab_selected")]
        self.assertEqual(len(tabs), 4)
        rows = {round(min(p["coords"][1::2])) for p in tabs}
        self.assertGreaterEqual(len(rows), 2)


class TestRound21ADataGridAdodc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_datagrid_empty_caption_ceiling(self):
        st, _ = self.mod.ocx_ceiling_instance_state(
            "DataGrid", {"column_count": 2, "grid_columns": [],
                         "column_widths": [1514.8, 1514.8]})
        self.assertEqual(st, "correct")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "DataGrid", {"column_count": 2, "grid_columns": [],
                         "column_widths": [1514.8]})
        self.assertEqual(st, "approx")

    def test_adodc_empty_caption_slot(self):
        # 九字串槽全空、Caption 槽存在
        b = bytearray(108)
        for _ in range(9):
            b += struct.pack("<I", 0)
        out = self.mod._r11_parse_adodc(bytes(b))
        self.assertTrue(out["caption_slot_present"])
        self.assertEqual(out["caption"], "")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "Adodc", {"caption_slot_present": True},
            caption="Data1")
        self.assertEqual(st, "correct")
        st, _ = self.mod.ocx_ceiling_instance_state(
            "Adodc", {})
        self.assertEqual(st, "approx")

    def test_adodc_empty_caption_draw_blank(self):
        plan = self.mod.ocx_internal_draw_plan(
            "Adodc", {"caption_slot_present": True},
            0, 0, 300, 24, caption="Data1")
        caps = [p for p in plan if p["role"] == "caption"]
        # 空文字不產生文字圖元；重點是不回退顯示 Data1
        self.assertTrue(all(not p.get("text") for p in caps))


class TestRound21ANegativeCeiling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_unconverted_classes_stay_approx(self):
        for cls in ("MSFlexGrid", "ImageCombo"):
            st, _ = self.mod.ocx_ceiling_instance_state(cls, {})
            self.assertEqual(st, "approx", cls)
        # SSTab style=1 維持 approx（TabOrientation 未解析）
        st, _ = self.mod.ocx_ceiling_instance_state(
            "SSTab", {"tab_captions": ["a"], "tabs": 1,
                      "tabs_per_row": 1, "curr_tab": 0,
                      "style": 1})
        self.assertEqual(st, "approx")


class TestRound21ALocaleCombo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def _combo(self, name, height, style=2, font=None):
        ex = {"style": style}
        if font:
            ex["font_name"] = font
        return SimpleNamespace(
            name=name, index=-1, class_name="ComboBox",
            caption="", width=1000, height=height,
            parent=None, extra=ex)

    def _form(self, controls, font=None):
        return SimpleNamespace(name="frmMain",
                               controls=controls,
                               font_name=font, font_size=None)

    def test_combo_height_path_winpick_type(self):
        # WinPick4 型：ambient Style2 ComboBox 18 筆高全 300
        forms = [self._form([self._combo(f"c{i}", 300)
                             for i in range(18)])]
        ev = self.mod.vb_locale_default_font_evidence(
            forms, 0x404)
        self.assertTrue(ev["proven"])
        self.assertEqual(ev["path"], "combo_height")
        self.assertEqual(ev["combo_height_exact"], 18)

    def test_combo_ms_height_not_proven(self):
        forms = [self._form([self._combo(f"c{i}", 315)
                             for i in range(18)])]
        ev = self.mod.vb_locale_default_font_evidence(
            forms, 0x404)
        self.assertFalse(ev["proven"])
        self.assertEqual(ev["combo_height_ms"], 18)

    def test_combo_too_few_not_proven(self):
        forms = [self._form([self._combo(f"c{i}", 300)
                             for i in range(3)])]
        ev = self.mod.vb_locale_default_font_evidence(
            forms, 0x404)
        self.assertFalse(ev["proven"])

    def test_combo_style1_excluded(self):
        # Style1 Simple Combo 高作者可調，不作證據
        forms = [self._form([self._combo(f"c{i}", 300, style=1)
                             for i in range(18)])]
        ev = self.mod.vb_locale_default_font_evidence(
            forms, 0x404)
        self.assertFalse(ev["proven"])
        self.assertEqual(ev["combo_controls"], 0)

    def test_combo_form_font_excluded(self):
        # Editor 型：表單明示 MS 粗體、高 300 不作證據
        forms = [self._form([self._combo(f"c{i}", 300)
                             for i in range(18)],
                            font="MS Sans Serif")]
        ev = self.mod.vb_locale_default_font_evidence(
            forms, 0x404)
        self.assertFalse(ev["proven"])

    @unittest.skipUnless(
        (SAMPLES / "r20_tw_winpick4.exe").exists(),
        "無 WinPick4 樣本")
    def test_real_winpick4(self):
        a = self.mod.analyze_vb6(
            str(SAMPLES / "r20_tw_winpick4.exe"))
        ev = self.mod.vb_locale_default_font_evidence(
            a.forms, a.vb_header.language_id)
        self.assertTrue(ev["proven"], ev)
        self.assertEqual(ev["path"], "combo_height")


if __name__ == "__main__":
    unittest.main()

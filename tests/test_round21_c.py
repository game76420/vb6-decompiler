#!/usr/bin/env python3
# 第二十一輪 C 線：OCX 未定位旗標（全語料實例變異分離）。
# 定案：MSComctlLib Slider 十欄、ListView View/Arrange/
# LabelEdit/Sorted/SortOrder/HideSelection/FullRowSelect/
# GridLines/SortKey/OLEDragMode、TabStrip MultiRow/
# TabMinWidth；未持久化：UpDown Orientation/Alignment
# （Tapit 橫向單例）、MSFlexGrid 欄寬；維持 candidate：
# MonthView ShowToday/ShowWeekNumbers 順序、Appearance/
# StartOfWeek、FlatScrollBar Orientation/Arrows、
# ImageCombo Text、TabStrip TabWidthStyle/FixedWidth。
# 整合前以 VB6_TOOL=reports/round21_c_work/vb6_tool.py
# 執行；整合後預設測 work/vb6_tool.py。樣本只靜態分析。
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
        "vb6_tool_r21c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r21c"] = mod
    spec.loader.exec_module(mod)
    return mod


def blob_with(dwords, size=160):
    b = bytearray(size)
    b[0:2] = b"LB"
    for off, val in dwords.items():
        struct.pack_into("<i", b, off, val)
    return bytes(b)


class TestRound21C(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()
        cls._cache = {}

    def got(self, sample, cls_name):
        if sample not in self._cache:
            self._cache[sample] = self.mod.analyze_vb6(
                str(ROOT / "samples" / sample))
        a = self._cache[sample]
        return a, [(f, c) for f in a.forms for c in f.controls
                   if (c.class_name or "").split(".")[-1]
                   == cls_name]

    # ---------- Slider（46 實例定案） ----------
    def test_slider_synthetic_v6(self):
        blob = blob_with({
            28: 393216, 32: 28, 36: 0, 40: 5, 44: 5,
            48: 1, 52: 1000, 56: 65536, 60: 100, 64: 0,
            68: 3, 72: 50, 76: 100, 80: 1,
            84: -1412567295}, size=124)
        out = self.mod.parse_ocx_blob(
            "MSComctlLib.Slider", blob)
        self.assertEqual(
            (out["min"], out["max"], out["value"],
             out["large_change"], out["small_change"],
             out["tick_style"], out["tick_frequency"],
             out["sel_start"], out["text_position"]),
            (1, 1000, 100, 5, 5, 3, 50, 100, 1))
        # Orientation/SelLength 無變異，candidate 不升值
        self.assertEqual(out["orientation_candidate"], 0)
        self.assertNotIn("orientation", out)
        self.assertNotIn("sel_length", out)
        # 哨兵不符不臆測
        bad = blob_with({28: 393216, 40: 5, 44: 1, 48: 0,
                         52: 10, 60: 0, 72: 1, 84: 0},
                        size=124)
        self.assertNotIn(
            "value",
            self.mod.parse_ocx_blob("MSComctlLib.Slider",
                                    bad))

    def test_slider_synthetic_v5(self):
        # vcepack 型：LargeChange=1、Max=5、哨兵 +80。
        # 整合裁決（R21）：真 blob 槽位 +68 TickStyle=0、
        # +72 TickFrequency=1、+76 SelStart=0，槽序至 +76
        # 與 v6 相同、僅無 TextPosition（哨兵提前至 +80）；
        # 原 C 線合成值（68=1/72=0）與真 blob 不符，依真
        # blob 更新（原 C v5 映射會拒絕真 vcepack）。
        blob = blob_with({
            28: 327682, 32: 28, 36: 0, 40: 1, 44: 1,
            48: 0, 52: 5, 56: 0, 60: 0, 64: 0, 68: 0,
            72: 1, 76: 0, 80: -1412567295}, size=120)
        out = self.mod.parse_ocx_blob(
            "ComctlLib.Slider", blob)
        self.assertEqual(
            (out["large_change"], out["min"], out["max"],
             out["value"], out["tick_frequency"]),
            (1, 0, 5, 0, 1))

    @unittest.skipUnless(
        (ROOT / "samples/r19_vh.exe").exists(),
        "無 VH 樣本")
    def test_slider_vh_gt_matrix(self):
        _a, got = self.got("r19_vh.exe", "Slider")
        self.assertEqual(len(got), 43)
        by_name = {}
        for _f, c in got:
            by_name.setdefault(c.name, []).append(c)
        # GT 逐例抽驗（Min/Max/Value/TickFrequency）
        expect = {
            "VidRate": (51, 1000, 100, 50),
            "CharZoom": (10, 1000, 100, 1),
            "sliderVoiceVolume": (1, 65535, 32767, 2000),
            "sliderType": (-1, 5, -1, 1),
            "Slider6": (1, 6000, 1, 100),
        }
        for name, exp in expect.items():
            c = by_name[name][0]
            self.assertEqual(
                (c.extra["min"], c.extra["max"],
                 c.extra["value"],
                 c.extra["tick_frequency"]), exp, name)
        self.assertEqual(
            by_name["CharZoom"][0].extra["tick_style"], 3)
        self.assertEqual(
            by_name["sliderVoicePitch"][0]
            .extra["text_position"], 1)
        # 全部三值齊備（ceiling 依值條件），舊啟發式
        # tick_frequency=10 誤報已由解析值覆寫
        for _f, c in got:
            for k in ("min", "max", "value"):
                self.assertIn(k, c.extra, c.name)
        src = self.mod.generate_frm_source(
            by_name["VidRate"][0] and
            [f for f, c in got if c.name == "VidRate"][0])
        self.assertIn("Min             =   51", src)
        self.assertIn("Value           =   100", src)
        self.assertIn("TickFrequency   =   50", src)

    # ---------- ListView（15 實例分離） ----------
    def test_listview_synthetic_bits(self):
        # lvwSound 型 flags：View3/Arrange2/LabelEdit1/
        # LabelWrap/HideColumnHeaders/FullRow/GridLines
        blob = blob_with({36: 0, 40: 0, 44: 0x18A2B},
                         size=106)
        out = self.mod._r11_parse_listview_flags(blob)
        self.assertEqual(
            (out["view"], out["arrange"], out["label_edit"],
             out["label_wrap"], out["hide_selection"],
             out["hide_column_headers"],
             out["full_row_select"], out["grid_lines"]),
            (3, 2, 1, True, False, True, True, True))
        # lvClanList 型：Sorted+SortOrder、SortKey=2、
        # OLEDragMode=1、HideSelection、無 GridLines
        blob = blob_with({36: 2, 40: 1, 44: 0xCE3},
                         size=106)
        out = self.mod._r11_parse_listview_flags(blob)
        self.assertEqual(
            (out["view"], out["arrange"], out["sorted"],
             out["sort_order"], out["sort_key"],
             out["ole_drag_mode"], out["grid_lines"],
             out["full_row_select"]),
            (3, 0, True, True, 2, 1, False, False))
        # lvFriendList 型：Sorted True/SortOrder 預設
        # False，僅 bit7（bit6=SortOrder 分離證據）
        blob = blob_with({36: 2, 40: 1, 44: 0xCA3},
                         size=106)
        out = self.mod._r11_parse_listview_flags(blob)
        self.assertTrue(out["sorted"])
        self.assertFalse(out["sort_order"])
        # HotTracking/HoverSelection 順序未分離
        self.assertNotIn("hot_tracking", out)
        self.assertNotIn("hover_selection", out)

    @unittest.skipUnless(
        (ROOT / "samples/r20_stealthbot.exe").exists()
        and (ROOT / "samples/b_Othello.exe").exists(),
        "無 StealthBot/Othello 樣本")
    def test_listview_real_gt(self):
        _a, got = self.got("r20_stealthbot.exe", "ListView")
        by_name = {c.name: c for _f, c in got}
        # View 三值分離
        self.assertEqual(by_name["lvGroups"].extra["view"], 1)
        self.assertEqual(by_name["lvwChars"].extra["view"], 0)
        self.assertEqual(by_name["lvChannel"].extra["view"], 3)
        # Arrange 三值分離、GridLines 與 Arrange 分離
        self.assertEqual(by_name["lvwChars"].extra["arrange"], 1)
        self.assertEqual(by_name["lvAliases"].extra["arrange"], 2)
        self.assertFalse(by_name["lvAliases"].extra["grid_lines"])
        # Sorted/SortOrder 分離
        self.assertTrue(by_name["lvClanList"].extra["sorted"])
        self.assertTrue(
            by_name["lvClanList"].extra["sort_order"])
        self.assertTrue(by_name["lvFriendList"].extra["sorted"])
        self.assertFalse(
            by_name["lvFriendList"].extra["sort_order"])
        self.assertEqual(
            by_name["lvClanList"].extra["sort_key"], 2)
        self.assertEqual(
            by_name["lvChannel"].extra["ole_drag_mode"], 1)
        _a, got = self.got("b_Othello.exe", "ListView")
        by_name = {c.name: c for _f, c in got}
        self.assertTrue(by_name["lvwSound"].extra["grid_lines"])
        self.assertFalse(
            by_name["lvwOnline"].extra["grid_lines"])
        self.assertFalse(
            by_name["lvwOnline"].extra["hide_selection"])
        # 繪製：Arrange=2 無 GridLines 不畫格線；
        # GridLines=True 畫格線且證據 parsed
        plan = self.mod.ocx_internal_draw_plan(
            "ListView",
            {"lv_columns": [{"text": "A", "width": 3000}],
             "arrange": 2, "grid_lines": False},
            0, 0, 400, 200)
        self.assertFalse(any(
            p["role"].startswith("gridline") for p in plan))
        plan = self.mod.ocx_internal_draw_plan(
            "ListView",
            {"lv_columns": [{"text": "A", "width": 3000}],
             "grid_lines": True},
            0, 0, 400, 200)
        gl = [p for p in plan
              if p["role"].startswith("gridline")]
        self.assertTrue(gl)
        self.assertTrue(all(
            p["evidence"] == "parsed" for p in gl))

    # ---------- TabStrip MultiRow/TabMinWidth ----------
    @unittest.skipUnless(
        (ROOT / "samples/r18_pdfcreator.exe").exists(),
        "無 PDFCreator 樣本")
    def test_tabstrip_pdfcreator_min_width(self):
        _a, got = self.got("r18_pdfcreator.exe", "TabStrip")
        self.assertEqual(len(got), 1)
        f, c = got[0]
        # GT TabMinWidth=884 逐值全等、MultiRow 未明示
        self.assertEqual(c.extra["tab_min_width"], 884)
        self.assertFalse(c.extra["multi_row"])
        self.assertNotIn("tab_width_style", c.extra)
        self.assertNotIn("hot_tracking", c.extra)
        src = self.mod.generate_frm_source(f)
        self.assertIn("TabMinWidth     =   884", src)
        # 繪製頁籤高不再誤用 TabMinWidth（884/15=59px）
        plan = self.mod.ocx_internal_draw_plan(
            "TabStrip",
            {"tab_captions": ["A", "B"], "tabs": 2,
             "tab_min_width": 884,
             "tab_height_candidate": 884},
            0, 0, 400, 200)
        tabs = [p for p in plan if p["role"].startswith("tab")
                and p["role"] != "tab_page"
                and p["role"] != "tab_text"]
        self.assertTrue(tabs)
        ys = [pt for p in tabs for pt in p["coords"][1::2]]
        self.assertLessEqual(max(ys), 30)

    # ---------- UpDown Orientation/Alignment 未持久化 ----------
    @unittest.skipUnless(
        (ROOT / "samples/r20_tapit.exe").exists(),
        "無 Tapit 樣本")
    def test_updown_tapit_orientation_not_persisted(self):
        _a, got = self.got("r20_tapit.exe", "UpDown")
        self.assertEqual(len(got), 1)
        _f, c = got[0]
        # GT Orientation=1/Alignment=0，blob +64 仍 0
        self.assertEqual(c.extra["unknown64_raw"], 0)
        self.assertIsNone(c.extra.get("orientation"))
        self.assertIsNone(c.extra.get("alignment"))
        self.assertEqual(
            (c.extra["min"], c.extra["max"],
             c.extra["value"]), (0, 10, 0))
        # 橫向幾何繪製左右箭頭（approx）
        plan = self.mod.ocx_internal_draw_plan(
            "UpDown", dict(c.extra), 0, 0, 80, 20)
        roles = {p["role"] for p in plan}
        self.assertIn("spin_left", roles)
        self.assertIn("spin_right", roles)
        plan = self.mod.ocx_internal_draw_plan(
            "UpDown", dict(c.extra), 0, 0, 16, 25)
        roles = {p["role"] for p in plan}
        self.assertIn("spin_up", roles)

    # ---------- 維持 candidate / None ----------
    @unittest.skipUnless(
        (ROOT / "samples/r18_adc.exe").exists()
        and (ROOT / "samples/r18_scheduler.exe").exists()
        and (ROOT / "samples/r19_vh.exe").exists(),
        "無 MonthView 樣本")
    def test_monthview_still_candidate(self):
        for sample in ("r18_adc.exe", "r18_scheduler.exe",
                       "r19_vh.exe"):
            _a, got = self.got(sample, "MonthView")
            for _f, c in got:
                self.assertIn("show_today_candidate", c.extra)
                self.assertNotIn("show_today", c.extra)
                self.assertNotIn(
                    "show_week_numbers", c.extra)
                self.assertNotIn("appearance", c.extra)
                self.assertNotIn("start_of_week", c.extra)

    @unittest.skipUnless(
        (ROOT / "samples/r18_ccube.exe").exists()
        and (ROOT / "samples/r18_borg_player.exe").exists(),
        "無 FlatScrollBar 樣本")
    def test_flatscrollbar_still_candidate(self):
        for sample in ("r18_ccube.exe",
                       "r18_borg_player.exe"):
            _a, got = self.got(sample, "FlatScrollBar")
            for _f, c in got:
                self.assertIn("orientation_candidate",
                              c.extra)
                self.assertNotIn("orientation", c.extra)
                self.assertNotIn("arrows", c.extra)

    @unittest.skipUnless(
        (ROOT / "samples/b_Othello.exe").exists(),
        "無 Othello 樣本")
    def test_imagecombo_text_unresolved(self):
        _a, got = self.got("b_Othello.exe", "ImageCombo")
        self.assertEqual(len(got), 3)
        for _f, c in got:
            # GT Text 未明示、blob 無字串記錄，維持 None
            self.assertIsNone(c.extra.get("text"))
            self.assertIn("fore_color", c.extra)

    @unittest.skipUnless(
        (ROOT / "samples/r10_zeroslasher_Pharmacy.exe")
        .exists(),
        "無 Pharmacy 樣本")
    def test_msflexgrid_col_width_not_persisted(self):
        _a, got = self.got(
            "r10_zeroslasher_Pharmacy.exe", "MSFlexGrid")
        self.assertTrue(got)
        for _f, c in got:
            self.assertIs(c.extra.get("col_width_persisted"),
                          False)
            self.assertEqual(
                c.extra.get("default_col_width_candidate"),
                960)
            self.assertNotIn("col_widths", c.extra)


if __name__ == "__main__":
    unittest.main()

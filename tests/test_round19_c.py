#!/usr/bin/env python3
# 第十九輪 C 線：OCX 未定位旗標（UpDown Enabled/Value/Min/Max、
# Animation AutoPlay、MonthView 旗標、FlatScrollBar Orientation）。
# 整合前以 VB6_TOOL=reports/round19_c_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py。樣本只靜態分析不執行。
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
    else ROOT / "vb6_tool.py"))  # 交付包版面：根目錄


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r19c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r19c"] = mod
    spec.loader.exec_module(mod)
    return mod


def controls(mod, sample, cls):
    a = mod.analyze_vb6(str(ROOT / "samples" / sample))
    return a, [(f, c) for f in a.forms for c in f.controls
               if (c.class_name or "").split(".")[-1] == cls]


def blob_with(dwords):
    b = bytearray(128)
    b[0:2] = b"LB"
    for off, val in dwords.items():
        struct.pack_into("<i", b, off, val)
    return bytes(b)


class TestRound19C(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    # ---------- UpDown：合成 blob 欄位 ----------
    def test_updown_synthetic_fields(self):
        # pcmania UpDown2 型：Orig/BuddyDispid/Increment/Max
        blob = blob_with({28: 327680, 32: 3720, 36: 1320, 40: 3960,
                          44: 1695, 48: 196612, 52: 0,
                          60: 0, 64: 0, 68: 10, 72: 228})
        out = self.mod.parse_ocx_blob("ComCtl2.UpDown", blob)
        self.assertEqual(
            (out["orig_left"], out["orig_top"],
             out["orig_right"], out["orig_bottom"]),
            (3720, 1320, 3960, 1695))
        self.assertEqual(out["buddy_dispid"], 196612)
        self.assertEqual(out["buddy_property"], 0)
        self.assertEqual(
            (out["min"], out["value"], out["increment"],
             out["max"]), (0, 0, 10, 228))
        # Enabled 未持久化：不得臆測寫入
        self.assertNotIn("enabled", out)

    def test_updown_vb6_defaults_no_buddy(self):
        blob = blob_with({28: 393216, 48: -1, 52: -1, 60: 0, 64: 0,
                          68: 1, 72: 10})
        out = self.mod.parse_ocx_blob("MSComCtl2.UpDown", blob)
        self.assertEqual((out["increment"], out["max"]), (1, 10))
        self.assertNotIn("buddy_dispid", out)
        self.assertNotIn("orig_left", out)
        self.assertNotIn("enabled", out)

    @unittest.skipUnless(
        (ROOT / "samples/r18_pcmania_picture.exe").exists(),
        "無 r18 pcmania 樣本")
    def test_pcmania_updown_gt(self):
        _a, got = controls(self.mod,
                           "r18_pcmania_picture.exe", "UpDown")
        self.assertEqual(len(got), 2)
        by_name = {c.name: c for _f, c in got}
        up2, up1 = by_name["UpDown2"], by_name["UpDown1"]
        self.assertEqual(
            (up2.extra["increment"], up2.extra["max"],
             up2.extra["buddy_dispid"]), (10, 228, 196612))
        self.assertEqual(
            (up1.extra["increment"], up1.extra["max"],
             up1.extra["buddy_dispid"]), (10, 318, 196617))
        self.assertEqual(
            (up2.extra["orig_left"], up2.extra["orig_bottom"]),
            (3720, 1695))
        for c in (up1, up2):
            self.assertIsNone(c.extra.get("enabled"))
        src = self.mod.generate_frm_source(got[0][0])
        self.assertIn("Increment       =   10", src)
        self.assertIn("Max             =   228", src)
        self.assertIn("BuddyDispid     =   196612", src)

    @unittest.skipUnless(
        (ROOT / "samples/r17_homeworld_hwss.exe").exists()
        and (ROOT / "samples/r18_adc.exe").exists(),
        "無 r17 hwss / r18 adc 樣本")
    def test_updown_enabled_not_persisted_13_vb6(self):
        # GT Enabled 0x3/-1x10（hwss+ADC），解析一律 None，
        # Max/Increment 為預設 10/1，frm 不輸出預設/Enabled
        for sample, n in (("r17_homeworld_hwss.exe", 4),
                          ("r18_adc.exe", 9)):
            _a, got = controls(self.mod, sample, "UpDown")
            self.assertEqual(len(got), n, sample)
            for _f, c in got:
                self.assertIsNone(c.extra.get("enabled"))
                self.assertEqual(
                    (c.extra["min"], c.extra["value"],
                     c.extra["increment"], c.extra["max"]),
                    (0, 0, 1, 10))

    # ---------- Animation AutoPlay ----------
    @unittest.skipUnless(
        (ROOT / "samples/r18_pdfcreator.exe").exists(),
        "無 r18 pdfcreator 樣本")
    def test_animation_autoplay_persisted_r20(self):
        # 第二十輪定案後改名（原 test_animation_autoplay_
        # not_persisted 舊斷言已更新，見下）
        _a, got = controls(self.mod, "r18_pdfcreator.exe",
                           "Animation")
        self.assertEqual(len(got), 1)
        ex = got[0][1].extra
        self.assertEqual((ex["full_width"], ex["full_height"]),
                         (273, 81))
        # 第二十輪 C 定案（round20_c_diag.md §2）：+44 旗標字
        # 0x12344320|bits，bit0=AutoPlay、bit1=Center，三實例
        # 單獨翻轉分離；舊斷言「未持久化/None」為單例誤判，
        # 更新為 autoplay=True、center=False（GT 全等）
        self.assertIs(ex.get("autoplay"), True)
        self.assertIs(ex.get("center"), False)

    # ---------- MonthView 日期/旗標 ----------
    @unittest.skipUnless(
        (ROOT / "samples/r18_scheduler.exe").exists()
        and (ROOT / "samples/r18_adc.exe").exists(),
        "無 r18 scheduler/adc 樣本")
    def test_monthview_dates_and_flag_pair(self):
        _a, got = controls(self.mod, "r18_scheduler.exe",
                           "MonthView")
        ex = got[0][1].extra
        self.assertEqual(ex["current_date"], 36168)
        self.assertEqual(ex["current_date_iso"], "1999-01-08")
        self.assertEqual(ex["max_date_iso"], "9999-12-31")
        self.assertEqual(ex["min_date_iso"], "1753-01-01")
        # Scheduler ShowToday=False、ShowWeekNumbers 預設
        # False：bits1/2 雙清 candidate
        self.assertIs(ex["show_today_candidate"], False)
        self.assertIs(ex["show_week_numbers_candidate"], False)
        src = self.mod.generate_frm_source(got[0][0])
        self.assertIn("CurrentDate     =   36168", src)

        _a, got = controls(self.mod, "r18_adc.exe", "MonthView")
        ex = got[0][1].extra
        self.assertEqual(ex["current_date"], 37517)
        self.assertEqual(ex["current_date_iso"], "2002-09-18")
        # ADC ShowWeekNumbers=True、ShowToday 預設 True：
        # bits1/2 雙設 candidate（順序未分離，不升解析值）
        self.assertIs(ex["show_today_candidate"], True)
        self.assertIs(ex["show_week_numbers_candidate"], True)
        self.assertNotIn("show_today", ex)
        self.assertNotIn("show_week_numbers", ex)

    def test_monthview_flag_bits_differ_no_candidate(self):
        # 合成：bits1/2 不一致時不得給 candidate 值
        blob = bytearray(214)
        blob[0:2] = b"LB"
        struct.pack_into("<I", blob, 36, 0x88A)  # 僅 bit1
        struct.pack_into("<HHHH", blob, 40, 2002, 9, 3, 18)
        out = self.mod.parse_ocx_blob("MSComCtl2.MonthView",
                                      bytes(blob))
        self.assertEqual(out["current_date"], 37517)
        self.assertNotIn("show_today_candidate", out)
        self.assertNotIn("show_week_numbers_candidate", out)

    def test_monthview_draw_candidate_approx(self):
        plan = self.mod.ocx_internal_draw_plan(
            "MonthView",
            {"show_today_candidate": True,
             "show_week_numbers_candidate": True},
            0, 0, 197, 168)
        roles = {p["role"]: p["evidence"] for p in plan}
        self.assertEqual(roles.get("monthview_week_numbers"),
                         "approx")
        self.assertEqual(roles.get("monthview_today_footer"),
                         "approx")
        plan_off = self.mod.ocx_internal_draw_plan(
            "MonthView",
            {"show_today_candidate": False,
             "show_week_numbers_candidate": False},
            0, 0, 180, 158)
        roles_off = [p["role"] for p in plan_off]
        self.assertNotIn("monthview_week_numbers", roles_off)
        self.assertNotIn("monthview_today_footer", roles_off)
        self.assertIn("monthview_grid", roles_off)

    # ---------- FlatScrollBar Orientation/Appearance ----------
    @unittest.skipUnless(
        (ROOT / "samples/r18_ccube.exe").exists()
        and (ROOT / "samples/r18_borg_player.exe").exists(),
        "無 r18 ccube/borg 樣本")
    def test_flatscrollbar_appearance_orientation(self):
        _a, got = controls(self.mod, "r18_ccube.exe",
                           "FlatScrollBar")
        by_name = {c.name: c for _f, c in got}
        pitch, yaw = by_name["ScrollPitch"], by_name["ScrollYaw"]
        # Pitch 直式 Appearance 預設 1、Yaw 橫式 GT 2
        self.assertEqual(
            (pitch.extra["appearance"],
             pitch.extra["orientation_candidate"]), (1, 0))
        self.assertEqual(
            (yaw.extra["appearance"],
             yaw.extra["orientation_candidate"]), (2, 1))
        _a, got = controls(self.mod, "r18_borg_player.exe",
                           "FlatScrollBar")
        borg = got[0][1]
        self.assertEqual(
            (borg.extra["appearance"],
             borg.extra["orientation_candidate"],
             borg.extra["max"]), (2, 0, 32767))
        # Orientation 僅 candidate，不升解析值、不輸出 frm
        for c in (pitch, yaw, borg):
            self.assertNotIn("orientation", c.extra)

    def test_flatscrollbar_draw_orientation_candidate(self):
        # candidate 與幾何矛盾時以 candidate 為準（approx）
        plan_h = self.mod.ocx_internal_draw_plan(
            "FlatScrollBar",
            {"max": 360, "value": 0, "orientation_candidate": 1},
            0, 0, 25, 137)  # 幾何直式
        plan_v = self.mod.ocx_internal_draw_plan(
            "FlatScrollBar",
            {"max": 360, "value": 0, "orientation_candidate": 0},
            0, 0, 25, 137)
        self.assertTrue(plan_h and plan_v)
        self.assertNotEqual(
            [(p["role"], p["coords"]) for p in plan_h],
            [(p["role"], p["coords"]) for p in plan_v])
        for p in plan_h + plan_v:
            if p["role"].startswith("flat_scrollbar"):
                self.assertEqual(p["evidence"], "approx")


if __name__ == "__main__":
    unittest.main()

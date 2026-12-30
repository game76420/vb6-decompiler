#!/usr/bin/env python3
# 第二十輪 C 線：OCX 未定位旗標（UpDown Min/Value 槽序更正、
# Enabled/AutoBuddy/SyncBuddy/Wrap 未持久化擴大證據、
# Animation AutoPlay/Center 位元定案、MonthView VH 第三實例、
# FlatScrollBar Orientation/Arrows 維持 candidate）＋
# 1cbackup 匯入表異常（檔案截斷根因、Bound Import 補名）。
# 整合前以 VB6_TOOL=reports/round20_c_work/vb6_tool.py 執行；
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
        "vb6_tool_r20c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r20c"] = mod
    spec.loader.exec_module(mod)
    return mod


def controls(mod, sample, cls):
    a = mod.analyze_vb6(str(ROOT / "samples" / sample))
    return a, [(f, c) for f in a.forms for c in f.controls
               if (c.class_name or "").split(".")[-1] == cls]


def blob_with(dwords, size=128):
    b = bytearray(size)
    b[0:2] = b"LB"
    for off, val in dwords.items():
        struct.pack_into("<i", b, off, val)
    return bytes(b)


class TestRound20C(unittest.TestCase):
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

    # ---------- UpDown Min/Value 槽序（更正第十九輪推定） ----------
    def test_updown_synthetic_slot_order(self):
        # pcmania68 UpDown1 型：Value+60=10、Min+76=8
        blob = blob_with({28: 327680, 32: 960, 36: 240,
                          40: 1200, 44: 615, 48: 196614,
                          52: 0, 60: 10, 64: 0, 68: 1,
                          72: 24, 76: 8})
        out = self.mod.parse_ocx_blob("ComCtl2.UpDown", blob)
        self.assertEqual(
            (out["min"], out["value"], out["increment"],
             out["max"]), (8, 10, 1, 24))
        self.assertEqual(out["unknown64_raw"], 0)
        self.assertNotIn("updown_flags76_raw", out)
        for k in ("enabled", "autobuddy", "syncbuddy", "wrap"):
            self.assertNotIn(k, out)

    @unittest.skipUnless(
        (ROOT / "samples/r19_pcmania68_vb27.exe").exists()
        and (ROOT / "samples/r19_pcmania71_vb30.exe").exists(),
        "無 r19 pcmania68/71 樣本")
    def test_updown_pcmania_gt_matrix(self):
        _a, got = self.got("r19_pcmania68_vb27.exe", "UpDown")
        self.assertEqual(len(got), 4)
        for _f, c in got:
            self.assertEqual(
                (c.extra["min"], c.extra["value"],
                 c.extra["increment"], c.extra["max"]),
                (8, 10, 1, 24), c.name)
            # AutoBuddy -1×3/未明示×1、Wrap -1×1/未明示×3：
            # blob/TLV 無差異，未持久化維持 None
            for k in ("enabled", "autobuddy", "syncbuddy",
                      "wrap"):
                self.assertIsNone(c.extra.get(k), (c.name, k))
        _a, got = self.got("r19_pcmania71_vb30.exe", "UpDown")
        self.assertEqual(len(got), 7)
        expect = {  # GT .frm：(Min, Value, Increment, Max)
            "UpDown1": (8, 8, 2, 14),
            "UpDown2": (10, 50, 10, 100),
            "UpDown3": (0, 0, 1, 10),
            "UpDown4": (1, 5, 1, 10),
            "UpDown5": (1, 5, 1, 10),
            "UpDown6": (1, 10, 1, 20),
            "UpDown7": (1, 10, 1, 20),
        }
        for _f, c in got:
            self.assertEqual(
                (c.extra["min"], c.extra["value"],
                 c.extra["increment"], c.extra["max"]),
                expect[c.name], c.name)
        src = self.mod.generate_frm_source(got[0][0])
        self.assertIn("Value           =   50", src)
        self.assertIn("Min             =   10", src)

    @unittest.skipUnless(
        (ROOT / "samples/r19_vh.exe").exists(),
        "無 r19 VH 樣本")
    def test_updown_vh_gt_and_enabled_not_persisted(self):
        _a, got = self.got("r19_vh.exe", "UpDown")
        by_name = {c.name: c for _f, c in got}
        wait = by_name["UpDownWait"]
        self.assertEqual(
            (wait.extra["min"], wait.extra["value"],
             wait.extra["max"], wait.extra["buddy_property"]),
            (1, 250, 2000, 65537))
        # GT Enabled：Wait=-1、Hours/Minutes=0，解析皆 None
        for name, mx in (("UpDownHours", 24),
                         ("UpDownMinutes", 60)):
            c = by_name[name]
            self.assertEqual(
                (c.extra["min"], c.extra["value"],
                 c.extra["max"]), (0, 0, mx), name)
        for c in by_name.values():
            self.assertIsNone(c.extra.get("enabled"), c.name)
            self.assertIsNone(c.extra.get("syncbuddy"), c.name)
            self.assertIsNone(c.extra.get("wrap"), c.name)

    # ---------- Animation AutoPlay/Center 位元 ----------
    def test_animation_synthetic_flag_bits(self):
        for flags, ap, ce in ((0x12344320, False, False),
                              (0x12344321, True, False),
                              (0x12344322, False, True),
                              (0x12344323, True, True)):
            blob = blob_with({28: 327680, 32: 305, 36: 105,
                              40: -2147483633,
                              44: flags})
            out = self.mod.parse_ocx_blob(
                "ComCtl2.Animation", blob)
            self.assertIs(out["autoplay"], ap, hex(flags))
            self.assertIs(out["center"], ce, hex(flags))
        # 哨兵型式不符：不臆測，維持 None
        blob = blob_with({28: 327680, 32: 305, 36: 105,
                          40: -2147483633,
                          44: 0x12344324})
        out = self.mod.parse_ocx_blob("ComCtl2.Animation",
                                      blob)
        self.assertNotIn("autoplay", out)
        self.assertNotIn("center", out)

    @unittest.skipUnless(
        (ROOT / "samples/r19_pcmania80_animation.exe").exists()
        and (ROOT / "samples/r18_pdfcreator.exe").exists(),
        "無 pcmania80/pdfcreator 樣本")
    def test_animation_real_gt(self):
        _a, got = self.got("r19_pcmania80_animation.exe",
                           "Animation")
        self.assertEqual(len(got), 2)
        by_form = {f.name: (f, c) for f, c in got}
        # Form1 皆未明示（預設 False）、Form2 Center=-1
        f1 = by_form["Form1"][1].extra
        f2 = by_form["Form2"][1].extra
        self.assertEqual(
            (f1["full_width"], f1["full_height"],
             f1["autoplay"], f1["center"]),
            (305, 105, False, False))
        self.assertEqual(
            (f2["full_width"], f2["full_height"],
             f2["autoplay"], f2["center"]),
            (137, 73, False, True))
        src2 = self.mod.generate_frm_source(
            by_form["Form2"][0])
        self.assertIn("Center          =   -1  'True", src2)
        self.assertNotIn("AutoPlay", src2)
        _a, got = self.got("r18_pdfcreator.exe", "Animation")
        ex = got[0][1].extra
        # GT AutoPlay=-1、Center 未明示
        self.assertIs(ex["autoplay"], True)
        self.assertIs(ex["center"], False)
        src = self.mod.generate_frm_source(got[0][0])
        self.assertIn("AutoPlay        =   -1  'True", src)

    # ---------- MonthView VH 第三實例 ----------
    @unittest.skipUnless(
        (ROOT / "samples/r19_vh.exe").exists(),
        "無 r19 VH 樣本")
    def test_monthview_vh_dates_candidate(self):
        _a, got = self.got("r19_vh.exe", "MonthView")
        self.assertEqual(len(got), 1)
        f, c = got[0]
        ex = c.extra
        # GT Current/Max/Min 非哨兵值逐一全等
        self.assertEqual(
            (ex["current_date"], ex["max_date"],
             ex["min_date"]), (38037, 73415, 18264))
        # ShowWeekNumbers=-1、ShowToday 未明示（預設
        # True）：bits1/2 雙設 candidate，順序仍未分離
        self.assertIs(ex["show_today_candidate"], True)
        self.assertIs(ex["show_week_numbers_candidate"], True)
        self.assertNotIn("show_today", ex)
        self.assertNotIn("show_week_numbers", ex)
        # Appearance=1/StartOfWeek 低字 1 三實例無變異，
        # 未定位不寫入
        self.assertNotIn("appearance", ex)
        self.assertNotIn("start_of_week", ex)
        src = self.mod.generate_frm_source(f)
        self.assertIn("CurrentDate     =   38037", src)
        self.assertIn("MaxDate         =   73415", src)
        self.assertIn("MinDate         =   18264", src)
        self.assertNotIn("ShowWeekNumbers", src)
        self.assertNotIn("StartOfWeek", src)

    # ---------- FlatScrollBar 維持 candidate ----------
    @unittest.skipUnless(
        (ROOT / "samples/r18_ccube.exe").exists()
        and (ROOT / "samples/r18_borg_player.exe").exists(),
        "無 r18 ccube/borg 樣本")
    def test_flatscrollbar_still_candidate(self):
        for sample in ("r18_ccube.exe",
                       "r18_borg_player.exe"):
            _a, got = self.got(sample, "FlatScrollBar")
            for _f, c in got:
                self.assertIn("orientation_candidate",
                              c.extra)
                # Orientation/Arrows 未分離，不升解析值
                self.assertNotIn("orientation", c.extra)
                self.assertNotIn("arrows", c.extra)

    # ---------- 1cbackup 截斷＋Bound Import 補名 ----------
    @unittest.skipUnless(
        (ROOT / "samples/r19_tw_1cbackup.exe").exists(),
        "無 1cbackup 樣本")
    def test_1cbackup_truncated_bound_import(self):
        data = (ROOT / "samples"
                / "r19_tw_1cbackup.exe").read_bytes()
        pe = self.mod.parse_pe(data)
        # 根因：檔案截斷，區段 raw 超出檔尾
        self.assertEqual(
            pe.truncated_sections,
            [(".idata", 1672), (".rsrc", 4232),
             (".reloc", 19592)])
        self.assertTrue(pe.import_truncated)
        # Bound Import 表頭區名稱完整，補回匯入 DLL 名
        self.assertEqual(pe.bound_imports, ["MSVBVM50.DLL"])
        self.assertEqual(pe.imports[0][0], "MSVBVM50.DLL")
        # ILT 84 筆至 EOF，序號匯入可解、具名函式名
        # 在 EOF 後維持 "" 不臆測
        funcs = pe.imports[0][1]
        self.assertEqual(len(funcs), 84)
        self.assertIn("#690", funcs)
        self.assertIn("", funcs)
        self.assertEqual(
            self.mod.detect_vb_runtime_version(pe), "VB5")
        kinds = [o["kind"] for o in
                 self.mod.detect_packed_anomalies(pe)]
        self.assertIn("truncated_file", kinds)
        self.assertNotIn("structure_anomaly", kinds)

    @unittest.skipUnless(
        (ROOT / "samples/r19_tw_1cbackup.exe").exists(),
        "無 1cbackup 樣本")
    def test_1cbackup_analyze_runtime_vb5(self):
        a, _got = self.got("r19_tw_1cbackup.exe", "UpDown")
        self.assertEqual(a.vb_runtime, "VB5")
        self.assertTrue(any("檔案截斷" in e
                            for e in a.errors), a.errors)
        self.assertFalse(any("VB 結構異常" in e
                             for e in a.errors), a.errors)

    @unittest.skipUnless(
        (ROOT / "samples/r18_ccube.exe").exists(),
        "無 ccube 樣本")
    def test_bound_import_order_matches_imports(self):
        # 多 DLL 樣本：bound 名順序與 import descriptor
        # 順序對應（補名路徑的通用性證據）；正常樣本
        # 名稱可讀，不走補名、匯入結果不變
        pe = self.mod.parse_pe(
            (ROOT / "samples"
             / "r18_ccube.exe").read_bytes())
        self.assertEqual(pe.bound_imports,
                         [d for d, _f in pe.imports])
        self.assertEqual(pe.truncated_sections, [])
        self.assertFalse(pe.import_truncated)


if __name__ == "__main__":
    unittest.main()

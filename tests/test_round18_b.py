#!/usr/bin/env python3
# 第十八輪 B 線整合：icon-box extent 尺寸、新 OCX 近似繪製、
# PictureClip blob 解析（Rows/Cols/Picture）、apuzzle 版本差證據。
# 整合前以 VB6_TOOL=reports/round18_b_work/vb6_tool.py 執行；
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
    spec = importlib.util.spec_from_file_location("vb6_tool_r18b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r18b"] = mod
    spec.loader.exec_module(mod)
    return mod


def controls(mod, sample, cls):
    a = mod.analyze_vb6(str(ROOT / "samples" / sample))
    return a, [(f, c) for f in a.forms for c in f.controls
               if (c.class_name or "").split(".")[-1] == cls]


class TestRound18B(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()
        # 交付包不含樣本：無 samples/ 時樣本相依測試跳過
        cls.has_samples = (ROOT / "samples").is_dir()

    def test_icon_only_classes(self):
        for name in ("SysInfo", "MAPISession", "MAPIMessages",
                     "PictureClip", "MSComm"):
            self.assertIn(name, self.mod.ICON_ONLY_CLASSES)

    def test_icon_design_size_from_extent(self):
        f = self.mod.icon_design_size_twips
        # CommonDialog GT extent 847 -> 480 twips = 32px
        self.assertEqual(f("CommonDialog",
                           {"extent_x": 847, "extent_y": 847}),
                         (480, 480))
        # SysInfo/MAPI GT extent 1005 -> 570 twips = 38px
        self.assertEqual(f("SysInfo",
                           {"extent_x": 1005, "extent_y": 1005}),
                         (570, 570))
        # PictureClip pcmania Peonzas extent = BMP 393x182px
        w, h = f("PictureClip",
                 {"extent_x": 10398, "extent_y": 4815})
        self.assertEqual((round(w / 15), round(h / 15)), (393, 182))
        # 無 extent（Timer）慣例 32px
        self.assertEqual(f("Timer", {}), (480, 480))

    def test_draw_plans_approx_not_correct(self):
        cases = [
            ("Animation", {"full_width": 273, "full_height": 81},
             273, 81, "animation_frame"),
            ("MonthView", {}, 180, 158, "monthview_grid"),
            ("FlatScrollBar", {"max": 360, "value": 0},
             25, 137, "flat_scrollbar_track"),
            ("FlatScrollBar", {"max": 360, "value": 0},
             153, 25, "flat_scrollbar_track"),
            ("SysInfo", {}, 38, 38, "sysinfo_monitor_glyph"),
            ("MAPISession", {}, 38, 38, "mapi_envelope_glyph"),
            ("MAPIMessages", {}, 38, 38, "mapi_envelope_back"),
            ("PictureClip", {"rows": 3, "cols": 6},
             393, 182, "pictureclip_grid"),
        ]
        for cls, extra, w, h, role in cases:
            plan = self.mod.ocx_internal_draw_plan(
                cls, extra, 0, 0, w, h)
            self.assertTrue(plan, cls)
            self.assertIn(role, [p["role"] for p in plan], cls)
            # 近似繪製不得宣稱 parsed 正確（PictureClip 真圖
            # image_ref 除外，本案例無圖）
            for p in plan:
                if p["role"] == role:
                    self.assertEqual(p["evidence"], "approx",
                                     (cls, role))

    def test_pictureclip_blob_synthetic(self):
        # 合成 blob：表頭 + Rows3/Cols6 + lt + BMP
        bmp = b"BM" + b"\x00" * 60
        blob = bytearray(52 + len(bmp))
        blob[0:2] = b"LB"
        struct.pack_into("<I", blob, 16, 10398)
        struct.pack_into("<I", blob, 20, 4815)
        struct.pack_into("<I", blob, 36, 1)
        struct.pack_into("<I", blob, 40, 3 | (6 << 16))
        blob[44:48] = b"lt\x00\x00"
        struct.pack_into("<I", blob, 48, len(bmp))
        blob[52:] = bmp
        out = self.mod.parse_ocx_blob("PicClip.PictureClip",
                                      bytes(blob))
        self.assertEqual((out["rows"], out["cols"]), (3, 6))
        pic = out["picture_blob"]
        # GT .frx 框架：[總長][GUID][lt][影像長][影像]
        self.assertEqual(struct.unpack_from("<I", pic, 0)[0],
                         len(pic) - 4)
        self.assertEqual(pic[20:24], b"lt\x00\x00")
        self.assertEqual(pic[28:30], b"BM")
        self.assertEqual(len(pic), 4 + 16 + 4 + 4 + len(bmp))

    @unittest.skipUnless(
        (ROOT / "samples/r18_pcmania_picture.exe").exists(),
        "無 r18 pcmania 樣本")
    def test_pcmania_pictureclip_picture_full(self):
        _a, got = controls(self.mod, "r18_pcmania_picture.exe",
                           "PictureClip")
        self.assertEqual(len(got), 2)
        by_form = {f.name: c for f, c in got}
        peon = by_form["Peonzas"]
        self.assertEqual((peon.extra["rows"], peon.extra["cols"]),
                         (3, 6))
        self.assertEqual((peon.width, peon.height), (5895, 2730))
        mapa = by_form["Mapa"]
        self.assertEqual((mapa.extra["rows"], mapa.extra["cols"]),
                         (1, 1))
        for c in (peon, mapa):
            pic = c.extra["picture_blob"]
            # 完整 BMP（舊版 Mapa 截斷 65541B、Peonzas 全漏）
            self.assertGreater(len(pic), 30000)
            bmp_at = pic.find(b"BM")
            self.assertTrue(0 <= bmp_at < 64)
            bmp_len = struct.unpack_from("<I", pic, bmp_at + 2)[0]
            self.assertEqual(bmp_at + bmp_len, len(pic))

    @unittest.skipUnless(
        (ROOT / "samples/r18_apuzzle.exe").exists(),
        "無 r18 apuzzle 樣本")
    def test_apuzzle_pictureclip1_absent_in_exe(self):
        # 根因證據：GT PictureClip1 名稱在 exe 內不存在
        # （ASCII/UTF-16 皆無）、程式碼未引用 -> 版本差/
        # 未編入，非漏解析。PicClip1 正常解析 Rows5/Cols10。
        data = (ROOT / "samples/r18_apuzzle.exe").read_bytes()
        self.assertNotIn(b"PictureClip1", data)
        self.assertNotIn("PictureClip1".encode("utf-16le"), data)
        _a, got = controls(self.mod, "r18_apuzzle.exe",
                           "PictureClip")
        self.assertEqual(len(got), 1)
        c = got[0][1]
        self.assertEqual(c.name, "PicClip1")
        self.assertEqual((c.extra["rows"], c.extra["cols"]),
                         (5, 10))
        self.assertNotIn("picture_blob", c.extra)

    @unittest.skipUnless(
        (ROOT / "samples/r18_mailfix.exe").exists(),
        "無 r18 mailfix 樣本")
    def test_mailfix_mapi_left_signed_and_size(self):
        for cls in ("MAPISession", "MAPIMessages"):
            _a, got = controls(self.mod, "r18_mailfix.exe", cls)
            self.assertEqual(len(got), 1)
            c = got[0][1]
            self.assertEqual(c.left, -120)  # GT Left=-120
            self.assertEqual((c.width, c.height), (570, 570))

    @unittest.skipUnless(
        (ROOT / "samples/r18_mousave_activator.exe").exists(),
        "無 r18 mousave 樣本")
    def test_sysinfo_size_and_frm(self):
        a, got = controls(self.mod, "r18_mousave_activator.exe",
                          "SysInfo")
        self.assertEqual(len(got), 1)
        form, c = got[0]
        self.assertEqual((c.width, c.height), (570, 570))
        src = self.mod.generate_frm_source(form)
        block = src.split("SysInfoLib.SysInfo")[1].split("End")[0]
        self.assertIn("Left", block)
        self.assertNotIn("Width", block)
        self.assertNotIn("Height", block)
        self.assertNotIn("TabIndex", block)

    @unittest.skipUnless(
        (ROOT / "samples/r18_pdfcreator.exe").exists(),
        "無 r18 pdfcreator 樣本")
    def test_animation_full_size(self):
        _a, got = controls(self.mod, "r18_pdfcreator.exe",
                           "Animation")
        self.assertEqual(len(got), 1)
        ex = got[0][1].extra
        self.assertEqual((ex["full_width"], ex["full_height"]),
                         (273, 81))

    @unittest.skipUnless(
        (ROOT / "samples/r18_scheduler.exe").exists(),
        "無 r18 scheduler 樣本")
    def test_monthview_colors(self):
        _a, got = controls(self.mod, "r18_scheduler.exe",
                           "MonthView")
        self.assertEqual(len(got), 1)
        ex = got[0][1].extra
        self.assertEqual(ex["fore_color"], -2147483630)
        self.assertEqual(ex["back_color"], -2147483633)

    @unittest.skipUnless(
        (ROOT / "samples/r18_ccube.exe").exists(),
        "無 r18 ccube 樣本")
    def test_flatscrollbar_max(self):
        _a, got = controls(self.mod, "r18_ccube.exe",
                           "FlatScrollBar")
        self.assertEqual(len(got), 2)
        for _f, c in got:
            self.assertEqual(c.extra["max"], 360)
            self.assertEqual(c.extra["value"], 0)


if __name__ == "__main__":
    unittest.main()

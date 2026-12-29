# -*- coding: utf-8 -*-
"""第十四輪 B 線測試：OCX blob 內部屬性解碼（CoolBar Bands、
DataRepeater bindings、MMControl、MaskEdBox PromptChar、
Winsock LocalPort、MSComm）＋預覽計畫＋QuoteChar provider 規則。
整合者搬入 tests/ 後以主程式模組執行；本檔在
reports/round14_b/ 時載入同目錄副本 vb6_tool.py。
樣本只靜態分析，不執行、不載入。"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE) if os.path.basename(HERE) == "tests" \
    else os.path.dirname(os.path.dirname(HERE))
for _p in (HERE, os.path.join(BASE, "work")):
    if os.path.isfile(os.path.join(_p, "vb6_tool.py")):
        sys.path.insert(0, _p)
        break
import vb6_tool as vt  # noqa: E402


def _lb(payload_len=0):
    return b"LB\x09\x00" + struct.pack("<I", payload_len) \
        + bytes([0x21, 0x43, 0x34, 0x12]) + b"\x08\x00\x00\x00" \
        + struct.pack("<II", 1005, 1005) + b"\x00\x00\x06\x00"


class TestWinsock(unittest.TestCase):
    def test_local_port(self):
        b = bytearray(_lb() + b"\x00" * 40)
        struct.pack_into("<i", b, 44, 554)
        blob = bytes(b)
        out = vt.parse_ocx_blob("MSWinsockLib.Winsock", blob)
        self.assertEqual(out["local_port"], 554)


class TestMaskEdBox(unittest.TestCase):
    def test_prompt_char(self):
        blob = _lb() + b"\x00" * 48 + b"\x02\x00" + "_".encode(
            "utf-16-le")
        self.assertEqual(len(blob), 80)  # _lb=28
        out = vt.parse_ocx_blob("MSMask.MaskEdBox", blob)
        self.assertEqual(out["prompt_char"], "_")

    def test_no_false_prompt(self):
        blob = _lb() + b"\x00" * 48
        out = vt.parse_ocx_blob("MSMask.MaskEdBox", blob)
        self.assertNotIn("prompt_char", out)


class TestMMControl(unittest.TestCase):
    def _blob(self, hidden=(), device=b""):
        b = bytearray(_lb() + b"\x00" * 72)
        struct.pack_into("<i", b, 48, 1000)
        names = ("Prev", "Next", "Play", "Pause", "Back", "Step",
                 "Stop", "Record", "Eject")
        for i, nm in enumerate(names):
            struct.pack_into("<h", b, 74 + 2 * i,
                             0 if nm in hidden else -1)
        if device:
            b = b[:100] + struct.pack("<H", len(device)) + device \
                + b"\x00\x00"
        return bytes(b)

    def test_visible_and_device(self):
        out = vt.parse_ocx_blob(
            "MCI.MMControl",
            self._blob(hidden=("Record", "Eject"),
                       device=b"waveaudio"))
        self.assertFalse(out["button_visible"]["Record"])
        self.assertFalse(out["button_visible"]["Eject"])
        self.assertTrue(out["button_visible"]["Play"])
        self.assertEqual(out["device_type"], "waveaudio")
        self.assertEqual(out["file_name"], "")

    def test_empty_device(self):
        out = vt.parse_ocx_blob("MCI.MMControl", self._blob())
        self.assertEqual(out["device_type"], "")
        self.assertTrue(all(out["button_visible"].values()))

    def test_preview_buttons(self):
        extra = {"button_visible": {"Prev": True, "Next": True,
                                    "Play": True, "Pause": True,
                                    "Back": True, "Step": True,
                                    "Stop": True, "Record": False,
                                    "Eject": False}}
        plan = vt.ocx_internal_draw_plan("MMControl", extra,
                                         0, 0, 210, 25)
        glyphs = [p for p in plan if p["role"] == "mm_glyph"]
        self.assertEqual(len(glyphs), 7)


class TestDataRepeater(unittest.TestCase):
    def test_bindings(self):
        def vt8(s):
            return b"\x08\x00" + struct.pack("<I", len(s)) \
                + s.encode("utf-16-le")
        marker = bytes([0x01, 0xEF, 0xCD, 0xAB])
        blob = _lb() + b"\x00" * 8 + vt8("Titles") + marker \
            + b"\x00" * 12 + vt8("DRCtrl.TitleList") + marker \
            + b"\x00" * 20 + marker + b"\x00" * 8 \
            + vt8("ISBN") + b"P\x00\x00" + vt8("ISBN") + marker \
            + b"\x00" * 8 + vt8("Title") + b"P\x00\x00" \
            + vt8("Title")
        out = vt.parse_ocx_blob(
            "MSDataRepeaterLib.DataRepeater", blob)
        self.assertEqual(out["caption"], "Titles")
        self.assertEqual(out["repeated_control_name"],
                         "DRCtrl.TitleList")
        self.assertEqual(out["repeater_bindings"], [
            {"property_name": "ISBN", "data_field": "ISBN"},
            {"property_name": "Title", "data_field": "Title"}])


class TestCoolBar(unittest.TestCase):
    def test_bands_from_named_bag(self):
        base = {"uc_props": {
            "bandcount": 2, "fixedorder": True,
            "_cbwidth": 4680.0, "_cbheight": 765.0,
            "_version": "6.0.8169", "child1": "Toolbar1",
            "minheight1": 315.0, "width1": 705.0,
            "newrow1": False, "caption2": "Address:",
            "child2": "Combo1", "minheight2": 315.0,
            "width2": 1200.0, "newrow2": True}}
        out = vt._r14_parse_ocx_blob("ComCtl3.CoolBar",
                                     _lb() + b"\x00" * 8, base)
        self.assertEqual(out["band_count"], 2)
        self.assertTrue(out["fixed_order"])
        self.assertEqual(out["coolbar_bands"][1]["caption"],
                         "Address:")
        plan = vt.ocx_internal_draw_plan(
            "CoolBar", out, 0, 0, 400, 60)
        caps = [p for p in plan if p["role"] == "band_caption"]
        self.assertEqual(len(caps), 1)


class TestMSComm(unittest.TestCase):
    def test_fields(self):
        b = bytearray(_lb() + b"\x00" * 40)
        struct.pack_into("<h", b, 32, 1)
        struct.pack_into("<h", b, 36, 10)
        struct.pack_into("<h", b, 38, 100)
        struct.pack_into("<i", b, 44, 4000000)
        struct.pack_into("<h", b, 50, 4)
        struct.pack_into("<h", b, 52, 2)
        struct.pack_into("<h", b, 60, 48)
        out = vt.parse_ocx_blob("MSCommLib.MSComm", bytes(b))
        self.assertEqual(out["baud_rate"], 4000000)
        self.assertEqual(out["in_buffer_size"], 10)
        self.assertEqual(out["input_len"], 100)
        self.assertEqual(out["data_bits"], 4)
        self.assertEqual(out["stop_bits"], 2)
        self.assertEqual(out["parity_replace"], 48)
        self.assertIn("推定", out["ocx_confidence"])


class TestMaskPreview(unittest.TestCase):
    def test_prompt_shown(self):
        plan = vt.ocx_internal_draw_plan(
            "MaskEdBox", {"prompt_char": "_"}, 0, 0, 200, 25)
        texts = [p for p in plan if p["role"] == "prompt_text"]
        self.assertEqual(len(texts), 1)
        self.assertEqual(texts[0]["evidence"], "approx")


class TestSampleBlobs(unittest.TestCase):
    """真樣本靜態對帳（樣本缺席時 skip，不假造）。"""

    def _ctrl(self, sample, cls_part):
        path = os.path.join(BASE, "samples", sample)
        if not os.path.isfile(path):
            self.skipTest("sample absent: " + sample)
        a = vt.analyze_vb6(path)
        for form in a.forms:
            for c in form.controls:
                if cls_part in (c.class_name or ""):
                    return c
        self.fail("control not found: " + cls_part)

    def test_r13_coolbar(self):
        c = self._ctrl("r13_rizky_CoolBar.exe", "CoolBar")
        self.assertEqual(c.extra["band_count"], 7)
        self.assertEqual(c.extra["coolbar_bands"][1]["caption"],
                         "Address:")

    def test_r13_datarepeater(self):
        c = self._ctrl("r13_rizky_DataRepeater.exe", "DataRepeater")
        self.assertEqual(c.extra["caption"], "Titles")
        self.assertEqual(len(c.extra["repeater_bindings"]), 2)

    def test_r13_mmcontrol(self):
        c = self._ctrl("r13_rizky_MMControlMulti.exe", "MMControl")
        self.assertEqual(c.extra["device_type"], "waveaudio")
        self.assertFalse(c.extra["button_visible"]["Eject"])

    def test_r14_mscomm(self):
        c = self._ctrl("r14_jucko13_SerialConsole.exe", "MSComm")
        self.assertEqual(c.extra["baud_rate"], 4000000)
        self.assertEqual(c.extra["parity_replace"], 48)


if __name__ == "__main__":
    unittest.main()

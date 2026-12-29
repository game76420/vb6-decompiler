#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三輪繁中編碼修正測試：全形空格、長選單 Caption、mojibake 修復。"""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "vb6_tool.py"
if not TOOL.exists():
    TOOL = ROOT / "work" / "vb6_tool.py"
_spec = importlib.util.spec_from_file_location("vb6_tool_r3tw", TOOL)
vb = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r3tw"] = vb
_spec.loader.exec_module(vb)


class TestPrintableText(unittest.TestCase):
    def test_ideographic_space(self):
        self.assertTrue(vb._is_printable_text("前往檔案列表\u3000\u3000F3"))

    def test_control_char_rejected(self):
        self.assertFalse(vb._is_printable_text("abc\x01def"))


class TestMojibakeRepair(unittest.TestCase):
    def test_big5_mojibake(self):
        raw = "前往檔案列表\u3000\u3000F3".encode("cp950")
        mojibake = raw.decode("latin-1")
        self.assertEqual(vb._repair_latin1_mojibake(mojibake, "cp950"),
                         "前往檔案列表\u3000\u3000F3")

    def test_western_text_untouched(self):
        s = "Café résumé naïve"
        self.assertEqual(vb._repair_latin1_mojibake(s, "cp950"), s)

    def test_already_cjk_untouched(self):
        s = "繁體中文測試"
        self.assertEqual(vb._repair_latin1_mojibake(s, "cp950"), s)


class TestLongMenuCaption(unittest.TestCase):
    def test_menu_variant_13_01(self):
        cap = "K-Lite Mega Codec Pack ( 播放非 Windows Media Files 與特殊格式所需 )"
        raw = cap.encode("cp950")
        name = b"mnuDlPlus"
        data = (b"\x09" + len(name).to_bytes(2, "little") + name + b"\x00"
                + b"\x13\x01\x00\x00\x03" + len(raw).to_bytes(2, "little")
                + raw + b"\x00")
        items = vb.parse_vb_menu_stream(data)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["caption"], cap)

    def test_long_cp950_caption_extract(self):
        cap = "K-Lite Mega Codec Pack ( 播放非 Windows Media Files 與特殊格式所需 )"
        raw = cap.encode("cp950")
        self.assertGreater(len(raw), 60)
        data = b"mnuDlPlus\x00\x13\x01\x00\x00\x03" + len(raw).to_bytes(2, "little") + raw + b"\x00"
        caps = vb.extract_cp950_captions(data)
        self.assertEqual(caps.get("mnuDlPlus"), cap)


if __name__ == "__main__":
    unittest.main()

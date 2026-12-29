#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第七輪測試：body TLV 文法、關係碼建樹、選單鏈、Fn1 類別碼、
系統色、字體 CJK、UC 真座標、Picture 通用輸出。
樣本僅靜態 analyze，絕不執行；Lite 匯出僅作 ground-truth 斷言。"""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r7", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r7"] = m
spec.loader.exec_module(m)

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
_CACHE = {}


def analyze(name):
    if name not in _CACHE:
        p = SAMPLES / name
        if not p.exists():
            raise unittest.SkipTest(f"樣本不存在 {name}")
        _CACHE[name] = m.analyze_vb6(str(p))
    return _CACHE[name]


def find_ctrl(a, form_name, ctrl_name, index=-1):
    for f in a.forms:
        if f.name != form_name:
            continue
        for c in f.controls:
            if c.name == ctrl_name and c.index == index:
                return f, c
    return None, None


class TestBodyTLV(unittest.TestCase):
    def test_picturebox_forecolor_not_geometry(self):
        # ExtraButton.picLn(0) body：ForeColor 04 08000080 在幾何 tag05 前，
        # 舊掃描誤讀 08 為幾何 tag（幾何錯位根因）
        body = bytes.fromhex(
            "00" "01" "00000000" "02" "0000" "04" "08000080"
            "05" "e001" "3c00" "6603" "0f00" "12" "0000"
            "1a" "0100" "42" "00" "24" "00" "3b" "00" "ff")
        cls, entries, consumed, status = m.parse_body_tlv(body, 0, len(body))
        self.assertEqual((cls, status), (0, "ok"))
        by_name = {e["name"]: e["value"] for e in entries}
        self.assertEqual(by_name["Geometry"], (480, 60, 870, 15))
        self.assertEqual(by_name["ForeColor"], 0x80000008)
        self.assertEqual(by_name["BackColor"], 0)
        self.assertEqual(consumed, len(body) - 1)

    def test_filelistbox_fn1_body(self):
        body = bytes.fromhex(
            "12" "04" "7800" "bd06" "af14" "2007" "0b" "2e00"
            "2b" "00" "2e" "01" "2f" "01" "ff")
        cls, entries, _c, status = m.parse_body_tlv(body, 0, len(body))
        self.assertEqual((cls, status), (18, "ok"))
        by_name = {e["name"]: e["value"] for e in entries}
        self.assertEqual(by_name["Geometry"], (120, 1725, 5295, 1824))
        self.assertEqual(by_name["TabIndex"], 46)

    def test_unknown_tag_stops_gracefully(self):
        body = bytes([1, 0x7E, 0x01, 0xFF])  # Label 未知 tag
        cls, entries, consumed, status = m.parse_body_tlv(body, 0, len(body))
        self.assertEqual(status, "unknown_tag_7e")
        self.assertEqual(entries, [])

    def test_font_entry_cjk_name(self):
        name = "新細明體".encode("cp950")
        body = (bytes([0, 0x39, 0x01, 136, 0, 0])
                + struct.pack("<H", 400)
                + struct.pack("<I", 90000)
                + bytes([len(name)]) + name + b"\xff")
        cls, entries, _c, status = m.parse_body_tlv(body, 0, len(body))
        self.assertEqual(status, "ok")
        font = entries[0]["value"]
        self.assertEqual(font["charset"], 136)
        self.assertEqual(font["name_bytes"].decode("cp950"), "新細明體")
        fname, charset = m._decode_font_name(name)
        self.assertEqual((fname, charset), ("新細明體", 136))


class TestMenuChain(unittest.TestCase):
    def test_menu_body_tags(self):
        body = bytes([0x13, 0x02, 0x00, 0x03]) + struct.pack("<H", 5) \
            + b"PopUp\x00" + bytes([0x07, 0xFF, 0xFF])
        props = m._parse_menu_body(body)
        self.assertEqual(props["caption"], "PopUp")
        self.assertEqual(props["visible_raw"], 0)
        self.assertEqual(props["has_children_raw"], 0xFF)

    def test_menu_caption_fullwidth_space(self):
        raw = "前往檔案列表　　F3".encode("cp950")
        self.assertEqual(m._decode_menu_caption(raw), "前往檔案列表　　F3")

    def test_extraflv_menu_array_index_preserved(self):
        a = analyze("tw_ExtraFLV.exe")
        _f, c = find_ctrl(a, "frmList", "mnuSwithItem", 7)
        self.assertIsNotNone(c)
        self.assertEqual(c.class_name, "Menu")
        self.assertEqual(c.parent, "mnuSwith")
        menus = [x for f in a.forms for x in f.controls
                 if x.class_name == "Menu"]
        self.assertEqual(len(menus), 129)
        checked = [x for x in menus if (x.extra or {}).get("checked")]
        self.assertEqual(len(checked), 7)


class TestFn1AndGeometry(unittest.TestCase):
    def test_fn1_is_filelistbox_with_parent(self):
        a = analyze("tw_ExtraFLV.exe")
        _f, c = find_ctrl(a, "frmList", "Fn1")
        self.assertIsNotNone(c)
        self.assertEqual(c.class_name, "FileListBox")
        self.assertEqual((c.left, c.top, c.width, c.height),
                         (120, 1725, 5295, 1824))
        self.assertEqual(c.parent, "picTab1")
        self.assertEqual(c.tab_index, 46)

    def test_control_counts_match_lite(self):
        for name, total in (("b_wbloggar.exe", 474),
                            ("Sovereign_Sovereign.exe", 216),
                            ("tw_ExtraFLV.exe", 517)):
            a = analyze(name)
            n = sum(len(f.controls) for f in a.forms)
            self.assertEqual(n, total, name)

    def test_uc_true_coordinates(self):
        a = analyze("tw_ExtraFLV.exe")
        uc = next((f for f in a.forms if f.name == "ExtraTab"), None)
        self.assertIsNotNone(uc)
        self.assertEqual((uc.client_width, uc.client_height), (2655, 1890))
        src = m.generate_frm_source(uc, root_class="VB.UserControl")
        self.assertIn("Begin VB.UserControl ExtraTab", src)
        self.assertIn("ClientWidth", src)


class TestSystemColorAndOutput(unittest.TestCase):
    def test_system_color_mapping(self):
        self.assertEqual(m.vb_system_color_name(0x8000000F), "vbButtonFace")
        self.assertEqual(m.vb_color_to_hex(0x80000008), "#000000")
        self.assertEqual(m.vb_color_to_hex(0x0000FF00), "#00ff00")

    def test_picture_universal_output(self):
        a = analyze("b_wbloggar.exe")
        pics = [c for f in a.forms for c in f.controls
                if (c.extra or {}).get("picture_blob")]
        self.assertEqual(len(pics), 21)
        ole = [c for f in a.forms for c in f.controls
               if (c.extra or {}).get("ole_blob")]
        self.assertEqual(len(ole), 47)


class TestNegative(unittest.TestCase):
    def test_tlv_empty_and_garbage(self):
        self.assertEqual(m.parse_body_tlv(b"", 0, 0)[3], "empty")
        cls, entries, _c, status = m.parse_body_tlv(b"\x09\xff", 0, 2)
        self.assertEqual((cls, status), (9, "ok"))
        self.assertEqual(m.parse_menu_chain(b"\x00" * 32, 0, 32), None)
        self.assertEqual(m.find_menu_section(b"\xff\x05" + b"\x00" * 32,
                                             0, 34), None)


if __name__ == "__main__":
    unittest.main()

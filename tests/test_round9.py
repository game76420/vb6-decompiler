#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第九輪測試：GUI 根因修復（上限/escape/名長/root/codepage/
mnu/OCX 結構/Line 換算）。合成案例為主，樣本僅靜態 analyze。"""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r9", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r9"] = m
spec.loader.exec_module(m)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def analyze(name):
    p = SAMPLES / name
    if not p.exists():
        raise unittest.SkipTest(f"樣本缺失 {name}")
    return m.analyze_vb6(str(p))


class GeoEscape(unittest.TestCase):
    def test_entry_len_escape(self):
        data = bytes([5, 0x00, 0x80]) + struct.pack("<4i", -75000, 0, 100, 200)
        self.assertEqual(m._tlv_entry_len(data, 0, "geo", len(data)), 19)

    def test_decode_escape(self):
        data = bytes([5, 0x00, 0x80]) + struct.pack("<4i", -75000, 0, 100, 200)
        self.assertEqual(m._tlv_decode_value(data, 0, "geo", 19),
                         (-75000, 0, 100, 200))

    def test_decode_normal(self):
        data = bytes([5]) + struct.pack("<4h", 10, 20, 300, 400)
        self.assertEqual(m._tlv_entry_len(data, 0, "geo", len(data)), 9)
        self.assertEqual(m._tlv_decode_value(data, 0, "geo", 9),
                         (10, 20, 300, 400))


class TagTable(unittest.TestCase):
    def test_round9_tags_present(self):
        # (class, tag) -> 屬性名（診斷證據表）
        cases = {(4, 3): "BackColor", (4, 9): "Visible",
                 (4, 0x19): "Tag", (4, 0x28): "UseMaskColor",
                 (5, 9): "Enabled", (5, 0x19): "Alignment",
                 (1, 0x1E): "WordWrap", (1, 0x13): "BorderStyle",
                 (3, 3): "BackColor", (3, 0x16): "Tag",
                 (7, 3): "BackColor", (8, 0x15): "Sorted",
                 (22, 2): "BackColor", (22, 0x0F): "FillColor",
                 (24, 7): "Enabled", (0, 0x32): "Align",
                 (9, 0x0A): "Min", (10, 0x0E): "Value"}
        for key, name in cases.items():
            self.assertEqual(m.VB_TAG_TABLE[key][0], name, key)


class Codepage(unittest.TestCase):
    def test_gbk_decode(self):
        raw = "关于 黑白棋".encode("gbk")
        self.assertEqual(m._decode_ansi_bytes(raw, "gbk"), "关于 黑白棋")

    def test_cp950_decode(self):
        raw = "繁體中文測試".encode("cp950")
        self.assertEqual(m._decode_ansi_bytes(raw, "cp950"), "繁體中文測試")

    def test_vote_gbk(self):
        blobs = ["设置窗口大小".encode("gbk"), "确定取消".encode("gbk")]
        cp, _why = m._vote_form_codepage(blobs, [])
        self.assertEqual(cp, "gbk")

    def test_vote_lang_hint_wins(self):
        cp, _why = m._vote_form_codepage([], [], lang_hint="cp950")
        self.assertEqual(cp, "cp950")


class RecordHeader(unittest.TestCase):
    def _record(self, name, cls=11, body=b"\xff"):
        nb = name.encode("ascii")
        size = 4 + 1 + 2 + len(nb) + 1 + len(body)
        return (struct.pack("<I", size) + bytes([0])
                + struct.pack("<H", len(nb)) + nb + b"\x00"
                + bytes([cls]) + body)

    def test_long_name_43_accepted(self):
        data = self._record("tmrCheckContainedControlsAdditionDesignTime")
        h = m._tlv_record_header(data, 0, len(data))
        self.assertIsNotNone(h)
        self.assertEqual(len(h["name"]), 43)

    def test_unknown_first_tag_accepted(self):
        # CommandButton 首 tag 0x38（未解）entries 空仍接受
        data = self._record("cmdX", cls=4, body=b"\x38\x50\x38\xff")
        h = m._tlv_header_ok(data, 0, len(data))
        self.assertIsNotNone(h)
        self.assertIn("tlv_partial", h)


class OcxStructure(unittest.TestCase):
    def test_edwina_toolbar_statusbar(self):
        a = analyze("r9_hardcode_Edwina.exe")
        btns = panels = None
        for f in a.forms:
            for c in f.controls:
                ex = c.extra or {}
                if ex.get("buttons"):
                    btns = ex["buttons"]
                if ex.get("panels"):
                    panels = ex["panels"]
        self.assertEqual(len(btns), 21)
        self.assertEqual(btns[0]["key"], "New")
        self.assertEqual(btns[3]["style"], 3)
        self.assertEqual(len(panels), 8)
        self.assertEqual(panels[3]["tool_tip_text"], "Margin")
        self.assertEqual(panels[7]["text"], "SAV")

    def test_sstab_captions_no_child_names(self):
        a = analyze("r9_hardcode_AllAbout.exe")
        caps = None
        for f in a.forms:
            for c in f.controls:
                if (c.extra or {}).get("tab_captions"):
                    caps = c.extra["tab_captions"]
        self.assertEqual(caps, ["System", "Video", "Drives", "Version"])

    def test_compdoc_sstab_long_caption(self):
        a = analyze("r9_eduardo_CompDoc.exe")
        caps = []
        for f in a.forms:
            for c in f.controls:
                if (c.extra or {}).get("tab_captions"):
                    caps = c.extra["tab_captions"]
        self.assertEqual(len(caps), 5)
        self.assertIn("Page header for multiple pages", caps)


class RootsAndNames(unittest.TestCase):
    def test_mdi_root_and_child(self):
        a = analyze("r9_vbacc_TestMDITabs6.exe")
        by = {f.name: f for f in a.forms}
        self.assertEqual(by["mfrmMain"].root_kind, "MDIForm")
        self.assertEqual(by["mfrmMain"].caption, "MDI Tab Tester")
        self.assertEqual(by["mfrmMain"].client_width, 10050)
        self.assertTrue(by["frmTest"].mdi_child)
        self.assertEqual(by["frmTest"].client_left, 3870)

    def test_propertypage_caption(self):
        a = analyze("r9_eduardo_NewTab01.ocx")
        by = {f.name: f for f in a.forms}
        self.assertEqual(by["pagNewTabTabs"].root_kind, "PropertyPage")
        self.assertEqual(by["pagNewTabTabs"].caption, "Tabs")
        self.assertEqual(by["pagNewTabTabs"].font_name, "Tahoma")

    def test_mnu_commandbutton_not_menu(self):
        a = analyze("r9_eduardo_NewTab01.ocx")
        found = {c.name: c.class_name for f in a.forms
                 for c in f.controls if c.name in ("mnuPaste", "mnuCopy")}
        self.assertEqual(found, {"mnuPaste": "CommandButton",
                                 "mnuCopy": "CommandButton"})

    def test_short_name_hs_kept(self):
        a = analyze("r9_hardcode_TPalette.exe")
        hs = [c for f in a.forms for c in f.controls if c.name == "hs"]
        self.assertEqual(len(hs), 1)
        self.assertEqual(hs[0].class_name, "HScrollBar")

    def test_childless_uc_root_kept(self):
        a = analyze("r9_vbacc_vbalSbar6.ocx")
        self.assertEqual(len(a.forms), 1)
        self.assertEqual(a.forms[0].root_kind, "UserControl")
        self.assertEqual(len(a.forms[0].controls), 0)

    def test_uc_root_size_not_overwritten(self):
        a = analyze("r9_vbacc_vbalTbar5.ocx")
        by = {f.name: f for f in a.forms}
        self.assertEqual((by["cReBar"].client_width,
                          by["cReBar"].client_height), (4905, 525))


class LargeProject(unittest.TestCase):
    def test_photodemon_not_truncated(self):
        a = analyze("r9_photodemon_PhotoDemon.exe")
        self.assertGreaterEqual(len(a.forms), 280)
        self.assertGreaterEqual(len(a.objects), 500)
        self.assertGreater(
            sum(len(f.controls) for f in a.forms), 3000)


class LineScaleMode(unittest.TestCase):
    def test_pixel_conversion_in_frm(self):
        form = m.VBForm(name="frmX", caption="X")
        form.scale_mode = 3
        form.client_width, form.client_height = 4800, 3600
        line = m.VBControl(name="Line1", class_name="Line",
                           left=0, top=0, width=2580, height=0,
                           extra={"x1": 0, "y1": 0, "x2": 2580, "y2": 0})
        form.controls = [line]
        src = m.generate_frm_source(form)
        self.assertIn("X2              =   172", src)


class Negative(unittest.TestCase):
    def test_ocx_blob_garbage(self):
        self.assertEqual(m.parse_ocx_blob("MSComctlLib.Toolbar", b""), {})
        self.assertEqual(m.parse_ocx_blob("TabDlg.SSTab", b"LBxx"), {})

    def test_decode_empty(self):
        self.assertEqual(m._decode_ansi_bytes(b"", "gbk"), "")


class PreviewFontBranch(unittest.TestCase):
    def test_default_branch_uses_ctrl_font(self):
        # ProgID 類別/無 Caption 按鈕的名稱文字須用 _ctrl_font
        # （繼承表單字體），不得寫死微軟正黑體 8/7。
        src = TOOL.read_text(encoding="utf-8")
        self.assertNotIn('text=str(c.name)[:24],\n                    fill=fg, font=("微軟正黑體"', src)
        self.assertIn("font=_ctrl_font(c, 8, form, by_name, by_key)", src)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十輪測試：容器裁切、多行 TextBox、Data/未知 tag、幻影控件、
root 命名、mnemonic/password 呈現。合成案例為主，樣本僅靜態 analyze；
樣本缺失時 skip（打包後無樣本亦可跑合成測試）。"""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r10", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r10"] = m
spec.loader.exec_module(m)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def analyze(name):
    p = SAMPLES / name
    if not p.exists():
        raise unittest.SkipTest(f"樣本缺失 {name}")
    return m.analyze_vb6(str(p))


class FakeCanvas:
    def __init__(self):
        self.items = []
        self._photos = []

    def _add(self, kind, coords, kw):
        self.items.append({"kind": kind, "coords": tuple(coords),
                           "kwargs": dict(kw),
                           "tags": tuple(kw.get("tags") or ())})
        return len(self.items)

    def create_rectangle(self, *coords, **kw):
        return self._add("rectangle", coords, kw)

    def create_oval(self, *coords, **kw):
        return self._add("oval", coords, kw)

    def create_arc(self, *coords, **kw):
        return self._add("arc", coords, kw)

    def create_line(self, *coords, **kw):
        return self._add("line", coords, kw)

    def create_polygon(self, *coords, **kw):
        return self._add("polygon", coords, kw)

    def create_text(self, x, y, **kw):
        return self._add("text", (x, y), kw)

    def create_image(self, x, y, **kw):
        return self._add("image", (x, y), kw)


def ctrl(name, cls, left=0, top=0, width=1500, height=300,
         parent="", caption="", extra=None):
    return m.VBControl(name=name, class_name=cls, caption=caption,
                       left=left, top=top, width=width, height=height,
                       parent=parent, extra=extra or {})


class ClipProxy(unittest.TestCase):
    def _form(self):
        frame = ctrl("Frame1", "Frame", 0, 0, 1500, 1500)
        child = ctrl("Label1", "Label", 1200, 1200, 1500, 300,
                     parent="Frame1", caption="溢出")
        hidden = ctrl("Label2", "Label", -75000, 0, 1500, 300,
                      parent="Frame1", caption="隱藏頁")
        form = m.VBForm(name="Form1", client_width=6000,
                        client_height=4500,
                        controls=[frame, child, hidden])
        return form, frame, child, hidden

    def test_partial_overflow_clipped(self):
        form, _f, child, _h = self._form()
        raw = FakeCanvas()
        proxy = m.ClipCanvasProxy(raw, mode="designer")
        proxy.set_form_context(form, 0, 0, 15.0)
        proxy.create_rectangle(80, 80, 180, 100,
                               tags=("ctrl", str(id(child))))
        self.assertEqual(raw.items[-1]["coords"], (80, 80, 100, 100))
        self.assertIn("clipped", raw.items[-1]["tags"])

    def test_fully_outside_designer_grey_and_marker(self):
        form, _f, _c, hidden = self._form()
        raw = FakeCanvas()
        proxy = m.ClipCanvasProxy(raw, mode="designer")
        proxy.set_form_context(form, 0, 0, 15.0)
        proxy.create_rectangle(-5000, 0, -4900, 20,
                               tags=("ctrl", str(id(hidden))))
        proxy.finish()
        self.assertTrue(any("clip_marker" in it["tags"]
                            for it in raw.items))

    def test_fully_outside_runtime_dropped(self):
        form, _f, _c, hidden = self._form()
        raw = FakeCanvas()
        proxy = m.ClipCanvasProxy(raw, mode="runtime")
        proxy.set_form_context(form, 0, 0, 15.0)
        proxy.create_rectangle(-5000, 0, -4900, 20,
                               tags=("ctrl", str(id(hidden))))
        self.assertEqual(raw.items, [])

    def test_nested_clip_intersection(self):
        outer = ctrl("Frame1", "Frame", 0, 0, 3000, 3000)
        inner = ctrl("Frame2", "Frame", 1500, 0, 3000, 3000,
                     parent="Frame1")
        child = ctrl("Label1", "Label", 1200, 0, 1500, 300,
                     parent="Frame2")
        form = m.VBForm(name="Form1", controls=[outer, inner, child])
        by_name = {c.name: c for c in form.controls}
        by_key = {(c.name, c.index): c for c in form.controls}
        clip, own = m.ancestor_clip_twips(child, by_name, by_key)
        self.assertEqual(clip, (1500, 0, 3000, 3000))
        self.assertEqual(own, (2700, 0, 4200, 300))

    def test_geometry_helpers(self):
        self.assertEqual(m.rect_intersect((0, 0, 10, 10),
                                          (5, 5, 20, 20)),
                         (5, 5, 10, 10))
        self.assertIsNone(m.rect_intersect((0, 0, 1, 1),
                                           (5, 5, 6, 6)))
        seg = m.clip_segment((-10, 5), (10, 5), (0, 0, 10, 10))
        self.assertEqual(seg, ((0.0, 5.0), (10.0, 5.0)))
        poly = m.clip_polygon([(0, 0), (20, 0), (20, 20), (0, 20)],
                              (0, 0, 10, 10))
        self.assertTrue(all(0 <= x <= 10 and 0 <= y <= 10
                            for x, y in poly))


class EditPreview(unittest.TestCase):
    def _draw(self, extra, label="", w=200, h=60):
        raw = FakeCanvas()
        form = m.VBForm(name="Form1", controls=[])
        c = ctrl("Text1", "TextBox", width=w * 15, height=h * 15,
                 extra=extra)
        drawn = m.draw_edit_preview(
            raw, 0, 0, w, h, c, form, label, "#ffffff", "#000000",
            ("ctrl", str(id(c))),
            lambda _c, _s, _f: ("MS Sans Serif", 8))
        texts = [it["kwargs"].get("text") for it in raw.items
                 if it["kind"] == "text"]
        return drawn, texts, raw

    def test_multiline_draws_fitting_lines(self):
        extra = {"text": "一\n二\n三\n四\n五", "multiline": True,
                 "scroll_bars": 2}
        drawn, texts, _raw = self._draw(extra, h=40)
        self.assertGreaterEqual(len(drawn), 2)
        self.assertLess(len(drawn), 5)
        self.assertEqual(texts, drawn)

    def test_both_scrollbars(self):
        extra = {"text": "甲\n乙", "multiline": True,
                 "scroll_bars": 3}
        _d, _t, raw = self._draw(extra)
        rects = [it for it in raw.items if it["kind"] == "rectangle"]
        self.assertGreaterEqual(len(rects), 5)

    def test_single_line_password_mask(self):
        extra = {"text": "PASSWORD", "password_char": "*"}
        drawn, texts, _raw = self._draw(extra)
        self.assertEqual(drawn, ["********"])
        self.assertEqual(texts, ["********"])

    def test_caption_state_password_and_multiline(self):
        c = ctrl("Text1", "TextBox", height=600,
                 extra={"password_char": "*"})
        self.assertEqual(
            m.caption_state("PASSWORD", ["********"], c)[0],
            "correct")
        c2 = ctrl("Text2", "TextBox", height=450,
                  extra={"multiline": True, "scroll_bars": 2})
        state = m.caption_state("一\n二\n三\n四", ["一", "二"], c2)
        self.assertEqual(state[0], "approx")


class TagTables(unittest.TestCase):
    def test_data_class_byte_37(self):
        self.assertEqual(m.VB_BODY_CLASS[37], "Data")
        # OLE 38 為相鄰推定、無實例（報告明標）
        self.assertEqual(m.VB_BODY_CLASS[38], "OLE")

    def test_caption_garbage_whitespace_kept(self):
        self.assertTrue(m._caption_garbage("ÿÿ"))
        self.assertFalse(m._caption_garbage("   "))
        self.assertFalse(m._caption_garbage("© 2023"))

    def test_data_tags(self):
        cases = {0x12: "Connect", 0x13: "DatabaseName",
                 0x18: "RecordSource", 0x19: "Caption",
                 0x25: "RecordsetType", 0x2C: "DefaultType"}
        for tag, name in cases.items():
            self.assertEqual(m.VB_TAG_TABLE[(37, tag)][0], name)

    def test_round10_unknown_tags(self):
        cases = {(7, 4): "ForeColor", (8, 2): "BackColor",
                 (3, 0x1B): "Font", (4, 0x27): "MaskColor",
                 (4, 0x1F): "Appearance", (0, 0x1F): "FillColor",
                 (22, 0x0B): "Shape", (18, 0x0D): "Pattern",
                 (255, 0x44): "Bindings", (2, 0x38): "DataFormat"}
        for key, name in cases.items():
            self.assertEqual(m.VB_TAG_TABLE[key][0], name, key)

    def test_itemdata_multichar(self):
        items = [str(i).encode() for i in range(1, 35)]
        body = bytes([0x38]) + struct.pack("<HH", len(items), 0)
        for it in items:
            body += struct.pack("<H", len(it)) + it
        self.assertEqual(
            m._tlv_entry_len(body, 0, "itemdata", len(body)),
            len(body))

    def test_bindings_decode(self):
        name = b"Adodc1"
        body = (bytes([0x44]) + struct.pack("<IIH", 0, 42, len(name))
                + name + b"\x00" + b"\x00" * 6)
        ln = m._tlv_entry_len(body, 0, "bindings", len(body))
        self.assertEqual(ln, len(body))
        self.assertEqual(m._tlv_decode_value(body, 0, "bindings", ln),
                         name)

    def test_dataformat_rest_stops_at_record_end(self):
        body = bytes([0x38, 0x50, 0x38, 1, 2, 3, 0xFF])
        self.assertEqual(m._tlv_entry_len(body, 0, "rest", len(body)),
                         len(body) - 1)


class SampleRegression(unittest.TestCase):
    def test_hotel_form2_complete(self):
        a = analyze("r10_rizky_HotelMgmt.exe")
        by = {f.name: f for f in a.forms}
        self.assertEqual(len(by["Form2"].controls), 132)
        self.assertEqual(sum(len(f.controls) for f in a.forms), 279)
        data = [c for f in a.forms for c in f.controls
                if c.class_name == "Data"]
        self.assertEqual(len(data), 15)

    def test_hotel_sstab_tabs(self):
        a = analyze("r10_rizky_HotelMgmt.exe")
        ss = [c for f in a.forms for c in f.controls
              if "SSTab" in c.class_name]
        self.assertEqual(len(ss), 1)
        ex = ss[0].extra or {}
        self.assertEqual(ex.get("tab_captions"),
                         ["MAIN", "CHECK IN", "RESERVATION",
                          "CHECK OUT"])
        self.assertEqual(ex.get("curr_tab"), 0)
        self.assertEqual(len(ex.get("tab_controls") or []), 4)

    def test_libapps_root_and_no_phantom(self):
        a = analyze("r10_febritecno_LibApps.exe")
        names = [f.name for f in a.forms]
        self.assertIn("Form5", names)
        self.assertEqual(names.count("Form13"), 1)
        # 第十二輪 B：designer items 已還原（5 DR sections 攤平
        # 72 items），一般表單控件仍 139，合計 211
        self.assertEqual(sum(len(f.controls) for f in a.forms
                             if not m.is_designer_root(f)), 139)
        self.assertEqual(sum(len(f.controls) for f in a.forms
                             if m.is_designer_root(f)), 72)
        self.assertEqual(sum(len(f.controls) for f in a.forms), 211)

    def test_pharmacy_case_and_no_phantom(self):
        a = analyze("r10_zeroslasher_Pharmacy.exe")
        self.assertIn("USERFEAT", [f.name for f in a.forms])
        self.assertEqual(sum(len(f.controls) for f in a.forms), 267)

    def test_penjualan_dtgrid_and_adodc_caption(self):
        a = analyze("r10_novri3h_Penjualan.exe")
        self.assertEqual(sum(len(f.controls) for f in a.forms), 126)
        caps = {(f.name, c.name): c.caption
                for f in a.forms for c in f.controls}
        self.assertEqual(caps[("Penjualan", "DTGrid")], "")
        self.assertEqual(caps[("Penjualan", "Adodc1")], "Transaksi")
        self.assertEqual(caps[("Rincian", "Adodc1")], "Adodc1")


class Negative(unittest.TestCase):
    def test_ocx_blob_garbage(self):
        self.assertEqual(m.parse_ocx_blob("MSAdodcLib.Adodc", b""), {})
        self.assertEqual(m.parse_ocx_blob("MSDataGridLib.DataGrid",
                                          b"LBxx"), {})

    def test_clip_garbage(self):
        self.assertIsNone(m.clip_segment((0, 0), (1, 1),
                                         (5, 5, 6, 6)))
        self.assertEqual(m.caption_state("", [], ctrl("x", "Label")),
                         None)


class PreviewSourceGuards(unittest.TestCase):
    def test_mnemonic_iconbox_fit_lightweight_present(self):
        src = TOOL.read_text(encoding="utf-8")
        self.assertIn("underline=_mn_idx", src)
        self.assertIn("真尺寸（Data Height", src)
        self.assertIn("大表單自動縮放 fit", src)
        self.assertIn("輕量控件（Label/Image/Shape/Line）", src)
        self.assertIn("圖形按鈕 Picture＋Caption 並存", src)


if __name__ == "__main__":
    unittest.main()

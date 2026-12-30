# -*- coding: utf-8 -*-
"""第十三輪 A 線測試：SSTab 切頁、TabStrip mask/flags、
DBGrid 名表。整合者搬入 tests/ 後以主程式模組執行；
本檔在 reports/round13_a/ 時載入同目錄副本 vb6_tool.py。
樣本只靜態分析，不執行、不載入。"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE) if os.path.basename(HERE)=="tests" else os.path.dirname(os.path.dirname(HERE))
# tests/ 位置：BASE/tests/test_round13_a.py -> 模組在 work/
# reports/round13_a/ 位置：同目錄副本優先
for _p in (HERE, os.path.join(BASE, "work")):
    if os.path.isfile(os.path.join(_p, "vb6_tool.py")):
        sys.path.insert(0, _p)
        break
import vb6_tool as vt  # noqa: E402


class _Ctrl:
    def __init__(self, name, index=-1, cls="Label", parent=None,
                 left=0, extra=None):
        self.name = name
        self.index = index
        self.class_name = cls
        self.parent = parent
        self.left = left
        self.top = 0
        self.width = 1000
        self.height = 300
        self.extra = extra or {}


def _sstab_form():
    sstab = _Ctrl("SSTab1", cls="TabDlg.SSTab", left=120, extra={
        "curr_tab": 0,
        "tab_controls": [["Label1"], ["lbl(0)", "Frame1"]]})
    lab1 = _Ctrl("Label1", parent="SSTab1", left=240)
    lbl0 = _Ctrl("lbl", index=0, parent="SSTab1", left=-74880)
    frame = _Ctrl("Frame1", cls="Frame", parent="SSTab1",
                  left=-72240)
    inner = _Ctrl("Text1", cls="TextBox", parent="Frame1",
                  left=120)

    class _Form:
        controls = [sstab, lab1, lbl0, frame, inner]
    return _Form, sstab, lab1, lbl0, frame, inner


class TestSSTabSwitch(unittest.TestCase):
    def test_hidden_offset_constant(self):
        self.assertEqual(vt.SSTAB_HIDDEN_OFFSET, 75000)

    def test_effective_left_curr_state_unchanged(self):
        form, sstab, lab1, lbl0, frame, inner = _sstab_form()
        by_name = {c.name: c for c in form.controls}
        by_key = {(c.name, c.index): c for c in form.controls}
        self.assertEqual(
            vt.sstab_effective_left(lbl0, by_name, by_key, {}),
            -74880)
        self.assertEqual(
            vt.sstab_effective_left(lab1, by_name, by_key, {}), 240)

    def test_effective_left_switched_page(self):
        form, sstab, lab1, lbl0, frame, inner = _sstab_form()
        by_name = {c.name: c for c in form.controls}
        by_key = {(c.name, c.index): c for c in form.controls}
        ov = {str(id(sstab)): 1}
        # 隱藏頁還原：-74880 + 75000 = 120
        self.assertEqual(
            vt.sstab_effective_left(lbl0, by_name, by_key, ov), 120)
        self.assertEqual(
            vt.sstab_effective_left(frame, by_name, by_key, ov),
            2760)
        # 原當前頁隱藏：240 - 75000
        self.assertEqual(
            vt.sstab_effective_left(lab1, by_name, by_key, ov),
            240 - 75000)
        # 非直接子控件不移位（祖先移位由 abs 累加處理）
        self.assertEqual(
            vt.sstab_effective_left(inner, by_name, by_key, ov), 120)

    def test_hidden_ids_follow_state(self):
        form, sstab, lab1, lbl0, frame, inner = _sstab_form()
        self.assertEqual(vt.sstab_hidden_ids(form, {}),
                         {id(lbl0), id(frame)})
        ov = {str(id(sstab)): 1}
        self.assertEqual(vt.sstab_hidden_ids(form, ov), {id(lab1)})

    def test_state_page_clamps_and_defaults(self):
        _form, sstab, *_ = _sstab_form()
        self.assertEqual(vt.sstab_state_page(sstab, {}), 0)
        self.assertEqual(
            vt.sstab_state_page(sstab, {str(id(sstab)): 99}), 1)
        plain = _Ctrl("X", cls="SSTab")
        self.assertIsNone(vt.sstab_state_page(plain, {}))

    def test_ancestor_clip_uses_effective_left(self):
        form, sstab, lab1, lbl0, frame, inner = _sstab_form()
        sstab.width, sstab.height = 9000, 6000
        frame.width, frame.height = 6000, 4000
        by_name = {c.name: c for c in form.controls}
        by_key = {(c.name, c.index): c for c in form.controls}
        ov = {str(id(sstab)): 1}
        clip, own = vt.ancestor_clip_twips(
            inner, by_name, by_key, sstab_pages=ov)
        # 整合 D 語意：SSTab 子控件表單相對不加 SSTab Left，
        # inner abs = 2760(Frame 有效) + 120 = 2880
        self.assertEqual(own[0], 2880)
        self.assertIsNotNone(clip)


def _len_utf16(s):
    return struct.pack("<I", len(s)) + s.encode("utf-16-le")


def _tabstrip_blob(flags, tabs, header44=0):
    b = bytearray(96)
    struct.pack_into("<i", b, 36, flags)
    struct.pack_into("<i", b, 44, header44)
    struct.pack_into("<i", b, 48, 1000)
    # 第二十一輪定案：+88 NumTabs（6 實例 GT 全等），
    # 合成 blob 須寫入真值，否則 tabs 依 +88 為 0
    struct.pack_into("<i", b, 88, len(tabs))
    for mask, caption, key, tooltip in tabs:
        b += struct.pack("<I", mask)
        b += _len_utf16(caption) + _len_utf16(key)
        if tooltip is not None:
            b += _len_utf16(tooltip)
        b += b"\x00\x00\x00\x00"
    return bytes(b)


class TestTabStrip(unittest.TestCase):
    def test_mask03_caption_key(self):
        blob = _tabstrip_blob(3, [(3, "基本资料", "BaseInfo", None),
                                  (3, "详细资料", "Info", None)],
                              header44=4)
        out = vt._r11_parse_tabstrip_v2(blob)
        self.assertEqual(out["tab_captions"], ["基本资料", "详细资料"])
        self.assertTrue(out["multirow_candidate"])
        self.assertTrue(out["hot_tracking_candidate"])

    def test_mask0b_tooltip(self):
        blob = _tabstrip_blob(
            3, [(0x0B, "General", "General", "Who & When")])
        out = vt._r11_parse_tabstrip_v2(blob)
        self.assertEqual(out["tabs"], 1)
        self.assertEqual(out["tab_items"][0]["tooltip"], "Who & When")

    def test_multirow_false_flags2(self):
        blob = _tabstrip_blob(
            2, [(0x0B, "Display", "Display", "tip")])
        out = vt._r11_parse_tabstrip_v2(blob)
        self.assertFalse(out["multirow_candidate"])
        self.assertFalse(out["hot_tracking_candidate"])

    def test_no_tabs_still_flags(self):
        blob = _tabstrip_blob(3, [])
        out = vt._r11_parse_tabstrip_v2(blob)
        self.assertEqual(out["tabs"], 0)
        self.assertTrue(out["multirow_candidate"])


def _name_record(dispid, name):
    raw = name.encode("ascii") + b"\x00"
    return struct.pack("<ii", dispid, len(raw)) + raw


class TestDBGridNameTables(unittest.TestCase):
    def _blob(self):
        payload = b"\xfe\xff\x00\x00" + b"\x00" * 64
        for obj, props in (
                ("Column0", [(5, "Caption"), (8, "DataField"),
                             (9, "DefaultValue"),
                             (17, "NumberFormat")]),
                ("Split0", [(5, "AllowFocus"), (1, "Locked"),
                            (31, "MarqueeStyle"), (17, "ScrollBars")]),
                ("DBGrid1", [(-501, "BackColor"), (-512, "Font"),
                             (2003, "_ExtentX"), (2007, "_Version")])):
            payload += _name_record(0, obj)
            for dispid, name in props:
                payload += _name_record(dispid, name)
            payload += b"\x00" * 8
        return b"LB" + struct.pack("<H", 13) + b"\x00" * 4 + payload

    def test_name_tables(self):
        out = vt.parse_dbgrid_blob(self._blob())
        self.assertEqual(out["dbgrid_columns"], ["Column0"])
        self.assertEqual(out["dbgrid_splits"], ["Split0"])
        self.assertEqual(out["column_count"], 1)
        objs = {t["object"]: t for t in out["dbgrid_objects"]}
        self.assertEqual(
            [(p["dispid"], p["name"])
             for p in objs["Column0"]["properties"]],
            [(5, "Caption"), (8, "DataField"),
             (9, "DefaultValue"), (17, "NumberFormat")])

    def test_short_chain_rejected(self):
        blob = b"LB" + struct.pack("<H", 13) + b"\x00" * 4 + \
            b"\xfe\xff\x00\x00" + _name_record(0, "Column0") + \
            _name_record(5, "Caption")
        out = vt.parse_dbgrid_blob(blob)
        self.assertNotIn("dbgrid_objects", out)

    @unittest.skipUnless(
        os.path.isfile(os.path.join(
            BASE, "samples", "r12_rizky_DBList.exe")),
        "無 DBList 樣本")
    def test_real_sample_columns(self):
        a = vt.analyze_vb6(os.path.join(
            BASE, "samples", "r12_rizky_DBList.exe"))
        grids = [c for f in a.forms for c in f.controls
                 if (c.class_name or "").endswith("DBGrid")]
        self.assertEqual(len(grids), 1)
        ex = grids[0].extra
        self.assertEqual(ex["dbgrid_columns"],
                         ["Column0", "Column1"])
        self.assertEqual(ex["dbgrid_splits"], ["Split0"])


if __name__ == "__main__":
    unittest.main()

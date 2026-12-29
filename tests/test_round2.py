#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第二輪回歸測試：控件陣列 header / FF02 選單記錄 / 大 bag /
refine 合併 / 效能快取等價性。純標準庫、合成 bytes，
絕不執行任何 exe/dll。"""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
if not TOOL.exists():  # 開發 scratch 佈局
    TOOL = Path(__file__).resolve().parent / "vb6_tool_r2.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r2", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r2"] = m
spec.loader.exec_module(m)


def _name_field(name: str) -> bytes:
    raw = name.encode("ascii")
    return struct.pack("<H", len(raw)) + raw + b"\x00"


def _ctrl_record(name, ctrl_index=1, array_index=None, body=b"\x04\x64\x00\x64\x00\xc8\x00\x64\x00",
                 op=b"\xff\x03"):
    """FF03 | size | ctrl_index | [array_index WORD] | name | body。
    size 自 size 欄位起算（含 size/index/name/body）。"""
    head = struct.pack("<I", 0) + bytes([ctrl_index])
    if array_index is not None:
        head += struct.pack("<H", array_index)
    payload = head[4:] + _name_field(name) + body
    size = 4 + len(payload)
    if array_index is not None:
        size |= 0x80000000
    return op + struct.pack("<I", size) + payload


def _bag(records, form_name="frmTest"):
    return (struct.pack("<I", 0) + _name_field(form_name)
            + b"".join(records) + b"\xff\x04")


def _pe_with_bag(bag: bytes):
    data = bag + b"\x00" * 64
    return m.PEInfo(data=data, image_base=0x400000, entry_rva=0x1000,
                    sections=[], imports=[]), 0, len(bag)


class TestControlArrayHeader(unittest.TestCase):
    def test_array_index_preserved_and_following_controls_parsed(self):
        # 陣列集群後接一般控件：舊版 steps 配額會把後半截丟掉
        recs = [_ctrl_record("lblItem", 9, array_index=i) for i in (6, 3, 1, 0)]
        recs.append(_ctrl_record("cmdOK", 2))
        bag = _bag(recs)
        pe, lo, hi = _pe_with_bag(bag)
        form, _ = m.parse_form_property_bag(pe, lo, hi, "frmTest")
        got = [(c.name, c.index) for c in form.controls]
        self.assertEqual(got, [("lblItem", 6), ("lblItem", 3),
                               ("lblItem", 1), ("lblItem", 0),
                               ("cmdOK", -1)])

    def test_ff02_menu_separator_kept(self):
        recs = [
            _ctrl_record("mnuFile", 1, body=b"\x13\x03\x05\x00&File\x00"),
            _ctrl_record("blank7", 7, body=b"\x13\x03\x01\x00-\x00", op=b"\xff\x02"),
            _ctrl_record("mnuExit", 2, body=b"\x13\x03\x05\x00&Exit\x00"),
        ]
        bag = _bag(recs)
        pe, lo, hi = _pe_with_bag(bag)
        form, _ = m.parse_form_property_bag(pe, lo, hi, "frmTest")
        names = [c.name for c in form.controls]
        self.assertIn("blank7", names)
        blank = [c for c in form.controls if c.name == "blank7"][0]
        self.assertEqual(blank.class_name, "Menu")

    def test_large_block_over_128k_not_rejected(self):
        big_body = b"\x00" * 0x21000
        recs = [
            _ctrl_record("picHelp", 1, body=big_body),
            _ctrl_record("lblAfter", 2),
        ]
        bag = _bag(recs)
        pe, lo, hi = _pe_with_bag(bag)
        form, _ = m.parse_form_property_bag(pe, lo, hi, "frmTest")
        self.assertEqual([c.name for c in form.controls],
                         ["picHelp", "lblAfter"])


class TestGuiTableLargeBag(unittest.TestCase):
    def test_data_size_not_truncated(self):
        # GUI table 一筆，data_size=591529（Sovereign helpForm 量級）
        data = bytearray(0x3000 + 591529)
        # section: VA 0x1000 -> raw 0x400，GUI table 放 raw 0x400
        gui_off = 0x400
        struct.pack_into("<I", data, gui_off, 0x50)
        struct.pack_into("<I", data, gui_off + 0x24, 0)       # object_id
        struct.pack_into("<I", data, gui_off + 0x40, 591529)  # data_size
        struct.pack_into("<I", data, gui_off + 0x48, 0x400000 + 0x2000)
        pe = m.PEInfo(
            data=bytes(data), image_base=0x400000, entry_rva=0x1000,
            sections=[m.Section(".data", 0x1000, len(data), 0x400,
                                len(data) - 0x400)],
            imports=[])
        hdr = m.VBHeader(
            signature="VB5!", runtime_build=0, language_dll="",
            backup_language_dll="", runtime_revision=0, language_id=0,
            backup_language_id=0, sub_main_va=0, project_info_va=0,
            mdl_int_ctls=0, mdl_int_ctls2=0, thread_flags=0,
            thread_count=0, form_count=1, external_count=0,
            thunk_count=0, gui_table_va=0x400000 + 0x1000,
            external_table_va=0, com_reg_data_va=0,
            project_description="", project_exe_name="",
            project_help_file="", project_name="", file_offset=0)
        entries = m.parse_gui_table(pe, hdr)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].bag_end - entries[0].bag_offset,
                         591529 - 0x5E)


class TestRefineMerge(unittest.TestCase):
    def test_refine_does_not_replace_menu_form_or_duplicate(self):
        recs = [
            _ctrl_record("mnuFile", 1, body=b"\x13\x03\x05\x00&File\x00"),
            _ctrl_record("blank2", 7, body=b"\x13\x03\x01\x00-\x00", op=b"\xff\x02"),
            _ctrl_record("imgLogo", 3),
        ]
        bag = _bag(recs)
        pe, lo, hi = _pe_with_bag(bag)
        form, _ = m.parse_form_property_bag(pe, lo, hi, "frmTest")
        before = [(c.name, c.index) for c in form.controls]
        m.refine_form_controls_structured(pe, form, ["frmTest"])
        after = [(c.name, c.index) for c in form.controls]
        self.assertEqual(before, after)  # 不覆寫、不重複灌入


class TestPerfCaches(unittest.TestCase):
    def test_extract_strings_cache_returns_copy(self):
        blob = b"HelloWorld\0" + "中文測試字串".encode("utf-16le")
        a = m.extract_strings(blob)
        a.append((999, "pollution"))
        b = m.extract_strings(blob)
        self.assertNotIn((999, "pollution"), b)

    def test_vtable_slot_map_cache_and_invalidation(self):
        obj = m.VBObject(index=0, name="CThing", method_count=2,
                         method_names=["Move", "Caption_2"],
                         object_info_va=0, object_type_hint="Class",
                         proc_code_vas=[], file_offset=0)
        sm1 = m.build_vtable_slot_map(obj, 0x1C)
        sm1[0x1C] = "pollution"
        sm2 = m.build_vtable_slot_map(obj, 0x1C)
        self.assertEqual(sm2[0x1C], "Move")
        self.assertEqual(sm2[0x20], "Set Caption")
        obj.method_names = ["Draw"]
        sm3 = m.build_vtable_slot_map(obj, 0x1C)
        self.assertEqual(sm3, {0x1C: "Draw"})


class TestSignedGeometryAndSuffix(unittest.TestCase):
    def test_negative_top_geometry(self):
        # tag 03 + L=1215 T=-15 W=930 H=1140（Sovereign fra*Button 實測）
        body = b"\x03" + struct.pack("<hhhh", 1215, -15, 930, 1140)
        recs = [_ctrl_record("fraThing", 1, body=body)]
        bag = _bag(recs)
        pe, lo, hi = _pe_with_bag(bag)
        form, _ = m.parse_form_property_bag(pe, lo, hi, "frmTest")
        c = [x for x in form.controls if x.name == "fraThing"][0]
        self.assertEqual((c.left, c.top, c.width, c.height),
                         (1215, -15, 930, 1140))

    def test_suffix_class_guess(self):
        self.assertEqual(m._guess_class_from_name("rotationTimer"), "Timer")
        self.assertEqual(m._guess_class_from_name("licencePicture"),
                         "PictureBox")
        # 前綴優先：fraConfigButton 是 Frame 不是 CommandButton
        self.assertEqual(m._guess_class_from_name("fraConfigButton"), "Frame")

    def test_i16(self):
        self.assertEqual(m.i16(b"\xf1\xff", 0), -15)
        self.assertEqual(m.i16(b"\xc4\xff", 0), -60)


if __name__ == "__main__":
    unittest.main(verbosity=2)

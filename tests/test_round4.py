#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第四輪測試：字串引用 / HEX 編輯 / MAP·IDA·HIEW 匯出 /
同步檢視位址換算 / 改名持久化 / 單檔匯出。
合成資料為主；樣本僅靜態 analyze，絕不執行。"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r4", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r4"] = m
spec.loader.exec_module(m)

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def make_pe(data=b"\x00" * 0x2000):
    pe = m.PEInfo(data=data, image_base=0x400000, entry_rva=0x1000,
                  sections=[m.Section(".text", 0x1000, 0x1000, 0x400, 0x1000),
                            m.Section(".rdata", 0x2000, 0x1000, 0x1400, 0x1000)],
                  imports=[("KERNEL32.DLL", ["CreateFileA"])],
                  iat_map={0x402000: ("KERNEL32.DLL", "CreateFileA")})
    return pe


def make_analysis():
    a = m.VBAnalysis(path="C:/demo/Demo.exe", pe=make_pe())
    a.project_name = "Demo"
    form = m.VBForm(name="frmMain", caption="主表單")
    form.controls = [m.VBControl(name="cmdGo", class_name="VB.CommandButton",
                                 caption="開始")]
    form.bag_offset, form.bag_end = 0x800, 0x900
    a.forms = [form]
    a.objects = [
        m.VBObject(0, "frmMain", 2, ["cmdGo_Click", "Form_Load"],
                   0x402100, "Form", [0x401000, 0x401100], 0x500),
        m.VBObject(1, "modUtil", 2, ["Helper", "Helper"],
                   0x402200, "Module", [0x401200, 0x401300], 0x600),
    ]
    a.strings = [(0x1500, "Hello World"), (0x1520, "其他字串")]
    a.api_imports = [("KERNEL32.DLL", "CreateFileA")]
    return a


class TestHexEditorCore(unittest.TestCase):
    def test_patch_undo_redo_changes(self):
        ed = m.HexEditorCore(b"Hello World\x00rest", original_path="/tmp/orig.exe")
        ed.patch(0, b"J")
        self.assertEqual(bytes(ed.data[:5]), b"Jello")
        ch = ed.changes()
        self.assertEqual(len(ch), 1)
        self.assertEqual(ch[0]["offset"], 0)
        self.assertEqual(ch[0]["old_hex"], "48")
        self.assertEqual(ch[0]["new_hex"], "4A")
        self.assertTrue(ed.undo())
        self.assertEqual(bytes(ed.data[:5]), b"Hello")
        self.assertEqual(ed.changes(), [])
        self.assertTrue(ed.redo())
        self.assertEqual(bytes(ed.data[:5]), b"Jello")

    def test_patch_out_of_range(self):
        ed = m.HexEditorCore(b"abc")
        with self.assertRaises((ValueError, IndexError)):
            ed.patch(2, b"XYZ")
        with self.assertRaises((ValueError, IndexError)):
            ed.patch(-1, b"X")

    def test_save_as_refuses_original_and_preserves_hash(self):
        with tempfile.TemporaryDirectory() as td:
            orig = Path(td) / "orig.exe"
            orig.write_bytes(b"Hello World\x00")
            before = hashlib.sha256(orig.read_bytes()).hexdigest()
            ed = m.HexEditorCore(orig.read_bytes(), original_path=str(orig))
            ed.patch(6, b"VB6  ")
            with self.assertRaises((ValueError, PermissionError)):
                ed.save_as(str(orig))
            out = Path(td) / "patched.exe"
            ed.save_as(str(out))
            self.assertEqual(out.read_bytes(), b"Hello VB6  \x00")
            self.assertEqual(hashlib.sha256(orig.read_bytes()).hexdigest(), before)

    def test_search_hex_and_text(self):
        ed = m.HexEditorCore(b"\x4d\x5aHello\x00Hello")
        self.assertEqual(ed.search("4D 5A"), [0])
        self.assertEqual(ed.search("Hello"), [2, 8])

    def test_region_warning(self):
        a = make_analysis()
        ed = m.HexEditorCore(a.pe.data, analysis=a)
        self.assertEqual(ed.region_at(0x400)["section"], ".text")
        self.assertIn("表單", ed.region_label(0x850))

    def test_parse_patch_spec(self):
        off, raw = m.parse_hex_patch_spec("0x10:4D5A")
        self.assertEqual((off, raw), (0x10, b"MZ"))
        off, raw = m.parse_hex_patch_spec("16:90")
        self.assertEqual((off, raw), (16, b"\x90"))
        with self.assertRaises(ValueError):
            m.parse_hex_patch_spec("bad")


class TestSymbolsExport(unittest.TestCase):
    def test_sanitize_and_dedupe(self):
        used = set()
        self.assertEqual(m.sanitize_symbol_name("frmMain.cmdGo_Click", used),
                         "frmMain_cmdGo_Click")
        self.assertEqual(m.sanitize_symbol_name("frmMain.cmdGo_Click", used),
                         "frmMain_cmdGo_Click_2")
        self.assertTrue(m.sanitize_symbol_name("123 abc", set()).startswith("_"))
        self.assertTrue(m.sanitize_symbol_name("主表單", set()))

    def test_collect_symbols_counts(self):
        a = make_analysis()
        syms = m.collect_symbols(a)
        kinds = {}
        for s in syms:
            kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
        self.assertEqual(kinds.get("procedure"), 4)
        self.assertGreaterEqual(kinds.get("object", 0), 2)
        self.assertGreaterEqual(kinds.get("form", 0), 1)
        self.assertGreaterEqual(kinds.get("string", 0), 2)
        self.assertGreaterEqual(kinds.get("api", 0), 1)
        names = [s["name"] for s in syms]
        self.assertEqual(len(names), len(set(names)), "符號名必須唯一")

    def test_map_roundtrip(self):
        a = make_analysis()
        text = m.export_map_text(a)
        rows = m.parse_map_text(text)
        syms = [s for s in m.collect_symbols(a) if s.get("va")]
        self.assertEqual(len(rows), len(syms))
        for r in rows:
            self.assertIn(r["section"], (1, 2))
            self.assertTrue(r["name"])

    def test_idc_roundtrip(self):
        a = make_analysis()
        text = m.export_idc_text(a)
        self.assertIn("MakeName", text)
        rows = m.parse_idc_text(text)
        syms = [s for s in m.collect_symbols(a) if s.get("va")]
        # IDC 一址一名：條目數 = 唯一 VA 數
        self.assertEqual(len(rows), len({s["va"] for s in syms}))
        vas = {r["va"] for r in rows}
        self.assertIn(0x401000, vas)

    def test_hiew_roundtrip(self):
        a = make_analysis()
        text = m.export_hiew_text(a)
        rows = m.parse_hiew_text(text)
        syms = [s for s in m.collect_symbols(a) if s.get("va")]
        self.assertEqual(len(rows), len({s["va"] for s in syms}))

    def test_renames_applied(self):
        a = make_analysis()
        syms = m.collect_symbols(a, renames={"frmMain.cmdGo_Click": "OnGoClicked"})
        names = [s["name"] for s in syms]
        self.assertIn("OnGoClicked", names)


class TestRenameNotes(unittest.TestCase):
    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "Demo.vb6notes.json"
            m.save_rename_notes(str(p), {"frmMain.cmdGo_Click": "OnGo",
                                         "modUtil.Helper": "輔助函式"})
            got = m.load_rename_notes(str(p))
            self.assertEqual(got["frmMain.cmdGo_Click"], "OnGo")
            self.assertEqual(got["modUtil.Helper"], "輔助函式")
            raw = json.loads(p.read_text(encoding="utf-8"))
            self.assertIn("renames", raw)

    def test_load_missing_returns_empty(self):
        self.assertEqual(m.load_rename_notes("/nonexistent/x.json"), {})


class TestSyncView(unittest.TestCase):
    def test_va_offset_roundtrip(self):
        pe = make_pe()
        self.assertEqual(m.va_to_file_offset(pe, 0x401000), 0x400)
        self.assertEqual(m.file_offset_to_va(pe, 0x400), 0x401000)
        self.assertIsNone(m.va_to_file_offset(pe, 0x123456))

    def test_code_line_address_parse(self):
        self.assertEqual(m.parse_code_line_va("0049400C  OnErrorGoto 0x015C"),
                         0x49400C)
        self.assertEqual(m.parse_code_line_va("0x00401000:  push 0x402000"),
                         0x401000)
        self.assertIsNone(m.parse_code_line_va("' 註解行"))


class TestSingleFileExport(unittest.TestCase):
    def test_single_file_text(self):
        a = make_analysis()
        text = m.single_file_export_text(
            a, {"frmMain.frm": "VERSION 5.00\n", "modUtil.bas": "Attribute VB_Name\n"})
        self.assertIn("Demo", text)
        self.assertIn("frmMain.frm", text)
        self.assertIn("VERSION 5.00", text)
        self.assertIn("modUtil.bas", text)


@unittest.skipUnless((SAMPLES / "b_wbloggar.exe").exists(), "無 wbloggar 樣本")
class TestStringXrefSample(unittest.TestCase):
    def test_wbloggar_xrefs(self):
        a = m.analyze_vb6(str(SAMPLES / "b_wbloggar.exe"))
        xref = m.build_string_xrefs(a)
        st = xref["stats"]
        self.assertGreater(st["total_refs"], 100)
        self.assertGreater(st["referenced_strings"], 50)
        self.assertGreater(st["pcode_refs"], 0)
        # 位元組級抽查：有 va 的字串，其 offset bytes 應能解出該字串開頭
        checked = 0
        for s in xref["strings"]:
            if s.get("offset") is None or not s.get("value"):
                continue
            off = s["offset"]
            raw = a.pe.data[off:off + len(s["value"]) * 2]
            try:
                dec = raw.decode("utf-16le")
            except Exception:
                continue
            if dec == s["value"]:
                checked += 1
            if checked >= 10:
                break
        self.assertGreaterEqual(checked, 5)

    def test_xref_text_and_json(self):
        a = m.analyze_vb6(str(SAMPLES / "b_wbloggar.exe"))
        xref = m.build_string_xrefs(a)
        text = m.format_string_xrefs_text(xref)
        self.assertIn("字串引用", text)
        js = json.dumps(m.string_xrefs_jsonable(xref), ensure_ascii=False)
        self.assertIn("stats", js)


@unittest.skipUnless((SAMPLES / "tw_ExtraFLV.exe").exists(), "無 ExtraFLV 樣本")
class TestStringXrefNative(unittest.TestCase):
    def test_extraflv_native_xrefs(self):
        a = m.analyze_vb6(str(SAMPLES / "tw_ExtraFLV.exe"))
        xref = m.build_string_xrefs(a)
        st = xref["stats"]
        self.assertGreater(st["native_refs"], 0)
        self.assertGreater(st["referenced_strings"], 0)


if __name__ == "__main__":
    unittest.main()

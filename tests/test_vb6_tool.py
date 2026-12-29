#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vb6_tool 單元/負面測試（純標準庫）。執行：python3 -m pytest tests/ 或 python3 tests/test_vb6_tool.py
只靜態讀 bytes，絕不執行任何 exe/dll。"""
import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():  # 開發目錄佈局 work/vb6_tool.py
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool"] = m
spec.loader.exec_module(m)


def make_pe(sections=((b".text", 0x1000, 0x200, 0x400, 0x200),), entry_rva=0x1000, imports=None):
    """組最小 PE32 bytes（測試用，非真實程式）。"""
    e_lfanew = 0x80
    opt_size = 0xE0
    data = bytearray(0x600)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, e_lfanew)
    data[e_lfanew:e_lfanew + 4] = b"PE\0\0"
    struct.pack_into("<H", data, e_lfanew + 6, len(sections))
    struct.pack_into("<H", data, e_lfanew + 20, opt_size)
    opt = e_lfanew + 24
    struct.pack_into("<H", data, opt, 0x10B)
    struct.pack_into("<I", data, opt + 16, entry_rva)
    struct.pack_into("<I", data, opt + 28, 0x400000)
    struct.pack_into("<I", data, opt + 92, 16)
    sec_off = opt + opt_size
    for i, (name, va, vs, raw, rs) in enumerate(sections):
        o = sec_off + i * 40
        data[o:o + len(name)] = name
        struct.pack_into("<I", data, o + 8, vs)
        struct.pack_into("<I", data, o + 12, va)
        struct.pack_into("<I", data, o + 16, rs)
        struct.pack_into("<I", data, o + 20, raw)
    return bytes(data)


class TestBounds(unittest.TestCase):
    def test_u32_oob(self):
        with self.assertRaises(ValueError):
            m.u32(b"\x01\x02", 0)

    def test_parse_pe_rejects_non_pe(self):
        for blob in (b"", b"hello", b"MZ" + b"\0" * 10):
            with self.assertRaises(ValueError):
                m.parse_pe(blob)

    def test_parse_pe_truncated_sections(self):
        data = bytearray(make_pe())
        struct.pack_into("<H", data, 0x80 + 6, 90)  # 區段表超出檔案
        with self.assertRaises(ValueError):
            m.parse_pe(bytes(data))

    def test_rva_virtual_tail_not_file(self):
        # virtual_size > raw_size：尾段是零填，不可映射到檔案
        pe = m.parse_pe(make_pe(sections=((b".data", 0x1000, 0x1000, 0x400, 0x200),)))
        self.assertIsNotNone(pe.rva_to_offset(0x1000))
        self.assertIsNone(pe.rva_to_offset(0x1000 + 0x800))

    def test_vb5_string_alone_not_vb_header(self):
        data = bytearray(make_pe())
        data[0x400:0x404] = b"VB5!"  # 只有簽名、欄位不合理
        pe = m.parse_pe(bytes(data))
        self.assertIsNone(m.find_vb_header_offset(pe))


class TestEncoding(unittest.TestCase):
    def test_gbk_not_misread_as_big5(self):
        raw = "正在连接服务器，请稍候".encode("gbk") + b"\0"
        self.assertEqual(m.read_c_string(raw, 0), "正在连接服务器，请稍候")

    def test_big5_still_read(self):
        raw = "繁體中文測試檔案".encode("cp950") + b"\0"
        self.assertEqual(m.read_c_string(raw, 0), "繁體中文測試檔案")

    def test_extract_strings_utf16_bstr_chinese(self):
        payload = "中文測試字串".encode("utf-16le")
        blob = struct.pack("<I", len(payload)) + payload + b"\0\0"
        strs = [s for _, s in m.extract_strings(b"\0" * 16 + blob)]
        self.assertIn("中文測試字串", strs)

    def test_extract_strings_no_cjk_false_positive_ascii(self):
        blob = b"HelloWorld this is plain ascii text\0" * 20
        strs = [s for _, s in m.extract_strings(blob)]
        self.assertFalse(any(any("\u4e00" <= c <= "\u9fff" for c in s) for s in strs))


class TestPCode(unittest.TestCase):
    def test_disassemble_basic(self):
        insns = m.disassemble_pcode(bytes([0x00]))  # 至少不崩潰
        self.assertTrue(insns)

    def test_unknown_stats(self):
        insns = m.disassemble_pcode(bytes([0xFB, 0xAD, 0x00]))
        unk, total = m.pcode_unknown_stats(insns)
        self.assertGreaterEqual(unk, 1)
        self.assertEqual(total, len(insns))


class TestOverfitGate(unittest.TestCase):
    def _ctrl(self, cap):
        c = m.VBControl(name="cmd", class_name="CommandButton", caption=cap)
        return c

    def test_calculator_evidence_requires_digits_and_ops(self):
        self.assertFalse(m._calculator_evidence([self._ctrl("0"), self._ctrl("+")]))
        caps = [str(i) for i in range(10)] + ["+", "-", "*", "/"]
        self.assertTrue(m._calculator_evidence([self._ctrl(c) for c in caps]))

    def test_form_load_not_synthesized_for_normal_form(self):
        form = m.VBForm(name="Form1", controls=[
            m.VBControl(name="Label1", class_name="Label", caption="Hello")])
        out = m.finalize_bodies_for_compile({"Form_Load": []}, form=form)
        text = "\n".join(out.get("Form_Load") or [])
        self.assertNotIn('Caption = "0"', text)
        self.assertNotIn("cmdC_Click", out)


class TestCLI(unittest.TestCase):
    def test_missing_file_exit_2(self):
        self.assertEqual(m.main(["/tmp/definitely_not_exist_12345.exe", "--dump"]), 2)

    def test_directory_exit_2(self):
        self.assertEqual(m.main(["/tmp", "--dump"]), 2)

    def test_non_vb_file_dump_no_crash(self):
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"not a pe file at all")
            name = f.name
        self.assertEqual(m.main([name, "--dump"]), 1)  # 有錯誤但不崩潰、不開 GUI

    def test_compare_requires_decompile(self):
        with self.assertRaises(SystemExit):
            m.main(["x.exe", "--compare-source", "src"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

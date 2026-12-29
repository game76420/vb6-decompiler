#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第八輪測試：Tracing 第二期、效能死碼移除、OCX 屬性袋解析。
樣本僅靜態 analyze，絕不執行。"""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r8", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r8"] = m
spec.loader.exec_module(m)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def ins(offset, name, operands=b""):
    return m.TraceInsn(offset=offset, opcode=0, size=1 + len(operands),
                       name=name, operands=operands, text=name)


class TracingRound8(unittest.TestCase):
    def test_selectcasebyte_supported(self):
        seq = [ins(0, "LitI2_Byte", bytes([1])),
               ins(2, "SelectCaseByte", bytes([3])),
               ins(4, "ExitProcHresult")]
        r = m.trace_pcode(seq)
        self.assertNotEqual(r.status, "unsupported")

    def test_invalidexcode_still_unsupported(self):
        seq = [ins(0, "InvalidExcode"), ins(2, "ExitProcHresult")]
        r = m.trace_pcode(seq)
        self.assertEqual(r.status, "unsupported")

    def test_coverage_unsupported_only_two(self):
        cov = m.opcode_coverage(["SelectCaseByte", "Assert",
                                 "InvalidExcode", "Unknow"], {})
        self.assertEqual(cov["unsupported_kinds"], 2)

    def test_breakpoint_parse(self):
        bp = m.parse_trace_breakpoints("10;20:arg0>3")
        self.assertIn(10, bp)
        self.assertIn(20, bp)

    def test_watch_parse(self):
        self.assertTrue(m.parse_trace_watch("0;1"))


class PerfRound8(unittest.TestCase):
    def test_dead_slice_removed(self):
        src = TOOL.read_text(encoding="utf-8", errors="ignore")
        code=[l for l in src.splitlines() if not l.strip().startswith("#")]
        self.assertFalse(any("][:0]" in l for l in code))


class OcxRound8(unittest.TestCase):
    def test_parse_ocx_blob_empty(self):
        r = m.parse_ocx_blob("MSComctlLib.ListView", b"")
        self.assertIsInstance(r, dict)

    def test_othello_blob_recovery(self):
        p = SAMPLES / "b_Othello.exe"
        if not p.exists():
            self.skipTest("樣本不存在")
        a = m.analyze_vb6(str(p))
        blobs = 0
        for f in a.forms:
            for c in f.controls:
                if (c.extra or {}).get("ole_blob"):
                    blobs += 1
        # 第七輪 24 → 第八輪 80（鏈保存修正）；保守斷言 >24
        self.assertGreater(blobs, 24)


if __name__ == "__main__":
    unittest.main()

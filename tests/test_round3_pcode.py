#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三輪 P-Code 測試：lead 長度語意 / DOC opcode / handler 覆寫 /
分支絕對目標 / COM thunk 排除 / msvbvm60 分派表定位。
純合成 bytes（msvbvm60 僅靜態讀取分派表，絕不執行任何 exe/dll）。"""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r3", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r3"] = m
spec.loader.exec_module(m)
m._init_pcode_ops()


def dis(hexs):
    return m.disassemble_pcode(bytes.fromhex(hexs))


class TestLeadLengthSemantics(unittest.TestCase):
    """公開表 lead size = lead 之後長度，總長 = size+1（Mem 家族已是總長）。"""

    def test_lead_no_operand(self):
        ins = dis("fb01 14")  # ImpUI1; ExitProc
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("ImpUI1", 2), ("ExitProc", 1)])

    def test_lead_word_operand(self):
        # FCE1 FLdI2 WORD 運算元（舊版只吃 1 byte，FFxx 變假未知）
        ins = dis("fce1 70ff 14")
        self.assertEqual(ins[0].name, "FLdI2")
        self.assertEqual(ins[0].size, 4)
        self.assertEqual(ins[0].operands, b"\x70\xff")
        self.assertEqual(ins[1].name, "ExitProc")

    def test_lead_byte_operand(self):
        ins = dis("ff1a ff 14")  # LitI2_Byte -1
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("LitI2_Byte", 3), ("ExitProc", 1)])

    def test_mem_family_already_total_not_double_counted(self):
        ins = dis("fd70 3400 14")  # MemLdUI1 WORD offset，總長4
        self.assertEqual((ins[0].size, ins[0].operands), (4, b"\x34\x00"))
        self.assertEqual(ins[1].name, "ExitProc")

    def test_redim_already_total(self):
        ins = dis("fe8e" + "00" * 8 + "14")
        self.assertEqual(ins[0].size, 10)
        self.assertEqual(ins[1].name, "ExitProc")


class TestDocOpcodes(unittest.TestCase):
    """DOC 與目標共用 handler：語意/運算元長同目標。"""

    def test_single_byte_doc(self):
        ins = dis("51 74ff 14")  # 51 = FLdZeroAd（同 3E）
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("FLdZeroAd", 3), ("ExitProc", 1)])
        ins = dis("5e 0100 0800 14")  # 5E = ImpAdCallI2（同 0B）
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("ImpAdCallI2", 5), ("ExitProc", 1)])

    def test_lead_doc(self):
        ins = dis("fb38 14")  # FB38 = NeI4（同 CC）
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("NeI4", 2), ("ExitProc", 1)])
        ins = dis("fd04 2000 14")  # FD04 = BranchF（同 1C），WORD 運算元
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("BranchF", 4), ("ExitProc", 1)])

    def test_varlen_doc(self):
        # FEB2 = FFreeVar（同 36）：WORD 長度 + 資料
        ins = dis("feb2 0400 48ff00ff 14")
        self.assertEqual(ins[0].name, "FFreeVar")
        self.assertEqual(ins[0].size, 8)
        self.assertEqual(ins[1].name, "ExitProc")

    def test_invalid_doc_stays_unknown(self):
        # 03 / FFE1 的 handler 是 InvalidExcode：保留 Unk_ 明標
        for hexs, name in (("03", "Unk_03"), ("ffe1", "Unk_FFE1"),
                           ("ffff", "Unk_FFFF")):
            ins = dis(hexs)
            self.assertEqual(ins[0].name, name)

    def test_doc_table_count(self):
        self.assertEqual(len(m._PCODE_DOC_OPS), 79)


class TestHandlerOverrides(unittest.TestCase):
    def test_exitproc_frame_cb_operand4(self):
        ins = dis("fe9e 0c00 0400 14")
        self.assertEqual((ins[0].name, ins[0].size),
                         ("ExitProcFrameCb", 6))
        self.assertEqual(ins[1].name, "ExitProc")

    def test_var_late_mem_call_operand6(self):
        # FF3E 三個 WORD 運算元，後接 FF41 VarLateMemLdVar
        ins = dis("ff3e 00ff bf01 0100 ff41 f0fe c001 14")
        self.assertEqual([(i.name, i.size) for i in ins],
                         [("VarLateMemCallLdRfVar", 8),
                          ("VarLateMemLdVar", 6), ("ExitProc", 1)])

    def test_on_gosub_varlen(self):
        ins = dis("fe95 0400 1e00 2a00 14")  # 跳表 4 bytes
        self.assertEqual((ins[0].name, ins[0].size), ("OnGosub", 8))
        self.assertEqual(ins[1].name, "ExitProc")


class TestBranchAbsoluteTarget(unittest.TestCase):
    def test_branch_target_is_absolute_offset(self):
        # Gosub -> offset 5（絕對，非相對）：0:fd0a0500 4:14 5:f402 7:fcc9 9:14
        code = bytes.fromhex("fd0a 0500 14 f402 fcc9 14")
        ins = m.disassemble_pcode(code)
        lines = m.decompile_pcode_to_vb(ins, "TestProc")
        joined = "\n".join(lines)
        # 相對解讀會得到 loc_0009；絕對 offset 才是 loc_0005
        self.assertIn("GoSub loc_0005", joined)

    def test_on_error_resume_next_sentinel(self):
        ins = dis("4b ffff f401 14")
        lines = m.decompile_pcode_to_vb(ins, "TestProc")
        self.assertIn("On Error Resume Next", "\n".join(lines))

    def test_on_error_goto_zero(self):
        ins = dis("4b feff f401 14")
        lines = m.decompile_pcode_to_vb(ins, "TestProc")
        self.assertIn("On Error GoTo 0", "\n".join(lines))


class TestComThunkExcluded(unittest.TestCase):
    def test_interface_thunk_not_pcode(self):
        thunk = (b"\x81\x44\x24\x04" + struct.pack("<I", 0x34)
                 + b"\xb9" + struct.pack("<I", 0x401234) + b"\xff\xe1"
                 + b"\x00" * 64)
        pe = m.PEInfo(data=thunk, image_base=0x400000, entry_rva=0x1000,
                      sections=[m.Section(".text", 0x1000, len(thunk),
                                          0, len(thunk))],
                      imports=[])
        code, _base = m.extract_pcode_for_method(pe, 0x401000)
        self.assertEqual(code, b"")


class TestMsvbvm60Dispatch(unittest.TestCase):
    def test_dispatch_table_and_handler_sizes(self):
        dll = TOOL.parent / "msvbvm60.dll"
        if not dll.exists():
            dll = TOOL.parent.parent / "work" / "msvbvm60.dll"
        if not dll.exists():
            self.skipTest("msvbvm60.dll 不在工具旁")
        self.assertTrue(m.load_msvbvm60(str(dll)))
        self.assertEqual(len(m._MSVBVM60_DISPATCH), 1351)
        # Bos 00/02 同 handler、03 與 FFE1 為 InvalidExcode
        self.assertEqual(m.msvbvm60_handler_va(0x00),
                         m.msvbvm60_handler_va(0x02))
        self.assertEqual(m.msvbvm60_handler_va(0x03),
                         m._MSVBVM60_INVALID_HANDLER)
        self.assertEqual(m.msvbvm60_handler_va(0xFFE1),
                         m._MSVBVM60_INVALID_HANDLER)
        # DOC 同 handler
        self.assertEqual(m.msvbvm60_handler_va(0x51),
                         m.msvbvm60_handler_va(0x3E))
        self.assertEqual(m.msvbvm60_handler_va(0x5E),
                         m.msvbvm60_handler_va(0x0B))
        # dispatch tail 推導總長
        for op, size in ((0x04, 3), (0x51, 3), (0x5E, 5),
                         (0xFB01, 2), (0xFCE1, 4), (0xFD70, 4),
                         (0xFF1A, 3)):
            self.assertEqual(m.refine_opcode_size_from_handler(op), size,
                             hex(op))
        self.assertIsNone(m.refine_opcode_size_from_handler(0x03))


if __name__ == "__main__":
    unittest.main(verbosity=2)

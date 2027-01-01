#!/usr/bin/env python3
# 第三十輪 B 線：VB4 32 位元 P-Code opcode 差異與反編譯。
# 真樣本 4 支（samples/r30b_*，來源與雜湊見
# samples/SAMPLES_R30B.md）。覆蓋 VB40032 分派表靜態定位、
# VB4 opcode 表、程序 descriptor/P-Code 邊界走訪、反組譯與
# decompile 產出、VB5/VB6 回歸抽驗。只靜態分析，不執行樣本。
# 執行：python3 tests/test_round30_b.py
# 整合後以 VB6_TOOL=work/vb6_tool.py 執行。
import importlib.util
import os
import re
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round30_b_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round30_b_work" / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "samples"

SAMPLE_FILES = (
    "r30b_3dmaze/3DMAZE.EXE",
    "r30b_calendar/CALENDAR.EXE",
    "r30b_ezftp/FTP.EXE",
    "r30b_submarine/SUBMARINE.EXE",
)
# (程序數, P-Code 指令數) 實測值（descriptor 邊界走訪）
EXPECTED = {
    "r30b_3dmaze/3DMAZE.EXE": (40, 17997),
    "r30b_calendar/CALENDAR.EXE": (44, 6085),
    "r30b_ezftp/FTP.EXE": (30, 1548),
    "r30b_submarine/SUBMARINE.EXE": (26, 6427),
}
TRAMP = re.compile(
    rb"\x33\xc9\xba(....)\xa1(....)\xe9(....)\x00\xb9(..)\x00\x00\x66\x3d",
    re.S)


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r30b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r30b"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def sample_procs(rel):
    """回傳 [(code_bytes, start_va), ...]，經 VB4 trampoline 定位。"""
    data = (SAMPLES / rel).read_bytes()
    pe = M.parse_pe(data)
    out = []
    for mm in TRAMP.finditer(data):
        # .text raw 0x400 / VA 0x401000（四支樣本一致，實測）
        tramp_va = 0x401000 + (mm.start() - 0x400)
        code, start = M.extract_pcode_for_method(pe, tramp_va)
        out.append((code, start))
    return pe, out


class TestVB40032Dispatch(unittest.TestCase):
    def test_load_vb40032_static(self):
        dll = SAMPLES / "r30b_dl" / "3dmaze" / "VB40032.DLL"
        self.assertTrue(M.load_vb40032(str(dll)))
        self.assertEqual(len(M._VB40032_DISPATCH), 1034)
        self.assertEqual(M._VB40032_TABLE_VA, 0x0F7B99F4)
        self.assertEqual(M._VB40032_TAIL_REFS, 449)
        self.assertEqual(M._VB40032_INVALID_HANDLER, 0x0F7A21F5)
        from collections import Counter
        n_invalid = Counter(M._VB40032_DISPATCH)[M._VB40032_INVALID_HANDLER]
        self.assertEqual(n_invalid, 174)
        self.assertEqual(1034 - n_invalid, 860)
        # index 0 為 invalid（與 VB5/6 opcode 0=Bos 不同）
        self.assertEqual(M.vb40032_handler_va(0),
                         M._VB40032_INVALID_HANDLER)
        self.assertEqual(M.msvbvm_handler_va(0x15E, "VB4"),
                         M.vb40032_handler_va(0x15E))

    def test_vb4_ops_table(self):
        ops = M.pcode_ops_for_runtime("VB4")
        # 第三十一輪 A 更新：0x1B2=Stop 已入表（前後 anchor
        # Error/Erase 對齊 VB5 FCC1/FCC2/FCC3，size=2 推定，
        # 見 round31_a_diag），入表 859->860。
        self.assertEqual(len(ops), 860)
        self.assertEqual(ops[0x1B2], (2, "Stop"))
        self.assertEqual(M.VB4_TABLE_ENTRIES, 1034)
        self.assertEqual(M.VB4_VALID_OPCODES, 860)
        self.assertEqual(M.VB4_INVALID_OPCODES, 174)
        # 抽驗運算元長度（size = 總長含 2-byte opcode）
        self.assertEqual(ops[0x15E], (2, "ExitProc"))
        self.assertEqual(ops[0x1F4], (4, "BranchF"))
        self.assertEqual(ops[0x3A8], (6, "LitI4"))
        self.assertEqual(ops[0x3AF][0], -1)  # LitStrInline 變長


class TestVB4Samples(unittest.TestCase):
    def test_runtime_detect(self):
        for rel in SAMPLE_FILES:
            pe = M.parse_pe((SAMPLES / rel).read_bytes())
            self.assertEqual(M.detect_vb_runtime_version(pe), "VB4", rel)
            dlls = [d.upper() for d, _ in pe.imports]
            self.assertIn("VB40032.DLL", dlls, rel)

    def test_walk_exact_boundaries(self):
        for rel in SAMPLE_FILES:
            _pe, procs = sample_procs(rel)
            want_procs, want_insns = EXPECTED[rel]
            self.assertEqual(len(procs), want_procs, rel)
            total = unk = exact = 0
            for code, start in procs:
                self.assertTrue(code, rel)
                insns = M.disassemble_pcode(code, start, runtime="VB4")
                total += len(insns)
                unk += sum(1 for x in insns
                           if x.name.startswith("Unk_"))
                if sum(x.size for x in insns) == len(code):
                    exact += 1
            self.assertEqual(total, want_insns, rel)
            self.assertEqual(unk, 0, rel)
            self.assertEqual(exact, want_procs, rel)

    def test_vb5_table_baseline_worse(self):
        # 同程序邊界下基線 VB5 表（byte 解碼）未知率遠高於 VB4 表
        for rel in SAMPLE_FILES:
            _pe, procs = sample_procs(rel)
            vb5_tot = vb5_unk = 0
            for code, start in procs:
                insns = M.disassemble_pcode(code, start, runtime="VB5")
                vb5_tot += len(insns)
                vb5_unk += sum(1 for x in insns
                               if x.name.startswith("Unk_"))
            self.assertGreater(vb5_unk / vb5_tot, 0.10, rel)

    def test_decompile_produces_statements(self):
        _pe, procs = sample_procs("r30b_ezftp/FTP.EXE")
        lines = []
        for code, start in procs:
            insns = M.disassemble_pcode(code, start, runtime="VB4")
            lines += M.decompile_pcode_to_vb(insns, "proc_test")
        self.assertGreater(len(lines), 500)
        # inline 字串與小整數有還原（非全註解）
        self.assertTrue(any(not ln.lstrip().startswith("'")
                            for ln in lines))


class TestVB4Synthetic(unittest.TestCase):
    def test_word_decoding(self):
        # LitSmallI2_1 (op 0x14A, word 0x294) + ExitProc (0x15E)
        code = struct.pack("<HH", 0x14A * 2, 0x15E * 2)
        insns = M.disassemble_pcode(code, 0, runtime="VB4")
        self.assertEqual([x.name for x in insns],
                         ["LitSmallI2_1", "ExitProc"])
        self.assertEqual(M.decompile_pcode_to_vb(insns, "f"), [])

    def test_lit_str_inline(self):
        s = "Hi".encode("utf-16-le") + b"\x00\x00"
        operand = struct.pack("<HHH", 4 + len(s), len(s), 0) + s
        code = struct.pack("<H", 0x3AF * 2) + operand + \
            struct.pack("<H", 0x15E * 2)
        insns = M.disassemble_pcode(code, 0, runtime="VB4")
        self.assertEqual(insns[0].name, "LitStrInline")
        self.assertEqual(insns[0].size, 2 + len(operand))
        self.assertEqual(insns[1].name, "ExitProc")

    def test_invalid_and_odd_marked(self):
        code = struct.pack("<HHH", 0, 0x0003, 0x15E * 2)
        insns = M.disassemble_pcode(code, 0, runtime="VB4")
        self.assertTrue(insns[0].name.startswith("Unk_"))
        self.assertTrue(insns[1].name.startswith("Unk_"))
        self.assertEqual(insns[2].name, "ExitProc")

    def test_current_runtime_switch(self):
        old = M.set_current_vb_runtime("VB4")
        try:
            self.assertEqual(M.current_vb_runtime(), "VB4")
            code = struct.pack("<H", 0x15E * 2)
            insns = M.disassemble_pcode(code, 0)
            self.assertEqual(insns[0].name, "ExitProc")
        finally:
            M.set_current_vb_runtime(old)


class TestVB5VB6Regression(unittest.TestCase):
    def test_ops_counts(self):
        self.assertEqual(len(M.pcode_ops_for_runtime("VB5")), 1146)
        self.assertEqual(len(M.pcode_ops_for_runtime("VB6")), 1166)

    def test_vb6_disasm_unchanged(self):
        # Bos(0x00) + LitI2_Byte? 以 ExitProc 0x14 抽驗 byte 解碼
        insns = M.disassemble_pcode(bytes([0x14]), 0,
                                     runtime="VB6")
        self.assertEqual(len(insns), 1)
        self.assertTrue(insns[0].name.startswith("ExitProc"))

    def test_compile_mode_label_vb4(self):
        class A:
            vb_runtime = "VB4"
            project_info = None
        # 整合標籤含 DLL 名（C 線格式），子字串對齊整合版
        self.assertIn("VB4 32 位元（VB40032.DLL）P-Code（無 native）",
                      M.compile_mode_label(A()))


if __name__ == "__main__":
    unittest.main(verbosity=2)

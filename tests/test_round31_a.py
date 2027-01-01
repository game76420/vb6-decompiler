#!/usr/bin/env python3
"""第三十一輪 A：VB4 opcode 命名與事件還原測試。

對象：VB6_TOOL 環境變數指定者，預設
reports/round31_a_work/vb6_tool.py（本輪副本）。
樣本與 VB40032.DLL 只靜態分析、絕不執行。
執行：python3 tests/test_round31_a.py
"""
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
    ROOT / "reports" / "round31_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round31_a_work" / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "samples"

SAMPLE_FILES = (
    "r30b_3dmaze/3DMAZE.EXE",
    "r30b_calendar/CALENDAR.EXE",
    "r30b_ezftp/FTP.EXE",
    "r30b_submarine/SUBMARINE.EXE",
)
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
    spec = importlib.util.spec_from_file_location("vb6_tool_r31a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r31a"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def sample_procs(rel):
    data = (SAMPLES / rel).read_bytes()
    pe = M.parse_pe(data)
    out = []
    for mm in TRAMP.finditer(data):
        tramp_va = 0x401000 + (mm.start() - 0x400)
        code, start = M.extract_pcode_for_method(pe, tramp_va)
        out.append((code, start))
    return pe, out


class TestVB4OpcodeNaming(unittest.TestCase):
    def test_counts_and_evidence_grades(self):
        ops = M.pcode_ops_for_runtime("VB4")
        self.assertEqual(len(ops), 860)
        self.assertEqual(
            M.vb4_opcode_name_counts(),
            {"valid": 860, "named": 856, "證實": 851,  # R32 A線逐支核對190支升級
             "推定": 5, "未命名": 4})
        unnamed = sorted(op for op, (_sz, name) in ops.items()
                         if name.startswith("VB4_"))
        self.assertEqual(unnamed, [0x0E3, 0x2EF, 0x3F9, 0x406])
        self.assertEqual(M.VB4_UNRESOLVED_OPCODES,
                         (0x0E3, 0x2EF, 0x3F9, 0x406))
        for op in unnamed:
            self.assertEqual(M.vb4_opcode_evidence(op), "未命名")

    def test_stop_and_representative_names(self):
        ops = M.pcode_ops_for_runtime("VB4")
        self.assertEqual(ops[0x1B2], (2, "Stop"))
        self.assertEqual(M.vb4_opcode_evidence(0x1B2), "證實")  # R32 GT Stop陳述+出現5次
        # 舊名更正（handler 對齊證據，見 diag）
        self.assertEqual(ops[0x1B8][1], "End")
        self.assertEqual(ops[0x056][1], "LtI2")
        self.assertEqual(ops[0x3A2][1], "FFreeVar")
        self.assertEqual(ops[0x3A3][1], "FFreeStr")
        self.assertEqual(ops[0x388][1], "LateMemCall")
        self.assertEqual(ops[0x390][1], "LateIdCall")
        self.assertEqual(ops[0x401][1], "StAryMove")
        self.assertEqual(ops[0x402][1], "StAryCopy")
        # VB4 特有編碼保留，不套 VB5 名稱
        self.assertEqual(ops[0x149][1], "LitSmallI2_0")
        self.assertEqual(ops[0x153][1], "LitSmallI2_10")
        self.assertEqual(ops[0x3AF][1], "LitStrInline")
        self.assertEqual(ops[0x3B6][1], "LitVarStrInline")
        self.assertEqual(ops[0x15E][1], "ExitProc")
        self.assertEqual(ops[0x1B4][1], "Bos")
        self.assertEqual(ops[0x400][1], "Bos")

    def test_lit_var_str_inline_synthetic(self):
        s = "Hi".encode("utf-16-le")
        operand = struct.pack("<HhI", 12, -252, len(s)) + s + b"\x00\x00"
        code = (struct.pack("<H", 0x3B6 * 2) + operand
                + struct.pack("<H", 0x15E * 2))
        insns = M.disassemble_pcode(code, 0, runtime="VB4")
        self.assertEqual([x.name for x in insns],
                         ["LitVarStrInline", "ExitProc"])
        self.assertEqual(insns[0].size, 16)

    def test_sample_walk_exact_and_fully_named(self):
        for rel in SAMPLE_FILES:
            _pe, procs = sample_procs(rel)
            want_procs, want_insns = EXPECTED[rel]
            self.assertEqual(len(procs), want_procs, rel)
            total = unk = unnamed = exact = 0
            for code, start in procs:
                insns = M.disassemble_pcode(code, start, runtime="VB4")
                total += len(insns)
                unk += sum(1 for x in insns
                           if x.name.startswith("Unk_"))
                unnamed += sum(1 for x in insns
                               if x.name.startswith("VB4_"))
                if sum(x.size for x in insns) == len(code):
                    exact += 1
            self.assertEqual(total, want_insns, rel)
            self.assertEqual(unk, 0, rel)
            self.assertEqual(unnamed, 0, rel)
            self.assertEqual(exact, want_procs, rel)


class TestVB4Events(unittest.TestCase):
    def analyze(self, name):
        return M.analyze_vb6(str(SAMPLES / name))

    def test_dswin_dir_drive_and_eyepiece(self):
        a = self.analyze("r30c_dswin.exe")
        self.assertEqual(len(a.forms), 14)
        self.assertEqual(sum(len(f.controls) for f in a.forms), 437)
        self.assertEqual(sum(len(f.event_handlers) for f in a.forms), 112)
        by_name = {f.name: f for f in a.forms}
        for ev in ("Dir1_Change", "Dir1_LostFocus", "Drive1_Change"):
            self.assertIn(ev, by_name["FileDlg"].event_handlers)
        self.assertIn("Form_Paint", by_name["EyePiece"].event_handlers)
        # OCX 空 handler 未綁定，不猜名
        self.assertNotIn("Grid1_RowColChange",
                         by_name["Logs"].event_handlers)
        info = "\n".join(a.errors)
        self.assertIn("未歸屬槽位 0", info)
        self.assertIn("已命名 856/860", info)

    def test_milltime_version_gap_not_fabricated(self):
        a = self.analyze("r30c_milltime.exe")
        self.assertEqual(sum(len(f.event_handlers) for f in a.forms), 5)
        handlers = [h for f in a.forms for h in f.event_handlers]
        self.assertNotIn("Form_Activate", handlers)
        self.assertNotIn("adelante_Click", handlers)
        info = "\n".join(a.errors)
        self.assertIn("ecx=0x1111 未綁定事件 3 支", info)
        self.assertIn("空程序（ProcSize=2）3 支", info)

    def test_no_gt_samples_no_regression(self):
        expected = {
            "r30c_3dmaze.exe": 18,
            "r30c_easyc.exe": 119,
            "r30c_blakes7scr.scr": 3,
            "r30c_puffer.scr": 4,
            # form GUID DWORD+2 進位修正：56 -> 60
            "r30c_siemu.exe": 60,
        }
        for name, events in expected.items():
            a = self.analyze(name)
            self.assertEqual(a.vb_runtime, "VB4", name)
            self.assertEqual(
                sum(len(f.event_handlers) for f in a.forms), events, name)


class TestVB5VB6Regression(unittest.TestCase):
    def test_ops_counts(self):
        self.assertEqual(len(M.pcode_ops_for_runtime("VB5")), 1146)
        self.assertEqual(len(M.pcode_ops_for_runtime("VB6")), 1166)

    def test_vb6_disasm_unchanged(self):
        insns = M.disassemble_pcode(bytes([0x14]), 0, runtime="VB6")
        self.assertEqual(len(insns), 1)
        self.assertTrue(insns[0].name.startswith("ExitProc"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""第三十二輪 A：VB4-32 opcode 推定 195 支逐支 GT/handler 核對測試。

對象：VB6_TOOL 環境變數指定者，預設
reports/round32_a_work/vb6_tool.py（本輪副本）。
樣本與 VB40032.DLL 只靜態分析、絕不執行。
執行：python3 tests/test_round32_a.py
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
    ROOT / "reports" / "round32_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round32_a_work" / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "samples"

TRAMP = re.compile(
    rb"\x33\xc9\xba(....)\xa1(....)\xe9(....)\x00\xb9(..)\x00\x00\x66\x3d",
    re.S)


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r32a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r32a"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def sample_procs(rel):
    data = (SAMPLES / rel).read_bytes()
    pe = M.parse_pe(data)
    out = []
    seen = set()
    for mm in TRAMP.finditer(data):
        desc = struct.unpack("<I", mm.group(1))[0]
        if desc in seen:
            continue
        seen.add(desc)
        tramp_va = pe.image_base + 0x1000 + (mm.start() - 0x400)
        code, start = M.extract_pcode_for_method(pe, tramp_va)
        if code:
            out.append((code, start))
    return out


class TestVB4OpcodeEvidenceR32(unittest.TestCase):
    def test_counts(self):
        # 基線證實 661/推定 195/未命名 4；本輪升級 190 支
        self.assertEqual(
            M.vb4_opcode_name_counts(),
            {"valid": 860, "named": 856, "證實": 851,
             "推定": 5, "未命名": 4})

    def test_remaining_presumed_and_unnamed(self):
        ops = M.pcode_ops_for_runtime("VB4")
        presumed = sorted(op for op in ops
                          if M.vb4_opcode_evidence(op) == "推定")
        self.assertEqual(presumed,
                         [0x3F3, 0x3FA, 0x3FB, 0x3FC, 0x3FD])
        self.assertEqual([ops[op][1] for op in presumed],
                         ["CExtInstUnk", "GetRecOwn3", "GetRecOwn4",
                          "PutRecOwn3", "PutRecOwn4"])
        unnamed = sorted(op for op, (_sz, name) in ops.items()
                         if name.startswith("VB4_"))
        self.assertEqual(unnamed, [0x0E3, 0x2EF, 0x3F9, 0x406])
        for op in unnamed:
            self.assertEqual(M.vb4_opcode_evidence(op), "未命名")

    def test_representative_upgrades(self):
        # 每類證據碼至少一支（見 round32_a_diag.md 證據碼表）
        for op, name in (
                (0x02F, "EqVar"),          # F1 比較常數/表偏移
                (0x0AB, "DivR8"),          # F2 fdivrp 同 handler
                (0x12B, "FnCDblR8"),       # F3 FPU 序列
                (0x166, "GetRec3"),        # F4 helper 本體 sim=1.0
                (0x1A7, "Ary1StVargAd"),   # F5 St 格位+helper
                (0x292, "ImpAdLdStr"),     # F6 載入寬度
                (0x311, "ImpAdCallI4"),    # F7 回傳處理 push eax
                (0x319, "ImpAdCallFPR4"),  # F7 回傳留 FPU 堆疊
                (0x2F9, "ThisVCallHidden"),  # F8
                (0x1B2, "Stop"),           # F9 GT Stop 出現
                (0x3B6, "LitVarStrInline"),  # F9 GT 大量出現
                (0x260, "MemLdUI1"),       # H1 sim=1.0
                (0x39A, "LateIdNamedCall"),  # H1/H2
                (0x2AB, "ImpAdStVarAd"),   # F6/T 目標映射
                (0x400, "Bos"),            # 同 handler 同名
        ):
            self.assertEqual(M.pcode_ops_for_runtime("VB4")[op][1], name)
            self.assertEqual(M.vb4_opcode_evidence(op), "證實",
                             hex(op))

    def test_no_name_or_size_changes(self):
        # 本輪只改證據分級：名稱/運算元長度與基線相同
        ops = M.pcode_ops_for_runtime("VB4")
        self.assertEqual(len(ops), 860)
        self.assertEqual(ops[0x1B2], (2, "Stop"))
        self.assertEqual(ops[0x3F3], (2, "CExtInstUnk"))
        self.assertEqual(ops[0x3FA], (6, "GetRecOwn3"))
        self.assertEqual(ops[0x396][0], -1)  # LateMemNamed 變長
        self.assertEqual(ops[0x3B6][0], -1)  # LitVarStrInline 變長

    def test_gt_sample_walk_exact(self):
        # GT 樣本邊界走訪（只計 exact 程序；dswin 有 7 支
        # 非 exact 程序明標不計，見 diag）
        expected = {
            "r30b_3dmaze/3DMAZE.EXE": (40, 17997),
            "r31c_planman.exe": (432, 49897),
            "r31c_sd.exe": (306, 25913),
        }
        for rel, (want_procs, want_insns) in expected.items():
            procs = sample_procs(rel)
            exact = total = unk = 0
            for code, start in procs:
                insns = M.disassemble_pcode(code, start, runtime="VB4")
                if sum(x.size for x in insns) == len(code) and not any(
                        x.name.startswith("Unk_") for x in insns):
                    exact += 1
                    total += len(insns)
                unk += sum(1 for x in insns
                           if x.name.startswith("Unk_"))
            self.assertEqual(exact, want_procs, rel)
            self.assertEqual(total, want_insns, rel)
            self.assertEqual(unk, 0, rel)

    def test_analyze_message_counts(self):
        a = M.analyze_vb6(str(SAMPLES / "r30c_dswin.exe"))
        info = "\n".join(a.errors)
        self.assertIn("已命名 856/860", info)
        self.assertIn("證實 851、推定 5、未命名 4", info)

    def test_vb5_vb6_regression(self):
        self.assertEqual(len(M.pcode_ops_for_runtime("VB5")), 1146)
        self.assertEqual(len(M.pcode_ops_for_runtime("VB6")), 1166)


if __name__ == "__main__":
    unittest.main(verbosity=2)

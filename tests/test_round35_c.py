#!/usr/bin/env python3
# 第三十五輪 C 線測試：官網宣稱對照補深。
# 只靜態分析、不執行樣本（自有模擬器 stub 除外）。
# 執行：python3 tests/test_round35_c.py
# （VB6_TOOL 可指定副本，預設 work/vb6_tool.py）
import importlib.util
import os
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r35c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r35c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def vex(map_, pp, l, w, op, modrm, vvvv=0):
    b1 = 0xE0 | map_
    b2 = (w << 7) | (((~vvvv) & 15) << 3) | (l << 2) | pp
    return bytes([0xC4, b1, b2, op, modrm])


class FakeSim:
    mode64 = True

    def __init__(self):
        self.xmm = [0] * 16
        self.ymm = [0] * 16
        self.regs = [0] * 16
        self.flags = {k: 0 for k in
                      ("CF", "OF", "SF", "ZF", "AF", "PF", "DF")}
        self.mem = {}

    def read_mem(self, addr, bits):
        n = bits // 8
        return int.from_bytes(
            bytes(self.mem.get(addr + i, 0) for i in range(n)),
            "little")

    def write_mem(self, addr, bits, val):
        n = bits // 8
        for i in range(n):
            self.mem[addr + i] = (val >> (8 * i)) & 0xFF

    def ea(self, op):
        return op[5]

    def get_reg(self, idx, bits):
        return self.regs[idx & 15] & ((1 << bits) - 1)

    def set_reg(self, idx, bits, val):
        self.regs[idx & 15] = val & ((1 << bits) - 1)

    def _set_szp(self, result, size):
        mask = (1 << size) - 1
        result &= mask
        self.flags["ZF"] = 1 if result == 0 else 0
        self.flags["SF"] = (result >> (size - 1)) & 1
        self.flags["PF"] = 1 if bin(
            result & 0xFF).count("1") % 2 == 0 else 0


class TestDecodeR35C(unittest.TestCase):
    CASES = [
        (vex(2, 3, 1, 0, 0xCB, 0xC2, vvvv=1), "vsha512rnds2"),
        (vex(2, 3, 1, 0, 0xCC, 0xC2), "vsha512msg1"),
        (vex(2, 3, 1, 0, 0xCD, 0xC2), "vsha512msg2"),
        (vex(2, 0, 0, 0, 0xDA, 0xC2, vvvv=1), "vsm3msg1"),
        (vex(2, 1, 0, 0, 0xDA, 0xC2, vvvv=1), "vsm3msg2"),
        (vex(2, 2, 0, 0, 0xDA, 0xC2, vvvv=1), "vsm4key4"),
        (vex(2, 3, 1, 0, 0xDA, 0xC2, vvvv=1), "vsm4rnds4"),
        (vex(3, 1, 0, 0, 0xDE, 0xC2, vvvv=1) + b"\x05",
         "vsm3rnds2"),
        (vex(2, 1, 0, 0, 0xE0, 0x18, vvvv=2), "cmpoxadd"),
        (vex(2, 1, 0, 1, 0xE4, 0x18, vvvv=2), "cmpexadd"),
        (vex(2, 1, 0, 0, 0xEF, 0x18, vvvv=2), "cmpgxadd"),
        (bytes.fromhex("0f183d00000000"), "prefetchit0"),
        (bytes.fromhex("0f183500000000"), "prefetchit1"),
    ]

    def test_decode_corpus(self):
        for code, want in self.CASES:
            ins = M.decode_x86_insn(code, 0x1000, mode64=True)
            self.assertEqual(ins["mnemonic"], want, code.hex())
            self.assertEqual(ins["size"], len(code), code.hex())

    def test_crypto_decode_only_marked(self):
        ins = M.decode_x86_insn(self.CASES[0][0], 0x1000,
                                mode64=True)
        self.assertFalse(ins["sim_supported"])

    def test_prefetchit_non_rip_is_nop(self):
        # 0F18 /7 非 RIP 相對維持 hint nop
        ins = M.decode_x86_insn(bytes.fromhex("0f1838"),
                                0x1000, mode64=True)
        self.assertEqual(ins["mnemonic"], "nop")


class TestCmpccxaddSim(unittest.TestCase):
    def _exec(self, sim, mn, word=32):
        insn = {"mnemonic": mn,
                "operands": [
                    ("mem", word, None, None, 1, 0x2000, None),
                    ("reg", 3, word), ("reg", 2, word)],
                "addr": 0x1000, "size": 5, "vector": True,
                "vex": True, "vex_w": word == 64,
                "sim_supported": True}
        err = M._r26c_exec_vex(sim, insn)
        self.assertIsNone(err)

    def test_equal_adds_and_returns_old(self):
        sim = FakeSim()
        sim.write_mem(0x2000, 32, 10)
        sim.regs[3] = 10  # reg1
        sim.regs[2] = 5   # reg2
        self._exec(sim, "cmpexadd")
        self.assertEqual(sim.read_mem(0x2000, 32), 15)
        self.assertEqual(sim.regs[3], 10)
        self.assertEqual(sim.flags["ZF"], 1)

    def test_not_equal_no_add(self):
        sim = FakeSim()
        sim.write_mem(0x2000, 32, 10)
        sim.regs[3] = 9
        sim.regs[2] = 5
        self._exec(sim, "cmpexadd")
        self.assertEqual(sim.read_mem(0x2000, 32), 10)
        self.assertEqual(sim.regs[3], 10)
        self.assertEqual(sim.flags["ZF"], 0)

    def test_below_condition(self):
        sim = FakeSim()
        sim.write_mem(0x2000, 32, 3)
        sim.regs[3] = 10  # mem < reg1 -> CF=1, cmpb 成立
        sim.regs[2] = 7
        self._exec(sim, "cmpbxadd")
        self.assertEqual(sim.read_mem(0x2000, 32), 10)
        self.assertEqual(sim.flags["CF"], 1)


class TestJumpTableR35C(unittest.TestCase):
    def test_sub_base_byte_index(self):
        data = bytearray(0x4000)
        data[0x2000:0x2005] = bytes([0, 1, 1, 2, 0])
        for i, t in enumerate((0x401100, 0x401200, 0x401300)):
            struct.pack_into("<Q", data, 0x3000 + 8 * i, t)
        pe = SimpleNamespace(
            data=bytes(data),
            va_to_offset=lambda va: va - 0x400000
            if 0x400000 <= va < 0x404000 else None)

        def ins(va, mn, ops):
            return {"addr": va, "mnemonic": mn, "operands": ops}
        seq = [
            ins(0x400FF0, "lea",
                [("reg", 2, 64),
                 ("mem", 64, None, None, 1, 0x402000, None)]),
            ins(0x400FF7, "sub",
                [("reg", 0, 32), ("imm", 10, 32)]),
            ins(0x400FFA, "cmp",
                [("reg", 0, 32), ("imm", 4, 32)]),
            ins(0x400FFD, "ja", [("rel", 0x401400)]),
            ins(0x401000, "movzx",
                [("reg", 0, 32),
                 ("mem", 8, 2, 0, 1, 0, None)]),
            ins(0x401005, "jmp",
                [("mem", 64, None, 0, 8, 0x403000, None)]),
        ]
        tables = M.detect_native_jump_tables(pe, seq)
        self.assertEqual(len(tables), 1)
        t = tables[0]
        self.assertEqual(t["case_base"], 10)
        self.assertEqual(t["form"],
                         "jmp_mem_qword_byte_index")
        self.assertEqual(t["case_targets"],
                         [0x401100, 0x401200, 0x401200,
                          0x401300, 0x401100])
        pseudo = M.format_jump_table_pseudo(tables)
        self.assertIn("Case 10:", pseudo[2])
        self.assertIn("Case 14:", pseudo[6])


class TestXrefR35C(unittest.TestCase):
    SRC = {"a.bas": "Public gCount As Long\n"
                    "Sub Inc()\n gCount = gCount + 1\n"
                    " Debug.Print gCount\nEnd Sub\n"}

    def test_global_references(self):
        r = M.find_global_references(self.SRC, "gCount")
        self.assertEqual(r["count"], 4)
        self.assertEqual(r["by_kind"],
                         {"declare": 1, "write": 1, "read": 2})

    def test_rename_session_undo_redo(self):
        sess = M.RenameSession(self.SRC)
        sess.rename("gCount", "gTotal")
        self.assertIn("gTotal", sess.sources["a.bas"])
        self.assertTrue(sess.undo())
        self.assertEqual(sess.sources, self.SRC)
        self.assertTrue(sess.redo())
        self.assertIn("gTotal", sess.sources["a.bas"])
        self.assertFalse(M.RenameSession(self.SRC).undo())

    def test_dotnet_xref_non_dotnet(self):
        r = M.dotnet_method_xref(b"MZ" + b"\0" * 100)
        self.assertFalse(r["is_dotnet"])


class TestResxR35C(unittest.TestCase):
    def test_typed_and_metadata(self):
        resx = """<root>
<alias name="Point" alias="System.Drawing.Point"/>
<data name="P1" type="System.Drawing.Point, System.Drawing">
<value>10, 20</value></data>
<data name="D1" type="System.Decimal">
<value>1.2300</value></data>
<data name="Bin" type="System.Byte[]">
<value>aGVsbG8=</value></data>
<metadata name="Designer" type="System.String">
<value>meta</value></metadata>
</root>"""
        r = M.parse_resx_text(resx)
        self.assertEqual(r["typed_count"], 2)
        self.assertEqual(r["entries"][0]["typed_value"],
                         {"x": 10, "y": 20})
        self.assertEqual(r["entries"][1]["typed_value"],
                         "1.2300")
        self.assertEqual(r["entries"][2]["decoded_len"], 5)
        self.assertEqual(len(r["metadata"]), 1)
        self.assertEqual(len(r["aliases"]), 1)


class TestApiLintClaimR35C(unittest.TestCase):
    def test_api_expanded_no_duplicates(self):
        audit = M.api_prototype_audit()
        self.assertGreaterEqual(audit["prototypes"], 1113 + 100)
        self.assertGreaterEqual(audit["dll_count"], 38)
        self.assertEqual(audit["raw_duplicate_names"], [])
        self.assertEqual(
            audit["vb_name_collisions"]["groups"], 0)
        for name in ("BCryptGenRandom", "WinHttpOpen",
                     "DwmFlush", "GdiplusStartup",
                     "SQLFetch", "ImmGetContext"):
            self.assertIsNotNone(M.api_prototype(name), name)

    def test_lint_block_pairing(self):
        bad = {"x.bas": "Sub A()\n If x Then\n  y = 1\n"
                        "End Sub\n"}
        self.assertGreater(
            M.vb_source_lint(bad)["error_count"], 0)
        good = {"x.bas": "Sub A()\n If x Then\n  y = 1\n"
                         " End If\n If y Then z = 2\n"
                         "End Sub\n"}
        self.assertEqual(
            M.vb_source_lint(good)["error_count"], 0)

    def test_packer_signatures_expanded(self):
        self.assertGreaterEqual(
            len(M._R21D_PACKER_SECTION_SIGS), 88)
        self.assertGreaterEqual(
            len(M._R21D_PACKER_STRING_SIGS), 42)

    def test_claim_audit(self):
        g = M.gap_audit_r35c()
        self.assertEqual(
            g["exceeds"] + g["meets"] + g["below"], 10)
        self.assertEqual(g["below"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)

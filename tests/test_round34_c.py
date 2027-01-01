#!/usr/bin/env python3
# 第三十四輪 C 線測試：矩陣 10 項「部分」補深。
# 只靜態分析、不執行樣本（自有模擬器 stub 除外）。
# 執行：python3 tests/test_round34_c.py（預設整合版
# work/vb6_tool.py，第三十四輪整合收尾改預設；VB6_TOOL 可指定副本）
import importlib.util
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r34c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r34c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class FakeSim:
    mode64 = True

    def __init__(self):
        self.xmm = [0] * 16
        self.mm = [0] * 8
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


def exec_insn(sim, mn, ops):
    insn = {"mnemonic": mn, "operands": ops, "addr": 0x1000,
            "size": 4, "vector": False, "sim_supported": True}
    note, stop = M._r25c_exec_common(sim, insn)
    assert stop is None, (mn, stop)
    return note


class TestDecodeR34C(unittest.TestCase):
    # 公開 opcode map 編碼（Intel SDM）
    CASES = [
        ("f3480f1e28", "rdsspq"), ("f30f1e28", "rdsspd"),
        ("f3480fae28", "incsspq"), ("f30faee8", "setssbsy"),
        ("f30fae30", "clrssbsy"), ("f3480faef0", "umonitor"),
        ("f3480f38f618", "wrss"), ("660f38f618", "wruss"),
        ("660f38f6c3", "adcx"),   # 66=adcx（舊版誤判 adox）
        ("f30f38f6c3", "adox"),   # F3=adox（舊版誤判 adcx）
        ("f3480faec0", "rdfsbase"), ("f3480faec8", "rdgsbase"),
        ("f3480faed0", "wrfsbase"), ("f3480faed8", "wrgsbase"),
        ("f30faee0", "ptwrite"), ("f3480faee0", "ptwrite"),
        ("660f01f1", "tpause"), ("f20f01f1", "umwait"),
        ("0f1c00", "cldemote"),
        ("0f1800", "prefetchnta"), ("0f1808", "prefetcht0"),
        ("0f1810", "prefetcht1"), ("0f1818", "prefetcht2"),
        ("f20f38fc18", "aadd"), ("f20f38f418", "aand"),
        ("f20f38f518", "axor"), ("f20f38f618", "aor"),
        ("0f01c5", "pconfig"), ("0f01c6", "wrmsrns"),
        ("f20f01c6", "rdmsrlist"), ("f30f01c6", "wrmsrlist"),
        ("660f01c8", "pbndkb"), ("0f01fa", "monitorx"),
        ("0f01fb", "mwaitx"), ("0f01fd", "rdpru"),
        ("f30f3af0c000", "hreset"),
    ]

    def test_decode_and_sim_supported(self):
        for hexs, mn in self.CASES:
            ins = M.decode_x86_insn(bytes.fromhex(hexs), 0x1000,
                                    mode64=True)
            self.assertEqual(ins["mnemonic"], mn, hexs)
            self.assertFalse(ins["unknown"], hexs)
            self.assertTrue(ins["sim_supported"], hexs)
            self.assertEqual(ins["size"],
                             len(bytes.fromhex(hexs)), hexs)

    def test_adcx_operand_size_not_16(self):
        ins = M.decode_x86_insn(bytes.fromhex("660f38f6c3"),
                                0x1000, mode64=True)
        self.assertEqual(ins["operands"][0][2], 32)
        ins = M.decode_x86_insn(bytes.fromhex("66480f38f6c3"),
                                0x1000, mode64=True)
        self.assertEqual(ins["mnemonic"], "adcx")
        self.assertEqual(ins["operands"][0][2], 64)


class TestSimR34C(unittest.TestCase):
    def test_wrss_rao_fsgsbase_rdssp(self):
        sim = FakeSim()
        sim.regs[3] = 0xDEADBEEF
        exec_insn(sim, "wrss",
                  [("mem", 32, None, None, 1, 0x2000, None),
                   ("reg", 3, 32)])
        self.assertEqual(sim.read_mem(0x2000, 32), 0xDEADBEEF)
        sim.write_mem(0x3000, 32, 10)
        sim.regs[3] = 5
        exec_insn(sim, "aadd",
                  [("mem", 32, None, None, 1, 0x3000, None),
                   ("reg", 3, 32)])
        self.assertEqual(sim.read_mem(0x3000, 32), 15)
        exec_insn(sim, "axor",
                  [("mem", 32, None, None, 1, 0x3000, None),
                   ("reg", 3, 32)])
        self.assertEqual(sim.read_mem(0x3000, 32), 15 ^ 5)
        sim.regs[0] = 0x7F000000
        exec_insn(sim, "wrfsbase", [("reg", 0, 64)])
        sim.regs[1] = 0
        exec_insn(sim, "rdfsbase", [("reg", 1, 64)])
        self.assertEqual(sim.regs[1], 0x7F000000)
        exec_insn(sim, "rdsspq", [("reg", 2, 64)])
        self.assertEqual(sim.regs[2], 0)


class TestJumpTableR34C(unittest.TestCase):
    def _pe(self):
        data = bytearray(0x4000)
        # dword 表 @0x402000（PIC 相對偏移）
        for i, t in enumerate((0x401100, 0x401200, 0x401300)):
            struct.pack_into("<i", data, 0x2000 + 4 * i,
                             t - 0x402000)
        # qword 表 @0x403000
        for i, t in enumerate((0x401100, 0x401200, 0x401300)):
            struct.pack_into("<Q", data, 0x3000 + 8 * i, t)
        return SimpleNamespace(
            data=bytes(data),
            va_to_offset=lambda va: va - 0x400000
            if 0x400000 <= va < 0x404000 else None)

    def _ins(self, va, mn, ops):
        return {"addr": va, "mnemonic": mn, "operands": ops}

    def test_qword_and_movsxd_pic(self):
        pe = self._pe()
        cmp_ja = [self._ins(0x401000, "cmp",
                            [("reg", 0, 32), ("imm", 2, 32)]),
                  self._ins(0x401003, "ja", [("rel", 0x401400)])]
        jmpq = self._ins(0x401005, "jmp",
                         [("mem", 64, None, 0, 8, 0x403000, None)])
        tables = M.detect_native_jump_tables(pe, cmp_ja + [jmpq])
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["form"], "jmp_mem_qword")
        self.assertEqual(tables[0]["targets"],
                         [0x401100, 0x401200, 0x401300])
        lea = self._ins(0x400FF0, "lea",
                        [("reg", 2, 64),
                         ("mem", 64, None, None, 1, 0x402000,
                          None)])
        movsxd = self._ins(0x401005, "movsxd",
                           [("reg", 1, 64),
                            ("mem", 32, 2, 0, 4, 0, None)])
        add = self._ins(0x40100A, "add",
                        [("reg", 1, 64), ("reg", 2, 64)])
        jmp = self._ins(0x40100D, "jmp", [("reg", 1, 64)])
        tables2 = M.detect_native_jump_tables(
            pe, [lea] + cmp_ja + [movsxd, add, jmp])
        self.assertEqual(len(tables2), 1)
        self.assertEqual(tables2[0]["form"], "movsxd_pic")
        self.assertEqual(tables2[0]["targets"],
                         [0x401100, 0x401200, 0x401300])


class TestApiPackerR34C(unittest.TestCase):
    def test_api_expanded(self):
        audit = M.api_prototype_audit()
        self.assertGreaterEqual(audit["prototypes"], 884 + 200)
        for name in ("ReadDirectoryChangesW", "HeapCreate",
                     "TlsAlloc", "GetConsoleWindow",
                     "InitializeSRWLock", "GetAncestor",
                     "RegisterRawInputDevices",
                     "GetTouchInputInfo", "InflateRect",
                     "CreateIoCompletionPort"):
            self.assertIsNotNone(M.api_prototype(name), name)

    def test_packer_new_sigs_and_audit(self):
        def synth_pe(sec_name):
            data = bytearray(0x400)
            data[0:2] = b"MZ"
            struct.pack_into("<I", data, 0x3C, 0x80)
            data[0x80:0x84] = b"PE\0\0"
            struct.pack_into("<HHIIIHH", data, 0x84,
                             0x14C, 1, 0, 0, 0, 0xE0, 0)
            struct.pack_into("<H", data, 0x98, 0x10B)
            sec = 0x98 + 0xE0
            raw = sec_name.encode()[:8]
            data[sec:sec + len(raw)] = raw
            struct.pack_into("<IIII", data, sec + 8,
                             0x100, 0x1000, 0x100, 0x200)
            return bytes(data)
        for sec, packer in ((".aspr01", "ASProtect"),
                            (".pklstb", "PKLite"),
                            (".npack", "nPack")):
            audit = M.packer_detection_audit(synth_pe(sec))
            names = [r["packer"] for r in audit["rows"]]
            self.assertIn(packer, names, sec)
            row = [r for r in audit["rows"]
                   if r["packer"] == packer][0]
            self.assertFalse(row["auto_unpack"])


class TestLintResxXrefR34C(unittest.TestCase):
    def test_lint(self):
        src = {"a.bas": (
            "Public Sub Foo()\nEnd Sub\n"
            "Public Sub Foo()\nEnd Function\n"
            "Declare Function Bar Lib \"x\" () As Long\n"
            "Declare Function Baz () As Long\n"
            + "x = " + "1" * 1100 + "\n")}
        r = M.vb_source_lint(src)
        kinds = [i["kind"] for i in r["issues"]]
        self.assertIn("duplicate_procedure", kinds)
        self.assertIn("end_mismatch", kinds)
        self.assertIn("declare_missing_lib", kinds)
        self.assertIn("line_too_long", kinds)
        clean = M.vb_source_lint(
            {"b.bas": "Public Sub Ok()\nEnd Sub\n"})
        self.assertEqual(clean["error_count"], 0)

    def test_resx_typed(self):
        text = ('<?xml version="1.0"?><root>'
                '<resheader name="resmimetype"><value>'
                'text/microsoft-resx</value></resheader>'
                '<data name="Count" type="System.Int32">'
                '<value>42</value></data>'
                '<data name="Flag" type="System.Boolean">'
                '<value>True</value></data>'
                '<data name="Ratio" type="System.Double">'
                '<value>1.5</value></data>'
                '<data name="Title"><value>你好</value></data>'
                '</root>')
        r = M.parse_resx_text(text)
        self.assertTrue(r["ok"])
        self.assertEqual(r["headers"]["resmimetype"],
                         "text/microsoft-resx")
        vals = {e["name"]: e["typed_value"]
                for e in r["entries"]}
        self.assertEqual(vals["Count"], 42)
        self.assertEqual(vals["Flag"], True)
        self.assertEqual(vals["Ratio"], 1.5)
        self.assertEqual(r["typed_count"], 3)

    def test_obfuscation_readiness_lint(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            out = Path(td) / "out"
            src.mkdir()
            (src / "Module1.bas").write_text(
                'Attribute VB_Name = "Module1"\n'
                'Public Sub HelloWorld()\n'
                '    MsgBox "secret text"\n'
                'End Sub\n', encoding="utf-8")
            M.obfuscate_vb_source_dir(str(src), str(out))
            r = M.obfuscation_compile_readiness(
                str(src), str(out))
            self.assertIn("lint", r)
            self.assertEqual(r["lint"]["error_count"], 0)


class TestGapAuditR34C(unittest.TestCase):
    def test_gap_audit(self):
        g = M.gap_audit_r34c()
        self.assertEqual(len(g["items"]), 10)
        self.assertEqual(g["partial"] + g["have"], 10)
        self.assertIn("付費版未實測",
                      M.format_gap_audit_r34c(g))


if __name__ == "__main__":
    unittest.main(verbosity=2)

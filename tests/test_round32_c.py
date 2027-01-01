#!/usr/bin/env python3
# 第三十二輪 C 線測試：矩陣 11 項「部分」補深。
# 只靜態分析、不執行樣本（自有模擬器 stub 除外）。
# 執行：VB6_TOOL=reports/round32_c_work/vb6_tool.py \
#       python3 tests/test_round32_c.py
import hashlib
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
    ROOT / "reports" / "round32_c_work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r32c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r32c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
M32 = 0xFFFFFFFF


def rol(v, n):
    return ((v << n) | (v >> (32 - n))) & M32


def ror(v, n):
    return ((v >> n) | (v << (32 - n))) & M32


def pack(ws):
    return (ws[0] << 96) | (ws[1] << 64) | (ws[2] << 32) | ws[3]


def unpack(v):
    return [(v >> 96) & M32, (v >> 64) & M32,
            (v >> 32) & M32, v & M32]


class FakeSim:
    """自有模擬器 stub（非執行樣本）。"""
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
            "size": 4, "vector": mn.startswith(("sha1", "sha256")),
            "sim_supported": True}
    note, stop = M._r25c_exec_common(sim, insn)
    assert stop is None, (mn, stop)
    return note


class TestDecodeR32C(unittest.TestCase):
    CASES = [
        ("0f38ccc800", "sha1rnds4"), ("0f38cbc8", "sha256rnds2"),
        ("0f38c8c8", "sha1nexte"), ("0f38c9c8", "sha1msg1"),
        ("0f38cac8", "sha1msg2"), ("0f38cdc8", "sha256msg1"),
        ("0f38cec8", "sha256msg2"),
        ("0f38f908", "movdiri"),
        ("f20f38f808", "enqcmd"),    # F2（舊版誤判 enqcmds）
        ("f30f38f808", "enqcmds"),   # F3（舊版誤判 enqcmd）
        ("660f38f808", "movdir64b"),  # 66 0F38 F8（舊版誤作 F9）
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


class TestShaSimR32C(unittest.TestCase):
    def test_sha1_full_block_vs_hashlib(self):
        msg = b"abc"
        block = msg + b"\x80" + b"\0" * 52 \
            + struct.pack(">Q", len(msg) * 8)
        w = list(struct.unpack(">16I", block))
        for i in range(16, 80):
            w.append(rol(w[i - 3] ^ w[i - 8] ^ w[i - 14]
                         ^ w[i - 16], 1))
        h = [0x67452301, 0xEFCDAB89, 0x98BADCFE,
             0x10325476, 0xC3D2E1F0]
        a, b, c, d, e = h
        sim = FakeSim()
        for g in range(20):
            sim.xmm[1] = pack([a, b, c, d])
            sim.xmm[2] = pack([(e + w[4 * g]) & M32,
                               w[4 * g + 1], w[4 * g + 2],
                               w[4 * g + 3]])
            e_next = rol(a, 30)
            exec_insn(sim, "sha1rnds4",
                      [("xmm", 1, 128), ("xmm", 2, 128),
                       ("imm", g // 5, 8)])
            a, b, c, d = unpack(sim.xmm[1])
            e = e_next
        digest = struct.pack(
            ">5I", *[(x + y) & M32
                     for x, y in zip(h, [a, b, c, d, e])])
        self.assertEqual(digest, hashlib.sha1(msg).digest())

    def test_sha256_full_block_vs_hashlib(self):
        msg = b"abc"
        block = msg + b"\x80" + b"\0" * 52 \
            + struct.pack(">Q", len(msg) * 8)
        w = list(struct.unpack(">16I", block))
        for i in range(16, 64):
            s0 = ror(w[i - 15], 7) ^ ror(w[i - 15], 18) \
                ^ (w[i - 15] >> 3)
            s1 = ror(w[i - 2], 17) ^ ror(w[i - 2], 19) \
                ^ (w[i - 2] >> 10)
            w.append((w[i - 16] + s0 + w[i - 7] + s1) & M32)
        K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
             0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
             0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
             0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
             0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
             0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
             0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
             0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
             0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
             0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
             0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
             0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
             0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
             0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
             0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
             0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]
        h = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
             0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
        abef = [h[0], h[1], h[4], h[5]]
        cdgh = [h[2], h[3], h[6], h[7]]
        sim = FakeSim()
        for g in range(32):
            sim.xmm[0] = ((w[2 * g] + K[2 * g]) & M32) \
                | (((w[2 * g + 1] + K[2 * g + 1]) & M32) << 32)
            sim.xmm[1] = pack(cdgh)
            sim.xmm[2] = pack(abef)
            exec_insn(sim, "sha256rnds2",
                      [("xmm", 1, 128), ("xmm", 2, 128)])
            cdgh, abef = abef, unpack(sim.xmm[1])
        final = [abef[0], abef[1], cdgh[0], cdgh[1],
                 abef[2], abef[3], cdgh[2], cdgh[3]]
        digest = struct.pack(
            ">8I", *[(x + y) & M32 for x, y in zip(h, final)])
        self.assertEqual(digest, hashlib.sha256(msg).digest())

    def test_msg_schedule_helpers(self):
        sim = FakeSim()
        # sha1nexte: 首 dword += rol(A,30)
        sim.xmm[1] = pack([0x80000000, 1, 2, 3])
        sim.xmm[2] = pack([10, 20, 30, 40])
        exec_insn(sim, "sha1nexte",
                  [("xmm", 1, 128), ("xmm", 2, 128)])
        self.assertEqual(unpack(sim.xmm[1])[0],
                         (10 + rol(0x80000000, 30)) & M32)
        # sha1msg1/msg2、sha256msg1/msg2 對照公開公式
        sim.xmm[1] = pack([1, 2, 3, 4])
        sim.xmm[2] = pack([5, 6, 7, 8])
        exec_insn(sim, "sha1msg1",
                  [("xmm", 1, 128), ("xmm", 2, 128)])
        self.assertEqual(unpack(sim.xmm[1]),
                         [3 ^ 1, 4 ^ 2, 5 ^ 3, 6 ^ 4])
        sim.xmm[1] = pack([10, 20, 30, 40])
        sim.xmm[2] = pack([1, 2, 3, 4])
        exec_insn(sim, "sha1msg2",
                  [("xmm", 1, 128), ("xmm", 2, 128)])
        o0, o1, o2 = rol(10 ^ 2, 1), rol(20 ^ 3, 1), rol(30 ^ 4, 1)
        self.assertEqual(unpack(sim.xmm[1]),
                         [o0, o1, o2, rol(40 ^ o0, 1)])


class TestMovdirSimR32C(unittest.TestCase):
    def test_movdiri_movdir64b_enqcmd(self):
        sim = FakeSim()
        sim.regs[0] = 0xDEADBEEF
        exec_insn(sim, "movdiri",
                  [("mem", 32, None, None, 1, 0x2000, None),
                   ("reg", 0, 32)])
        self.assertEqual(sim.read_mem(0x2000, 32), 0xDEADBEEF)
        # movdir64b: reg=目的位址, mem=64B 來源
        for i in range(64):
            sim.mem[0x3000 + i] = i
        sim.regs[3] = 0x4000
        exec_insn(sim, "movdir64b",
                  [("reg", 3, 64),
                   ("mem", 512, None, None, 1, 0x3000, None)])
        self.assertEqual(
            bytes(sim.mem[0x4000 + i] for i in range(64)),
            bytes(range(64)))
        # enqcmd 無裝置: ZF=1 retry、store 丟棄
        sim.flags["CF"] = 1
        exec_insn(sim, "enqcmd",
                  [("reg", 3, 64),
                   ("mem", 512, None, None, 1, 0x3000, None)])
        self.assertEqual(sim.flags["ZF"], 1)
        self.assertEqual(sim.flags["CF"], 0)
        # 未對齊目的 -> fault 停止
        sim.regs[3] = 0x4004
        insn = {"mnemonic": "movdir64b",
                "operands": [("reg", 3, 64),
                             ("mem", 512, None, None, 1,
                              0x3000, None)],
                "addr": 0x1000, "size": 5, "vector": False,
                "sim_supported": True}
        _note, stop = M._r25c_exec_common(sim, insn)
        self.assertEqual(stop[0], "fault")


class TestJumpTableR32C(unittest.TestCase):
    def _pe(self):
        data = bytearray(0x3000)
        for i, t in enumerate((0x401100, 0x401200, 0x401300)):
            struct.pack_into("<I", data, 0x2000 + 4 * i, t)
        return SimpleNamespace(
            data=bytes(data),
            va_to_offset=lambda va: va - 0x400000
            if 0x400000 <= va < 0x403000 else None)

    def _ins(self, va, mn, ops):
        return {"addr": va, "mnemonic": mn, "operands": ops}

    def test_mov_jmp_reg_and_lea_variant(self):
        pe = self._pe()
        cmp_ja = [self._ins(0x401000, "cmp",
                            [("reg", 0, 32), ("imm", 2, 32)]),
                  self._ins(0x401003, "ja", [("rel", 0x401400)])]
        mov = self._ins(0x401005, "mov",
                        [("reg", 1, 32),
                         ("mem", 32, None, 0, 4, 0x402000, None)])
        jmp = self._ins(0x40100C, "jmp", [("reg", 1, 32)])
        tables = M.detect_native_jump_tables(
            pe, cmp_ja + [mov, jmp])
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["form"], "mov_jmp_reg")
        self.assertEqual(tables[0]["targets"],
                         [0x401100, 0x401200, 0x401300])
        lea = self._ins(0x400FF0, "lea",
                        [("reg", 2, 32),
                         ("mem", 32, None, None, 1, 0x402000,
                          None)])
        mov2 = self._ins(0x401005, "mov",
                         [("reg", 1, 32),
                          ("mem", 32, 2, 0, 4, 0, None)])
        tables2 = M.detect_native_jump_tables(
            pe, [lea] + cmp_ja + [mov2, jmp])
        self.assertEqual(len(tables2), 1)
        self.assertEqual(tables2[0]["form"], "lea_mov_jmp_reg")


class TestApiR32C(unittest.TestCase):
    def test_expanded_prototypes(self):
        audit = M.api_prototype_audit()
        self.assertGreaterEqual(audit["prototypes"], 884)
        self.assertGreaterEqual(audit["dll_count"], 29)
        for name in ("VirtualAllocEx", "WriteProcessMemory",
                     "CreateRemoteThread", "DeviceIoControl",
                     "RegisterClassExA", "CreateCaret",
                     "BeginPath", "FillRgn", "midiOutOpen",
                     "WinVerifyTrust", "DnsQuery_A",
                     "NetShareEnum", "GetUserNameExA"):
            self.assertIsNotNone(M.api_prototype(name), name)
        p = M.api_prototype("VirtualAllocEx")
        self.assertEqual(p["dll"], "kernel32")
        self.assertEqual(len(p["params"]), 5)


class TestXrefRenameR32C(unittest.TestCase):
    def test_rename_across_sources_collision(self):
        src = {"a.bas": "Sub Foo()\n Bar 1\nEnd Sub\n",
               "b.bas": "' Bar 註解\nx = \"Bar\"\nCall Bar\n"}
        out = M.rename_identifier_in_sources(src, "Bar", "Baz")
        self.assertEqual(out["total"], 2)
        self.assertIn('"Bar"', out["sources"]["b.bas"])
        with self.assertRaises(ValueError):
            M.rename_identifier_in_sources(
                {"a.bas": "Dim Baz\nBar\n"}, "Bar", "Baz")


class TestResxPackerObfR32C(unittest.TestCase):
    def test_resx(self):
        text = ('<?xml version="1.0"?><root>'
                '<data name="Title" xml:space="preserve">'
                '<value>你好</value></data>'
                '<data name="Icon" type="System.Drawing.Icon" '
                'mimetype="application/x-microsoft.net.'
                'object.bytearray.base64"><value>AAAA</value>'
                '</data></root>')
        r = M.parse_resx_text(text)
        self.assertTrue(r["ok"])
        self.assertEqual((r["count"], r["string_count"],
                          r["binary_count"]), (2, 1, 1))
        self.assertEqual(r["entries"][0]["value"], "你好")
        self.assertIsNone(r["entries"][1]["value"])
        self.assertFalse(M.parse_resx_text("<root>")["ok"])

    def test_baml_serializer_support(self):
        s = M.baml_serializer_support()
        self.assertEqual(s["decoded_count"], 11)
        self.assertEqual(s["detect_only_count"], 2)

    def test_packer_audit_synthetic_section(self):
        # 合成 PE：區段名 .svkp（僅偵測簽名驗證）
        data = bytearray(0x400)
        data[0:2] = b"MZ"
        struct.pack_into("<I", data, 0x3C, 0x80)
        data[0x80:0x84] = b"PE\0\0"
        struct.pack_into("<HHIIIHH", data, 0x84,
                         0x14C, 1, 0, 0, 0, 0xE0, 0)
        struct.pack_into("<H", data, 0x98, 0x10B)
        sec = 0x98 + 0xE0
        data[sec:sec + 5] = b".svkp"
        struct.pack_into("<IIII", data, sec + 8,
                         0x100, 0x1000, 0x100, 0x200)
        audit = M.packer_detection_audit(bytes(data))
        names = [r["packer"] for r in audit["rows"]]
        self.assertIn("SVKP", names)
        row = [r for r in audit["rows"]
               if r["packer"] == "SVKP"][0]
        self.assertFalse(row["auto_unpack"])

    def test_obfuscation_readiness(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            out = Path(td) / "out"
            src.mkdir()
            (src / "Module1.bas").write_text(
                'Attribute VB_Name = "Module1"\n'
                'Public Declare Function GetTickCount Lib '
                '"kernel32" () As Long\n'
                'Public Sub HelloWorld()\n'
                '    MsgBox "secret text"\n'
                'End Sub\n', encoding="utf-8")
            M.obfuscate_vb_source_dir(str(src), str(out))
            r = M.obfuscation_compile_readiness(
                str(src), str(out))
            self.assertTrue(r["declares_preserved"])
            self.assertEqual(r["declares_src"], 1)
            self.assertIn("非真編譯", r["note"])


class TestGapAuditR32C(unittest.TestCase):
    def test_gap_audit(self):
        g = M.gap_audit_r32c()
        self.assertEqual(len(g["items"]), 11)
        self.assertEqual(g["partial"] + g["have"], 11)
        text = M.format_gap_audit_r32c(g)
        self.assertIn("付費版未實測", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)

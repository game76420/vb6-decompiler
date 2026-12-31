#!/usr/bin/env python3
# 第二十五輪 C 線：Native Tracing 補深（MMX/SSE 子集、FPU 補齊）
# + x64 模擬基礎。合成 x86/x64 位元組 + 合成 PE32+ fixture + CLI。
# 全部只靜態分析/模擬，不執行樣本真碼。
# 執行：python3 reports/round25_c_work/test_round25_c.py
# 整合後以 VB6_TOOL=work/vb6_tool.py 執行同一測試。
import importlib.util
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 第二十五輪整合：tests/ 下 ROOT 為專案根、預設整合版 work/。
ROOT = HERE.parent if HERE.name == "tests" else HERE.parent.parent
_candidates = [
    ROOT / "work" / "vb6_tool.py",
    HERE / "vb6_tool.py",
    ROOT / "reports" / "round25_c_work" / "vb6_tool.py",
]
TOOL = Path(os.environ.get("VB6_TOOL") or next(
    (p for p in _candidates if p.exists()), _candidates[-1]))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r25c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r25c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
hx = bytes.fromhex
DATA_VA = 0x404000


def trace32(code, data=None, **kw):
    regions = [(DATA_VA, data, False)] if data else None
    return M.trace_native_bytes(code, extra_regions=regions, **kw)


class TestMMX(unittest.TestCase):
    def test_mmx_paddb_movd(self):
        # movq mm0,[DATA]; paddb mm0,mm0; movd eax,mm0; emms; ret
        code = hx("0f6f0500404000" "0ffcc0" "0f7ec0" "0f77" "c3")
        r = trace32(code, bytes([1, 2, 3, 4, 5, 6, 7, 8]))
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["mm_regs"][0], 0x100E0C0A08060402)
        self.assertEqual(r["regs"]["eax"], 0x08060402)

    def test_mmx_packuswb_punpck(self):
        # movq mm0,[DATA] (words 300,-5,100,0)
        # packuswb mm0,mm0 -> bytes sat 255,0,100,0,255,0,100,0
        # movd eax,mm0 -> 0x006400ff
        data = struct.pack("<4h", 300, -5, 100, 0)
        code = hx("0f6f0500404000" "0f67c0" "0f7ec0" "c3")
        r = trace32(code, data)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 0x006400FF)
        # punpcklbw: mm0 bytes 1..8, mm1=mm0 -> 1,1,2,2,3,3,4,4
        code2 = hx("0f6f0500404000" "0f6fc8" "0f60c1" "0f7ec0"
                   "c3")
        r2 = trace32(code2, bytes([1, 2, 3, 4, 5, 6, 7, 8]))
        self.assertEqual(r2["regs"]["eax"], 0x02020101)

    def test_mmx_shift_imm_and_psadbw(self):
        # movq mm0,[DATA]=0x0002000200020002; psllw mm0,3
        # movd eax,mm0 -> 0x00100010
        data = struct.pack("<4H", 2, 2, 2, 2)
        code = hx("0f6f0500404000" "0f71f003" "0f7ec0" "c3")
        r = trace32(code, data)
        self.assertEqual(r["regs"]["eax"], 0x00100010)
        # psadbw mm0,mm0 -> 0
        code2 = hx("0f6f0500404000" "0ff6c0" "0f7ec0" "c3")
        r2 = trace32(code2, bytes(range(8)))
        self.assertEqual(r2["regs"]["eax"], 0)


class TestSSE(unittest.TestCase):
    def test_sse_addps_movmskps(self):
        data = struct.pack("<4f", 1.0, -2.0, 3.0, -4.0)
        code = hx("0f280500404000" "0f58c0" "0f50c0" "c3")
        r = trace32(code, data)
        self.assertEqual(r["status"], "returned")
        lanes = struct.unpack(
            "<4f", struct.pack("<Q", r["xmm_regs"][0]
                               & 0xFFFFFFFFFFFFFFFF)
            + struct.pack("<Q", r["xmm_regs"][0] >> 64))
        self.assertEqual(lanes, (2.0, -4.0, 6.0, -8.0))
        self.assertEqual(r["regs"]["eax"], 0b1010)

    def test_sse2_paddd_pshufd(self):
        # movdqa xmm0,[DATA] dwords 1,2,3,4; paddd xmm0,xmm0
        # pshufd xmm0,xmm0,0x1b (reverse); movd eax,xmm0 -> 8
        data = struct.pack("<4I", 1, 2, 3, 4)
        code = hx("660f6f0500404000" "660ffec0"
                  "660f70c01b" "660f7ec0" "c3")
        r = trace32(code, data)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 8)

    def test_sse_scalar_ss_sd_cvt(self):
        # movss xmm0,[DATA]=2.5f; cvtss2si eax,xmm0 -> 2 (even)
        # movsd xmm1,[DATA+8]=3.5; cvtsd2si ecx,xmm1 -> 4
        data = struct.pack("<f", 2.5) + b"\0" * 4 \
            + struct.pack("<d", 3.5)
        code = hx("f30f100500404000" "f30f2dc0"
                  "f20f100d08404000" "f20f2dc9" "c3")
        r = trace32(code, data)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 2)
        self.assertEqual(r["regs"]["ecx"], 4)

    def test_sse_comiss_flags(self):
        # movss xmm0,[DATA]=1.0; comiss xmm0,[DATA+4]=2.0
        # -> CF=1,ZF=0; setb al; movzx eax,al -> 1
        data = struct.pack("<2f", 1.0, 2.0)
        code = hx("f30f100500404000" "0f2f0504404000"
                  "0f92c0" "0fb6c0" "c3")
        r = trace32(code, data)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 1)

    def test_ssse3_pshufb_sse4_pmovzx(self):
        # movdqa xmm0,[DATA] bytes 10..25
        # movdqa xmm1,[DATA+16] idx 15,14,...,0
        # pshufb xmm0,xmm1 -> reverse; movd eax,xmm0
        data = bytes(range(10, 26)) + bytes(range(15, -1, -1))
        code = hx("660f6f0500404000" "660f6f0d10404000"
                  "660f3800c1" "660f7ec0" "c3")
        r = trace32(code, data)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"],
                         int.from_bytes(bytes([25, 24, 23, 22]),
                                        "little"))
        # pmovzxbw xmm0,[DATA] bytes 1,2,3,4.. -> words
        code2 = hx("660f38300500404000"
                   "660f7ec0" "c3")
        r2 = trace32(code2, bytes([1, 2, 3, 4, 5, 6, 7, 8]))
        self.assertEqual(r2["regs"]["eax"], 0x00020001)

    def test_sse_unsupported_aes_marked(self):
        # 第二十六輪 C：AES 已模擬（見 round26_c_diag）
        code = hx("660f38dbc0" "c3")  # aesimc xmm0,xmm0
        r = trace32(code)
        self.assertEqual(r["status"], "returned")
        insn = M.decode_x86_insn(hx("660f38dbc0"), 0x401000)
        self.assertEqual(insn["mnemonic"], "aesimc")
        self.assertTrue(insn["sim_supported"])
        self.assertFalse(insn["unknown"])


class TestFPUCompletion(unittest.TestCase):
    def test_fpu_constants_sqrt_frndint(self):
        # fldpi; fld1; fld1; faddp (2); fsqrt; frndint
        # fistp [DATA]; mov eax,[DATA] -> 1 ; pi 留在堆疊
        code = hx("d9eb" "d9e8" "d9e8" "dec1" "d9fa" "d9fc"
                  "db1d00404000" "a100404000" "c3")
        r = trace32(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 1)
        self.assertAlmostEqual(r["fpu_stack"][-1],
                               3.141592653589793)

    def test_fpu_transcendental_fptan_fsin(self):
        # fldz; fptan -> tan0=0, push 1 -> ST0=1,ST1=0
        # fistp [DATA]; mov eax,[DATA] -> 1
        code = hx("d9ee" "d9f2" "db1d00404000"
                  "a100404000" "c3")
        r = trace32(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 1)
        self.assertEqual(r["fpu_stack"], [0.0])
        # fldz; fsin; fistp -> 0
        code2 = hx("d9ee" "d9fe" "db1d00404000"
                   "a100404000" "c3")
        self.assertEqual(trace32(code2)["regs"]["eax"], 0)

    def test_fpu_fist_rounding_vs_fisttp(self):
        # 2.5f: fistp -> 2（最近偶數）；fisttp -> 2（截斷）
        # 3.5f: fistp -> 4；fisttp -> 3
        for val, fist_exp, tp_exp in ((2.5, 2, 2), (3.5, 4, 3)):
            data = struct.pack("<f", val)
            code = hx("d90500404000" "db1d00404000"
                      "a100404000" "c3")
            self.assertEqual(trace32(code, data)["regs"]["eax"],
                             fist_exp)
            code_tp = hx("d90500404000" "db0d00404000"
                         "a100404000" "c3")
            self.assertEqual(
                trace32(code_tp, data)["regs"]["eax"], tp_exp)

    def test_fpu_fcmov_and_bcd(self):
        # xor eax,eax; cmp eax,1 -> CF=1
        # fld1; fldz; fcmovb st,st(1) -> ST0=1
        # fistp [DATA]; mov eax,[DATA] -> 1
        code = hx("31c0" "83f801" "d9e8" "d9ee" "dac1"
                  "db1d00404000" "a100404000" "c3")
        r = trace32(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 1)
        # fbld BCD 12345; fistp [DATA]; mov eax -> 12345
        bcd = bytes([0x45, 0x23, 0x01, 0, 0, 0, 0, 0, 0, 0])
        code2 = hx("df2500404000" "db1d00404000"
                   "a100404000" "c3")
        r2 = trace32(code2, bcd)
        self.assertEqual(r2["regs"]["eax"], 12345)


class TestX64Sim(unittest.TestCase):
    def test_x64_rex_r8_r15_zero_extend(self):
        # mov rax,rcx; add rax,r8; mov r15,rax; xor eax,eax
        # (零擴展); mov rax,r15; ret  args rcx=40,r8=2
        code = hx("4889c8" "4c01c0" "4989c7" "31c0"
                  "4c89f8" "c3")
        r = M.trace_x64_bytes(code, stack_args=[40, 0, 2, 0])
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["rax"], 42)
        self.assertEqual(r["regs"]["r15"], 42)

    def test_x64_rip_relative_and_imm64(self):
        # mov rax,[rip+1]; ret; dq 0x1122334455667788
        code = hx("488b0501000000" "c3" "8877665544332211")
        r = M.trace_x64_bytes(code)
        self.assertEqual(r["regs"]["rax"], 0x1122334455667788)
        # movabs r9, imm64; mov rax,r9; ret
        code2 = hx("49b98877665544332211" "4c89c8" "c3")
        r2 = M.trace_x64_bytes(code2)
        self.assertEqual(r2["regs"]["rax"], 0x1122334455667788)

    def test_x64_call_stub_iat_and_internal(self):
        # call internal (+6); add rax,1; ret; internal: mov eax,41; ret
        code = hx("e806000000" "4883c001" "c3"
                  "90" "b829000000" "c3")
        # 修正偏移: call 在 0, 下一指令 5, internal 在 5+3+1+1=10
        code = hx("e805000000" "4883c001" "c3" "b829000000" "c3")
        r = M.trace_x64_bytes(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["rax"], 42)
        # call [rip+0] IAT stub: slot 在 code 後
        base = 0x140001000
        code2 = hx("ff1500000000" "c3") + struct.pack("<Q", 0)
        slot = base + 6 + 1  # call size6, rip=base+6, disp0
        # slot 實際在 base+7（ret 後）；disp=1
        code2 = hx("ff1501000000" "c3") + struct.pack("<Q", 0)
        r2 = M.trace_x64_bytes(
            code2, base_va=base, stub_spec="*=0x2a",
            iat_map={slot: ("KERNEL32.DLL", "GetTickCount")})
        self.assertEqual(r2["status"], "returned")
        self.assertEqual(r2["regs"]["rax"], 0x2A)
        self.assertEqual(r2["stub_calls"][0]["name"],
                         "KERNEL32.DLL.GetTickCount")

    def test_x64_sse_and_movsxd(self):
        # movsxd rax, ecx (rcx=-5 as 32-bit) ; ret
        code = hx("4863c1" "c3")
        r = M.trace_x64_bytes(code, stack_args=[0xFFFFFFFB])
        self.assertEqual(r["regs"]["rax"], 0xFFFFFFFFFFFFFFFB)
        # SSE in x64: pxor xmm0,xmm0; movdqa xmm1,xmm0; ret
        code2 = hx("660fefc0" "660f6fc8" "c3")
        r2 = M.trace_x64_bytes(code2)
        self.assertEqual(r2["status"], "returned")
        self.assertEqual(r2["xmm_regs"][0], 0)

    def test_x64_unsupported_syscall_vex(self):
        r = M.trace_x64_bytes(hx("0f05" "c3"))  # syscall
        self.assertEqual(r["status"], "unsupported")
        # 第二十六輪 C：VEX/AVX 已模擬，vzeroupper 已支援
        insn = M.decode_x86_insn(hx("c5f877"), 0x140001000,
                                 mode64=True)
        self.assertEqual(insn["mnemonic"], "vzeroupper")
        self.assertEqual(insn["size"], 3)
        self.assertTrue(insn["sim_supported"])
        r2 = M.trace_x64_bytes(hx("c5f877" "c3"))
        self.assertEqual(r2["status"], "returned")

    def test_x64_partial_regs_ah_spl(self):
        # mov rax,-1; mov al,0; ret -> rax=...ff00
        code = hx("48c7c0ffffffff" "b000" "c3")
        r = M.trace_x64_bytes(code)
        self.assertEqual(r["regs"]["rax"], 0xFFFFFFFFFFFFFF00)
        # mov eax,0x1234; mov ah,0x56; ret -> eax=0x5634
        code2 = hx("b834120000" "b456" "c3")
        r2 = M.trace_x64_bytes(code2)
        self.assertEqual(r2["regs"]["rax"], 0x5634)


def make_pe64(code: bytes) -> bytes:
    """合成 PE32+：.text（code）+ .idata（KERNEL32.ExitProcess）。"""
    hdr = 0x200
    opt_size = 0xF0
    text_rva, text_raw = 0x1000, 0x200
    idata_rva, idata_raw = 0x2000, 0x400
    data = bytearray(0x600)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 0x84,
                     0x8664, 2, 0, 0, 0, opt_size, 0x0022)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<I", data, opt + 16, text_rva)
    struct.pack_into("<Q", data, opt + 24, 0x140000000)
    struct.pack_into("<I", data, opt + 32, 0x1000)
    struct.pack_into("<I", data, opt + 36, 0x200)
    struct.pack_into("<I", data, opt + 56, 0x3000)
    struct.pack_into("<H", data, opt + 68, 3)
    struct.pack_into("<I", data, opt + 108, 16)
    # import directory @ opt+112+8
    struct.pack_into("<II", data, opt + 120, idata_rva, 0x50)
    sec = opt + opt_size
    for k, (name, va, raw, chars) in enumerate((
            (b".text", text_rva, text_raw, 0x60000020),
            (b".idata", idata_rva, idata_raw, 0xC0000040))):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8,
                         0x1000, va, 0x200, raw)
        struct.pack_into("<I", data, o + 36, chars)
    data[text_raw:text_raw + len(code)] = code
    # import descriptor: ILT=id+0x28, name=id+0x40, IAT=id+0x30
    struct.pack_into("<IIIII", data, idata_raw,
                     idata_rva + 0x28, 0, 0,
                     idata_rva + 0x40, idata_rva + 0x30)
    struct.pack_into("<Q", data, idata_raw + 0x28,
                     idata_rva + 0x50)
    struct.pack_into("<Q", data, idata_raw + 0x30,
                     idata_rva + 0x50)
    data[idata_raw + 0x40:idata_raw + 0x40 + 13] = \
        b"KERNEL32.DLL\0"
    struct.pack_into("<H", data, idata_raw + 0x50, 0)
    data[idata_raw + 0x52:idata_raw + 0x52 + 12] = \
        b"ExitProcess\0"
    return bytes(data)


class TestX64PEAndCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), *args],
            capture_output=True, text=True, timeout=120)

    def test_trace_x64_pe_entry_stub(self):
        # 入口: sub rsp,0x28; call [rip+disp -> IAT]; add rsp,0x28; ret
        # IAT VA=0x140002030, call 在 0x140001004 size6
        disp = 0x140002030 - (0x140001004 + 6)
        code = hx("4883ec28") + b"\xff\x15" \
            + struct.pack("<i", disp) + hx("4883c428" "c3")
        data = make_pe64(code)
        r = M.trace_x64_for_pe_data(data, stub_spec="*=7")
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["rax"], 7)
        self.assertEqual(r["stub_calls"][0]["name"],
                         "KERNEL32.DLL.ExitProcess")

    def test_cli_x64_trace(self):
        code = hx("4883ec28" "31c0" "4883c428" "c3")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x64.exe"
            p.write_bytes(make_pe64(code))
            r = self.run_cli(str(p), "--x64-trace")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("x64 Tracing", r.stdout)
            self.assertIn("returned", r.stdout)
            # native-trace 對 x64 仍明標拒絕並指向 --x64-trace
            r2 = self.run_cli(str(p), "--native-trace",
                              "0x140001000")
            self.assertEqual(r2.returncode, 1)
            self.assertIn("僅支援", r2.stderr)
            self.assertIn("--x64-trace", r2.stderr)


class TestDecodeRegression(unittest.TestCase):
    def test_decode_mmx_sse_names(self):
        cases = [
            ("0ffcc0", "paddb"), ("660ffec0", "paddd"),
            ("0f58c0", "addps"), ("660f58c0", "addpd"),
            ("f30f58c0", "addss"), ("f20f58c0", "addsd"),
            ("0f6fc0", "movq"), ("660f6fc0", "movdqa"),
            ("f30f6fc0", "movdqu"), ("d9fa", "fsqrt"),
            ("4863c1", "movsxd"), ("f30f1efa", "endbr64"),
        ]
        for hexs, name in cases:
            insn = M.decode_x86_insn(hx(hexs), 0x140001000,
                                     mode64=True)
            self.assertEqual(insn["mnemonic"], name, hexs)
            self.assertFalse(insn["unknown"], hexs)


if __name__ == "__main__":
    unittest.main(verbosity=2)

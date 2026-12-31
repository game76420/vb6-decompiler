#!/usr/bin/env python3
# 第二十四輪 B 線：Native Tracing 模擬第一期 + x64 反組譯基礎。
# 合成 x86/x64 位元組（迴圈/呼叫 stub/條件跳/旗標/堆疊/記憶體）
# + 合成 PE32+ fixture（區段/匯入/入口/RIP 相對 IAT）+ CLI。
# 全部只靜態分析/模擬，不執行樣本真碼。
# 執行：python3 tests/test_round24_b.py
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
ROOT = HERE.parent
_candidates = [
    HERE / "vb6_tool.py",
    ROOT / "reports" / "round24_b_work" / "vb6_tool.py",
    ROOT / "work" / "vb6_tool.py",
]
TOOL = Path(os.environ.get("VB6_TOOL") or next(
    (p for p in _candidates if p.exists()), _candidates[-1]))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r24b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r24b"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
hx = bytes.fromhex


def make_pe64(code: bytes, imports=True) -> bytes:
    """合成 PE32+：.text（code）+ .idata（KERNEL32.ExitProcess）。"""
    hdr = 0x200
    opt_size = 0xF0
    text_rva, text_raw = 0x1000, 0x200
    idata_rva, idata_raw = 0x2000, 0x400
    image_base = 0x140000000
    data = bytearray(0x600)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    pe = 0x80
    data[pe:pe + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, pe + 4,
                     0x8664, 2, 0, 0, 0, opt_size, 0x0022)
    opt = pe + 24
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<I", data, opt + 16, text_rva)      # entry
    struct.pack_into("<Q", data, opt + 24, image_base)
    struct.pack_into("<II", data, opt + 32, 0x1000, 0x200)
    struct.pack_into("<I", data, opt + 56, 0x3000)
    struct.pack_into("<H", data, opt + 68, 3)             # subsystem
    struct.pack_into("<I", data, opt + 108, 16)           # num dirs
    if imports:
        # import dir (index1) @ opt+112+8
        struct.pack_into("<II", data, opt + 112 + 8, idata_rva, 0x80)
    sec = opt + opt_size
    for k, (name, va, raw, chars) in enumerate([
            (b".text", text_rva, text_raw, 0x60000020),
            (b".idata", idata_rva, idata_raw, 0xC0000040)]):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, 0x200, va, 0x200, raw)
        struct.pack_into("<I", data, o + 36, chars)
    data[text_raw:text_raw + len(code)] = code
    if imports:
        # descriptor @ idata: ILT=+0x40, name=+0x60, IAT=+0x50
        struct.pack_into("<IIIII", data, idata_raw,
                         idata_rva + 0x40, 0, 0,
                         idata_rva + 0x60, idata_rva + 0x50)
        # ILT/IAT 一筆 -> hint/name @ +0x80
        struct.pack_into("<Q", data, idata_raw + 0x40,
                         idata_rva + 0x80)
        struct.pack_into("<Q", data, idata_raw + 0x50,
                         idata_rva + 0x80)
        data[idata_raw + 0x60:idata_raw + 0x60 + 13] = \
            b"KERNEL32.dll\0"
        struct.pack_into("<H", data, idata_raw + 0x80, 0x123)
        data[idata_raw + 0x82:idata_raw + 0x82 + 12] = \
            b"ExitProcess\0"
    return bytes(data)


class TestNativeTraceSynthetic(unittest.TestCase):
    def test_loop_sum(self):
        # xor eax,eax; mov ecx,10; L:add eax,ecx; dec ecx; jne L; ret
        code = hx("31c0" "b90a000000" "01c8" "49" "75fb" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 55)
        self.assertEqual(r["regs"]["ecx"], 0)
        self.assertEqual(r["stats"]["executed"], 33)
        self.assertEqual(r["stats"]["distinct_vas"], 6)
        self.assertEqual(r["stats"]["unsupported"], 0)

    def test_conditional_jump_taken_and_not(self):
        # mov eax,5; cmp eax,5; je +3; mov eax,0; ret
        code = hx("b805000000" "83f805" "7403" "b800000000" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["regs"]["eax"], 5)
        branches = [s["branch"] for s in r["steps"] if s["branch"]]
        self.assertIn("taken", branches)
        # cmp eax,6 -> je not taken -> eax=0
        code2 = hx("b805000000" "83f806" "7403" "b800000000" "c3")
        r2 = M.trace_native_bytes(code2)
        self.assertEqual(r2["regs"]["eax"], 0)
        self.assertIn("not-taken",
                      [s["branch"] for s in r2["steps"]])

    def test_signed_compare_flags(self):
        # mov eax,-1; cmp eax,1; jl +3; mov ebx,1; ret  (signed -1<1)
        code = hx("b8ffffffff" "83f801" "7c03" "bb01000000" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["regs"]["ebx"], 0)
        # unsigned: ja taken
        code2 = hx("b8ffffffff" "83f801" "7703" "bb01000000" "c3")
        r2 = M.trace_native_bytes(code2)
        self.assertEqual(r2["regs"]["ebx"], 0)
        # jb not taken (0xffffffff > 1 unsigned)
        code3 = hx("b8ffffffff" "83f801" "7203" "bb01000000" "c3")
        r3 = M.trace_native_bytes(code3)
        self.assertEqual(r3["regs"]["ebx"], 1)

    def test_call_internal_and_ret_imm(self):
        # call +1; ret ; sub: mov eax,7; ret  (call target after ret)
        code = hx("e801000000" "c3" "b807000000" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 7)
        # ret imm16 清理參數：push 1; push 2; call sub; ret; sub: ret 8
        code2 = hx("6a01" "6a02" "e801000000" "c3" "c20800")
        r2 = M.trace_native_bytes(code2)
        self.assertEqual(r2["status"], "returned")
        self.assertEqual(r2["regs"]["esp"], 0x19F000)

    def test_call_iat_stub_configured_ret(self):
        # push 0x11; call [0x403000]; add esp,4; ret
        code = hx("6811000000" "ff1500304000" "83c404" "c3")
        r = M.trace_native_bytes(
            code,
            stub_spec="MSVBVM60.DLL.__vbaStrCopy=0x2a:0",
            iat_map={0x403000: ("MSVBVM60.DLL", "__vbaStrCopy")})
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 0x2A)
        self.assertEqual(len(r["stub_calls"]), 1)
        self.assertEqual(r["stub_calls"][0]["name"],
                         "MSVBVM60.DLL.__vbaStrCopy")
        self.assertEqual(r["stub_calls"][0]["stack_preview"][0],
                         0x11)
        # 短名鍵 + stdcall 清理
        code2 = hx("6a01" "6a02" "ff1500304000" "c3")
        r2 = M.trace_native_bytes(
            code2, stub_spec="__vbaStrCopy=9:8",
            iat_map={0x403000: ("MSVBVM60.DLL", "__vbaStrCopy")})
        self.assertEqual(r2["status"], "returned")
        self.assertEqual(r2["regs"]["eax"], 9)
        self.assertEqual(r2["regs"]["esp"], 0x19F000)

    def test_call_external_va_stub_default(self):
        # call 0x70000000（影像外）; ret ；預設 stub ret=0
        code = hx("e8" "fbffff6f" "c3")  # rel = 0x70000000-0x401005
        r = M.trace_native_bytes(code, stub_spec="*=0x1234")
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 0x1234)
        self.assertEqual(len(r["stub_calls"]), 1)

    def test_thunk_jmp_iat_stub_then_ret(self):
        # call thunk; ret; thunk: jmp [0x403000]
        code = hx("e801000000" "c3" "ff2500304000")
        r = M.trace_native_bytes(
            code, stub_spec="*=0x77",
            iat_map={0x403000: ("KERNEL32.DLL", "Sleep")})
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 0x77)
        self.assertEqual(r["stub_calls"][0]["name"],
                         "KERNEL32.DLL.Sleep")

    def test_stack_frame_and_args(self):
        # push ebp; mov ebp,esp; mov eax,[ebp+8]; add eax,[ebp+12];
        # pop ebp; ret   args=(30,12) -> 42
        code = hx("55" "8bec" "8b4508" "03450c" "5d" "c3")
        r = M.trace_native_bytes(code, stack_args=[30, 12])
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 42)
        # 合成參數由呼叫端清理：ret 後 esp = top - 8
        self.assertEqual(r["regs"]["esp"], 0x19F000 - 8)

    def test_memory_write_read_and_lea(self):
        # mov dword [0x404000],0xdead; mov eax,[0x404000];
        # lea ecx,[eax+1]; ret  (0x404000 未映射寫入 overlay)
        code = hx("c70500404000" "adde0000" "a100404000"
                  "8d4801" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["regs"]["eax"], 0xDEAD)
        self.assertEqual(r["regs"]["ecx"], 0xDEAE)
        self.assertGreater(r["stats"]["unmapped_writes"], 0)

    def test_alu_shifts_mul_div(self):
        # mov eax,3; shl eax,4 (=48); xor eax,0x30 (=0); inc eax;
        # imul eax,eax,7? 用 69 c0 07000000; ret
        code = hx("b803000000" "c1e004" "8330" "30" "40"
                  "69c007000000" "c3")
        # xor eax,imm8 是 83 f0 30，修正：
        code = hx("b803000000" "c1e004" "83f030" "40"
                  "69c007000000" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["regs"]["eax"], 7)
        # mul/div：mov eax,100; mov ecx,7; xor edx,edx; div ecx; ret
        code2 = hx("b864000000" "b907000000" "31d2" "f7f1" "c3")
        r2 = M.trace_native_bytes(code2)
        self.assertEqual(r2["regs"]["eax"], 14)
        self.assertEqual(r2["regs"]["edx"], 2)
        # div by zero -> fault 明標
        code3 = hx("b801000000" "31c9" "31d2" "f7f1" "c3")
        r3 = M.trace_native_bytes(code3)
        self.assertEqual(r3["status"], "fault")
        self.assertIn("除以零", r3["status_note"])

    def test_byte_regs_and_movzx(self):
        # mov eax,0x12345678; mov al,0xff; movzx ecx,ah; ret
        code = hx("b878563412" "b0ff" "0fb6cc" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["regs"]["eax"], 0x123456FF)
        self.assertEqual(r["regs"]["ecx"], 0x56)

    def test_step_limit_and_breakpoint(self):
        code = hx("ebfe")  # jmp $
        r = M.trace_native_bytes(code, max_steps=50)
        self.assertEqual(r["status"], "step_limit")
        self.assertEqual(r["stats"]["executed"], 50)
        code2 = hx("90" "90" "90" "c3")
        r2 = M.trace_native_bytes(code2,
                                  breakpoints=[0x401002])
        self.assertEqual(r2["status"], "breakpoint")
        self.assertEqual(r2["stats"]["executed"], 2)
        r3 = M.trace_native_bytes(code2, breakpoints=[0x401001],
                                  break_action="record")
        self.assertEqual(r3["status"], "returned")
        self.assertEqual(r3["breakpoint_hits"], [0x401001])

    def test_unknown_and_fpu_unsupported(self):
        r = M.trace_native_bytes(hx("d6" "c3"))
        self.assertEqual(r["status"], "unsupported")
        self.assertEqual(r["stats"]["unsupported"], 1)
        # 第二十五輪 C 更新（證據：round25_c_diag FPU 補齊）：
        # fptan = d9 f2 已模擬（fld1; fptan; ret -> tan(1), 1.0），
        # 不再是未支援；真正未支援改測 AES（66 0f 38 db c0
        # aesimc xmm0,xmm0，僅解碼不模擬明標）。
        r2 = M.trace_native_bytes(hx("d9e8" "d9f2" "c3"))
        self.assertEqual(r2["status"], "returned")
        self.assertAlmostEqual(r2["fpu_stack"][0],
                               1.5574077246549023, places=12)
        self.assertEqual(r2["fpu_stack"][1], 1.0)
        # 第二十六輪 C：AES 已模擬，aesimc 不再未支援
        r3 = M.trace_native_bytes(hx("660f38dbc0" "c3"))
        self.assertEqual(r3["status"], "returned")

    def test_fpu_subset(self):
        # fld1; fld1; faddp st(1),st (de c1); fistp dword [0x404000]
        # (db 1d 00404000); mov eax,[0x404000]; fnclex; ret -> 2
        code = hx("d9e8" "d9e8" "dec1" "db1d00404000"
                  "a100404000" "dbe2" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["regs"]["eax"], 2)
        # fild/fcomp/fnstsw：mov dword [0x404000],5; fild [..];
        # fldz; fcompp (de d9); fnstsw ax (df e0); ret
        # ST(0)=0 < ST(1)=5 -> C0=1（0x100）
        code2 = hx("c70500404000" "05000000" "db0500404000"
                   "d9ee" "ded9" "dfe0" "c3")
        r2 = M.trace_native_bytes(code2)
        self.assertEqual(r2["status"], "returned")
        self.assertEqual(r2["regs"]["eax"] & 0x4500, 0x100)
        self.assertEqual(r2["fpu_stack"], [])

    def test_pushad_popad_string_ops(self):
        # mov eax,1; pushad; mov eax,2; popad; ret -> eax=1
        code = hx("b801000000" "60" "b802000000" "61" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["regs"]["eax"], 1)
        # rep stosb：mov edi,0x404000; mov al,0x41; mov ecx,4;
        # rep stosb; mov eax,[0x404000]; ret
        code2 = hx("bf00404000" "b041" "b904000000" "f3aa"
                   "a100404000" "c3")
        r2 = M.trace_native_bytes(code2)
        self.assertEqual(r2["regs"]["eax"], 0x41414141)

    def test_stub_spec_parse_errors(self):
        self.assertEqual(
            M.parse_native_stub_spec("A=1:8; *=0x10"),
            {"A": {"ret": 1, "cleanup": 8},
             "*": {"ret": 0x10, "cleanup": 0}})
        with self.assertRaises(ValueError):
            M.parse_native_stub_spec("A")
        with self.assertRaises(ValueError):
            M.parse_native_stub_spec("A=1:3")

    def test_format_output_marks_simulated(self):
        r = M.trace_native_bytes(hx("31c0" "c3"))
        text = M.format_native_trace(r)
        self.assertIn("非執行樣本", text)
        self.assertIn("模擬值", text)
        self.assertIn("returned", text)


class TestX64(unittest.TestCase):
    def test_decode_rex_rip_relative(self):
        insns = M.disassemble_x86_bytes(
            hx("488b05f00f0000" "4883ec28" "488bc1" "c3"),
            0x140001000, mode64=True)
        self.assertEqual([i["mnemonic"] for i in insns],
                         ["mov", "sub", "mov", "ret"])
        self.assertEqual(insns[0]["operands"][1][0], "ripmem")
        self.assertEqual(insns[0]["operands"][1][2], 0xFF0)
        self.assertIn("rax", insns[0]["op_str"])
        self.assertIn("rsp", insns[1]["op_str"])
        self.assertFalse(any(i["unknown"] for i in insns))

    def test_decode_x64_common(self):
        # push rbp; mov rbp,rsp; mov rax,imm64; call rel32;
        # xor eax,eax; je +0; syscall; ud2; db unknown
        code = hx("55" "4889e5"
                  "48b88877665544332211"
                  "e800000000" "31c0" "7400" "0f05" "0f0b" "d6")
        insns = M.disassemble_x86_bytes(code, 0x140001000,
                                        mode64=True)
        mns = [i["mnemonic"] for i in insns]
        self.assertEqual(mns[:6], ["push", "mov", "mov", "call",
                                   "xor", "je"])
        self.assertIn("syscall", mns)
        self.assertIn("ud2", mns)
        self.assertTrue(insns[-1]["unknown"])
        mov_imm = insns[2]
        self.assertEqual(mov_imm["operands"][1][1],
                         0x1122334455667788)

    def test_parse_pe64_and_disasm_entry(self):
        # code: sub rsp,0x28; call [rip+disp -> IAT]; xor eax,eax; ret
        # 入口 VA=0x140001000，IAT slot=0x140002050
        # call 在 +4，長度 6，disp=0x140002050-0x14000100a=0xff6... 計:
        disp = 0x140002050 - (0x140001000 + 4 + 6)
        code = hx("4883ec28") + b"\xff\x15" + \
            struct.pack("<i", disp) + hx("31c0" "c3")
        data = make_pe64(code)
        pe = M.parse_pe64(data)
        self.assertTrue(pe["is64"])
        self.assertEqual(pe["machine_name"], "x86-64 (AMD64)")
        self.assertEqual(pe["image_base"], 0x140000000)
        self.assertEqual(pe["entry_va"], 0x140001000)
        self.assertEqual([s["name"] for s in pe["sections"]],
                         [".text", ".idata"])
        self.assertTrue(pe["sections"][0]["executable"])
        self.assertEqual(pe["imports"][0]["dll"], "KERNEL32.DLL")
        fn = pe["imports"][0]["funcs"][0]
        self.assertEqual(fn["name"], "ExitProcess")
        self.assertEqual(fn["iat_va"], 0x140002050)
        self.assertEqual(pe["iat_map"][0x140002050],
                         ("KERNEL32.DLL", "ExitProcess"))
        res = M.disassemble_x64(data, max_insns=8,
                                prefer_capstone=False)
        self.assertIn("builtin", res["decoder"])
        self.assertEqual(res["stats"]["unknown"], 0)
        call_insn = res["insns"][1]
        self.assertEqual(call_insn["mnemonic"], "call")
        self.assertIn("ExitProcess", call_insn["note"])
        text = M.format_x64_disasm(res)
        self.assertIn("PE32+", text)
        self.assertIn("ExitProcess", text)

    def test_parse_pe64_rejects_garbage(self):
        with self.assertRaises(ValueError):
            M.parse_pe64(b"not a pe")
        with self.assertRaises(ValueError):
            M.disassemble_x64(make_pe64(hx("c3")),
                              va=0x140009000,
                              prefer_capstone=False)

    def test_x64_rva_argument(self):
        data = make_pe64(hx("31c0" "c3"))
        res = M.disassemble_x64(data, va=0x1000,
                                prefer_capstone=False)
        self.assertEqual(res["va"], 0x140001000)
        self.assertEqual(res["insns"][0]["mnemonic"], "xor")


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), *args],
            capture_output=True, text=True, timeout=120)

    def test_cli_x64_disasm(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x64.exe"
            p.write_bytes(make_pe64(hx("4883ec28" "31c0" "c3")))
            r = self.run_cli(str(p), "--x64-disasm")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("PE32+", r.stdout)
            self.assertIn("sub rsp", r.stdout)
            self.assertIn("KERNEL32.DLL", r.stdout)

    def test_cli_native_trace_va_and_stub(self):
        # 合成 PE32：.text 入口 loop sum + IAT stub 呼叫
        # 用 make_pe64 改 magic 不行，另建最小 PE32
        data = make_pe32_native()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "n.exe"
            p.write_bytes(data)
            r = self.run_cli(str(p), "--native-trace", "0x401000",
                             "--native-trace-steps", "1000",
                             "--native-trace-stub", "*=0x2a")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Native Tracing", r.stdout)
            self.assertIn("returned", r.stdout)
            self.assertIn("stub", r.stdout)
            # x64 檔 native-trace 明標拒絕
            p64 = Path(td) / "x64.exe"
            p64.write_bytes(make_pe64(hx("c3")))
            r2 = self.run_cli(str(p64), "--native-trace",
                              "0x140001000")
            self.assertEqual(r2.returncode, 1)
            self.assertIn("僅支援", r2.stderr)


def make_pe32_native() -> bytes:
    """合成 PE32：入口 push 1; call [IAT]; add esp,4; ret。
    IAT slot VA=0x402050（.idata RVA 0x2000+0x50）。"""
    opt_size = 0xE0
    data = bytearray(0x600)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    pe = 0x80
    data[pe:pe + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, pe + 4,
                     0x14C, 2, 0, 0, 0, opt_size, 0x0102)
    opt = pe + 24
    struct.pack_into("<H", data, opt, 0x10B)
    struct.pack_into("<I", data, opt + 16, 0x1000)
    struct.pack_into("<I", data, opt + 28, 0x400000)
    struct.pack_into("<II", data, opt + 32, 0x1000, 0x200)
    struct.pack_into("<I", data, opt + 56, 0x3000)
    struct.pack_into("<I", data, opt + 92, 16)
    struct.pack_into("<II", data, opt + 96 + 8, 0x2000, 0x80)
    sec = opt + opt_size
    for k, (name, va, raw, chars) in enumerate([
            (b".text", 0x1000, 0x200, 0x60000020),
            (b".idata", 0x2000, 0x400, 0xC0000040)]):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, 0x200, va, 0x200, raw)
        struct.pack_into("<I", data, o + 36, chars)
    code = hx("6a01" "ff1550204000" "83c404" "c3")
    data[0x200:0x200 + len(code)] = code
    struct.pack_into("<IIIII", data, 0x400,
                     0x2040, 0, 0, 0x2060, 0x2050)
    struct.pack_into("<I", data, 0x440, 0x2080)
    struct.pack_into("<I", data, 0x450, 0x2080)
    data[0x460:0x460 + 13] = b"MSVBVM60.dll\0"
    struct.pack_into("<H", data, 0x480, 0)
    data[0x482:0x482 + 13] = b"__vbaStrCopy\0"
    return bytes(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)

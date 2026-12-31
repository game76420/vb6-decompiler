#!/usr/bin/env python3
# 第二十六輪 C 線：AVX/VEX 模擬、SEH fs:[0]/.pdata、x64 補深。
# 合成 x86/x64 位元組 + 合成 PE fixture + CLI；只靜態分析/模擬，
# 絕不執行樣本真碼。執行：python3 reports/round26_c_work/test_round26_c.py
import importlib.util
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "tests" else HERE.parent.parent
_candidates = [
    ROOT / "work" / "vb6_tool.py",
    HERE / "vb6_tool.py",
    ROOT / "reports" / "round26_c_work" / "vb6_tool.py",
]
TOOL = Path(os.environ.get("VB6_TOOL") or next(
    (p for p in _candidates if p.exists()), _candidates[-1]))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r26c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r26c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
hx = bytes.fromhex
DATA_VA = 0x404000
DATA64 = 0x140004000


def trace64(code, data=None, **kw):
    regions = [(DATA64, data, False)] if data else None
    return M.trace_x64_bytes(code, extra_regions=regions, **kw)


def mov_rax_imm64(val):
    return b"\x48\xb8" + struct.pack("<Q", val)


class TestAVXDecode(unittest.TestCase):
    def test_vex_decode_names(self):
        cases = {
            "c5f877": ("vzeroupper", 3, True),
            "c5fc57c0": ("vxorps", 4, True),
            "c5f458c2": ("vaddps", 4, True),
            "c5f5fec2": ("vpaddd", 4, True),
            "c4e37d19c101": ("vextractf128", 6, True),
            "c4e27d18c1": ("vbroadcastss", 5, True),
            "c4e260f2c1": ("andn", 5, True),
            "c4e271dcc2": ("vaesenc", 5, True),
            # 第27輪 B 線 EVEX 解碼+模擬（round27_b_diag.md）：
            # 原「evex 僅偵測不模擬」舊預期更新為 vaddps 可模擬
            "62f17c4858c0": ("vaddps", 6, True),
        }
        for code, (mn, size, sup) in cases.items():
            d = M.decode_x86_insn(hx(code), 0x140001000,
                                  mode64=True)
            self.assertEqual(d["mnemonic"], mn, code)
            self.assertEqual(d["size"], size, code)
            self.assertEqual(d["sim_supported"], sup, code)
        d = M.decode_x86_insn(hx("c5f458c2"), 0, mode64=True)
        self.assertEqual(d["op_str"], "ymm0, ymm1, ymm2")
        self.assertTrue(d["vex"])

    def test_vex32_vs_les(self):
        # 32 位元 mod=3 為 VEX；mod!=3 為 les
        d = M.decode_x86_insn(hx("c5fc57c0"), 0x401000,
                              mode64=False)
        self.assertEqual(d["mnemonic"], "vxorps")
        d2 = M.decode_x86_insn(hx("c403"), 0x401000, mode64=False)
        self.assertEqual(d2["mnemonic"], "les")
        self.assertFalse(d2["sim_supported"])


class TestAVXSim(unittest.TestCase):
    def test_vmovaps_vaddps_vzeroupper(self):
        data = struct.pack("<8f", 1, 2, 3, 4, 5, 6, 7, 8)
        code = (mov_rax_imm64(DATA64) + hx("c5fc2800")
                + hx("c5fc58c0") + hx("c5f877") + hx("c3"))
        r = trace64(code, data + b"\0" * 32)
        self.assertEqual(r["status"], "returned")
        lanes = struct.unpack("<8f", r["ymm_regs"][0].to_bytes(
            32, "little"))
        self.assertEqual(lanes[:4], (2.0, 4.0, 6.0, 8.0))
        self.assertEqual(lanes[4:], (0.0, 0.0, 0.0, 0.0))

    def test_vaddpd_vpaddd_vpxor(self):
        data = struct.pack("<4d", 1.5, 2.5, 3.5, 4.5)
        code = (mov_rax_imm64(DATA64) + hx("c5fd2800")
                + hx("c5fd58c0") + hx("c3"))
        r = trace64(code, data)
        lanes = struct.unpack("<4d", r["ymm_regs"][0].to_bytes(
            32, "little"))
        self.assertEqual(lanes, (3.0, 5.0, 7.0, 9.0))
        # vpaddd ymm0,ymm0,ymm0 後 vpxor ymm1,ymm0,ymm0
        data2 = struct.pack("<8I", *range(1, 9))
        code2 = (mov_rax_imm64(DATA64) + hx("c5fd6f00")
                 + hx("c5fdfec0") + hx("c5fdefc8") + hx("c3"))
        r2 = trace64(code2, data2)
        self.assertEqual(
            struct.unpack("<8I", r2["ymm_regs"][0].to_bytes(
                32, "little")),
            (2, 4, 6, 8, 10, 12, 14, 16))
        self.assertEqual(r2["ymm_regs"][1], 0)

    def test_vex128_zeroes_upper_legacy_preserves(self):
        data = struct.pack("<8I", *range(1, 9))
        # 載入 ymm0；legacy pxor xmm0,xmm0 保留高半
        code = (mov_rax_imm64(DATA64) + hx("c5fd6f00")
                + hx("660fefc0") + hx("c3"))
        r = trace64(code, data)
        self.assertEqual(r["xmm_regs"][0], 0)
        self.assertNotEqual(r["ymm_regs"][0] >> 128, 0)
        # VEX.128 vxorps xmm0,xmm0,xmm0 清高半
        code2 = (mov_rax_imm64(DATA64) + hx("c5fd6f00")
                 + hx("c5f857c0") + hx("c3"))
        r2 = trace64(code2, data)
        self.assertEqual(r2["ymm_regs"][0], 0)

    def test_broadcast_extract_insert_perm2(self):
        # vbroadcastss ymm0,xmm1（xmm1 低 float=3.0 先載入）
        data = struct.pack("<f", 3.0) + b"\0" * 28
        code = (mov_rax_imm64(DATA64) + hx("c5fa1008")
                + hx("c4e27d18c1") + hx("c3"))
        # c5fa1008 = vmovss xmm1,[rax]（3op 形式需 vvvv，改用
        # vmovss xmm1,xmm1,[rax]：vvvv=~1 -> c5f21008）
        code = (mov_rax_imm64(DATA64) + hx("c5f21008")
                + hx("c4e27d18c1") + hx("c3"))
        r = trace64(code, data)
        lanes = struct.unpack("<8f", r["ymm_regs"][0].to_bytes(
            32, "little"))
        self.assertEqual(lanes, (3.0,) * 8)
        # vinsertf128/vextractf128 往返
        data2 = struct.pack("<8I", *range(1, 9))
        code2 = (mov_rax_imm64(DATA64) + hx("c5fd6f00")
                 + hx("c4e37d19c901")  # vextractf128 xmm1,ymm0,1
                 + hx("c5f877") + hx("c4e37d18c801") + hx("c3"))
        # vinsertf128 ymm0,ymm0,xmm1,1: reg0 rm1 = c1
        code2 = (mov_rax_imm64(DATA64) + hx("c5fd6f00")
                 + hx("c4e37d19c101") + hx("c5f877")
                 + hx("c4e37d18c101") + hx("c3"))
        r2 = trace64(code2, data2)
        self.assertEqual(
            struct.unpack("<8I", r2["ymm_regs"][0].to_bytes(
                32, "little")),
            (1, 2, 3, 4, 5, 6, 7, 8))

    def test_vpshufb_vpermd_blend_cmp(self):
        data = bytes(range(32))
        # vmovdqa ymm1,[rax]; vpshufb ymm0,ymm1,ymm1（索引=值）
        code = (mov_rax_imm64(DATA64) + hx("c5fd6f08")
                + hx("c4e27500c1") + hx("c3"))
        r = trace64(code, data)
        self.assertEqual(r["ymm_regs"][0].to_bytes(32, "little"),
                         bytes(range(32)))
        # vcmppd ymm0,ymm0,ymm0,0（EQ）-> 全 1
        code2 = hx("c5fdc2c000") + hx("c3")
        r2 = trace64(code2)
        self.assertEqual(r2["ymm_regs"][0], (1 << 256) - 1)

    def test_fma_and_bmi(self):
        # ymm0=2.0s, ymm1=3.0s, ymm2=4.0s 由 broadcast 建立後
        # vfmadd231ps ymm0,ymm1,ymm2 -> 3*4+2=14
        data = struct.pack("<3f", 2.0, 3.0, 4.0) + b"\0" * 20
        code = (mov_rax_imm64(DATA64)
                + hx("c5f21000") + hx("c4e27d18c0")      # ymm0=2
                + mov_rax_imm64(DATA64 + 4)
                + hx("c5ea1008") + hx("c4e27518c9")      # ymm1=3
                + mov_rax_imm64(DATA64 + 8)
                + hx("c5e21010") + hx("c4e26d18d2")      # ymm2=4
                + hx("c4e275b8c2") + hx("c3"))
        r = trace64(code, data)
        self.assertEqual(r["status"], "returned", r["status_note"])
        lanes = struct.unpack("<8f", r["ymm_regs"][0].to_bytes(
            32, "little"))
        self.assertEqual(lanes, (14.0,) * 8)
        # andn eax,ebx,ecx（ebx=0xF0, ecx=0xFF -> 0x0F）
        code2 = hx("bbf0000000" "b9ff000000" "c4e260f2c1" "c3")
        r2 = trace64(code2)
        self.assertEqual(r2["regs"]["rax"], 0x0F)
        # blsi eax,ecx（ecx=0x18 -> 0x08）
        code3 = hx("b918000000" "c4e27af3d9" "c3")
        r3 = trace64(code3)
        self.assertEqual(r3["regs"]["rax"], 0x08)
        # rorx eax,ecx,3（ecx=0x10 -> 2）
        code4 = hx("b910000000" "c4e37bf0c103" "c3")
        r4 = trace64(code4)
        self.assertEqual(r4["regs"]["rax"], 2)

    def test_avx_unsupported_sha_evex(self):
        # vsha256rnds2 xmm0,xmm1,xmm2 僅解碼不模擬
        d = M.decode_x86_insn(hx("c4e271cbc2"), 0, mode64=True)
        self.assertEqual(d["mnemonic"], "vsha256rnds2")
        self.assertFalse(d["sim_supported"])
        r = trace64(hx("c4e271cbc2") + hx("c3"))
        self.assertEqual(r["status"], "unsupported")
        # 第27輪 B 線：EVEX vaddps 已可模擬（round27_b_diag.md，
        # test_round27_b 同位元組驗證），舊 unsupported 預期更新
        r2 = trace64(hx("62f17c4858c0") + hx("c3"))
        self.assertEqual(r2["status"], "returned")

    def test_aes_pclmul_vshift(self):
        # vaesenclast xmm0,xmm0,xmm1：xmm0=0,xmm1=0 -> 全 0x63
        code = hx("c5f957c0" "c5f957c9" "c4e271ddc1" "c3")
        # vxorps xmm0 / xmm1 清零後 vaesenclast xmm0,xmm0,xmm1
        r = trace64(code)
        self.assertEqual(r["xmm_regs"][0],
                         int.from_bytes(b"\x63" * 16, "little"))
        # vpclmulqdq xmm0,xmm1,xmm2,0：xmm1=0b1011,xmm2=0b101
        data = struct.pack("<QQ", 0b1011, 0) + \
            struct.pack("<QQ", 0b101, 0)
        code2 = (mov_rax_imm64(DATA64) + hx("c5f96f08")
                 + mov_rax_imm64(DATA64 + 16) + hx("c5f96f10")
                 + hx("c4e37144c200") + hx("c3"))
        # vmovdqa xmm1,[rax]=c5f96f08; xmm2,[rax]=c5f96f10
        r2 = trace64(code2, data)
        self.assertEqual(r2["xmm_regs"][0], 0x27)
        # vpsrlvd ymm0,ymm1,ymm2：計數逐 lane
        data3 = struct.pack("<8I", 0x80000000, 0x40000000,
                            0x20000000, 0x10000000,
                            0x08000000, 0x04000000,
                            0x02000000, 0x01000000) + \
            struct.pack("<8I", 1, 2, 3, 4, 5, 6, 7, 8)
        code3 = (mov_rax_imm64(DATA64) + hx("c5fd6f08")
                 + mov_rax_imm64(DATA64 + 32) + hx("c5fd6f10")
                 + hx("c4e27545c2") + hx("c3"))
        r3 = trace64(code3, data3)
        self.assertEqual(
            struct.unpack("<8I", r3["ymm_regs"][0].to_bytes(
                32, "little")),
            (0x40000000, 0x10000000, 0x04000000, 0x01000000,
             0x00400000, 0x00100000, 0x00040000, 0x00010000))

    def test_avx32_trace(self):
        code = hx("c5fc57c0" "c5f877" "c3")
        r = M.trace_native_bytes(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["ymm_regs"][0], 0)

    def test_cpuid_avx_xsave_cmpxchg16b(self):
        r = trace64(hx("b801000000" "0fa2" "c3"))
        self.assertTrue(r["regs"]["rcx"] >> 28 & 1)  # AVX
        r2 = trace64(hx("b807000000" "31c9" "0fa2" "c3"))
        self.assertTrue(r2["regs"]["rbx"] >> 5 & 1)  # AVX2
        # xsave/xrstor ymm 往返
        data = struct.pack("<8I", *range(1, 9)) + b"\0" * 1024
        code = (mov_rax_imm64(DATA64) + hx("c5fd6f00")
                + b"\x48\xbe" + struct.pack("<Q", DATA64 + 64)
                + hx("b8ffffffff" "baffffffff" "0fae26")
                + hx("c5fc57c0") + hx("0fae2e") + hx("c3"))
        r3 = trace64(code, data)
        self.assertEqual(
            struct.unpack("<8I", r3["ymm_regs"][0].to_bytes(
                32, "little")), tuple(range(1, 9)))
        # cmpxchg16b 成功
        mem = struct.pack("<QQ", 1, 2) + b"\0" * 16
        code4 = (b"\x48\xbe" + struct.pack("<Q", DATA64)
                 + hx("b801000000" "ba02000000"
                      "bb03000000" "b904000000"
                      "f0480fc70e" "c3"))
        r4 = trace64(code4, mem)
        self.assertEqual(r4["flags"]["ZF"], 1)


# ── SEH x86 ──────────────────────────────────────────────────────
SEH_BASE = 0x401000


def seh_code(handler_off=0x30, fault=False, handler_ret=-1):
    """install SEH -> (fault div0) -> remove -> ret；handler 在尾。"""
    code = bytearray()
    code += b"\x68" + struct.pack("<I", SEH_BASE + handler_off)
    code += hx("64a100000000")      # mov eax, fs:[0]
    code += hx("50")                # push eax
    code += hx("64892500000000")    # mov fs:[0], esp
    if fault:
        code += hx("31d2")          # xor edx,edx
        code += hx("b80a000000")    # mov eax,10
        code += hx("31c9")          # xor ecx,ecx
        code += hx("f7f1")          # div ecx（除以零 fault）
        code += hx("89c3")          # mov ebx,eax
    code += hx("8b0424")            # mov eax,[esp]
    code += hx("64a300000000")      # mov fs:[0],eax
    code += hx("83c408")            # add esp,8
    code += hx("c3")                # ret
    code += b"\x90" * (handler_off - len(code))
    code += b"\xb8" + struct.pack("<i", handler_ret)
    code += hx("c21000")            # ret 16
    return bytes(code)


class TestSEHX86(unittest.TestCase):
    def test_teb_fs_reads(self):
        r = M.trace_native_bytes(hx("64a118000000" "c3"))
        self.assertEqual(r["regs"]["eax"], 0x7FFDF000)
        r2 = M.trace_native_bytes(hx("64a100000000" "c3"))
        self.assertEqual(r2["regs"]["eax"], 0xFFFFFFFF)
        self.assertEqual(r2["seh_chain"], [])

    def test_install_remove_events(self):
        r = M.trace_native_bytes(seh_code())
        self.assertEqual(r["status"], "returned")
        kinds = [e["kind"] for e in r["seh_events"]]
        self.assertEqual(kinds, ["install", "remove"])
        install = r["seh_events"][0]
        self.assertEqual(install["chain"][0]["handler"],
                         SEH_BASE + 0x30)
        self.assertEqual(r["seh_chain"], [])

    def test_dispatch_continue_execution(self):
        code = seh_code(fault=True, handler_ret=-1)
        r_off = M.trace_native_bytes(code)
        self.assertEqual(r_off["status"], "fault")
        r = M.trace_native_bytes(code, seh_dispatch=True)
        self.assertEqual(r["status"], "returned",
                         r["status_note"])
        self.assertEqual(len(r["seh_dispatches"]), 1)
        self.assertEqual(r["seh_dispatches"][0]["exception_code"],
                         0xC0000094)
        self.assertEqual(r["regs"]["ebx"], 10)

    def test_dispatch_continue_search_exhausts(self):
        code = seh_code(fault=True, handler_ret=0)
        r = M.trace_native_bytes(code, seh_dispatch=True)
        self.assertEqual(r["status"], "fault")
        self.assertIn("continue-search", r["status_note"])

    def test_gs_teb_x64(self):
        code = hx("65488b042530000000"   # mov rax,gs:[0x30]
                  "65488b0c2560000000"   # mov rcx,gs:[0x60]
                  "c3")
        r = trace64(code)
        self.assertEqual(r["regs"]["rax"], r["teb_va"])
        self.assertEqual(r["regs"]["rcx"], r["peb_va"])


# ── 合成 PE fixture ──────────────────────────────────────────────

def make_pe32_seh() -> bytes:
    """PE32：.text（SEH 樣式）+ .rdata（load config+SafeSEH 表）。"""
    data = bytearray(0x800)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    opt_size = 0xE0
    struct.pack_into("<HHIIIHH", data, 0x84,
                     0x14C, 2, 0, 0, 0, opt_size, 0x0102)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x10B)
    struct.pack_into("<I", data, opt + 16, 0x1000)
    struct.pack_into("<I", data, opt + 28, 0x400000)
    struct.pack_into("<I", data, opt + 92, 16)
    # load config 目錄（10）@ opt+96+80
    struct.pack_into("<II", data, opt + 176, 0x2000, 0x48)
    sec = opt + opt_size
    for k, (name, va, raw, chars) in enumerate((
            (b".text", 0x1000, 0x200, 0x60000020),
            (b".rdata", 0x2000, 0x400, 0x40000040))):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, 0x1000, va,
                         0x200, raw)
        struct.pack_into("<I", data, o + 36, chars)
    code = seh_code()
    # handler 位址改為 0x401030（SEH_BASE=0x401000 已符合）
    data[0x200:0x200 + len(code)] = code
    # load config @0x400：size=0x48, cookie@+60, seh table@+64
    struct.pack_into("<I", data, 0x400, 0x48)
    struct.pack_into("<I", data, 0x400 + 60, 0x402100)
    struct.pack_into("<I", data, 0x400 + 64, 0x402080)
    struct.pack_into("<I", data, 0x400 + 68, 2)
    struct.pack_into("<II", data, 0x480, 0x1030, 0x1040)
    return bytes(data)


def make_pe64_pdata() -> bytes:
    """PE32+：.text + .pdata（1 筆）+ .xdata（UNWIND_INFO）。"""
    data = bytearray(0xA00)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    opt_size = 0xF0
    struct.pack_into("<HHIIIHH", data, 0x84,
                     0x8664, 3, 0, 0, 0, opt_size, 0x0022)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<I", data, opt + 16, 0x1000)
    struct.pack_into("<Q", data, opt + 24, 0x140000000)
    struct.pack_into("<I", data, opt + 108, 16)
    # exception 目錄（3）@ opt+112+24
    struct.pack_into("<II", data, opt + 136, 0x2000, 12)
    sec = opt + opt_size
    for k, (name, va, raw, chars) in enumerate((
            (b".text", 0x1000, 0x200, 0x60000020),
            (b".pdata", 0x2000, 0x400, 0x40000040),
            (b".xdata", 0x3000, 0x600, 0x40000040))):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, 0x1000, va,
                         0x200, raw)
        struct.pack_into("<I", data, o + 36, chars)
    data[0x200:0x203] = hx("31c0c3")  # xor eax,eax; ret
    # RUNTIME_FUNCTION begin=0x1000 end=0x1010 unwind=0x3000
    struct.pack_into("<III", data, 0x400, 0x1000, 0x1010, 0x3000)
    # UNWIND_INFO: ver1|EHANDLER, prolog=8, codes=2, frame=0
    data[0x600] = 1 | (1 << 3)
    data[0x601] = 8
    data[0x602] = 2
    data[0x603] = 0
    data[0x604] = 4
    data[0x605] = 0x50   # UWOP_PUSH_NONVOL rbp
    data[0x606] = 8
    data[0x607] = 0x42   # UWOP_ALLOC_SMALL info4 -> 40B
    struct.pack_into("<I", data, 0x608, 0x1050)  # handler RVA
    return bytes(data)


class TestPdataAndScan(unittest.TestCase):
    def test_scan_seh_x86_safeseh(self):
        result = M.scan_seh_x86(make_pe32_seh())
        self.assertGreaterEqual(result["counts"]["install"], 1)
        self.assertIn(0x401030, result["handler_candidates"])
        self.assertEqual(result["safeseh_handler_rvas"],
                         [0x1030, 0x1040])
        self.assertEqual(
            result["load_config"]["security_cookie_va"], 0x402100)

    def test_parse_pdata(self):
        result = M.parse_pdata(make_pe64_pdata())
        self.assertTrue(result["present"])
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["with_handler"], 1)
        entry = result["entries"][0]
        self.assertEqual(entry["begin_va"], 0x140001000)
        info = entry["unwind"]
        self.assertEqual(info["handler_va"], 0x140001050)
        self.assertEqual(info["stack_alloc"], 48)
        self.assertEqual(info["saved_regs"], ["rbp"])
        found = M.find_runtime_function(result, 0x140001008)
        self.assertIsNotNone(found)
        self.assertIsNone(
            M.find_runtime_function(result, 0x140009000))

    def test_kind_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            M.parse_pdata(make_pe32_seh())
        with self.assertRaises(ValueError):
            M.scan_seh_x86(make_pe64_pdata())

    def test_trace_x64_pdata_attached(self):
        r = M.trace_x64_for_pe_data(make_pe64_pdata(),
                                    max_steps=10)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["pdata_count"], 1)
        self.assertIsNotNone(r["entry_runtime_function"])
        text = M.format_x64_trace(r)
        self.assertIn(".pdata", text)

    def test_cli_seh_info(self):
        with tempfile.TemporaryDirectory() as td:
            p32 = Path(td) / "seh32.exe"
            p32.write_bytes(make_pe32_seh())
            p64 = Path(td) / "seh64.exe"
            p64.write_bytes(make_pe64_pdata())
            for path, needle in ((p32, "fs:[0]"),
                                 (p64, "RUNTIME_FUNCTION")):
                proc = subprocess.run(
                    [sys.executable, str(TOOL), str(path),
                     "--seh-info"],
                    capture_output=True, text=True, timeout=300)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(needle, proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

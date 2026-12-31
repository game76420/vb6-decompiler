#!/usr/bin/env python3
# 第二十七輪 B 線：EVEX/AVX-512 子集模擬、k mask 暫存器、
# C++ 例外還原（FuncInfo/FuncInfo4/scope table）。
# 合成指令 bytes（GNU as/objdump 核對編碼）+ 合成 PE fixture
# + CLI；只靜態分析/模擬，絕不執行樣本真碼。
# 執行：python3 tests/test_round27_b.py
# （整合前以 VB6_TOOL=reports/round27_b_work/vb6_tool.py 指定副本）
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
    ROOT / "reports" / "round27_b_work" / "vb6_tool.py",
]
TOOL = Path(os.environ.get("VB6_TOOL") or next(
    (p for p in _candidates if p.exists()), _candidates[-1]))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r27b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r27b"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
hx = bytes.fromhex
DATA64 = 0x140004000


def trace64(code, data=None, **kw):
    regions = [(DATA64, data, False)] if data else None
    return M.trace_x64_bytes(code, extra_regions=regions, **kw)


def mov_rax(val=DATA64):
    return b"\x48\xb8" + struct.pack("<Q", val)


def f32lanes(val, n=16):
    return struct.unpack(f"<{n}f", val.to_bytes(n * 4, "little"))


class TestEVEXDecode(unittest.TestCase):
    def test_fields_and_high_regs(self):
        cases = {
            # vmovaps zmm16,zmm0 / zmm0,zmm16 / zmm0,zmm31
            "62e17c4828c0": ("vmovaps", "zmm16, zmm0"),
            "62b17c4828c0": ("vmovaps", "zmm0, zmm16"),
            "62917c4828c7": ("vmovaps", "zmm0, zmm31"),
            # vaddps zmm16,zmm17,zmm18（vvvv 第 5 位）
            "62a1744058c2": ("vaddps", "zmm16, zmm17, zmm18"),
            # mask + zeroing 顯示
            "62f174c958c2": ("vaddps", "zmm0{k1}{z}, zmm1, zmm2"),
            # broadcast 記憶體來源
            "62f1745a5800": ("vaddps",
                             "zmm0{k2}, zmm1, "
                             "zmmword ptr [rax]{1to16}"),
            # disp8*N（N=64）
            "62f17c48284001": ("vmovaps",
                               "zmm0, zmmword ptr [rax + 0x40]"),
            # shift imm：dst 在 vvvv
            "62f17d4872f102": ("vpslld", "zmm0, zmm1, 0x2"),
            "62f17c48c2c901": ("vcmpps", "k1, zmm0, zmm1, 0x1"),
            "62f37d481fd102": ("vpcmpd", "k2, zmm0, zmm1, 0x2"),
            "62f27e4827c9": ("vptestnmd", "k1, zmm0, zmm1"),
            "62f17c485ac1": ("vcvtps2pd", "zmm0, ymm1"),
            "62f1fd485ac1": ("vcvtpd2ps", "ymm0, zmm1"),
        }
        for code, (mn, ops) in cases.items():
            d = M.decode_x86_insn(hx(code), 0x140001000,
                                  mode64=True)
            self.assertEqual(d["mnemonic"], mn, code)
            self.assertEqual(d["op_str"], ops, code)
            self.assertTrue(d["evex"], code)
            self.assertTrue(d["sim_supported"], code)
        d = M.decode_x86_insn(hx("62f174c958c2"), 0, mode64=True)
        self.assertEqual(d["evex_aaa"], 1)
        self.assertTrue(d["evex_z"])
        self.assertEqual(d["evex_ll"], 2)

    def test_unsupported_marked(self):
        # 子集外 opcode：通用 evex 名稱、未模擬明標
        d = M.decode_x86_insn(hx("62f27d48ffc0"), 0, mode64=True)
        self.assertEqual(d["mnemonic"], "evex")
        self.assertFalse(d["sim_supported"])
        r = trace64(hx("62f27d48ffc0c3"))
        self.assertEqual(r["status"], "unsupported")
        # LL=3 且 b=0（SAE 形式）：第28輪仍未標 sim_supported
        d2 = M.decode_x86_insn(hx("62f17c6858c0"), 0, mode64=True)
        self.assertEqual(d2["mnemonic"], "vaddps")
        self.assertFalse(d2["sim_supported"])
        # b=1 且 reg 來源（rounding）：第28輪已模擬
        d3 = M.decode_x86_insn(hx("62f17c5858c0"), 0, mode64=True)
        self.assertTrue(d3["sim_supported"])

    def test_evex32_vs_bound(self):
        d = M.decode_x86_insn(hx("62f17c4858c0"), 0x401000,
                              mode64=False)
        self.assertEqual(d["mnemonic"], "vaddps")
        d2 = M.decode_x86_insn(hx("6203"), 0x401000,
                               mode64=False)
        self.assertEqual(d2["mnemonic"], "bound")
        self.assertFalse(d2["sim_supported"])


class TestEVEXSim(unittest.TestCase):
    def test_load_add_xor(self):
        data = struct.pack("<16f", *range(1, 17))
        code = (mov_rax() + hx("62f17c482800")      # vmovaps zmm0,[rax]
                + hx("62f17c4858c0")                # vaddps zmm0,zmm0,zmm0
                + hx("c3"))
        r = trace64(code, data)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(f32lanes(r["zmm_regs"][0]),
                         tuple(2.0 * k for k in range(1, 17)))
        self.assertEqual(r["ymm_regs"][0],
                         r["zmm_regs"][0] & ((1 << 256) - 1))
        r2 = trace64(hx("62f17c4857c0c3"))          # vxorps zmm0
        self.assertEqual(r2["zmm_regs"][0], 0)

    def test_mask_merge_and_zero(self):
        data = struct.pack("<16f", *range(1, 17))
        # k1=0b101；zmm1=1..16；zmm0=0；vaddps zmm0{k1},zmm0,zmm1
        code = (hx("b805000000c5f892c8") + mov_rax()
                + hx("62f17c482808") + hx("62f17c4857c0")
                + hx("62f17c4958c1c3"))
        r = trace64(code, data)
        self.assertEqual(f32lanes(r["zmm_regs"][0]),
                         (1.0, 0.0, 3.0) + (0.0,) * 13)
        # zeroing：zmm0=1..16；vaddps zmm0{k1}{z},zmm0,zmm0
        code2 = (hx("b805000000c5f892c8") + mov_rax()
                 + hx("62f17c482800") + hx("62f17cc958c0c3"))
        r2 = trace64(code2, data)
        self.assertEqual(f32lanes(r2["zmm_regs"][0]),
                         (2.0, 0.0, 6.0) + (0.0,) * 13)

    def test_broadcast_mem_and_scalar(self):
        # vaddps zmm0{k2},zmm1,dword[rax]{1to16}，k2=0xffff
        code = (hx("b8ffff0000c5f892d0") + mov_rax()
                + hx("62f1744857c9") + hx("62f1745a5800c3"))
        r = trace64(code, struct.pack("<f", 2.5) + b"\0" * 60)
        self.assertEqual(f32lanes(r["zmm_regs"][0]), (2.5,) * 16)
        # vaddss xmm0{k1},xmm1,xmm2（1.5+2.5）
        sdata = (struct.pack("<16f", 1.5, *([0.0] * 15))
                 + struct.pack("<16f", 2.5, *([0.0] * 15)))
        code2 = (hx("b801000000c5f892c8") + mov_rax()
                 + hx("62f17c482808") + mov_rax(DATA64 + 64)
                 + hx("62f17c482810") + hx("62f1760958c2c3"))
        r2 = trace64(code2, sdata)
        self.assertEqual(f32lanes(r2["xmm_regs"][0], 4),
                         (4.0, 0.0, 0.0, 0.0))

    def test_int_shift_fma_cmpk(self):
        idata = struct.pack("<16I", *range(1, 17))
        code = (mov_rax() + hx("62f17c482808")
                + hx("62f17c482810") + hx("62f17548fec2c3"))
        r = trace64(code, idata)                    # vpaddd
        self.assertEqual(
            struct.unpack("<16I",
                          r["zmm_regs"][0].to_bytes(64, "little")),
            tuple(2 * k for k in range(1, 17)))
        code2 = (mov_rax() + hx("62f17c482808")
                 + hx("62f17d4872f102c3"))          # vpslld ...,2
        r2 = trace64(code2, idata)
        self.assertEqual(
            struct.unpack("<16I",
                          r2["zmm_regs"][0].to_bytes(64, "little")),
            tuple(4 * k for k in range(1, 17)))
        # vfmadd231ps zmm0,zmm1,zmm2：2+3*4=14（broadcast 建立）
        fdata = struct.pack("<3f", 2.0, 3.0, 4.0) + b"\0" * 52
        code3 = (mov_rax() + hx("62f27d481800")
                 + mov_rax(DATA64 + 4) + hx("62f27d481808")
                 + mov_rax(DATA64 + 8) + hx("62f27d481810")
                 + hx("62f27548b8c2c3"))
        r3 = trace64(code3, fdata)
        self.assertEqual(f32lanes(r3["zmm_regs"][0]), (14.0,) * 16)
        # vcmpps k1,zmm0,zmm1,0（EQ，皆 0）-> k1 全 1（16 lane）
        r4 = trace64(hx("62f17c4857c0" "62f17c48c2c900" "c3"))
        self.assertEqual(r4["k_regs"][1], 0xFFFF)

    def test_blendm_cvt_permq_masked_store(self):
        data = (struct.pack("<16f", *range(1, 17))
                + struct.pack("<16f", *range(101, 117)))
        code = (hx("b805000000c5f892c8") + mov_rax()
                + hx("62f17c482808") + mov_rax(DATA64 + 64)
                + hx("62f17c482810") + hx("62f2754965c2c3"))
        r = trace64(code, data)                     # vblendmps
        self.assertEqual(f32lanes(r["zmm_regs"][0])[:4],
                         (101.0, 2.0, 103.0, 4.0))
        # vcvtps2pd zmm0,ymm1
        r2 = trace64(mov_rax() + hx("62f17c482808")
                     + hx("62f17c485ac1c3"),
                     struct.pack("<16f", *range(1, 17)))
        self.assertEqual(
            struct.unpack("<8d",
                          r2["zmm_regs"][0].to_bytes(64, "little")),
            tuple(float(k) for k in range(1, 9)))
        # vpermq zmm0,zmm1,0x1b（每 256 半部反序）
        r3 = trace64(mov_rax() + hx("62f17c482808")
                     + hx("62f3754800c11bc3"),
                     struct.pack("<8Q", *range(1, 9)))
        self.assertEqual(
            struct.unpack("<8Q",
                          r3["zmm_regs"][0].to_bytes(64, "little")),
            (4, 3, 2, 1, 8, 7, 6, 5))
        # masked store：vmovaps [rax+64]{k1},zmm0 後讀回 zmm1
        mem = bytearray(b"\xee" * 128)
        mem[:64] = struct.pack("<16f", *range(1, 17))
        code4 = (hx("b805000000c5f892c8") + mov_rax()
                 + hx("62f17c482800") + hx("62f17c49294001")
                 + hx("62f17c48284801c3"))
        r4 = trace64(code4, bytes(mem))
        lanes = f32lanes(r4["zmm_regs"][1])
        self.assertEqual((lanes[0], lanes[2]), (1.0, 3.0))
        self.assertNotEqual(lanes[1], 2.0)          # 未寫入保留舊值

    def test_vex_legacy_zmm_sync(self):
        data = struct.pack("<16f", *range(1, 17))
        # VEX.128 寫入清 zmm 高半
        r = trace64(mov_rax() + hx("62f17c482800")
                    + hx("c5f857c0c3"), data)
        self.assertEqual(r["zmm_regs"][0], 0)
        # legacy pxor xmm0 保留 zmm 高半
        r2 = trace64(mov_rax() + hx("62f17c482800")
                     + hx("660fefc0c3"), data)
        self.assertEqual(r2["zmm_regs"][0] & ((1 << 128) - 1), 0)
        self.assertNotEqual(r2["zmm_regs"][0] >> 128, 0)
        # vzeroupper 清 zmm bits128-511
        r3 = trace64(mov_rax() + hx("62f17c482800")
                     + hx("c5f877c3"), data)
        self.assertEqual(f32lanes(r3["zmm_regs"][0]),
                         (1.0, 2.0, 3.0, 4.0) + (0.0,) * 12)

    def test_k_instructions(self):
        # kmovw/kandw/kortestw
        code = hx("b805000000" "c5f892c8"      # k1=5
                  "b803000000" "c5f892d0"      # k2=3
                  "c5f441da"                   # kandw k3,k1,k2
                  "c5f898db"                   # kortestw k3,k3
                  "c3")
        r = trace64(code)
        self.assertEqual(r["status"], "returned")
        self.assertEqual(r["k_regs"][3], 1)
        self.assertEqual(r["flags"]["ZF"], 0)
        # knotw k1,k2（k2=3 -> ~3 & 0xffff）
        r2 = trace64(hx("b803000000c5f892d0" "c5f844ca" "c3"))
        self.assertEqual(r2["k_regs"][1], 0xFFFC)
        # kshiftld k1,k2,3
        d = M.decode_x86_insn(hx("c4e3f932ca03"), 0, mode64=True)
        self.assertEqual(d["mnemonic"], "kshiftld")
        self.assertEqual(d["op_str"], "k1, k2, 0x3")

    def test_cpuid_xgetbv(self):
        r = trace64(hx("b80700000031c90fa2c3"))
        self.assertTrue(r["regs"]["rbx"] >> 16 & 1)   # AVX512F
        r2 = trace64(hx("31c90f01d0c3"))              # xgetbv
        self.assertEqual(r2["regs"]["rax"], 0b11100111)


# ── 合成 PE fixture（C++ EH）────────────────────────────────────

def make_pe32_funcinfo() -> bytes:
    """PE32：handler stub + FuncInfo/try/catch（std::bad_alloc）。"""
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
    sec = opt + opt_size
    for k, (name, va, raw, chars) in enumerate((
            (b".text", 0x1000, 0x200, 0x60000020),
            (b".rdata", 0x2000, 0x400, 0x40000040))):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, 0x1000, va,
                         0x200, raw)
        struct.pack_into("<I", data, o + 36, chars)
    # .text: stub mov eax,FuncInfoVA; jmp +0x15；catch/unwind ret
    data[0x200] = 0xB8
    struct.pack_into("<I", data, 0x201, 0x402100)
    data[0x205] = 0xE9
    struct.pack_into("<i", data, 0x206, 0x15)
    data[0x230] = 0xC3
    data[0x238] = 0xC3
    data[0x240] = 0xC3
    # 假 magic（應被驗證拒絕）
    struct.pack_into("<I", data, 0x280, 0x19930520)
    # .rdata raw0x400=RVA0x2000
    # unwind map RVA0x2080: (-1,0),(0,0x401040)
    struct.pack_into("<iI", data, 0x480, -1, 0)
    struct.pack_into("<iI", data, 0x488, 0, 0x401040)
    # handler array RVA0x20A0: 兩 catch
    struct.pack_into("<IIiI", data, 0x4A0, 8, 0x4020C0,
                     -0x78, 0x401030)
    struct.pack_into("<IIiI", data, 0x4B0, 0, 0, 0, 0x401038)
    # TypeDescriptor RVA0x20C0
    name = b".?AVbad_alloc@std@@\0"
    data[0x4C8:0x4C8 + len(name)] = name
    # try block map RVA0x20E0
    struct.pack_into("<iiiII", data, 0x4E0, 0, 0, 1, 2, 0x4020A0)
    # FuncInfo RVA0x2100
    struct.pack_into("<IiIIIII", data, 0x500, 0x19930520, 2,
                     0x402080, 1, 0x4020E0, 0, 0)
    return bytes(data)


def make_pe64_cpp_eh() -> bytes:
    """PE32+：EH4 + C_specific scope + Handler3 FuncInfo。

    版面（RVA->raw 一致，header 不與 raw 重疊）：
    .text 0x1000->0x400、.rdata 0x2000->0x800、
    .pdata 0x3000->0xC00、.xdata 0x4000->0x1000（raw 0x1000）。
    FuncInfo4 RVA0x4800、FuncInfo RVA0x4900 皆在 .xdata raw 內。
    """
    data = bytearray(0x2000)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    opt_size = 0xF0
    struct.pack_into("<HHIIIHH", data, 0x84,
                     0x8664, 4, 0, 0, 0, opt_size, 0x0022)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<I", data, opt + 16, 0x1000)
    struct.pack_into("<Q", data, opt + 24, 0x140000000)
    struct.pack_into("<I", data, opt + 108, 16)
    struct.pack_into("<II", data, opt + 120, 0x2000, 40)
    struct.pack_into("<II", data, opt + 136, 0x3000, 36)
    sec = opt + opt_size
    for k, (name, va, vsize, raw, rsize, chars) in enumerate((
            (b".text", 0x1000, 0x1000, 0x400, 0x400, 0x60000020),
            (b".rdata", 0x2000, 0x1000, 0x800, 0x400, 0x40000040),
            (b".pdata", 0x3000, 0x1000, 0xC00, 0x400, 0x40000040),
            (b".xdata", 0x4000, 0x2000, 0x1000, 0x1000,
             0x40000040))):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, vsize, va,
                         rsize, raw)
        struct.pack_into("<I", data, o + 36, chars)
    # .text thunks: jmp [rip+IAT]（RVA0x1000/0x1010）
    data[0x400:0x402] = hx("ff25")
    struct.pack_into("<i", data, 0x402, 0x20A0 - 0x1006)
    data[0x410:0x412] = hx("ff25")
    struct.pack_into("<i", data, 0x412, 0x20A8 - 0x1016)
    data[0x450] = 0xC3        # unknown handler 本體 RVA0x1050
    for off in (0x500, 0x600, 0x700):  # 函式 RVA0x1100/1200/1300
        data[off] = 0xC3
    # imports .rdata raw0x800=RVA0x2000
    struct.pack_into("<IIIII", data, 0x800, 0x2080, 0, 0,
                     0x20C0, 0x20A0)
    struct.pack_into("<QQQ", data, 0x880, 0x2100, 0x2120, 0)
    struct.pack_into("<QQQ", data, 0x8A0, 0x2100, 0x2120, 0)
    dll = b"VCRUNTIME140_1.dll\0"
    data[0x8C0:0x8C0 + len(dll)] = dll
    for off, nm in ((0x900, b"__CxxFrameHandler4\0"),
                    (0x920, b"__C_specific_handler\0")):
        struct.pack_into("<H", data, off, 0)
        data[off + 2:off + 2 + len(nm)] = nm
    # .pdata 三筆 raw0xC00=RVA0x3000
    for k, (begin, unwind) in enumerate(
            ((0x1100, 0x4000), (0x1200, 0x4100), (0x1300, 0x4200))):
        struct.pack_into("<III", data, 0xC00 + 12 * k,
                         begin, begin + 0x10, unwind)
    # .xdata UNWIND_INFO（raw0x1000=RVA0x4000）
    for raw, handler in ((0x1000, 0x1000), (0x1100, 0x1010),
                         (0x1200, 0x1050)):
        data[raw] = 1 | (1 << 3)
        struct.pack_into("<I", data, raw + 4, handler)
    struct.pack_into("<I", data, 0x1008, 0x4800)  # FuncInfo4 RVA
    # scope table inline @RVA0x4108 raw0x1108
    struct.pack_into("<I", data, 0x1108, 2)
    struct.pack_into("<IIII", data, 0x110C, 0x1200, 0x1208,
                     0x1250, 0x1260)
    struct.pack_into("<IIII", data, 0x111C, 0x1208, 0x1210,
                     0, 0x1270)
    struct.pack_into("<I", data, 0x1208, 0x4900)  # FuncInfo RVA
    # FuncInfo4 RVA0x4800 raw0x1800
    data[0x1800] = 0x60
    struct.pack_into("<I", data, 0x1801, 0x4805)
    # FuncInfo RVA0x4900 raw0x1900（RVA 指標）
    struct.pack_into("<IiIIIII", data, 0x1900, 0x19930520, 1,
                     0x4980, 1, 0x49A0, 0, 0)
    struct.pack_into("<iI", data, 0x1980, -1, 0)
    struct.pack_into("<iiiII", data, 0x19A0, 0, 0, 1, 1, 0x49C0)
    struct.pack_into("<IIiI", data, 0x19C0, 0, 0x49E0, 0, 0x1350)
    nm = b".?AVexception@std@@\0"
    data[0x19F0:0x19F0 + len(nm)] = nm
    return bytes(data)


class TestCppEH(unittest.TestCase):
    def test_x86_funcinfo_try_catch(self):
        r = M.analyze_cpp_eh(make_pe32_funcinfo())
        self.assertFalse(r["is64"])
        self.assertEqual(r["funcinfo_valid"], 1)
        self.assertGreaterEqual(r["magic_rejected"], 1)
        self.assertEqual(r["try_block_count"], 1)
        self.assertEqual(r["catch_count"], 2)
        self.assertEqual(r["catch_types"],
                         ["...", "std::bad_alloc"])
        self.assertEqual(len(r["handler_stubs"]), 1)
        fi = r["funcinfos"][0]
        self.assertTrue(any("catch(std::bad_alloc)" in a
                            for a in fi["annotation"]))
        self.assertEqual(fi["unwind_map"][1]["action_va"],
                         0x401040)
        text = M.format_cpp_eh(r)
        self.assertIn("std::bad_alloc", text)

    def test_x64_eh4_scope_funcinfo(self):
        r = M.analyze_cpp_eh(make_pe64_cpp_eh())
        self.assertTrue(r["is64"])
        self.assertEqual(r["pdata_count"], 3)
        self.assertEqual(r["with_handler"], 3)
        self.assertEqual(r["handler_kinds"].get("cxx_eh4"), 1)
        self.assertEqual(
            r["handler_kinds"].get("seh_c_specific"), 1)
        self.assertEqual(
            r["handler_kinds"].get("cxx_eh3_magic"), 1)
        self.assertEqual(len(r["funcinfo4s"]), 1)
        self.assertEqual(r["funcinfo4s"][0]["header"], 0x60)
        self.assertTrue(r["funcinfo4s"][0]["partial"])
        self.assertEqual(len(r["scope_tables"]), 1)
        self.assertEqual(r["scope_tables"][0]["count"], 2)
        self.assertEqual(
            r["scope_tables"][0]["entries"][0]["kind"],
            "__except")
        self.assertEqual(
            r["scope_tables"][0]["entries"][1]["kind"],
            "__finally")
        self.assertEqual(r["catch_types"], ["std::exception"])

    def test_demangle(self):
        self.assertEqual(
            M._r27b_demangle_type(".?AVbad_alloc@std@@"),
            "std::bad_alloc")
        self.assertEqual(
            M._r27b_demangle_type(".?AVprog_event@@"),
            "prog_event")

    def test_cli_cpp_eh(self):
        with tempfile.TemporaryDirectory() as td:
            p32 = Path(td) / "eh32.exe"
            p32.write_bytes(make_pe32_funcinfo())
            p64 = Path(td) / "eh64.exe"
            p64.write_bytes(make_pe64_cpp_eh())
            for path, needle in ((p32, "std::bad_alloc"),
                                 (p64, "FuncInfo4")):
                proc = subprocess.run(
                    [sys.executable, str(TOOL), str(path),
                     "--cpp-eh-info"],
                    capture_output=True, text=True, timeout=300)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(needle, proc.stdout)
            proc = subprocess.run(
                [sys.executable, str(TOOL), "--help"],
                capture_output=True, text=True, timeout=300)
            self.assertIn("--cpp-eh-info", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

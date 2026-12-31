#!/usr/bin/env python3
# 第二十八輪 B 線：EVEX 子集外指令、embedded rounding/SAE、
# FuncInfo4 壓縮 map。合成指令 bytes（GNU as/objdump 核對）
# + 合成 PE fixture；只靜態分析/模擬，絕不執行樣本真碼。
# 執行：VB6_TOOL=reports/round28_b_work/vb6_tool.py \
#       python3 tests/test_round28_b.py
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
    ROOT / "reports" / "round28_b_work" / "vb6_tool.py",
    ROOT / "work" / "vb6_tool.py",
]
TOOL = Path(os.environ.get("VB6_TOOL") or next(
    (p for p in _candidates if p.exists()), _candidates[-1]))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r28b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r28b"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
hx = bytes.fromhex
DATA = 0x140004000


def trace(code, data=None):
    regions = [(DATA, data, False)] if data else None
    return M.trace_x64_bytes(code, extra_regions=regions)


def mov_rax(val=DATA):
    return b"\x48\xb8" + struct.pack("<Q", val)


def set_k1(mask):
    return b"\xb8" + struct.pack("<I", mask) + hx("c5f892c8")


def load_zmm(reg, off=0):
    # vmovaps zmm<reg>,[rax+off]（off 64 的倍數）
    modrm = 0x40 | (reg << 3)
    return mov_rax(DATA + off) + hx("62f17c4828") + bytes([modrm, 0])


def lanes32(r, reg=0, n=16):
    return struct.unpack(
        f"<{n}I", r["zmm_regs"][reg].to_bytes(64, "little")[:4 * n])


def lanesf(r, reg=0, n=16):
    return struct.unpack(
        f"<{n}f", r["zmm_regs"][reg].to_bytes(64, "little")[:4 * n])


def run_zmm(insn, *blobs, pre=b""):
    """blobs 依序載入 zmm1,zmm2,zmm3；執行 insn 後 ret。"""
    data = b"".join(b.ljust(64, b"\0")[:64] for b in blobs)
    code = pre
    for i in range(len(blobs)):
        code += load_zmm(i + 1, i * 64)
    code += insn + b"\xc3"
    r = trace(code, data)
    assert r["status"] == "returned", r
    return r


class TestDecode(unittest.TestCase):
    def test_new_mnemonics_supported(self):
        cases = {
            "62f275488dc2": "vpermb", "62f2f5488dc2": "vpermw",
            "62f27d488fc9": "vpshufbitqmb",
            "62f27d4826c9": "vptestmb",
            "62f27d48c4c1": "vpconflictd",
            "62f27d4889c1": "vpexpandd",
            "62f27d488bc8": "vpcompressd",
            "62f27d488b08": "vpcompressd",
            "62f17d4872c903": "vprold",
            "62f2754815c2": "vprolvd",
            "62f2f54840c2": "vpmullq",
            "62f2f54828c2": "vpmuldq",
            "62f275480bc2": "vpmulhrsw",
            "62f2754804c2": "vpmaddubsw",
            "62f3754850c205": "vrangeps",
            "62f37d4856c105": "vreduceps",
            "62f3754854c205": "vfixupimmps",
            "62f37d4866c805": "vfpclassps",
            "62f27e4830c8": "vpmovwb",
            "62f27e4820c8": "vpmovswb",
            "62f27e4810c8": "vpmovuswb",
            "62f27d4820c1": "vpmovsxbw",
            "62f27d4831c1": "vpmovzxbd",
            "62f17c4879c1": "vcvtps2udq",
            "62f17f487ac1": "vcvtudq2ps",
            "62f1fc485bc1": "vcvtqq2ps",
            "62f17d487bc1": "vcvtps2qq",
            "62f27d4813c1": "vcvtph2ps",
            "62f37d481dc804": "vcvtps2ph",
            "62f17e4870c11b": "vpshufhw",
            "62f17e4812c1": "vmovsldup",
            "62f27d49920488": "vgatherdps",
            "62f27d49a20488": "vscatterdps",
            "62e27d43921488": "vgatherdps",
            "62f27548dcc2": "vaesenc",
            "62f3f548cec205": "vgf2p8affineqb",
            "62f2f548b4c2": "vpmadd52luq",
            "62f2f54883c2": "vpmultishiftqb",
            "62f2754850c2": "vpdpbusd",
            "62f27e4872c8": "vcvtneps2bf16",
            "62f2774872c2": "vcvtne2ps2bf16",
            "62f2764852c2": "vdpbf16ps",
            "62f27d281900": "vbroadcastf32x2",
            "62f2fe482ac1": "vpbroadcastmb2q",
            "62f3f5481ac201": "vinsertf64x4",
            "62f3fd481bc801": "vextractf64x4",
            "62f2f54811c2": "vpsravw",
            "62f27d48c8c1": "vexp2ps",
            "62f275082dc2": "vscalefss",
            "62f176087bc0": "vcvtusi2ss",
            "62f17e0879c0": "vcvtss2usi",
        }
        for code, mn in cases.items():
            d = M.decode_x86_insn(hx(code), 0, mode64=True)
            self.assertEqual(d["mnemonic"], mn, code)
            self.assertTrue(d["sim_supported"], code)

    def test_gather_high_regs_vsib(self):
        d = M.decode_x86_insn(hx("62e27d43921488"), 0,
                              mode64=True)
        self.assertIn("zmm18{k3}", d["op_str"])
        self.assertIn("zmm17*4", d["op_str"])
        d = M.decode_x86_insn(hx("62927d4992444810"), 0,
                              mode64=True)
        self.assertEqual(d["mnemonic"], "vgatherdps")
        self.assertIn("r8 + zmm9*2 + 0x40", d["op_str"])
        self.assertTrue(d["sim_supported"])
        # gather 無 mask 為非法：aaa=0 明標未支援
        d = M.decode_x86_insn(hx("62f27d48920488"), 0,
                              mode64=True)
        self.assertFalse(d["sim_supported"])

    def test_rounding_decode(self):
        for code, mode, suffix in (
                ("62f1741858c2", 0, "{rn-sae}"),
                ("62f1743858c2", 1, "{rd-sae}"),
                ("62f1745858c2", 2, "{ru-sae}"),
                ("62f1747858c2", 3, "{rz-sae}")):
            d = M.decode_x86_insn(hx(code), 0, mode64=True)
            self.assertEqual(d["mnemonic"], "vaddps")
            self.assertEqual(d["evex_rounding"], mode)
            self.assertTrue(d["evex_sae"])
            self.assertIn("zmm2" + suffix, d["op_str"])
            self.assertTrue(d["sim_supported"])
        d = M.decode_x86_insn(hx("62f1761858c2"), 0,
                              mode64=True)
        self.assertEqual(d["mnemonic"], "vaddss")
        self.assertIn("{rn-sae}", d["op_str"])
        # SAE-only
        d = M.decode_x86_insn(hx("62f27d1842c1"), 0,
                              mode64=True)
        self.assertEqual(d["mnemonic"], "vgetexpps")
        self.assertIsNone(d["evex_rounding"])
        self.assertTrue(d["evex_sae"])
        self.assertIn("{sae}", d["op_str"])
        self.assertTrue(d["sim_supported"])
        # 非法：整數指令 b=1 reg 形式明標未支援
        d = M.decode_x86_insn(hx("62f17518fec2"), 0,
                              mode64=True)
        self.assertFalse(d["sim_supported"])
        # 非法：SAE-only 指令 LL!=0
        d = M.decode_x86_insn(hx("62f27d3842c1"), 0,
                              mode64=True)
        self.assertFalse(d["sim_supported"])


class TestRoundingSim(unittest.TestCase):
    def test_packed_add_tie_modes(self):
        a = struct.pack("<16f", *([1.0] * 16))
        b = struct.pack("<16f", *([2.0 ** -24] * 16))
        expect = {0: 0x3F800000, 1: 0x3F800000,
                  2: 0x3F800001, 3: 0x3F800000}
        for mode, want in expect.items():
            p2 = 0x18 | (mode << 5)
            insn = bytes([0x62, 0xF1, 0x74, p2, 0x58, 0xC2])
            r = run_zmm(insn, a, b)
            self.assertEqual(lanes32(r)[0], want, mode)

    def test_scalar_and_overflow_and_subnormal(self):
        # vaddss xmm0,xmm1,xmm2{ru-sae} tie -> 向上
        a = struct.pack("<16f", 1.0, *([0] * 15))
        b = struct.pack("<16f", 2.0 ** -24, *([0] * 15))
        r = run_zmm(hx("62f1765858c2"), a, b)
        self.assertEqual(lanes32(r)[0], 0x3F800001)
        # overflow：max+max rd -> max finite；ru -> +inf
        big = struct.pack("<16f", *([3.4028235e38] * 16))
        r = run_zmm(hx("62f1743858c2"), big, big)
        self.assertEqual(lanes32(r)[0], 0x7F7FFFFF)
        r = run_zmm(hx("62f1745858c2"), big, big)
        self.assertEqual(lanes32(r)[0], 0x7F800000)
        # subnormal tie：2^-127 * 0.5，rn -> 0，ru -> min sub
        sub = struct.pack("<16I", *([1] * 16))
        half = struct.pack("<16f", *([0.5] * 16))
        r = run_zmm(hx("62f1741859c2"), sub, half)  # vmulps rn
        self.assertEqual(lanes32(r)[0], 0)
        r = run_zmm(hx("62f1745859c2"), sub, half)  # ru
        self.assertEqual(lanes32(r)[0], 1)

    def test_sqrt_fma_cvt_rounding(self):
        two = struct.pack("<16f", *([2.0] * 16))
        # vsqrtps zmm0,zmm1{rn-sae} sqrt(2) f32
        r = run_zmm(hx("62f17c1851c1"), two)
        self.assertEqual(lanes32(r)[0], 0x3FB504F3)
        # vfmadd231ps zmm0,zmm1,zmm2{rn-sae}：0+1.5*2=3
        r = run_zmm(hx("62f27518b8c2"),
                    struct.pack("<16f", *([1.5] * 16)),
                    struct.pack("<16f", *([2.0] * 16)))
        self.assertEqual(lanesf(r)[0], 3.0)
        # vcvtps2dq rn：2.5->2（ties even）、3.5->4
        vals = struct.pack("<16f", 2.5, 3.5, -2.5, *([0] * 13))
        r = run_zmm(hx("62f17d185bc1"), vals)
        self.assertEqual(lanes32(r)[:3], (2, 4, 0xFFFFFFFE))
        # vcvtps2udq：-1.0 -> indefinite 0x80000000
        vals = struct.pack("<16f", -1.0, 3.0, *([0] * 14))
        r = run_zmm(hx("62f17c4879c1"), vals)
        self.assertEqual(lanes32(r)[:2], (0x80000000, 3))

    def test_sae_only_sim(self):
        vals = struct.pack("<16f", 8.0, 0.5, *([1.0] * 14))
        r = run_zmm(hx("62f27d1842c1"), vals)  # vgetexpps{sae}
        self.assertEqual(lanesf(r)[:2], (3.0, -1.0))


class TestExtSim(unittest.TestCase):
    def test_permute_expand_compress_conflict(self):
        src = bytes(range(64))
        idx = bytes([63, 0, 1] + [0] * 61)
        r = run_zmm(hx("62f275488dc2"), idx, src)  # vpermb
        self.assertEqual(r["zmm_regs"][0] & 0xFFFFFF,
                         63 | (0 << 8) | (1 << 16))
        vals = struct.pack("<16I", *range(10, 26))
        r = run_zmm(hx("62f27d4989c1"), vals,
                    pre=set_k1(0b101))  # vpexpandd{k1}
        self.assertEqual(lanes32(r)[:4], (10, 0, 11, 0))
        r = run_zmm(hx("62f27d498bc8"), vals,
                    pre=set_k1(0b101))  # vpcompressd{k1}
        self.assertEqual(lanes32(r)[:4], (10, 12, 0, 0))
        dup = struct.pack("<16I", 5, 7, 5, 5, 7, *([0] * 11))
        r = run_zmm(hx("62f27d48c4c1"), dup)  # vpconflictd
        self.assertEqual(lanes32(r)[:5], (0, 0, 0b001, 0b101,
                                           0b010))

    def test_rotate_and_int_mul(self):
        vals = struct.pack("<16I", 0x80000001, *([0] * 15))
        r = run_zmm(hx("62f17d4872c903"), vals)  # vprold 3
        self.assertEqual(lanes32(r)[0], 0x0000000C)
        cnt = struct.pack("<16I", 1, *([0] * 15))
        r = run_zmm(hx("62f2754815c2"), vals, cnt)  # vprolvd
        self.assertEqual(lanes32(r)[0], 0x00000003)
        a = struct.pack("<8q", -3, *([0] * 7))
        b = struct.pack("<8q", 4, *([0] * 7))
        r = run_zmm(hx("62f2f54840c2"), a, b)  # vpmullq
        self.assertEqual(struct.unpack(
            "<q", r["zmm_regs"][0].to_bytes(64, "little")[:8])[0],
            -12)

    def test_down_up_cvt(self):
        vals = struct.pack("<32H", *range(16),
                           *[200 + i for i in range(16)])
        r = run_zmm(hx("62f27e4830c8"), vals)  # vpmovwb ymm0
        self.assertEqual(
            r["zmm_regs"][0].to_bytes(64, "little")[:32],
            bytes(list(range(16)) + [200 + i for i in range(16)]))
        sat = struct.pack("<32h", 300, -5, *([0] * 14),
                          *([0] * 16))
        r = run_zmm(hx("62f27e4810c8"), sat)  # vpmovuswb
        self.assertEqual(
            r["zmm_regs"][0].to_bytes(64, "little")[:2],
            bytes([255, 0]))
        small = struct.pack("<16h", -2, 3, *([0] * 14))
        r = run_zmm(hx("62f27d4820c1"), small)  # vpmovsxbw
        self.assertEqual(
            struct.unpack("<4i", r["zmm_regs"][0].to_bytes(
                64, "little")[:16]), (-2, 3, 0, 0))

    def test_gather_scatter(self):
        vals = struct.pack("<16I", *range(100, 116))
        idx = struct.pack("<16i", 3, 0, 15, 1, *([0] * 12))
        data = vals.ljust(64, b"\0") + idx.ljust(64, b"\0")
        code = (set_k1(0b1111) + load_zmm(1, 64) + mov_rax()
                + hx("62f27d49920488") + b"\xc3")
        r = trace(code, data)
        self.assertEqual(r["status"], "returned", r)
        self.assertEqual(lanes32(r)[:4], (103, 100, 115, 101))
        # scatter：zmm0 值寫到 idx 位置（mask 1100 只寫前兩）
        src = struct.pack("<16I", 900, 901, 902, *([0] * 13))
        data2 = bytearray(128)
        data2[64:128] = idx.ljust(64, b"\0")
        code2 = (set_k1(0b0011) + load_zmm(1, 64)
                 + mov_rax(DATA + 128)
                 + hx("62f17c482800")  # zmm0 = src（下段資料）
                 + mov_rax() + hx("62f27d49a20488") + b"\xc3")
        r2 = trace(code2, bytes(data2) + src.ljust(64, b"\0"))
        self.assertEqual(r2["status"], "returned", r2)
        mem = r2["memory"].read(DATA, 64) \
            if hasattr(r2.get("memory"), "read") else None
        if mem is not None:
            got = struct.unpack("<16I", mem)
            self.assertEqual((got[3], got[0], got[15]),
                             (900, 901, 0))

    def test_fp_special(self):
        a = struct.pack("<16f", 1.5, *([0] * 15))
        b = struct.pack("<16f", -2.25, *([0] * 15))
        r = run_zmm(hx("62f3754850c205"), a, b)  # vrangeps 5
        self.assertEqual(lanesf(r)[0], -1.5)
        v = struct.pack("<16f", 1.75, *([0] * 15))
        r = run_zmm(hx("62f37d4856c100"), v)  # vreduceps rn n=0
        self.assertEqual(lanesf(r)[0], -0.25)
        # vfpclassps k1,zmm0,0xff：+0/-0/+inf/-inf/sub/-fin
        vals = struct.pack(
            "<16I", 0, 0x80000000, 0x7F800000, 0xFF800000,
            1, 0xBF800000, 0x7FC00000, 0x7F800001,
            *([0x3F800000] * 8))
        code = load_zmm(0, 0) + hx("62f37d4866c8ff") + b"\xc3"
        r = trace(code, vals.ljust(64, b"\0"))
        self.assertEqual(r["status"], "returned", r)
        k1 = r["k_regs"][1]
        self.assertEqual(
            [bool(k1 >> i & 1) for i in range(8)],
            [True, True, True, True, True, True, True, True])
        self.assertFalse(k1 >> 8 & 1)  # +1.0 無 class bit

    def test_crypto_gfni_vnni_bf16(self):
        zero = bytes(64)
        r = run_zmm(hx("62f27548dcc2"), zero, zero)  # vaesenc
        self.assertEqual(
            r["zmm_regs"][0].to_bytes(64, "little")[:16],
            bytes([0x63] * 16))
        # GFNI affine oracle：x=0x53 matrix/imm -> 0xfe/0xcf
        inp = bytes([0x53] * 64)
        mat = struct.pack("<8Q", *([0x1F1E1C1810080402] * 8))
        r = run_zmm(hx("62f3f548cec263"), inp, mat)
        self.assertEqual(r["zmm_regs"][0] & 0xFF, 0xFE)
        r = run_zmm(hx("62f3f548cfc263"), inp, mat)
        self.assertEqual(r["zmm_regs"][0] & 0xFF, 0xCF)
        # VNNI：dst0 + sum(u8*s8)；a=1.. b=1 -> 1+2+3+4=10
        va = bytes([1, 2, 3, 4] + [0] * 60)
        vb = bytes([1, 1, 1, 1] + [0] * 60)
        r = run_zmm(hx("62f2754850c2"), va, vb)  # vpdpbusd
        self.assertEqual(lanes32(r)[0], 10)
        # BF16 cvt：1.0->0x3f80、-2.0->0xc000
        vals = struct.pack("<16f", 1.0, -2.0, *([0] * 14))
        r = run_zmm(hx("62f27e4872c8"), vals)
        self.assertEqual(struct.unpack(
            "<2H", r["zmm_regs"][0].to_bytes(64, "little")[:4]),
            (0x3F80, 0xC000))
        # dpbf16：(1,2)·(3,4)=11
        pa = struct.pack("<16I", 0x40003F80, *([0] * 15))
        pb = struct.pack("<16I", 0x40804040, *([0] * 15))
        r = run_zmm(hx("62f2764852c2"), pa, pb)
        self.assertEqual(lanesf(r)[0], 11.0)

    def test_shuffle_insert_extract_scalar_gpr(self):
        vals = struct.pack("<16f", *range(16))
        r = run_zmm(hx("62f17e4812c1"), vals)  # vmovsldup
        self.assertEqual(lanesf(r)[:4], (0.0, 0.0, 2.0, 2.0))
        hi = struct.pack("<8d", *range(100, 108))
        r = run_zmm(hx("62f3fd481bc801"), hi)  # vextractf64x4 1
        self.assertEqual(struct.unpack(
            "<4d", r["zmm_regs"][0].to_bytes(64, "little")[:32]),
            (104.0, 105.0, 106.0, 107.0))
        # vcvtusi2ss xmm0,xmm1,eax（eax=3）
        code = (b"\xb8\x03\0\0\0" + hx("62f176087bc0")
                + b"\xc3")
        r = trace(code)
        self.assertEqual(r["status"], "returned", r)
        self.assertEqual(lanesf(r)[0], 3.0)
        # vcvtss2usi eax,xmm0（3.5 rn -> 4）
        vals = struct.pack("<16f", 3.5, *([0] * 15))
        code = load_zmm(0, 0) + hx("62f17e0879c0") + b"\xc3"
        r = trace(code, vals.ljust(64, b"\0"))
        self.assertEqual(r["regs"]["rax"] & 0xFFFFFFFF, 4)


def fh4_comp(v):
    if v < 128:
        return bytes([v << 1])
    if v < 16384:
        return struct.pack("<H", (v << 2) | 1)
    if v < 2097152:
        return ((v << 3) | 3).to_bytes(3, "little")
    if v < 268435456:
        return struct.pack("<I", (v << 4) | 7)
    return b"\x0f" + struct.pack("<I", v)


def make_pe64_fh4():
    """PE32+：export handler + jmp thunk + import thunk，
    三筆 FuncInfo4（try/unwind、separated、catch funclet）。"""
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
    struct.pack_into("<II", data, opt + 112, 0x2200, 0x100)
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

    def rva_off(rva):
        for va, raw, span in ((0x1000, 0x400, 0x1000),
                              (0x2000, 0x800, 0x1000),
                              (0x3000, 0xC00, 0x1000),
                              (0x4000, 0x1000, 0x2000)):
            if va <= rva < va + span:
                return raw + (rva - va)
        raise ValueError(rva)

    # .text：0x1000 jmp[IAT EH4]、0x1010 jmp rel32->export
    # 0x1100 export handler 本體、函式 0x1200/0x1300/0x1400
    data[0x400:0x402] = hx("ff25")
    struct.pack_into("<i", data, 0x402, 0x20A0 - 0x1006)
    data[0x410] = 0xE9
    struct.pack_into("<i", data, 0x411, 0x1100 - 0x1015)
    for rva in (0x1100, 0x1200, 0x1300, 0x1400, 0x1250):
        data[rva_off(rva)] = 0xC3
    # imports
    struct.pack_into("<IIIII", data, 0x800, 0x2080, 0, 0,
                     0x20C0, 0x20A0)
    struct.pack_into("<QQ", data, 0x880, 0x2100, 0)
    struct.pack_into("<QQ", data, 0x8A0, 0x2100, 0)
    dll = b"VCRUNTIME140_1.dll\0"
    data[0x8C0:0x8C0 + len(dll)] = dll
    nm = b"__CxxFrameHandler4\0"
    struct.pack_into("<H", data, 0x900, 0)
    data[0x902:0x902 + len(nm)] = nm
    # exports @RVA0x2200：1 function(0x1100) 1 name
    eo = rva_off(0x2200)
    struct.pack_into("<IIHHIIIII II".replace(" ", ""), data, eo,
                     0, 0, 0, 0, 0x2260, 1, 1, 1,
                     0x2240, 0x2248, 0x2250)
    struct.pack_into("<I", data, rva_off(0x2240), 0x1100)
    struct.pack_into("<I", data, rva_off(0x2248), 0x2270)
    struct.pack_into("<H", data, rva_off(0x2250), 0)
    data[rva_off(0x2260):rva_off(0x2260) + 8] = b"test.dll"
    data[rva_off(0x2270):rva_off(0x2270) + len(nm)] = nm
    # .pdata：export 本體 / jmp thunk / import thunk
    for k, (begin, unwind) in enumerate(
            ((0x1200, 0x4000), (0x1300, 0x4100),
             (0x1400, 0x4200))):
        struct.pack_into("<III", data, 0xC00 + 12 * k,
                         begin, begin + 0x40, unwind)
    for raw, handler, fi4 in (
            (0x1000, 0x1100, 0x4800), (0x1100, 0x1010, 0x4880),
            (0x1200, 0x1000, 0x4900)):
        data[raw] = 1 | (1 << 3)
        struct.pack_into("<I", data, raw + 4, handler)
        struct.pack_into("<I", data, raw + 8, fi4)
    # FuncInfo4 A @0x4800 header 0x78 unwind+try+ehs+noexcept
    o = rva_off(0x4800)
    data[o] = 0x78
    struct.pack_into("<III", data, o + 1, 0x4A00, 0x4A40,
                     0x4B00)
    # unwind map @0x4A00：4 entries type0/1/2/3
    um = fh4_comp(4)
    um += fh4_comp(0 << 2 | 0)                       # type0
    um += fh4_comp(0 << 2 | 1) + struct.pack("<I", 0x1250) \
        + fh4_comp(16)                               # type1
    um += fh4_comp(1 << 2 | 2) + struct.pack("<I", 0x1250) \
        + fh4_comp(32)                               # type2
    um += fh4_comp(1 << 2 | 3) + struct.pack("<I", 0x1250)
    data[rva_off(0x4A00):rva_off(0x4A00) + len(um)] = um
    # try map @0x4A40：1 block low0 high0 catchHigh1
    tm = fh4_comp(1) + fh4_comp(0) + fh4_comp(0) \
        + fh4_comp(1) + struct.pack("<I", 0x4A80)
    data[rva_off(0x4A40):rva_off(0x4A40) + len(tm)] = tm
    # handler array @0x4A80：2 catches
    ha = fh4_comp(2)
    # catch1：header adj|type|catchobj|cont1-offset
    ha += bytes([0x01 | 0x02 | 0x04 | 0x10])
    ha += fh4_comp(9)  # const|reference
    ha += struct.pack("<I", 0x4AC0)
    ha += fh4_comp(24)
    ha += struct.pack("<I", 0x1250)
    ha += fh4_comp(0x30)  # continuation offset
    # catch2：catch(...) header cont0
    ha += bytes([0x00]) + struct.pack("<I", 0x1250)
    data[rva_off(0x4A80):rva_off(0x4A80) + len(ha)] = ha
    td = b".?AVexception@std@@\0"
    data[rva_off(0x4AC0) + 16:rva_off(0x4AC0) + 16 + len(td)] = td
    # IP map A @0x4B00：delta10 state0、delta5 state1
    ipm = fh4_comp(2) + fh4_comp(10) + fh4_comp(1) \
        + fh4_comp(5) + fh4_comp(2)
    data[rva_off(0x4B00):rva_off(0x4B00) + len(ipm)] = ipm
    # FuncInfo4 B @0x4880 separated+ehs+noexcept=0x62
    o = rva_off(0x4880)
    data[o] = 0x62
    struct.pack_into("<I", data, o + 1, 0x4C00)
    sep = fh4_comp(2) + struct.pack("<II", 0x9999, 0x4C80) \
        + struct.pack("<II", 0x1300, 0x4C40)
    data[rva_off(0x4C00):rva_off(0x4C00) + len(sep)] = sep
    ipm = fh4_comp(1) + fh4_comp(7) + fh4_comp(0)
    data[rva_off(0x4C40):rva_off(0x4C40) + len(ipm)] = ipm
    # FuncInfo4 C @0x4900 catchfunclet|BBT|ehs=0x25
    o = rva_off(0x4900)
    data[o] = 0x25
    blob = fh4_comp(123) + struct.pack("<I", 0x4B40) \
        + fh4_comp(32)
    data[o + 1:o + 1 + len(blob)] = blob
    ipm = fh4_comp(1) + fh4_comp(3) + fh4_comp(1)
    data[rva_off(0x4B40):rva_off(0x4B40) + len(ipm)] = ipm
    return bytes(data)


class TestFuncInfo4(unittest.TestCase):
    def test_compressed_int_lengths(self):
        for v in (0, 127, 128, 16383, 16384, 2097151,
                  2097152, 268435455, 268435456, 0xFFFFFFFF):
            enc = fh4_comp(v)
            got, nxt = M._r28b_fh4_read_compressed(enc, 0)
            self.assertEqual(got, v)
            self.assertEqual(nxt, len(enc))
        got, _ = M._r28b_fh4_read_compressed(b"\x0f\x01", 0)
        self.assertIsNone(got)

    def test_full_parse_and_handler_identity(self):
        r = M.analyze_cpp_eh(make_pe64_fh4())
        self.assertEqual(r["handler_kinds"].get("cxx_eh4"), 3)
        self.assertEqual(len(r["funcinfo4s"]), 3)
        self.assertEqual(r["funcinfo4_map_complete"], 3)
        self.assertEqual(r["try_block_count"], 1)
        self.assertEqual(r["catch_count"], 2)
        self.assertEqual(r["catch_types"],
                         ["...", "std::exception"])
        a, b, c = sorted(r["funcinfo4s"],
                         key=lambda f: f["rva"])
        self.assertEqual([u["type"] for u in a["unwind_map"]],
                         [0, 1, 2, 3])
        self.assertEqual(a["unwind_map"][1]["extra"], 16)
        self.assertEqual(a["unwind_map"][3]["to_state"], -1)
        self.assertTrue(a["unwind_map"][3]
                        ["to_state_inferred"])
        catch = a["try_blocks"][0]["catches"][0]
        self.assertEqual(catch["catch_type"], "std::exception")
        self.assertEqual(catch["adjective_names"],
                         ["const", "reference"])
        self.assertEqual(catch["disp_catch_obj"], 24)
        self.assertEqual(catch["continuations"][0]["rva"],
                         0x1200 + 0x30)
        self.assertEqual(
            [(e["ip_rva"], e["state"])
             for e in a["ip_to_state"]],
            [(0x120A, 0), (0x120F, 1)])
        # separated 依 func begin 選表
        self.assertEqual(b["disp_ip_to_state"], 0x4C40)
        self.assertEqual(b["ip_to_state"][0]["state"], -1)
        # catch funclet + BBT 推定
        self.assertTrue(c["flags"]["is_catch_funclet"])
        self.assertEqual(c["bbt_value_inferred"], 123)
        self.assertEqual(c["disp_frame"], 32)
        text = M.format_cpp_eh(r)
        self.assertIn("catch(std::exception)", text)
        self.assertIn("map_complete=True", text)

    def test_truncated_partial_marked(self):
        data = bytearray(make_pe64_fh4())
        # 破壞 A 的 dispUnwind 指向超界
        struct.pack_into("<I", data, 0x1800 + 1, 0x7FFFFF00)
        r = M.analyze_cpp_eh(bytes(data))
        a = [f for f in r["funcinfo4s"]
             if f["rva"] == 0x4800][0]
        self.assertFalse(a["map_complete"])
        self.assertTrue(a["partial"])
        self.assertTrue(a["reject_reasons"])

    def test_cli_cpp_eh(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "eh64.exe"
            p.write_bytes(make_pe64_fh4())
            proc = subprocess.run(
                [sys.executable, str(TOOL), str(p),
                 "--cpp-eh-info"],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("FuncInfo4", proc.stdout)
            self.assertIn("std::exception", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

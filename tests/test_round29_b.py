#!/usr/bin/env python3
# 第二十九輪 B 線：C++/SEH handler unknown 削減。
# 合成 PE fixture（只靜態分析，絕不執行樣本真碼）：
# jmp thunk 鏈->GS stub、GS+SEH 全形、組語 SEH handler、
# 嚴格 FuncInfo4 推定、GS+EH/EH4/SEH 身分、delay import、
# export forwarder、CFG thunk 形、具名 handler、chained、
# unknown 原因分桶與負例。
# 執行：VB6_TOOL=reports/round29_b_work/vb6_tool.py \
#       python3 tests/test_round29_b.py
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
    ROOT / "reports" / "round29_b_work" / "vb6_tool.py",
    ROOT / "work" / "vb6_tool.py",
]
TOOL = Path(os.environ.get("VB6_TOOL") or next(
    (p for p in _candidates if p.exists()), _candidates[-1]))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r29b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r29b"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
hx = bytes.fromhex


def fh4_comp(v):
    if v < 128:
        return bytes([v << 1])
    if v < 16384:
        return struct.pack("<H", (v << 2) | 1)
    return ((v << 3) | 3).to_bytes(3, "little")


def make_pe64_handlers():
    """PE32+ 合成 fixture。

    .text RVA0x1000 raw0x400、.rdata 0x2000 raw0x1400、
    .pdata 0x3000 raw0x1800、.xdata 0x4000 raw0x1C00。
    函式 begin 自 0x1900 起每 0x40 一筆，unwind info 在
    .xdata 0x4000 起每 0x40 一筆（handler data inline）。
    """
    data = bytearray(0x3C00)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    opt_size = 0xF0
    struct.pack_into("<HHIIIHH", data, 0x84,
                     0x8664, 4, 0, 0, 0, opt_size, 0x0022)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<I", data, opt + 16, 0x1900)
    struct.pack_into("<Q", data, opt + 24, 0x140000000)
    struct.pack_into("<I", data, opt + 108, 16)
    # 目錄：export 0x2200、import 0x2000、exception 0x3000、
    # delay import 0x22E0
    struct.pack_into("<II", data, opt + 112, 0x2200, 0x180)
    struct.pack_into("<II", data, opt + 120, 0x2000, 60)
    struct.pack_into("<II", data, opt + 136, 0x3000, 12 * 24)
    struct.pack_into("<II", data, opt + 112 + 13 * 8,
                     0x22E0, 64)
    sec = opt + opt_size
    for k, (name, va, vsize, raw, rsize, chars) in enumerate((
            (b".text", 0x1000, 0x1000, 0x400, 0x1000, 0x60000020),
            (b".rdata", 0x2000, 0x1000, 0x1400, 0x400, 0x40000040),
            (b".pdata", 0x3000, 0x1000, 0x1800, 0x400, 0x40000040),
            (b".xdata", 0x4000, 0x2000, 0x1C00, 0x2000,
             0x40000040))):
        o = sec + k * 40
        data[o:o + len(name)] = name
        struct.pack_into("<IIII", data, o + 8, vsize, va,
                         rsize, raw)
        struct.pack_into("<I", data, o + 36, chars)

    def off(rva):
        for va, raw, span in ((0x1000, 0x400, 0x1000),
                              (0x2000, 0x1400, 0x400),
                              (0x3000, 0x1800, 0x400),
                              (0x4000, 0x1C00, 0x2000)):
            if va <= rva < va + span:
                return raw + (rva - va)
        raise ValueError(hex(rva))

    def put(rva, blob):
        o = off(rva)
        data[o:o + len(blob)] = blob

    def jmp_rel32(at, tgt):
        put(at, b"\xe9" + struct.pack("<i", tgt - at - 5))

    def jmp_iat(at, slot_rva):
        put(at, b"\xff\x25" + struct.pack(
            "<i", slot_rva - at - 6))

    def call_rel32(at, tgt):
        put(at, b"\xe8" + struct.pack("<i", tgt - at - 5))

    # ── imports：IAT slots .rdata 0x20A0 起 ──
    # 0:C_specific 1:C_specific_noexcept 2:RtlVirtualUnwind
    # 3:GS_EH4 4:GS_EH 5:GS_SEH（同一 DLL 名稱表簡化）
    struct.pack_into("<IIIII", data, off(0x2000),
                     0x2080, 0, 0, 0x20E0, 0x20A0)
    names = [b"__C_specific_handler", b"__C_specific_handler_noexcept",
             b"RtlVirtualUnwind", b"__GSHandlerCheck_EH4",
             b"__GSHandlerCheck_EH", b"__GSHandlerCheck_SEH"]
    for k, nm in enumerate(names):
        nrva = 0x2100 + k * 0x28
        struct.pack_into("<Q", data, off(0x2080) + 8 * k, nrva)
        struct.pack_into("<Q", data, off(0x20A0) + 8 * k, nrva)
        struct.pack_into("<H", data, off(nrva), 0)
        put(nrva + 2, nm + b"\0")
    put(0x20E0, b"VCRUNTIME140.dll\0")
    # ── delay import：__CxxFrameHandler4，IAT slot 0x2330 ──
    struct.pack_into("<IIIIIIII", data, off(0x22E0),
                     1, 0x2340, 0, 0x2330, 0x2320, 0, 0, 0)
    struct.pack_into("<Q", data, off(0x2320), 0x2360)
    put(0x2340, b"vcruntime140_1.dll\0")
    struct.pack_into("<H", data, off(0x2360), 0)
    put(0x2362, b"__CxxFrameHandler4\0")
    # ── exports：MyHandler 本體 0x1050、FwdHandler forwarder ──
    eo = off(0x2200)
    struct.pack_into("<IIHHIIIII II".replace(" ", ""), data, eo,
                     0, 0, 0, 0, 0x2270, 1, 2, 2,
                     0x2240, 0x2250, 0x2268)
    struct.pack_into("<II", data, off(0x2240), 0x1050, 0x2280)
    struct.pack_into("<II", data, off(0x2250), 0x22B0, 0x22C0)
    struct.pack_into("<HH", data, off(0x2268), 0, 1)
    put(0x2270, b"test.dll\0")
    put(0x2280, b"VCRUNTIME140.__C_specific_handler\0")
    put(0x22B0, b"MyHandler\0")
    put(0x22C0, b"FwdHandler\0")

    # ── .text handler 本體/thunk ──
    jmp_rel32(0x1000, 0x1100)            # ILT -> GS stub
    put(0x1010, b"\xeb\x06")             # jmp short -> 0x1018
    jmp_rel32(0x1018, 0x1100)
    jmp_rel32(0x1020, 0x1020)            # 自我循環（負例）
    # mov rax,[rip+IAT noexcept]; jmp rax（CFG 形）
    put(0x1030, hx("488b05") + struct.pack(
        "<i", 0x20A8 - 0x1037) + hx("ffe0"))
    put(0x1050, b"\xc3")                 # MyHandler 本體
    # GS stub @0x1100，call GS check @0x1200
    put(0x1100, hx("4883ec284d8b4138488bca498bd1"))
    call_rel32(0x110E, 0x1200)
    put(0x1113, hx("b8010000004883c428c3"))
    # __GSHandlerCheck 本體開頭 @0x1200
    put(0x1200, hx("4053458b18488bda4183e3f84c8bc941") + b"\xc3")
    # GS+SEH 全形 @0x1300：call GS check、call C_specific thunk
    gs_seh = bytearray(0x80)
    head = hx("488bc4488958084889681048897018488978204156"
              "4883ec204d8b5138")
    gs_seh[:len(head)] = head
    arith = hx("418b1a48c1e3044903da4c8d4304")
    gs_seh[0x2F:0x2F + len(arith)] = arith
    put(0x1300, bytes(gs_seh))
    call_rel32(0x133D, 0x1200)
    call_rel32(0x1365, 0x1400)
    jmp_iat(0x1400, 0x20A0)              # C_specific import thunk
    # 組語 SEH handler @0x1500
    asm = hx("5657535541544155415641579c4883ec40") \
        + hx("498b4078498b98f8000000498b71084d8b5938458b13"
             "4e8d1416493bda") \
        + hx("498b8098000000458b53044e8d1416493bda") \
        + hx("488d7010498db800020000b914000000fcf348a5") \
        + hx("488b7808488b7010498980980000004989b0a8000000"
             "4989b8b0000000") \
        + M._R29B_ASM_SEH_TAIL1 + M._R29B_ASM_SEH_TAIL2 \
        + hx("4c895424204c895c24284c8964243048894c2438")
    put(0x1500, asm)
    call_at = 0x1500 + len(asm)
    put(call_at, b"\xff\x15" + struct.pack(
        "<i", 0x20B0 - call_at - 6))     # RtlVirtualUnwind IAT
    put(call_at + 6, hx("b8010000004883c4409d415f415e415d"
                        "415c5d5b5f5ef3c3"))
    # 組語負例：只有 prologue @0x1600
    put(0x1600, hx("5657535541544155415641579c4883ec40c3"))
    put(0x1700, b"\xc3")                 # FH4 內部本體（未具名）
    put(0x1710, b"\xc3")                 # FH4 負例本體
    jmp_iat(0x1800, 0x2330)              # delay IAT FH4
    jmp_iat(0x1810, 0x20B8)              # GS_EH4
    jmp_iat(0x1820, 0x20C0)              # GS_EH
    jmp_iat(0x1830, 0x20C8)              # GS_SEH 身分

    # FuncInfo4 @0x4800（header 0x60、IP map @0x4805）
    put(0x4800, bytes([0x60]) + struct.pack("<I", 0x4805)
        + fh4_comp(1) + fh4_comp(0x10) + fh4_comp(0))
    # FuncInfo @0x4900（magic、maxState1、unwind @0x4980）
    put(0x4900, struct.pack("<IiIIIII", 0x19930520, 1,
                            0x4980, 0, 0, 0, 0))
    put(0x4980, struct.pack("<iI", -1, 0))
    # 嚴格 FH4 @0x4A00：header 0x28 unwind+EHS，
    # dispUnwind 0x4A09、dispIP 0x4A0F；unwind 1 筆
    # type3 action 0x1050；IP delta 0x10 state0
    fi4 = bytes([0x28]) + struct.pack("<II", 0x4A09, 0x4A0F)
    fi4 += fh4_comp(1) + fh4_comp(1 << 2 | 3) \
        + struct.pack("<I", 0x1050)
    assert 0x4A00 + len(fi4) == 0x4A0F, hex(len(fi4))
    fi4 += fh4_comp(1) + fh4_comp(0x10) + fh4_comp(1)
    put(0x4A00, fi4)
    # FH4 負例 @0x4B00：IP delta 超出函式範圍
    bad = bytes([0x60]) + struct.pack("<I", 0x4B05) \
        + fh4_comp(1) + fh4_comp(0x9000) + fh4_comp(0)
    put(0x4B00, bad)

    entries = []

    def add(handler, hd_words, flags=3):
        idx = len(entries)
        begin = 0x1900 + idx * 0x40
        unwind = 0x4000 + idx * 0x40
        put(begin, b"\xc3")
        uo = off(unwind)
        data[uo] = 1 | (flags << 3)
        struct.pack_into("<I", data, uo + 4, handler)
        for k, w in enumerate(hd_words):
            struct.pack_into("<I", data, uo + 8 + 4 * k, w)
        entries.append((begin, begin + 0x30, unwind))
        return begin

    scope1 = [1, 0x1900, 0x1910, 1, 0x1920, 0x41]
    add(0x1000, [0x60])                  # 0 ILT->GS stub
    add(0x1010, [0x80])                  # 1 short+rel32->GS stub
    add(0x1300, scope1)                  # 2 GS_SEH 全形本體
    # 3 組語 SEH，hd=[protected begin/end/offset/0]（begin 待定）
    b3 = 0x1900 + 3 * 0x40
    add(0x1500, [b3 + 8, b3 + 0x20, 0x30, 0], flags=1)
    add(0x1700, [0x4A00], flags=2)       # 4 FH4 內部推定
    add(0x1800, [0x4800])                # 5 delay FH4
    add(0x1810, [0x4800, 0x50])          # 6 GS_EH4
    add(0x1820, [0x4900, 0x58])          # 7 GS_EH
    add(0x1830, scope1)                  # 8 GS_SEH 身分
    add(0x1030, [1, 0x1900, 0x1910, 0x1050, 0x1920],
        flags=1)                         # 9 CFG 形 noexcept
    add(0x1050, [0])                     # 10 具名 MyHandler
    add(0x2280, [1, 0x1900, 0x1910, 0, 0x1920],
        flags=1)                         # 11 forwarder C_specific
    add(0x1020, [0x60])                  # 12 thunk 循環 unknown
    add(0x1600, [0], flags=1)            # 13 組語負例 unknown
    add(0x1710, [0x4B00], flags=2)       # 14 FH4 負例 unknown
    # 15 chained 片段：unwind flags=4，主函式為 entry0
    idx = len(entries)
    begin = 0x1900 + idx * 0x40
    unwind = 0x4000 + idx * 0x40
    put(begin, b"\xc3")
    uo = off(unwind)
    data[uo] = 1 | (4 << 3)
    struct.pack_into("<III", data, uo + 4,
                     entries[0][0], entries[0][1],
                     entries[0][2])
    entries.append((begin, begin + 0x30, unwind))
    for k, (begin, end, unwind) in enumerate(entries):
        struct.pack_into("<III", data, off(0x3000) + 12 * k,
                         begin, end, unwind)
    return bytes(data)


class TestHandlerUnknown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_pe64_handlers()
        cls.r = M.analyze_cpp_eh(cls.data)

    def test_kinds(self):
        k = self.r["handler_kinds"]
        self.assertEqual(self.r["with_handler"], 15)
        self.assertEqual(k.get("gs_handler"), 2)       # ILT+chain
        self.assertEqual(k.get("gs_handler_seh_scope"), 2)
        self.assertEqual(k.get("asm_seh_handler"), 1)
        self.assertEqual(k.get("cxx_eh4"), 1)          # delay
        self.assertEqual(k.get("cxx_eh4_inferred"), 1)
        self.assertEqual(k.get("gs_handler_eh4"), 1)
        self.assertEqual(k.get("gs_handler_eh"), 1)
        self.assertEqual(k.get("seh_c_specific"), 2)   # CFG+fwd
        self.assertEqual(k.get("named_other_handler"), 1)
        self.assertEqual(k.get("unknown"), 3)

    def test_evidence_and_reasons(self):
        ev = self.r["handler_evidence_counts"]
        self.assertEqual(
            ev.get("gs_stub_body+gs_check_callee"), 2)
        self.assertEqual(ev.get("identity:c_specific_noexcept"), 1)
        self.assertEqual(self.r["unknown_reasons"].get(
            "thunk_cycle"), 1)
        self.assertEqual(self.r["unknown_reasons"].get(
            "body_unmatched"), 2)
        det = {d["handler_rva"]: d
               for d in self.r["handler_details"]}
        self.assertEqual(det[0x1000]["thunk_hops"], 1)
        self.assertEqual(det[0x1000]["final_rva"], 0x1100)
        self.assertEqual(det[0x1000]["cookie_offset_raw"], 0x60)
        self.assertEqual(det[0x1010]["thunk_hops"], 2)

    def test_scope_cookie_and_asm(self):
        # GS_SEH scope table 被解析（2 筆）+ cookie 在表後
        self.assertEqual(len(self.r["scope_tables"]), 4)
        gs = [d for d in self.r["handler_details"]
              if d["kind"] == "gs_handler_seh_scope"]
        self.assertTrue(all(
            d["cookie_offset_raw"] == 0x41 for d in gs))
        scope_entries = [e for s in self.r["scope_tables"]
                         for e in s["entries"]]
        self.assertTrue(any(
            e.get("handler_constant") == 1
            for e in scope_entries))
        asm = self.r["asm_seh_handlers"]
        self.assertEqual(len(asm), 1)
        self.assertEqual(asm[0]["protected_begin_rva"],
                         asm[0]["func_begin_rva"] + 8)
        self.assertEqual(asm[0]["frame_offset"], 0x30)
        self.assertGreaterEqual(len(asm[0]["markers"]), 3)

    def test_funcinfo4_and_chained(self):
        self.assertEqual(len(self.r["funcinfo4s"]), 2)
        inferred = [f for f in self.r["funcinfo4s"]
                    if f.get("inferred")]
        self.assertEqual(len(inferred), 1)
        self.assertTrue(inferred[0]["map_complete"])
        self.assertEqual(self.r["chained_entries"], 1)
        self.assertEqual(
            self.r["chained_handler_resolved"], 1)
        text = M.format_cpp_eh(self.r)
        self.assertIn("handler 證據", text)
        self.assertIn("chained 片段 1", text)
        self.assertIn("unknown 原因", text)

    def test_delay_and_forwarder_identity(self):
        pe = M.parse_pe64(self.data)
        self.assertEqual(len(pe["delay_imports"]), 1)
        self.assertEqual(
            pe["delay_imports"][0]["dll"],
            "VCRUNTIME140_1.DLL")
        self.assertEqual(
            M._r27b_handler_identity(self.data, pe, 0x1800),
            "VCRUNTIME140_1.DLL.__CxxFrameHandler4")
        self.assertEqual(
            M._r27b_handler_identity(self.data, pe, 0x2280),
            "forwarder:VCRUNTIME140.__C_specific_handler")
        self.assertEqual(
            M._r27b_handler_identity(self.data, pe, 0x1050),
            "export:MyHandler")
        # GS stub 本體判準：thunk 本身不成立、鏈尾成立
        self.assertFalse(
            M._r27b_is_gs_handler_body(self.data, pe, 0x1000))
        self.assertTrue(
            M._r27b_is_gs_handler_body(self.data, pe, 0x1100))

    def test_cli_cpp_eh(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "eh64.exe"
            p.write_bytes(self.data)
            proc = subprocess.run(
                [sys.executable, str(TOOL), str(p),
                 "--cpp-eh-info"],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("gs_handler", proc.stdout)
            self.assertIn("asm_seh_handler", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

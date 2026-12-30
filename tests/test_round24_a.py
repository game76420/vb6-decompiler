#!/usr/bin/env python3
# 第二十四輪 A 線：.NET 結構化 C# + WinForms 還原基礎。
# 合成 .NET fixture 覆蓋 if/else、while、do-while、for 近似、
# switch、try/catch/finally（巢狀 EH）、using 近似、短路 &&、
# foreach 標註、無法結構化 goto 殘餘；WinForms 合成
# InitializeComponent 覆蓋控件建立/屬性/事件/Controls.Add/
# AddRange/SuspendLayout/ResumeLayout/Anchor 列舉。
# 真樣本（round23_b_work/samples 三支中的兩支）全量結構化量化
# 斷言；WinForms/WPF 在函式庫樣本應為未偵測。
# 全部只靜態分析，不執行樣本。
# 執行：python3 tests/test_round24_a.py
# 整合後以 VB6_TOOL=work/vb6_tool.py 執行同一測試。
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round24_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round24_a_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round23_b_work" / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r24a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r24a"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def make_pe(sections, dirs=None):
    opt_size = 0xE0
    hdr_size = 0x200
    dos = bytearray(hdr_size)
    dos[:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x80)
    pe = 0x80
    dos[pe:pe + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", dos, pe + 4,
                     0x14C, len(sections), 0, 0, 0, opt_size, 0x0102)
    opt = pe + 24
    struct.pack_into("<H", dos, opt, 0x10B)
    struct.pack_into("<I", dos, opt + 16, 0x1000)
    struct.pack_into("<I", dos, opt + 28, 0x400000)
    struct.pack_into("<II", dos, opt + 32, 0x1000, 0x200)
    struct.pack_into("<I", dos, opt + 60, hdr_size)
    struct.pack_into("<I", dos, opt + 92, 16)
    dd = opt + 96
    for idx, (rva, size) in (dirs or {}).items():
        struct.pack_into("<II", dos, dd + idx * 8, rva, size)
    body = bytearray()
    sec = opt + opt_size
    max_va = 0
    for i, (name, vsize, va, content, chars) in enumerate(sections):
        raw_ptr = hdr_size + len(body) if content else 0
        o = sec + i * 40
        dos[o:o + 8] = name.encode()[:8].ljust(8, b"\0")
        struct.pack_into("<IIIIIIHHI", dos, o + 8, vsize, va,
                         len(content), raw_ptr, 0, 0, 0, 0, chars)
        body.extend(content)
        body.extend(b"\0" * ((-len(body)) % 0x200))
        max_va = max(max_va, va + ((vsize + 0xFFF) & ~0xFFF))
    struct.pack_into("<I", dos, opt + 56, max_va)
    return bytes(dos) + bytes(body)


def tiny(code):
    assert len(code) < 64
    return bytes([(len(code) << 2) | 2]) + code


def fat(code, max_stack=8, local_token=0, init_locals=True,
        eh_section=b""):
    word = (3 << 12) | 3
    if eh_section:
        word |= 0x8
    if init_locals:
        word |= 0x10
    hdr = struct.pack("<HHII", word, max_stack, len(code),
                      local_token)
    body = hdr + code
    if eh_section:
        body += b"\0" * ((-len(body)) % 4) + eh_section
    return body


class Asm:
    """極小 IL 組裝器：標籤 + 短分支 + switch。"""

    def __init__(self):
        self.items = []
        self.labels = {}

    def label(self, name):
        self.items.append(("label", name))
        return self

    def emit(self, raw):
        self.items.append(("bytes", bytes(raw)))
        return self

    def op(self, *opcodes):
        return self.emit(bytes(opcodes))

    def token_op(self, opcode, token):
        return self.emit(bytes([opcode])
                         + struct.pack("<I", token))

    def branch(self, opcode, label):
        self.items.append(("branch", opcode, label))
        return self

    def switch(self, labels):
        self.items.append(("switch", labels))
        return self

    def assemble(self):
        offsets = {}
        pos = 0
        for item in self.items:
            if item[0] == "label":
                offsets[item[1]] = pos
            elif item[0] == "bytes":
                pos += len(item[1])
            elif item[0] == "branch":
                pos += 2
            elif item[0] == "switch":
                pos += 1 + 4 + 4 * len(item[1])
        out = bytearray()
        for item in self.items:
            if item[0] == "label":
                continue
            if item[0] == "bytes":
                out.extend(item[1])
            elif item[0] == "branch":
                delta = offsets[item[2]] - (len(out) + 2)
                assert -128 <= delta <= 127, (item, delta)
                out.extend([item[1], delta & 0xFF])
            elif item[0] == "switch":
                base = len(out) + 1 + 4 + 4 * len(item[1])
                out.append(0x45)
                out.extend(struct.pack("<I", len(item[1])))
                for lab in item[1]:
                    out.extend(struct.pack(
                        "<i", offsets[lab] - base))
        self.labels = offsets
        return bytes(out)


class Builder:
    def __init__(self, assembly_name):
        self.assembly_name = assembly_name
        self.strings = bytearray(b"\0")
        self.soff = {}
        self.blob = bytearray(b"\0")
        self.boff = {}
        self.us = bytearray(b"\0")
        self.us_offsets = {}
        self.rows = {}

    def sidx(self, s):
        if s not in self.soff:
            self.soff[s] = len(self.strings)
            self.strings.extend(s.encode() + b"\0")
        return self.soff[s]

    def bidx(self, raw):
        if raw not in self.boff:
            self.boff[raw] = len(self.blob)
            assert len(raw) < 0x80
            self.blob.append(len(raw))
            self.blob.extend(raw)
        return self.boff[raw]

    def usidx(self, text):
        if text not in self.us_offsets:
            self.us_offsets[text] = len(self.us)
            raw = text.encode("utf-16-le") + b"\x01"
            assert len(raw) < 0x80
            self.us.append(len(raw))
            self.us.extend(raw)
        return 0x70000000 | self.us_offsets[text]

    def build(self, il_section, entry_token=0x06000001):
        rows = self.rows
        rows.setdefault(0, [struct.pack(
            "<HHHHH", 0, self.sidx(self.assembly_name + ".dll"),
            1, 0, 0)])
        rows.setdefault(32, [struct.pack(
            "<IHHHHIHHH", 0x8004, 1, 0, 0, 0, 0, 0,
            self.sidx(self.assembly_name), 0)])
        valid = 0
        for tid in rows:
            valid |= 1 << tid
        tables = bytearray()
        tables.extend(struct.pack("<IBBBBQQ", 0, 2, 0, 0, 0,
                                  valid, 0))
        for tid in sorted(rows):
            tables.extend(struct.pack("<I", len(rows[tid])))
        for tid in sorted(rows):
            for r in rows[tid]:
                tables.extend(r)
        streams_data = [("#~", bytes(tables)),
                        ("#Strings", bytes(self.strings)),
                        ("#US", bytes(self.us)),
                        ("#GUID", b"\0" * 16),
                        ("#Blob", bytes(self.blob))]
        version = b"v4.0.30319\0"
        meta = bytearray(b"BSJB")
        meta.extend(struct.pack("<HHI", 1, 1, 0))
        meta.extend(struct.pack("<I", len(version)))
        meta.extend(version)
        meta.extend(b"\0" * ((-len(meta)) % 4))
        meta.extend(struct.pack("<HH", 0, len(streams_data)))
        header_len = len(meta) + sum(
            8 + ((len(n) + 1 + 3) & ~3) for n, _ in streams_data)
        cur = header_len
        stream_headers = bytearray()
        body = bytearray()
        for name, blob_data in streams_data:
            stream_headers.extend(
                struct.pack("<II", cur, len(blob_data)))
            nb = name.encode() + b"\0"
            stream_headers.extend(nb + b"\0" * ((-len(nb)) % 4))
            body.extend(blob_data)
            body.extend(b"\0" * ((-len(body)) % 4))
            cur = header_len + len(body)
        meta.extend(stream_headers)
        meta.extend(body)
        clr = bytearray(72)
        struct.pack_into("<IHH", clr, 0, 72, 2, 5)
        struct.pack_into("<II", clr, 8, 0x1000 + 72, len(meta))
        struct.pack_into("<II", clr, 16, 1, entry_token)
        text_section = bytes(clr) + bytes(meta)
        return make_pe(
            [(".text", 0x2000, 0x1000, text_section, 0x60000020),
             (".il", 0x2000, 0x3000, bytes(il_section),
              0x60000020)],
            dirs={14: (0x1000, 72)})


def class_sig(typeref_rid):
    return bytes([0x12, (typeref_rid << 2) | 1])


def value_sig(typeref_rid):
    return bytes([0x11, (typeref_rid << 2) | 1])


def method_sig(has_this, ret, params):
    conv = 0x20 if has_this else 0x00
    return bytes([conv, len(params)]) + ret + b"".join(params)


VOID = b"\x01"
BOOL = b"\x02"
I4 = b"\x08"
STRING = b"\x0e"
OBJECT = b"\x1c"
INTPTR = b"\x18"


def eh_small_section(clauses):
    """clauses: (flags, try_off, try_len, handler_off,
    handler_len, class_token)"""
    body = bytearray()
    for flags, try_off, try_len, h_off, h_len, token in clauses:
        body.extend(struct.pack("<HHBHBI", flags, try_off,
                                try_len, h_off, h_len, token))
    return bytes([0x01, 4 + len(body), 0, 0]) + bytes(body)


def make_structured_fixture():
    b = Builder("Synthetic")
    for s in ["mscorlib", "System", "Object", "Console",
              "Exception", "Disposable", "<Module>", "Program",
              "MyApp", "count", "WriteLine", "Dispose",
              "GetEnumerator", "MoveNext", "get_Current"]:
        b.sidx(s)
    # TypeRef: 1 Object, 2 Console, 3 Exception, 4 Disposable
    scope = (1 << 2) | 2
    b.rows[1] = [
        struct.pack("<HHH", scope, b.sidx(n), b.sidx("System"))
        for n in ("Object", "Console", "Exception", "Disposable")]
    b.rows[35] = [struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                              b.sidx("mscorlib"), 0, 0)]
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_ctor = b.bidx(method_sig(True, VOID, []))
    sig_int_int = b.bidx(method_sig(False, I4, [I4]))
    sig_int_2int = b.bidx(method_sig(False, I4, [I4, I4]))
    sig_writeline = b.bidx(method_sig(False, VOID, [STRING]))
    sig_dispose = b.bidx(method_sig(True, VOID, []))
    sig_getenum = b.bidx(method_sig(False, OBJECT, []))
    sig_movenext = b.bidx(method_sig(False, BOOL, []))
    sig_field_int = b.bidx(bytes([0x06]) + I4)
    sig_locals_2int = b.bidx(bytes([0x07, 2]) + I4 + I4)
    sig_locals_1int = b.bidx(bytes([0x07, 1]) + I4)
    sig_locals_disp = b.bidx(bytes([0x07, 1]) + class_sig(4))
    # MemberRef: 1 WriteLine, 2 Object.ctor, 3 Dispose,
    # 4 GetEnumerator, 5 MoveNext, 6 get_Current
    b.rows[10] = [
        struct.pack("<HHH", (2 << 3) | 1, b.sidx("WriteLine"),
                    sig_writeline),
        struct.pack("<HHH", (1 << 3) | 1, b.sidx(".ctor"),
                    sig_ctor),
        struct.pack("<HHH", (4 << 3) | 1, b.sidx("Dispose"),
                    sig_dispose),
        struct.pack("<HHH", (1 << 3) | 1,
                    b.sidx("GetEnumerator"), sig_getenum),
        struct.pack("<HHH", (1 << 3) | 1, b.sidx("MoveNext"),
                    sig_movenext),
        struct.pack("<HHH", (1 << 3) | 1, b.sidx("get_Current"),
                    sig_getenum),
    ]
    b.rows[17] = [struct.pack("<H", s) for s in (
        sig_locals_2int, sig_locals_1int, sig_locals_disp)]
    b.rows[4] = [struct.pack("<HHH", 0x16, b.sidx("count"),
                             sig_field_int)]
    hello = b.usidx("Hello 合成")

    def write_line(asm):
        asm.token_op(0x72, hello)
        asm.token_op(0x28, 0x0A000001)
        return asm

    methods = []  # (name, sig, flags, body_bytes)

    # IfElse
    a = Asm()
    a.op(0x02, 0x1B)                      # ldarg.0; ldc.i4.5
    a.branch(0x31, "else")                # ble.s else
    a.op(0x17, 0x2A)                      # ldc.i4.1; ret
    a.label("else").op(0x18, 0x2A)
    methods.append(("IfElse", sig_int_int, 0x96, tiny(a.assemble())))

    # ForLoop: loc0=0; br cond; body loc1+=loc0; loc0++; cond
    a = Asm()
    a.op(0x16, 0x0A)                      # ldc.i4.0; stloc.0
    a.branch(0x2B, "cond")
    a.label("body")
    a.op(0x07, 0x06, 0x58, 0x0B)          # loc1=(loc1+loc0)
    a.op(0x06, 0x17, 0x58, 0x0A)          # loc0=(loc0+1)
    a.label("cond")
    a.op(0x06, 0x1F, 10)                  # ldloc.0; ldc.i4.s 10
    a.branch(0x32, "body")                # blt.s body
    a.op(0x07, 0x2A)
    methods.append(("ForLoop", b.bidx(method_sig(False, I4, [])),
                    0x96, fat(a.assemble(), local_token=0x11000001)))

    # WhileCall: loc0=3; WriteLine; br cond; body WriteLine;
    # loc0--; cond loc0>0
    a = Asm()
    a.op(0x19, 0x0A)
    write_line(a)
    a.branch(0x2B, "cond")
    a.label("body")
    write_line(a)
    a.op(0x06, 0x17, 0x59, 0x0A)          # loc0=(loc0-1)
    a.label("cond")
    a.op(0x06, 0x16)
    a.branch(0x30, "body")                # bgt.s body
    a.op(0x2A)
    methods.append(("WhileCall", sig_void, 0x96,
                    fat(a.assemble(), local_token=0x11000002)))

    # DoWhile
    a = Asm()
    a.op(0x16, 0x0A)
    a.label("body")
    a.op(0x06, 0x17, 0x58, 0x0A)
    a.op(0x06, 0x19)
    a.branch(0x32, "body")                # blt.s body
    a.op(0x06, 0x2A)
    methods.append(("DoWhile", b.bidx(method_sig(False, I4, [])),
                    0x96, fat(a.assemble(), local_token=0x11000002)))

    # Switchy
    a = Asm()
    a.op(0x02)
    a.switch(["c0", "c1"])
    a.op(0x15, 0x2A)
    a.label("c0").op(0x16, 0x2A)
    a.label("c1").op(0x17, 0x2A)
    methods.append(("Switchy", sig_int_int, 0x96,
                    tiny(a.assemble())))

    # TryCatchFinally（巢狀 EH）
    a = Asm()
    a.label("try_start")
    write_line(a)
    a.branch(0xDE, "inner_after")         # leave.s
    a.label("catch_handler")
    a.op(0x26)                            # pop ex
    write_line(a)
    a.branch(0xDE, "inner_after")
    a.label("inner_after")
    a.branch(0xDE, "outer_after")
    a.label("finally_handler")
    write_line(a)
    a.op(0xDC)                            # endfinally
    a.label("outer_after")
    a.op(0x2A)
    code = a.assemble()
    lab = a.labels
    eh = eh_small_section([
        (0, lab["try_start"],
         lab["catch_handler"] - lab["try_start"],
         lab["catch_handler"],
         lab["inner_after"] - lab["catch_handler"],
         0x01000003),
        (2, lab["try_start"],
         lab["finally_handler"] - lab["try_start"],
         lab["finally_handler"],
         lab["outer_after"] - lab["finally_handler"], 0),
    ])
    methods.append(("TryCatchFinally", sig_void, 0x96,
                    fat(code, eh_section=eh)))

    # UsingTest
    a = Asm()
    a.token_op(0x73, 0x0A000003)          # newobj Disposable ctor?
    # MemberRef 3 是 Dispose；newobj 需 ctor MemberRef，改用
    # 另加的 MemberRef 7（見下方 rows 補齊）
    a.items = []
    a.token_op(0x73, 0x0A000007)          # newobj Disposable..ctor
    a.op(0x0A)                            # stloc.0
    a.label("try_start")
    write_line(a)
    a.branch(0xDE, "after")
    a.label("finally_handler")
    a.op(0x06)
    a.branch(0x2C, "endfin")              # brfalse.s
    a.op(0x06)
    a.token_op(0x6F, 0x0A000003)          # callvirt Dispose
    a.label("endfin")
    a.op(0xDC)
    a.label("after")
    a.op(0x2A)
    code = a.assemble()
    lab = a.labels
    eh = eh_small_section([
        (2, lab["try_start"],
         lab["finally_handler"] - lab["try_start"],
         lab["finally_handler"],
         lab["after"] - lab["finally_handler"], 0)])
    methods.append(("UsingTest", sig_void, 0x96,
                    fat(code, local_token=0x11000003,
                        eh_section=eh)))
    b.rows[10].append(struct.pack(
        "<HHH", (4 << 3) | 1, b.sidx(".ctor"), sig_ctor))

    # GotoResidual（雙入口迴圈，不可約形狀）
    a = Asm()
    a.op(0x02)
    a.branch(0x2D, "l1")                  # brtrue.s l1
    a.label("l2")
    write_line(a)
    a.op(0x02)
    a.branch(0x2D, "l3")                  # brtrue.s l3
    a.label("l1")
    write_line(a)
    a.branch(0x2B, "l2")
    a.label("l3")
    a.op(0x2A)
    methods.append(("GotoResidual", b.bidx(
        method_sig(False, VOID, [I4])), 0x96, tiny(a.assemble())))

    # ShortCircuit
    a = Asm()
    a.op(0x02)
    a.branch(0x2C, "else")
    a.op(0x03)
    a.branch(0x2C, "else")
    a.op(0x17, 0x2A)
    a.label("else").op(0x16, 0x2A)
    methods.append(("ShortCircuit", sig_int_2int, 0x96,
                    tiny(a.assemble())))

    # Foreachy（僅偵測標註）
    a = Asm()
    a.token_op(0x28, 0x0A000004)
    a.op(0x26)
    a.token_op(0x28, 0x0A000005)
    a.op(0x26)
    a.token_op(0x28, 0x0A000006)
    a.op(0x26, 0x2A)
    methods.append(("Foreachy", sig_void, 0x96,
                    tiny(a.assemble())))

    # Add / .ctor
    methods.append(("Add", sig_int_2int, 0x96,
                    tiny(bytes([0x02, 0x03, 0x58, 0x2A]))))
    a = Asm()
    a.op(0x02)
    a.token_op(0x28, 0x0A000002)
    a.op(0x2A)
    methods.append((".ctor", sig_ctor, 0x1886, tiny(a.assemble())))

    il_section = bytearray()
    method_rvas = []
    for _name, _sig, _flags, body in methods:
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x3000 + len(il_section))
        il_section.extend(body)
    extends_object = (1 << 2) | 1
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("Program"),
                    b.sidx("MyApp"), extends_object, 1, 1),
    ]
    # 參數名：每方法依序分配 Param 列（x, y）
    param_counts = [1, 0, 0, 0, 1, 0, 0, 1, 2, 0, 2, 0]
    param_rows = []
    param_lists = []
    for count in param_counts:
        param_lists.append(len(param_rows) + 1)
        for seq in range(1, count + 1):
            param_rows.append(struct.pack(
                "<HHH", 0, seq, b.sidx("x" if seq == 1 else "y")))
    b.rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, flags,
                    b.sidx(name), sig, param_lists[i])
        for i, (name, sig, flags, _body) in enumerate(methods)]
    b.rows[8] = param_rows
    return b.build(bytes(il_section))


def make_winforms_fixture(manifest_name=None):
    b = Builder("WinApp")
    # AssemblyRef: 1 mscorlib, 2 System.Windows.Forms,
    # 3 System.Drawing
    b.rows[35] = [
        struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                    b.sidx(n), 0, 0)
        for n in ("mscorlib", "System.Windows.Forms",
                  "System.Drawing")]
    # TypeRef rid 對照
    typerefs = [
        ("Object", "System", 1),                    # 1
        ("Form", "System.Windows.Forms", 2),        # 2
        ("Button", "System.Windows.Forms", 2),      # 3
        ("Panel", "System.Windows.Forms", 2),       # 4
        ("Label", "System.Windows.Forms", 2),       # 5
        ("Control", "System.Windows.Forms", 2),     # 6
        ("ControlCollection", "System.Windows.Forms", 2),  # 7
        ("Point", "System.Drawing", 3),             # 8
        ("Size", "System.Drawing", 3),              # 9
        ("EventHandler", "System", 1),              # 10
        ("AnchorStyles", "System.Windows.Forms", 2),  # 11
        ("DockStyle", "System.Windows.Forms", 2),   # 12
    ]
    b.rows[1] = [
        struct.pack("<HHH", (asm << 2) | 2, b.sidx(name),
                    b.sidx(ns))
        for name, ns, asm in typerefs]
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_ctor = b.bidx(method_sig(True, VOID, []))
    sig_point_ctor = b.bidx(method_sig(True, VOID, [I4, I4]))
    sig_set_point = b.bidx(method_sig(True, VOID, [value_sig(8)]))
    sig_set_size = b.bidx(method_sig(True, VOID, [value_sig(9)]))
    sig_set_string = b.bidx(method_sig(True, VOID, [STRING]))
    sig_set_int = b.bidx(method_sig(True, VOID, [I4]))
    sig_set_anchor = b.bidx(
        method_sig(True, VOID, [value_sig(11)]))
    sig_set_dock = b.bidx(method_sig(True, VOID, [value_sig(12)]))
    sig_add_click = b.bidx(
        method_sig(True, VOID, [class_sig(10)]))
    sig_get_controls = b.bidx(
        method_sig(True, class_sig(7), []))
    sig_resume = b.bidx(method_sig(True, VOID, [BOOL]))
    sig_add = b.bidx(method_sig(True, VOID, [class_sig(6)]))
    sig_add_range = b.bidx(method_sig(
        True, VOID, [b"\x1d" + class_sig(6)]))
    sig_event_ctor = b.bidx(
        method_sig(True, VOID, [OBJECT, INTPTR]))
    sig_click_handler = b.bidx(
        method_sig(True, VOID, [OBJECT, OBJECT]))
    sig_locals_arr = b.bidx(
        bytes([0x07, 1, 0x1D]) + class_sig(6))
    # MemberRef（順序即 rid）
    memberrefs = [
        (3, ".ctor", sig_ctor),              # 1 Button
        (4, ".ctor", sig_ctor),              # 2 Panel
        (5, ".ctor", sig_ctor),              # 3 Label
        (8, ".ctor", sig_point_ctor),        # 4 Point
        (9, ".ctor", sig_point_ctor),        # 5 Size
        (6, "set_Location", sig_set_point),  # 6
        (6, "set_Size", sig_set_size),       # 7
        (6, "set_Text", sig_set_string),     # 8
        (6, "set_Name", sig_set_string),     # 9
        (6, "set_TabIndex", sig_set_int),    # 10
        (6, "set_Anchor", sig_set_anchor),   # 11
        (6, "set_Dock", sig_set_dock),       # 12
        (6, "add_Click", sig_add_click),     # 13
        (6, "get_Controls", sig_get_controls),  # 14
        (6, "SuspendLayout", sig_ctor),      # 15 (void hasthis)
        (6, "ResumeLayout", sig_resume),     # 16
        (7, "Add", sig_add),                 # 17
        (7, "AddRange", sig_add_range),      # 18
        (2, "set_ClientSize", sig_set_size),  # 19
        (10, ".ctor", sig_event_ctor),       # 20
        (1, ".ctor", sig_ctor),              # 21 Object
    ]
    b.rows[10] = [
        struct.pack("<HHH", (parent << 3) | 1, b.sidx(name), sig)
        for parent, name, sig in memberrefs]
    b.rows[17] = [struct.pack("<H", sig_locals_arr)]
    # Field: 1 button1, 2 panel1, 3 label1
    b.rows[4] = [
        struct.pack("<HHH", 0x01, b.sidx(name),
                    b.bidx(bytes([0x06]) + class_sig(rid)))
        for name, rid in (("button1", 3), ("panel1", 4),
                          ("label1", 5))]
    if manifest_name:
        b.rows[40] = [struct.pack(
            "<IIHH", 0, 1, b.sidx(manifest_name), 0)]

    def ldc(asm, value):
        if 0 <= value <= 8:
            asm.op(0x16 + value)
        elif -128 <= value <= 127:
            asm.op(0x1F, value & 0xFF)
        else:
            asm.emit(bytes([0x20])
                     + struct.pack("<i", value))
        return asm

    def field(asm, rid):
        asm.op(0x02)                       # ldarg.0 (this)
        asm.token_op(0x7B, 0x04000000 | rid)  # ldfld
        return asm

    a = Asm()
    # 建立控件
    for field_rid, ctor_rid in ((1, 1), (2, 2), (3, 3)):
        a.op(0x02)
        a.token_op(0x73, 0x0A000000 | ctor_rid)
        a.token_op(0x7D, 0x04000000 | field_rid)
    # SuspendLayout
    field(a, 2)
    a.token_op(0x6F, 0x0A00000F)
    a.op(0x02)
    a.token_op(0x6F, 0x0A00000F)
    # button1 屬性
    field(a, 1)
    ldc(a, 10)
    ldc(a, 20)
    a.token_op(0x73, 0x0A000004)           # new Point
    a.token_op(0x6F, 0x0A000006)           # set_Location
    field(a, 1)
    ldc(a, 80)
    ldc(a, 24)
    a.token_op(0x73, 0x0A000005)           # new Size
    a.token_op(0x6F, 0x0A000007)           # set_Size
    field(a, 1)
    a.token_op(0x72, b.usidx("確定"))
    a.token_op(0x6F, 0x0A000008)           # set_Text
    field(a, 1)
    a.token_op(0x72, b.usidx("button1"))
    a.token_op(0x6F, 0x0A000009)           # set_Name
    field(a, 1)
    ldc(a, 0)
    a.token_op(0x6F, 0x0A00000A)           # set_TabIndex
    field(a, 1)
    ldc(a, 5)                              # Anchor Top|Left
    a.token_op(0x6F, 0x0A00000B)           # set_Anchor
    field(a, 1)
    ldc(a, 5)                              # Dock Fill
    a.token_op(0x6F, 0x0A00000C)           # set_Dock
    # button1.Click += button1_Click（MethodDef rid 3）
    field(a, 1)
    a.op(0x02)
    a.token_op(0xFE, 0x06000003) if False else None
    a.emit(bytes([0xFE, 0x06])
           + struct.pack("<I", 0x06000003))  # ldftn
    a.token_op(0x73, 0x0A000014)           # new EventHandler
    a.token_op(0x6F, 0x0A00000D)           # add_Click
    # label1 屬性
    field(a, 3)
    a.token_op(0x72, b.usidx("標籤"))
    a.token_op(0x6F, 0x0A000008)
    field(a, 3)
    ldc(a, 5)
    ldc(a, 5)
    a.token_op(0x73, 0x0A000004)
    a.token_op(0x6F, 0x0A000006)
    # panel1.Controls.Add(label1)
    field(a, 2)
    a.token_op(0x6F, 0x0A00000E)           # get_Controls
    field(a, 3)
    a.token_op(0x6F, 0x0A000011)           # Add
    # Control[] { panel1, button1 } -> loc0
    ldc(a, 2)
    a.token_op(0x8D, 0x01000006)           # newarr Control
    a.op(0x25)
    ldc(a, 0)
    field(a, 2)
    a.op(0xA2)                             # stelem.ref
    a.op(0x25)
    ldc(a, 1)
    field(a, 1)
    a.op(0xA2)
    a.op(0x0A)                             # stloc.0
    # this.Controls.AddRange(loc0)
    a.op(0x02)
    a.token_op(0x6F, 0x0A00000E)
    a.op(0x06)
    a.token_op(0x6F, 0x0A000012)           # AddRange
    # 表單屬性
    a.op(0x02)
    ldc(a, 300)
    ldc(a, 200)
    a.token_op(0x73, 0x0A000005)
    a.token_op(0x6F, 0x0A000013)           # set_ClientSize
    a.op(0x02)
    a.token_op(0x72, b.usidx("主視窗"))
    a.token_op(0x6F, 0x0A000008)
    a.op(0x02)
    a.token_op(0x72, b.usidx("Form1"))
    a.token_op(0x6F, 0x0A000009)
    # ResumeLayout(false)
    field(a, 2)
    ldc(a, 0)
    a.token_op(0x6F, 0x0A000010)
    a.op(0x02)
    ldc(a, 0)
    a.token_op(0x6F, 0x0A000010)
    a.op(0x2A)
    init_code = a.assemble()

    ctor = Asm()
    ctor.op(0x02)
    ctor.token_op(0x28, 0x0A000015)
    ctor.op(0x2A)
    methods = [
        (".ctor", sig_ctor, 0x1886, tiny(ctor.assemble())),
        ("InitializeComponent", sig_void, 0x81,
         fat(init_code, local_token=0x11000001)),
        ("button1_Click", sig_click_handler, 0x81,
         tiny(bytes([0x2A]))),
    ]
    il_section = bytearray()
    method_rvas = []
    for _name, _sig, _flags, body in methods:
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x3000 + len(il_section))
        il_section.extend(body)
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("Form1"),
                    b.sidx("MyApp"), (2 << 2) | 1, 1, 1),
    ]
    b.rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, flags,
                    b.sidx(name), sig, 1)
        for i, (name, sig, flags, _body) in enumerate(methods)]
    return b.build(bytes(il_section))


class TestStructuredSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_structured_fixture()
        cls.result = M.decompile_dotnet_csharp_structured(cls.data)
        cls.by_name = {m["name"]: m
                       for m in cls.result["methods"]}

    def text(self, name):
        return "\n".join(self.by_name[name]["lines"])

    def test_if_else(self):
        text = self.text("IfElse")
        self.assertIn("if ((x <= 5))", text)
        self.assertIn("else", text)
        self.assertNotIn("goto", text)
        self.assertTrue(self.by_name["IfElse"]["fully_structured"])

    def test_for_approx(self):
        text = self.text("ForLoop")
        self.assertIn("for (loc0 = 0; (loc0 < 10); "
                      "loc0 = (loc0 + 1))", text)
        self.assertIn("for 近似還原（推定）", text)
        self.assertIn("loc1 = (loc1 + loc0);", text)
        self.assertNotIn("goto", text)

    def test_while_and_do_while(self):
        while_text = self.text("WhileCall")
        self.assertIn("while ((loc0 > 0))", while_text)
        self.assertNotIn("goto", while_text)
        do_text = self.text("DoWhile")
        self.assertIn("do", do_text)
        self.assertIn("} while ((loc0 < 3));", do_text)
        self.assertNotIn("goto", do_text)

    def test_switch(self):
        text = self.text("Switchy")
        self.assertIn("switch (x)", text)
        self.assertIn("case 0:", text)
        self.assertIn("case 1:", text)
        self.assertIn("default:", text)
        self.assertNotIn("goto", text)

    def test_try_catch_finally(self):
        text = self.text("TryCatchFinally")
        self.assertIn("try", text)
        self.assertIn("catch (System.Exception)", text)
        self.assertIn("finally", text)
        self.assertNotIn("goto", text)
        stats = self.by_name["TryCatchFinally"]["struct_stats"]
        self.assertEqual(stats["try"], 2)
        self.assertEqual(stats["catch"], 1)
        self.assertEqual(stats["finally"], 1)

    def test_using_approx(self):
        text = self.text("UsingTest")
        self.assertIn("using (loc0)", text)
        self.assertIn("using 近似還原（推定）", text)
        self.assertNotIn("\n    finally", text)

    def test_short_circuit_and_foreach_note(self):
        text = self.text("ShortCircuit")
        self.assertIn("&&", text)
        self.assertIn("短路合併（推定）", text)
        foreach_text = self.text("Foreachy")
        self.assertIn("foreach 近似（推定）", foreach_text)

    def test_goto_residual_honest(self):
        method = self.by_name["GotoResidual"]
        self.assertGreaterEqual(method["goto_residual"], 1)
        self.assertFalse(method["fully_structured"])
        text = self.text("GotoResidual")
        self.assertIn("goto IL_", text)
        self.assertIn("無法結構化，退回 goto", text)
        # 標籤存在
        self.assertRegex(text, r"(?m)^IL_[0-9A-F]+:")

    def test_old_linear_unchanged(self):
        old = M.decompile_dotnet_csharp_pseudo(
            self.data, method_filter="IfElse")
        text = "\n".join(old["methods"][0]["lines"])
        self.assertIn("goto IL_", text)


class TestWinFormsSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_winforms_fixture()
        cls.result = M.analyze_dotnet_winforms(cls.data)

    def test_detection_and_tree(self):
        result = self.result
        self.assertTrue(result["is_dotnet"], result.get("error"))
        self.assertTrue(result["winforms_detected"])
        self.assertEqual(result["stats"]["forms_restored"], 1)
        self.assertEqual(result["stats"]["controls_created"], 3)
        self.assertEqual(result["stats"]["controls_added"], 3)
        form = result["forms"][0]
        tree = form["tree"]
        self.assertEqual(tree["name"], "Form1")
        self.assertEqual(tree["properties"]["Text"], "主視窗")
        self.assertEqual(
            tree["properties"]["ClientSize"]["width"], 300)
        self.assertEqual(
            tree["properties"]["ClientSize"]["height"], 200)
        child_names = [c["name"] for c in tree["children"]]
        self.assertEqual(child_names, ["panel1", "button1"])
        panel = tree["children"][0]
        self.assertEqual(panel["type"],
                         "System.Windows.Forms.Panel")
        self.assertEqual([c["name"] for c in panel["children"]],
                         ["label1"])
        self.assertIn("SuspendLayout", panel["layout_calls"])
        self.assertTrue(any(
            c.startswith("ResumeLayout")
            for c in panel["layout_calls"]))
        button = tree["children"][1]
        self.assertEqual(button["properties"]["Text"], "確定")
        self.assertEqual(
            button["properties"]["Location"]["x"], 10)
        self.assertEqual(
            button["properties"]["Location"]["y"], 20)
        self.assertEqual(button["properties"]["Size"]["width"], 80)
        self.assertEqual(button["properties"]["TabIndex"], 0)
        anchor = button["properties"]["Anchor"]
        self.assertEqual(anchor["value"], 5)
        self.assertEqual(anchor["name"], "Top | Left")
        self.assertEqual(button["properties"]["Dock"]["name"],
                         "Fill")
        self.assertIn("Click", button["events"])
        self.assertIn("button1_Click", button["events"]["Click"])
        label = panel["children"][0]
        self.assertEqual(label["properties"]["Text"], "標籤")
        self.assertEqual(form["orphans"], [])

    def test_text_and_json(self):
        text = M.format_dotnet_winforms_text(self.result,
                                             "WinApp.exe")
        self.assertIn("Form1 : MyApp.Form1", text)
        self.assertIn("button1 : System.Windows.Forms.Button",
                      text)
        self.assertIn("@Click +=", text)
        parsed = json.loads(json.dumps(self.result,
                                       ensure_ascii=False))
        self.assertTrue(parsed["winforms_detected"])

    def test_wpf_detection_only(self):
        data = make_winforms_fixture(
            manifest_name="WinApp.g.resources")
        result = M.analyze_dotnet_winforms(data)
        self.assertTrue(result["wpf"]["detected"])
        self.assertIn("WinApp.g.resources",
                      result["wpf"]["baml_resources"])
        self.assertIn("僅偵測", result["wpf"]["note"])
        plain = M.analyze_dotnet_winforms(
            make_structured_fixture())
        self.assertFalse(plain["winforms_detected"])
        self.assertFalse(plain["wpf"]["detected"])
        self.assertEqual(plain["stats"]["forms_restored"], 0)


class TestRealSamples(unittest.TestCase):
    def load(self, name):
        path = SAMPLES / name
        if not path.exists():
            self.skipTest(f"真樣本不存在: {path}")
        return path.read_bytes()

    def test_newtonsoft_structured_quantified(self):
        data = self.load("Newtonsoft.Json.netstandard2.0.dll")
        result = M.decompile_dotnet_csharp_structured(data)
        stats = result["stats"]
        self.assertEqual(stats["methods_total"], 4185)
        self.assertGreater(stats["if"], 1000)
        self.assertGreater(stats["while"] + stats["for_approx"],
                           100)
        self.assertGreater(stats["switch"], 50)
        self.assertGreater(stats["try"], 100)
        self.assertGreater(stats["using_approx"], 0)
        self.assertGreater(stats["foreach_approx"], 0)
        self.assertGreater(stats["fully_structured_ratio"], 0.85)
        baseline = M.decompile_dotnet_csharp_pseudo(data)
        baseline_goto = sum(
            line.count("goto IL_")
            for m in baseline["methods"] for line in m["lines"])
        self.assertLess(stats["goto_residual"],
                        baseline_goto // 4)
        wf = M.analyze_dotnet_winforms(data)
        self.assertFalse(wf["winforms_detected"])
        self.assertFalse(wf["wpf"]["detected"])
        self.assertEqual(wf["stats"]["forms_restored"], 0)

    def test_serilog_structured(self):
        data = self.load("Serilog.netstandard2.0.dll")
        result = M.decompile_dotnet_csharp_structured(data)
        stats = result["stats"]
        self.assertEqual(stats["methods_total"], 1198)
        self.assertGreater(stats["fully_structured_ratio"], 0.9)
        self.assertGreater(stats["for_approx"], 0)


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), *args],
            capture_output=True, text=True, timeout=300)

    def test_cli_structured_and_winforms(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "synthetic.dll"
            sample.write_bytes(make_structured_fixture())
            r = self.run_cli(str(sample),
                             "--dotnet-csharp-structured",
                             "--dotnet-method", "ForLoop")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("for (loc0 = 0;", r.stdout)
            self.assertIn("完全結構化", r.stdout)
            win = Path(td) / "WinApp.exe"
            win.write_bytes(make_winforms_fixture())
            r = self.run_cli(str(win), "--winforms")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("button1 : "
                          "System.Windows.Forms.Button", r.stdout)
            out_json = Path(td) / "winforms.json"
            r = self.run_cli(str(win), "--winforms-json",
                             str(out_json))
            self.assertEqual(r.returncode, 0, r.stderr)
            parsed = json.loads(out_json.read_text(
                encoding="utf-8"))
            self.assertEqual(
                parsed["stats"]["controls_created"], 3)
            r = self.run_cli(str(win), "--winforms-json")
            self.assertEqual(r.returncode, 0, r.stderr)
            parsed = json.loads(r.stdout)
            self.assertTrue(parsed["winforms_detected"])

    def test_cli_non_dotnet_rc(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "native.exe"
            sample.write_bytes(make_pe(
                [(".text", 0x1000, 0x1000,
                  b"\x31\xc0\xc3" + b"\0" * 0x1FD, 0x60000020)]))
            for flag in ("--dotnet-csharp-structured",
                         "--winforms"):
                r = self.run_cli(str(sample), flag)
                self.assertEqual(r.returncode, 1, flag)
                self.assertIn("非 .NET", r.stdout)


class TestGuiEntryPresent(unittest.TestCase):
    def test_dotnet_tab_views_in_source(self):
        src = TOOL.read_text(encoding="utf-8")
        self.assertIn('"C# 結構化（推定）"', src)
        self.assertIn('"WinForms 控件樹"', src)
        self.assertIn("decompile_dotnet_csharp_structured(", src)
        self.assertIn("analyze_dotnet_winforms(", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)

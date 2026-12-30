#!/usr/bin/env python3
# 第二十五輪 A 線：.NET async/iterator 狀態機還原、lambda/closure
# 基礎、foreach 改寫、WPF/BAML 基礎解析、真 WinForms 樣本驗證。
# 合成 fixture 覆蓋 async await 改寫、iterator yield 改寫、stub
# 屬性對應、lambda 建立點/快取欄位、foreach 改寫、.g.resources
# 條目、BAML 記錄/XAML 樹、WinForms/WPF 誤判修正。
# 真樣本：Newtonsoft/Serilog（round23_b_work/samples）、
# KeePass 2.57 WinForms 與 MahApps.Metro 2.4.10 WPF
# （round25_a_work/samples，來源與雜湊見 round25_a_diag.md）。
# 全部只靜態分析，不執行樣本。
# 執行：python3 reports/round25_a_work/test_round25_a.py
# 整合後放入 tests/，以 VB6_TOOL=work/vb6_tool.py 執行同一測試。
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
ROOT = HERE.parent.parent if HERE.name == "round25_a_work" \
    else HERE.parent
# 第二十五輪整合：tests/ 下預設用整合版 work/，不再用 A 線副本。
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "reports" / "round25_a_work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round23_b_work" / "samples"
R25_SAMPLES = ROOT / "reports" / "round25_a_work" / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r25a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r25a"] = mod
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

    def build(self, il_section, entry_token=0,
              resources=None):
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
        if resources is not None:
            pad = (-len(text_section)) % 8
            text_section += b'\0' * pad
            res_rva = 0x1000 + len(text_section)
            struct.pack_into('<II', clr, 24, res_rva,
                             4 + len(resources))
            text_section = bytes(clr) + text_section[72:] \
                + struct.pack('<I', len(resources)) \
                + resources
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




# ── 合成 async/iterator/lambda/foreach fixture ──
def make_deep_fixture():
    b = Builder("Synthetic")
    # AssemblyRef 1 mscorlib
    b.rows[35] = [struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                              b.sidx("mscorlib"), 0, 0)]
    # TypeRef: 1 Object, 2 AsyncTaskMethodBuilder,
    # 3 AsyncStateMachineAttribute, 4 IteratorStateMachineAttribute,
    # 5 Task, 6 TaskAwaiter, 7 Console, 8 Form(WinForms, 誤判測試)
    scope = (1 << 2) | 2
    typerefs = [
        ("Object", "System"), ("AsyncTaskMethodBuilder",
         "System.Runtime.CompilerServices"),
        ("AsyncStateMachineAttribute",
         "System.Runtime.CompilerServices"),
        ("IteratorStateMachineAttribute",
         "System.Runtime.CompilerServices"),
        ("Task", "System.Threading.Tasks"),
        ("TaskAwaiter", "System.Runtime.CompilerServices"),
        ("Console", "System"),
        ("Form", "System.Windows.Forms"),
    ]
    b.rows[1] = [struct.pack("<HHH", scope, b.sidx(n), b.sidx(ns))
                 for n, ns in typerefs]
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_ctor_str = b.bidx(method_sig(True, VOID, [STRING]))
    sig_task = b.bidx(method_sig(False, class_sig(5), []))
    sig_obj = b.bidx(method_sig(False, OBJECT, []))
    sig_bool_inst = b.bidx(method_sig(True, BOOL, []))
    sig_void_inst = b.bidx(method_sig(True, VOID, []))
    sig_configure = b.bidx(method_sig(
        True, class_sig(5), [BOOL]))
    sig_getawaiter = b.bidx(method_sig(
        True, class_sig(6), []))
    sig_await_on = b.bidx(method_sig(
        True, VOID, [OBJECT, OBJECT]))
    sig_write = b.bidx(method_sig(False, VOID, [OBJECT]))
    sig_getenum = b.bidx(method_sig(True, OBJECT, []))
    sig_int_int_inst = b.bidx(method_sig(True, I4, [I4]))
    # MemberRef: 1 AsyncAttr.ctor, 2 IterAttr.ctor,
    # 3 ConfigureAwait, 4 GetAwaiter, 5 get_IsCompleted,
    # 6 GetResult, 7 AwaitUnsafeOnCompleted, 8 SetResult,
    # 9 GetEnumerator, 10 MoveNext, 11 get_Current, 12 WriteLine
    def mref(parent_rid, name, sig):
        return struct.pack("<HHH", (parent_rid << 3) | 1,
                           b.sidx(name), sig)
    b.rows[10] = [
        mref(3, ".ctor", sig_ctor_str),
        mref(4, ".ctor", sig_ctor_str),
        mref(5, "ConfigureAwait", sig_configure),
        mref(5, "GetAwaiter", sig_getawaiter),
        mref(6, "get_IsCompleted", sig_bool_inst),
        mref(6, "GetResult", sig_void_inst),
        mref(2, "AwaitUnsafeOnCompleted", sig_await_on),
        mref(2, "SetResult", sig_void_inst),
        mref(1, "GetEnumerator", sig_getenum),
        mref(1, "MoveNext", sig_bool_inst),
        mref(1, "get_Current", sig_getenum),
        mref(7, "WriteLine", sig_write),
    ]
    sig_field_int = b.bidx(bytes([0x06]) + I4)
    sig_field_builder = b.bidx(bytes([0x06]) + class_sig(2))
    sig_field_program = b.bidx(
        bytes([0x06, 0x12, (2 << 2) | 0]))
    sig_field_awaiter = b.bidx(bytes([0x06]) + class_sig(6))
    sig_field_obj = b.bidx(bytes([0x06]) + OBJECT)
    sig_field_bool = b.bidx(bytes([0x06]) + BOOL)
    # Field: 1..5 d__0, 6..8 d__1, 9 <>c 快取
    b.rows[4] = [
        struct.pack("<HHH", 0x06, b.sidx("<>1__state"),
                    sig_field_int),
        struct.pack("<HHH", 0x06, b.sidx("<>t__builder"),
                    sig_field_builder),
        struct.pack("<HHH", 0x06, b.sidx("<>4__this"),
                    sig_field_program),
        struct.pack("<HHH", 0x06, b.sidx("<>u__1"),
                    sig_field_awaiter),
        struct.pack("<HHH", 0x06, b.sidx("<x>5__1"),
                    sig_field_int),
        struct.pack("<HHH", 0x06, b.sidx("<>1__state"),
                    sig_field_int),
        struct.pack("<HHH", 0x06, b.sidx("<>2__current"),
                    sig_field_obj),
        struct.pack("<HHH", 0x06, b.sidx("<>l__initialThreadId"),
                    sig_field_int),
        struct.pack("<HHH", 0x16, b.sidx("<>9__2_0"),
                    sig_field_obj),
    ]
    # locals: async MoveNext (int, Program, Task, TaskAwaiter)
    sig_locals_async = b.bidx(bytes(
        [0x07, 4]) + I4 + bytes([0x12, (2 << 2) | 0])
        + class_sig(5) + class_sig(6))
    sig_locals_2obj = b.bidx(bytes([0x07, 2]) + OBJECT + OBJECT)
    b.rows[17] = [struct.pack("<H", sig_locals_async),
                  struct.pack("<H", sig_locals_2obj)]

    methods = []  # (name, sig, flags, body)
    # 1 FetchAsync stub
    methods.append(("FetchAsync", sig_task, 0x96,
                    tiny(bytes([0x14, 0x2A]))))  # ldnull; ret
    # 2 Gen stub
    methods.append(("Gen", sig_obj, 0x96,
                    tiny(bytes([0x14, 0x2A]))))
    # 3 Main: ldftn lambda; stsfld <>9__2_0; ret
    a = Asm()
    a.emit(bytes([0xFE, 0x06])
           + struct.pack("<I", 0x06000007))
    a.token_op(0x80, 0x04000009)  # stsfld
    a.op(0x2A)
    methods.append(("Main", sig_void, 0x96, tiny(a.assemble())))
    # 4 ForeachTest(object)
    a = Asm()
    a.op(0x02)                       # ldarg.0
    a.token_op(0x6F, 0x0A000009)     # callvirt GetEnumerator
    a.op(0x0A)                       # stloc.0
    a.branch(0x2B, "cond")           # br.s cond
    a.label("body")
    a.op(0x06)                       # ldloc.0
    a.token_op(0x6F, 0x0A00000B)     # callvirt get_Current
    a.op(0x0B)                       # stloc.1
    a.op(0x07)                       # ldloc.1
    a.token_op(0x28, 0x0A00000C)     # call WriteLine
    a.label("cond")
    a.op(0x06)
    a.token_op(0x6F, 0x0A00000A)     # callvirt MoveNext
    a.branch(0x2D, "body")           # brtrue.s body
    a.op(0x2A)
    methods.append(("ForeachTest",
                    b.bidx(method_sig(False, VOID, [OBJECT])),
                    0x96, fat(a.assemble(),
                              local_token=0x11000002)))
    # 5 async MoveNext
    a = Asm()
    a.op(0x02)
    a.token_op(0x7B, 0x04000001)     # ldfld <>1__state
    a.op(0x0A)                       # stloc.0
    a.op(0x02)
    a.token_op(0x7B, 0x04000003)     # ldfld <>4__this
    a.op(0x0B)                       # stloc.1
    a.op(0x14)                       # ldnull (Task 佔位)
    a.op(0x16)                       # ldc.i4.0
    a.token_op(0x6F, 0x0A000003)     # ConfigureAwait
    a.op(0x0C)                       # stloc.2
    a.op(0x08)                       # ldloc.2
    a.token_op(0x6F, 0x0A000004)     # GetAwaiter
    a.op(0x0D)                       # stloc.3
    a.emit(bytes([0x12, 0x03]))      # ldloca.s 3
    a.token_op(0x28, 0x0A000005)     # get_IsCompleted
    a.branch(0x2D, "done")           # brtrue.s done
    a.op(0x02, 0x16)
    a.token_op(0x7D, 0x04000001)     # stfld state=0
    a.op(0x02, 0x09)                 # ldarg.0; ldloc.3
    a.token_op(0x7D, 0x04000004)     # stfld <>u__1
    a.op(0x02)
    a.token_op(0x7C, 0x04000002)     # ldflda builder
    a.emit(bytes([0x12, 0x03]))      # ldloca.s 3
    a.op(0x02)
    a.token_op(0x28, 0x0A000007)     # AwaitUnsafeOnCompleted
    a.op(0x2A)
    a.label("done")
    a.emit(bytes([0x12, 0x03]))
    a.token_op(0x28, 0x0A000006)     # GetResult
    a.op(0x02)
    a.token_op(0x7C, 0x04000002)
    a.token_op(0x28, 0x0A000008)     # SetResult
    a.op(0x2A)
    methods.append(("MoveNext", sig_void_inst, 0xC6,
                    fat(a.assemble(),
                        local_token=0x11000001)))
    # 6 iterator MoveNext
    a = Asm()
    a.op(0x02)
    a.op(0x1F, 42)                   # ldc.i4.s 42
    a.token_op(0x7D, 0x04000007)     # stfld <>2__current
    a.op(0x02, 0x17)
    a.token_op(0x7D, 0x04000006)     # stfld state=1
    a.op(0x17, 0x2A)                 # ldc.i4.1; ret
    methods.append(("MoveNext", sig_bool_inst, 0xC6,
                    tiny(a.assemble())))
    # 7 lambda <Main>b__2_0(int) -> int
    methods.append(("<Main>b__2_0", sig_int_int_inst, 0x86,
                    tiny(bytes([0x03, 0x17, 0x58, 0x2A]))))

    il_section = bytearray()
    method_rvas = []
    for _name, _sig, _flags, body in methods:
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x3000 + len(il_section))
        il_section.extend(body)
    extends_object = (1 << 2) | 1
    # TypeDef: 1 <Module>, 2 Program, 3 <FetchAsync>d__0,
    # 4 <Gen>d__1, 5 <>c
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("Program"),
                    b.sidx("MyApp"), extends_object, 1, 1),
        struct.pack("<IHHHHH", 0x100100,
                    b.sidx("<FetchAsync>d__0"), 0,
                    extends_object, 1, 5),
        struct.pack("<IHHHHH", 0x100100, b.sidx("<Gen>d__1"), 0,
                    extends_object, 6, 6),
        struct.pack("<IHHHHH", 0x100100, b.sidx("<>c"), 0,
                    extends_object, 9, 7),
    ]
    b.rows[41] = [struct.pack("<HH", nested, 2)
                  for nested in (3, 4, 5)]
    # Param 列：ForeachTest x、lambda x
    b.rows[8] = [struct.pack("<HHH", 0, 1, b.sidx("source")),
                 struct.pack("<HHH", 0, 1, b.sidx("x"))]
    param_lists = [1, 1, 1, 1, 2, 2, 2]
    b.rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, flags,
                    b.sidx(name), sig, param_lists[i])
        for i, (name, sig, flags, _body) in enumerate(methods)]
    # CustomAttribute: stub 方法屬性
    def ca_blob(type_name):
        raw = type_name.encode()
        return b.bidx(b"\x01\x00" + bytes([len(raw)]) + raw
                      + b"\x00\x00")
    b.rows[12] = [
        # parent MethodDef rid1: (1<<5)|0；type MemberRef rid1
        struct.pack("<HHH", (1 << 5) | 0, (1 << 3) | 3,
                    ca_blob("MyApp.Program+<FetchAsync>d__0,"
                            " Synthetic")),
        struct.pack("<HHH", (2 << 5) | 0, (2 << 3) | 3,
                    ca_blob("MyApp.Program+<Gen>d__1,"
                            " Synthetic")),
    ]
    return b.build(bytes(il_section))


# ── 合成 WPF/BAML fixture ──
def _7bit(n):
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _bw_str(text):
    raw = text.encode()
    return _7bit(len(raw)) + raw


def _baml_var(rec_type, payload):
    # size 含 size 本身
    size = len(payload) + len(_7bit(len(payload) + 1))
    return bytes([rec_type]) + _7bit(size) + payload


def make_baml_bytes():
    out = bytearray()
    out += struct.pack("<i", 12)
    out += "MSBAML".encode("utf-16-le")
    for _ in range(3):
        out += struct.pack("<HH", 0, 96)
    out += bytes([1, 0]) + struct.pack("<i", -1) + bytes([0])
    out += _baml_var(28, struct.pack("<h", 0)
                     + _bw_str("MyApp, Version=1.0.0.0"))
    out += _baml_var(29, struct.pack("<hh", 0, 0)
                     + _bw_str("MyApp.MainWindow"))
    out += _baml_var(29, struct.pack("<hh", 1, 0)
                     + _bw_str("System.Windows.Controls.Button"))
    out += _baml_var(31, struct.pack("<hhB", 0, 0, 0)
                     + _bw_str("Title"))
    out += _baml_var(31, struct.pack("<hhB", 1, 1, 0)
                     + _bw_str("Content"))
    out += bytes([3]) + struct.pack("<hB", 0, 0)   # ElementStart
    out += _baml_var(20, _bw_str("")
                     + _bw_str("http://schemas.microsoft.com/"
                               "winfx/2006/xaml/presentation")
                     + struct.pack("<h", 0))
    out += _baml_var(5, struct.pack("<h", 0)
                     + _bw_str("Hello WPF"))       # Property Title
    out += bytes([45]) + struct.pack("<i", 1)      # ConnectionId
    out += bytes([3]) + struct.pack("<hB", 1, 0)   # Button
    out += _baml_var(5, struct.pack("<h", 1)
                     + _bw_str("Click"))
    out += _baml_var(16, _bw_str("inner text"))    # Text
    out += bytes([4, 4, 2])                        # ends
    return bytes(out)


def make_resources_bytes(entries):
    """entries: [(name, type_code, raw_value_bytes)] v2 格式。"""
    reader = _bw_str("System.Resources.ResourceReader, mscorlib")
    rset = _bw_str("System.Resources.RuntimeResourceSet")
    skip = len(reader) + len(rset)
    header = struct.pack("<iii", -1091581234, 1, skip) \
        + reader + rset
    body = bytearray()
    body += struct.pack("<iii", 2, len(entries), 0)
    # pad to 8-byte boundary of whole file
    total = len(header) + len(body)
    body += b"PAD" * 3
    body = body[:len(body) - ((total + 7) & ~7) + total] \
        if False else body
    pad_len = (-(len(header) + 12)) % 8
    body = bytearray(struct.pack("<iii", 2, len(entries), 0))
    body += b"P" * pad_len
    # name/data sections
    name_section = bytearray()
    data_section = bytearray()
    positions = []
    for name, code, raw in entries:
        positions.append(len(name_section))
        name_utf16 = name.encode("utf-16-le")
        name_section += _7bit(len(name_utf16)) + name_utf16
        name_section += struct.pack("<i", len(data_section))
        data_section += _7bit(code) + raw
    hashes = [0] * len(entries)
    index = bytearray()
    for h in hashes:
        index += struct.pack("<i", h)
    for p in positions:
        index += struct.pack("<i", p)
    data_offset = len(header) + len(body) + len(index) + 4 \
        + len(name_section)
    index += struct.pack("<i", data_offset)
    return header + bytes(body) + bytes(index) \
        + bytes(name_section) + bytes(data_section)


def make_wpf_fixture():
    b = Builder("WpfApp")
    b.rows[35] = [
        struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                    b.sidx(n), 0, 0)
        for n in ("mscorlib", "PresentationFramework")]
    scope = (2 << 2) | 2
    b.rows[1] = [struct.pack(
        "<HHH", scope, b.sidx("Window"),
        b.sidx("System.Windows"))]
    sig_void = b.bidx(method_sig(False, VOID, []))
    il = tiny(bytes([0x2A]))
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("MainWindow"),
                    b.sidx("MyApp"), (1 << 2) | 1, 1, 1),
    ]
    b.rows[6] = [struct.pack("<IHHHHH", 0x3000, 0, 0x96,
                             b.sidx("InitializeComponent"),
                             sig_void, 1)]
    b.rows[40] = [struct.pack(
        "<IIHH", 0, 1, b.sidx("WpfApp.g.resources"), 0)]
    baml = make_baml_bytes()
    resources = make_resources_bytes([
        ("mainwindow.baml", 0x21,
         struct.pack("<i", len(baml)) + baml),
        ("title", 1, _bw_str("你好 WPF")),
        ("count", 8, struct.pack("<i", 7)),
        ("blob", 0x20, struct.pack("<i", 3) + b"\x01\x02\x03"),
    ])
    return b.build(il, resources=resources)


class TestStateMachineSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_deep_fixture()
        cls.result = M.analyze_dotnet_state_machines(cls.data)

    def test_async_identified_and_linked(self):
        stats = self.result["stats"]
        self.assertEqual(stats["state_machine_types"], 2)
        self.assertEqual(stats["async"], 1)
        self.assertEqual(stats["iterator"], 1)
        self.assertEqual(stats["stub_methods"], 2)
        self.assertEqual(stats["stubs_linked"], 2)

    def test_await_rewritten(self):
        sm = [m for m in self.result["machines"]
              if m["kind"] == "async"][0]
        text = "\n".join(sm["reconstructed_lines"])
        self.assertIn("await", text)
        self.assertIn("ConfigureAwait(false)", text)
        self.assertNotIn("AwaitUnsafeOnCompleted", text)
        self.assertNotIn("get_IsCompleted", text)
        self.assertIn("return;", text)  # SetResult 還原
        self.assertEqual(sm["points"]["await_suspend"], 1)
        self.assertEqual(sm["points"]["get_result"], 1)
        self.assertGreaterEqual(
            sm["reconstruct_stats"]["await_expr_rewritten"], 1)
        self.assertIn("x", [h["local"]
                            for h in sm["hoisted_locals"]])

    def test_yield_rewritten(self):
        sm = [m for m in self.result["machines"]
              if m["kind"] == "iterator"][0]
        text = "\n".join(sm["reconstructed_lines"])
        self.assertIn("yield return 42;", text)
        self.assertEqual(sm["points"]["yield_current_assign"], 1)
        self.assertEqual(
            self.result["stats"]["yield_rewrite_coverage"], 1.0)

    def test_structured_stub_annotation(self):
        res = M.decompile_dotnet_csharp_structured(
            self.data, max_methods=None)
        self.assertEqual(res["stats"]["async_stub_methods"], 1)
        self.assertEqual(
            res["stats"]["iterator_stub_methods"], 1)
        self.assertEqual(res["stats"]["lambda_methods"], 1)
        text = M.format_dotnet_csharp_structured_text(res)
        self.assertIn("async 方法 stub", text)
        self.assertIn("lambda 方法", text)


class TestLambdaForeachSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_deep_fixture()

    def test_lambda_closure(self):
        result = M.analyze_dotnet_lambdas(self.data)
        stats = result["stats"]
        self.assertEqual(stats["lambda_methods"], 1)
        self.assertEqual(stats["display_classes"], 1)
        self.assertEqual(stats["creation_sites"], 1)
        self.assertEqual(stats["cached_delegate_fields"], 1)
        self.assertGreaterEqual(
            stats["cached_delegate_field_refs"], 1)
        lam = result["lambdas"][0]
        self.assertEqual(lam["source_method"], "Main")
        self.assertIn("=>", "\n".join(lam["pseudo_lines"]))

    def test_foreach_rewrite(self):
        res = M.decompile_dotnet_csharp_structured(
            self.data, method_filter="ForeachTest",
            max_methods=None)
        self.assertGreaterEqual(
            res["stats"]["foreach_rewritten"], 1)
        text = "\n".join(res["methods"][0]["lines"])
        self.assertIn("foreach (var loc1 in source)", text)
        self.assertNotIn(".get_Current()", text)

    def test_foreach_rewrite_unit(self):
        lines = ["loc0 = xs.GetEnumerator();",
                 "while (loc0.MoveNext())", "{",
                 "    loc1 = loc0.get_Current();",
                 "    Use(loc1);", "}"]
        out, n = M._r25a_foreach_rewrite(lines)
        self.assertEqual(n, 1)
        self.assertIn("foreach (var loc1 in xs)", out[0])
        # 形狀不完整不改寫
        out2, n2 = M._r25a_foreach_rewrite(
            ["while (loc0.MoveNext())", "{", "    Use();", "}"])
        self.assertEqual(n2, 0)


class TestWpfSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_wpf_fixture()
        cls.result = M.analyze_dotnet_wpf(cls.data)

    def test_g_resources_entries(self):
        stats = self.result["stats"]
        self.assertEqual(stats["g_resources"], 1)
        self.assertEqual(stats["resource_entries"], 4)
        entries = self.result["resources"][0]["entries"]
        by_name = {e["name"]: e for e in entries}
        self.assertEqual(by_name["title"]["value"], "你好 WPF")
        self.assertEqual(by_name["count"]["value"], 7)
        self.assertEqual(by_name["blob"]["size"], 3)

    def test_baml_tree_and_xaml(self):
        stats = self.result["stats"]
        self.assertEqual(stats["baml_documents"], 1)
        self.assertEqual(stats["baml_errors"], 0)
        doc = self.result["baml_documents"][0]
        self.assertEqual(doc["elements"], 2)
        xaml = "\n".join(doc["xaml_lines"])
        self.assertIn("MyApp.MainWindow", xaml)
        self.assertIn('Title="Hello WPF"', xaml)
        self.assertIn("System.Windows.Controls.Button", xaml)
        self.assertIn('Content="Click"', xaml)
        self.assertIn("inner text", xaml)
        self.assertIn("ConnectionId 1", xaml)

    def test_baml_known_type_and_bad_record(self):
        blob = bytearray(make_baml_bytes())
        doc = M.parse_baml(bytes(blob))
        self.assertTrue(doc["ok"])
        bad = M.parse_baml(b"\x0c\x00\x00\x00"
                           + "MSBAML".encode("utf-16-le")
                           + b"\0" * 12 + bytes([99]))
        self.assertTrue(bad["errors"])
        not_baml = M.parse_baml(b"hello world, not baml......")
        self.assertFalse(not_baml["ok"])

    def test_resources_bad_magic(self):
        parsed = M.parse_dotnet_resources(b"\0" * 32)
        self.assertFalse(parsed["ok"])

    def test_winforms_not_wpf(self):
        # 合成 deep fixture 含 System.Windows.Forms TypeRef，
        # 不應誤判 WPF；WPF fixture 不應誤判 WinForms
        deep = make_deep_fixture()
        wpf = M.analyze_dotnet_wpf(deep)
        self.assertFalse(wpf["detection"]["detected"])
        wf = M.analyze_dotnet_winforms(self.data)
        self.assertFalse(wf["winforms_detected"])
        self.assertTrue(wf["wpf"]["detected"])


class TestRealSamples(unittest.TestCase):
    def load(self, name):
        path = SAMPLES / name
        if not path.exists():
            self.skipTest(f"樣本不存在 {path}")
        return path.read_bytes()

    def test_newtonsoft_async_iterator(self):
        data = self.load("Newtonsoft.Json.netstandard2.0.dll")
        result = M.analyze_dotnet_state_machines(data)
        stats = result["stats"]
        self.assertGreaterEqual(stats["async"], 80)
        self.assertGreaterEqual(stats["iterator"], 15)
        self.assertGreaterEqual(stats["await_expr_rewritten"], 50)
        self.assertGreaterEqual(stats["yield_rewritten"], 10)
        self.assertGreater(stats["await_rewrite_coverage"], 0.5)

    def test_serilog_lambda(self):
        data = self.load("Serilog.netstandard2.0.dll")
        result = M.analyze_dotnet_lambdas(data)
        stats = result["stats"]
        self.assertGreaterEqual(stats["lambda_methods"], 50)
        self.assertGreaterEqual(stats["display_classes"], 20)
        self.assertGreaterEqual(stats["creation_sites"], 20)

    def test_keepass_winforms(self):
        path = R25_SAMPLES / "KeePass.exe"
        if not path.exists():
            self.skipTest("KeePass 樣本不存在")
        result = M.analyze_dotnet_winforms(path.read_bytes())
        self.assertTrue(result["winforms_detected"])
        self.assertFalse(result["wpf"]["detected"])
        self.assertGreaterEqual(
            result["stats"]["initialize_component_methods"], 40)
        self.assertGreaterEqual(
            result["stats"]["controls_created"], 1000)
        self.assertGreaterEqual(
            result["stats"]["events_wired"], 500)

    def test_mahapps_wpf_baml(self):
        path = R25_SAMPLES / "MahApps.Metro.net47.dll"
        if not path.exists():
            self.skipTest("MahApps 樣本不存在")
        result = M.analyze_dotnet_wpf(path.read_bytes())
        stats = result["stats"]
        self.assertGreaterEqual(stats["baml_documents"], 100)
        self.assertGreaterEqual(stats["baml_records"], 100000)
        self.assertEqual(stats["baml_errors"], 0)
        wf = M.analyze_dotnet_winforms(path.read_bytes())
        self.assertFalse(wf["winforms_detected"])


class TestCLI(unittest.TestCase):
    def run_cli(self, data, *args):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sample.dll"
            path.write_bytes(data)
            proc = subprocess.run(
                [sys.executable, str(TOOL), str(path), *args],
                capture_output=True, text=True, timeout=300)
            return proc

    def test_cli_async_lambda_wpf(self):
        deep = make_deep_fixture()
        proc = self.run_cli(deep, "--dotnet-async")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("yield return 42;", proc.stdout)
        proc = self.run_cli(deep, "--dotnet-lambda")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("lambda 方法 1", proc.stdout)
        proc = self.run_cli(make_wpf_fixture(), "--wpf")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Hello WPF", proc.stdout)

    def test_cli_json_and_non_dotnet(self):
        proc = self.run_cli(make_wpf_fixture(), "--wpf-json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["stats"]["baml_documents"], 1)
        proc = self.run_cli(b"MZ not dotnet", "--dotnet-async")
        self.assertEqual(proc.returncode, 1)


class TestGuiEntryPresent(unittest.TestCase):
    def test_gui_views_wired(self):
        source = TOOL.read_text(encoding="utf-8")
        for text in ("async/iterator（推定）",
                     "lambda/closure（推定）",
                     "WPF/BAML（子集）",
                     "analyze_dotnet_state_machines(raw)",
                     "analyze_dotnet_lambdas(raw)",
                     "analyze_dotnet_wpf(raw)"):
            self.assertIn(text, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)

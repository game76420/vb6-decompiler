#!/usr/bin/env python3
# 第二十八輪 A 線：expression tree Try/Switch/Loop 還原。
# 合成 fixture 覆蓋 TryCatch/TryCatchFinally/TryFinally/
# TryFault/MakeTry、Catch（Type/Parameter+filter）/
# MakeCatchBlock、Switch（2/3/4/5 參數 overload，含
# comparison 已知/未知）、SwitchCase（多 testValues/空）、
# Loop（break/continue label、未知 label partial）、
# Label（target 建立/Label 表達式）、Goto/Break/Continue/
# Return、IfThenElse、未知 handlers partial、未處理工廠
# 方法仍計 unhandled。真樣本 5 支量化 Try/Switch/Loop
# 工廠呼叫數（來源與雜湊見 round25_a_diag.md）。
# 只靜態分析，不執行樣本。
# 執行：python3 reports/round28_a_work/test_round28_a.py
# 整合後放入 tests/，以 VB6_TOOL=work/vb6_tool.py 執行。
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
ROOT = HERE.parent.parent if HERE.name == "round28_a_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round28_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round28_a_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round23_b_work" / "samples"
R25_SAMPLES = ROOT / "reports" / "round25_a_work" / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r28a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r28a"] = mod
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


def fat(code, max_stack=8):
    word = (3 << 12) | 3 | 0x10
    return struct.pack("<HHII", word, max_stack, len(code), 0) \
        + code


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

    def build(self, il_section):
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
        struct.pack_into("<II", clr, 16, 1, 0)
        text_section = bytes(clr) + bytes(meta)
        return make_pe(
            [(".text", 0x2000, 0x1000, text_section, 0x60000020),
             (".il", 0x2000, 0x3000, bytes(il_section),
              0x60000020)],
            dirs={14: (0x1000, 72)})


VOID = b"\x01"
BOOL = b"\x02"
I4 = b"\x08"
STRING = b"\x0e"
OBJECT = b"\x1c"


def class_sig(typeref_rid):
    return bytes([0x12, (typeref_rid << 2) | 1])


def szarray(elem):
    return b"\x1d" + elem


def method_sig(has_this, ret, params, generic=0):
    conv = (0x20 if has_this else 0x00) | (0x10 if generic else 0)
    out = bytes([conv])
    if generic:
        out += bytes([generic])
    return out + bytes([len(params)]) + ret + b"".join(params)


def tok_op(opcode, token):
    return bytes([opcode]) + struct.pack("<I", token)




# TypeRef rid
(T_OBJECT, T_STRING, T_INT32, T_TYPE, T_EXPR, T_PARAM,
 T_LAMBDA, T_METHODINFO, T_CATCH, T_SWITCHCASE, T_LABEL,
 T_INVALIDOP, T_ARGEX, T_IENUM) = range(1, 15)
# MemberRef rid（依 make_fixture 內 b.rows[10] 順序）
(MR_PARAMETER, MR_CONSTANT, MR_ADD, MR_ASSIGN, MR_EQUAL,
 MR_LAMBDA, MR_GETTYPE, MR_CATCH_TYPE, MR_CATCH_PARAM,
 MR_MAKECATCH, MR_TRYCATCH, MR_TRYCATCHFINALLY,
 MR_TRYFINALLY, MR_TRYFAULT, MR_MAKETRY, MR_SWITCHCASE,
 MR_SWITCH2, MR_SWITCH3, MR_SWITCH4, MR_SWITCH5,
 MR_LABEL_NAME, MR_LABEL_NONE, MR_LABEL_TYPE_NAME,
 MR_LABEL_EXPR, MR_LABEL_EXPR_VAL, MR_LOOP, MR_BREAK,
 MR_CONTINUE, MR_GOTO, MR_RETURN, MR_IFTHENELSE, MR_BLOCK,
 MR_RUNTIMEVARS, MR_EQUALS) = range(1, 35)


def make_fixture():
    b = Builder("Synthetic28")
    b.rows[35] = [struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                              b.sidx("mscorlib"), 0, 0)]
    scope = (1 << 2) | 2
    typerefs = [
        ("Object", "System"), ("String", "System"),
        ("Int32", "System"), ("Type", "System"),
        ("Expression", "System.Linq.Expressions"),
        ("ParameterExpression", "System.Linq.Expressions"),
        ("LambdaExpression", "System.Linq.Expressions"),
        ("MethodInfo", "System.Reflection"),
        ("CatchBlock", "System.Linq.Expressions"),
        ("SwitchCase", "System.Linq.Expressions"),
        ("LabelTarget", "System.Linq.Expressions"),
        ("InvalidOperationException", "System"),
        ("ArgumentException", "System"),
        ("IEnumerable`1", "System.Collections.Generic"),
    ]
    b.rows[1] = [struct.pack("<HHH", scope, b.sidx(n), b.sidx(ns))
                 for n, ns in typerefs]
    EXPR = class_sig(T_EXPR)
    PARAM = class_sig(T_PARAM)
    CATCH = class_sig(T_CATCH)
    CASE = class_sig(T_SWITCHCASE)
    LABEL = class_sig(T_LABEL)
    TYPE = class_sig(T_TYPE)
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_void_methodinfo = b.bidx(method_sig(
        False, VOID, [class_sig(T_METHODINFO)]))
    sig_void_handlers = b.bidx(method_sig(
        False, VOID, [szarray(CATCH)]))
    sig_void_label = b.bidx(method_sig(False, VOID, [LABEL]))
    ienum_catch = (bytes([0x15]) + class_sig(T_IENUM)
                   + bytes([1]) + CATCH)

    def mref(parent_rid, name, sig):
        return struct.pack("<HHH", (parent_rid << 3) | 1,
                           b.sidx(name), sig)

    def msig(ret, params):
        return b.bidx(method_sig(False, ret, params))

    b.rows[10] = [
        mref(T_EXPR, "Parameter", msig(PARAM, [TYPE, STRING])),
        mref(T_EXPR, "Constant", msig(EXPR, [OBJECT, TYPE])),
        mref(T_EXPR, "Add", msig(EXPR, [EXPR, EXPR])),
        mref(T_EXPR, "Assign", msig(EXPR, [EXPR, EXPR])),
        mref(T_EXPR, "Equal", msig(EXPR, [EXPR, EXPR])),
        mref(T_EXPR, "Lambda",
             msig(class_sig(T_LAMBDA), [EXPR, szarray(PARAM)])),
        mref(T_TYPE, "GetTypeFromHandle",
             msig(TYPE, [class_sig(T_TYPE)])),
        mref(T_EXPR, "Catch", msig(CATCH, [TYPE, EXPR])),
        mref(T_EXPR, "Catch",
             msig(CATCH, [PARAM, EXPR, EXPR])),
        mref(T_EXPR, "MakeCatchBlock",
             msig(CATCH, [TYPE, PARAM, EXPR, EXPR])),
        mref(T_EXPR, "TryCatch",
             msig(EXPR, [EXPR, szarray(CATCH)])),
        mref(T_EXPR, "TryCatchFinally",
             msig(EXPR, [EXPR, EXPR, szarray(CATCH)])),
        mref(T_EXPR, "TryFinally", msig(EXPR, [EXPR, EXPR])),
        mref(T_EXPR, "TryFault", msig(EXPR, [EXPR, EXPR])),
        mref(T_EXPR, "MakeTry",
             msig(EXPR, [TYPE, EXPR, EXPR, EXPR, ienum_catch])),
        mref(T_EXPR, "SwitchCase",
             msig(CASE, [EXPR, szarray(EXPR)])),
        mref(T_EXPR, "Switch",
             msig(EXPR, [EXPR, szarray(CASE)])),
        mref(T_EXPR, "Switch",
             msig(EXPR, [EXPR, EXPR, szarray(CASE)])),
        mref(T_EXPR, "Switch",
             msig(EXPR, [EXPR, EXPR, class_sig(T_METHODINFO),
                         szarray(CASE)])),
        mref(T_EXPR, "Switch",
             msig(EXPR, [TYPE, EXPR, EXPR,
                         class_sig(T_METHODINFO),
                         szarray(CASE)])),
        mref(T_EXPR, "Label", msig(LABEL, [STRING])),
        mref(T_EXPR, "Label", msig(LABEL, [])),
        mref(T_EXPR, "Label", msig(LABEL, [TYPE, STRING])),
        mref(T_EXPR, "Label", msig(EXPR, [LABEL])),
        mref(T_EXPR, "Label", msig(EXPR, [LABEL, EXPR])),
        mref(T_EXPR, "Loop", msig(EXPR, [EXPR, LABEL, LABEL])),
        mref(T_EXPR, "Break", msig(EXPR, [LABEL])),
        mref(T_EXPR, "Continue", msig(EXPR, [LABEL])),
        mref(T_EXPR, "Goto", msig(EXPR, [LABEL])),
        mref(T_EXPR, "Return", msig(EXPR, [LABEL, EXPR])),
        mref(T_EXPR, "IfThenElse",
             msig(EXPR, [EXPR, EXPR, EXPR])),
        mref(T_EXPR, "Block", msig(EXPR, [szarray(EXPR)])),
        mref(T_EXPR, "RuntimeVariables",
             msig(EXPR, [szarray(PARAM)])),
        mref(T_STRING, "Equals",
             b.bidx(method_sig(True, BOOL, [OBJECT]))),
    ]

    def call(mr):
        return tok_op(0x28, 0x0A000000 | mr)

    def typeof(rid):
        return (tok_op(0xD0, 0x01000000 | rid)
                + call(MR_GETTYPE))

    def raw_int(v):
        if 0 <= v <= 8:
            return bytes([0x16 + v])
        return bytes([0x1F, v & 0xFF])

    def parameter(rid, name):
        return (typeof(rid) + tok_op(0x72, b.usidx(name))
                + call(MR_PARAMETER))

    def const_int(v):
        return (raw_int(v)
                + tok_op(0x8C, 0x01000000 | T_INT32)
                + typeof(T_INT32) + call(MR_CONSTANT))

    def array_of(elem_rid, codes):
        out = bytearray(raw_int(len(codes)))
        out += tok_op(0x8D, 0x01000000 | elem_rid)
        for i, code in enumerate(codes):
            out += bytes([0x25]) + raw_int(i) + code \
                + bytes([0xA2])
        return bytes(out)

    def ldloc(n):
        return bytes([0x06 + n]) if n <= 3 else bytes([0x11, n])

    def stloc(n):
        return bytes([0x0A + n]) if n <= 3 else bytes([0x13, n])

    def setup_x():
        # loc0 = Parameter(int, "x")；loc1 = [x]
        return (parameter(T_INT32, "x") + stloc(0)
                + array_of(T_PARAM, [ldloc(0)]) + stloc(1))

    def lambda_x(body):
        return body + ldloc(1) + call(MR_LAMBDA) \
            + bytes([0x26, 0x2A])

    def assign_x(value_code):
        return ldloc(0) + value_code + call(MR_ASSIGN)

    def add_x(v):
        return ldloc(0) + const_int(v) + call(MR_ADD)

    methods = []  # (name, sig, code, [param names])

    # 1: TryCatch + Catch(Type) + Catch(Parameter, filter)
    body = assign_x(add_x(1))
    h1 = (typeof(T_INVALIDOP) + assign_x(const_int(0))
          + call(MR_CATCH_TYPE))
    filt = ldloc(0) + const_int(0) + call(MR_EQUAL)
    h2 = (parameter(T_ARGEX, "ex") + assign_x(const_int(2))
          + filt + call(MR_CATCH_PARAM))
    m = setup_x() + lambda_x(
        body + array_of(T_CATCH, [h1, h2]) + call(MR_TRYCATCH))
    methods.append(("BuildTryCatch", sig_void, m, []))

    # 2: TryCatchFinally + MakeCatchBlock(filter=null)
    h = (typeof(T_INVALIDOP) + parameter(T_INVALIDOP, "e")
         + assign_x(const_int(0)) + bytes([0x14])
         + call(MR_MAKECATCH))
    m = setup_x() + lambda_x(
        assign_x(add_x(1)) + assign_x(const_int(3))
        + array_of(T_CATCH, [h]) + call(MR_TRYCATCHFINALLY))
    methods.append(("BuildTryCatchFinally", sig_void, m, []))

    # 3: TryFinally
    m = setup_x() + lambda_x(
        assign_x(add_x(1)) + assign_x(const_int(0))
        + call(MR_TRYFINALLY))
    methods.append(("BuildTryFinally", sig_void, m, []))

    # 4: TryFault
    m = setup_x() + lambda_x(
        assign_x(add_x(1)) + assign_x(const_int(0))
        + call(MR_TRYFAULT))
    methods.append(("BuildTryFault", sig_void, m, []))

    # 5: MakeTry(typeof int, body, finally, fault=null, [h])
    h = (typeof(T_ARGEX) + assign_x(const_int(0))
         + call(MR_CATCH_TYPE))
    m = setup_x() + lambda_x(
        typeof(T_INT32) + assign_x(add_x(1))
        + assign_x(const_int(3)) + bytes([0x14])
        + array_of(T_CATCH, [h]) + call(MR_MAKETRY))
    methods.append(("BuildMakeTry", sig_void, m, []))

    # 6: Switch(value, default, cases) 多 testValues
    c1 = (const_int(10)
          + array_of(T_EXPR, [const_int(1), const_int(2)])
          + call(MR_SWITCHCASE))
    c2 = (const_int(20) + array_of(T_EXPR, [const_int(3)])
          + call(MR_SWITCHCASE))
    m = setup_x() + lambda_x(
        ldloc(0) + const_int(0)
        + array_of(T_SWITCHCASE, [c1, c2]) + call(MR_SWITCH3))
    methods.append(("BuildSwitch", sig_void, m, []))

    # 7: Switch(Type, value, default, comparison=ldtoken, cases)
    c1 = (const_int(10) + array_of(T_EXPR, [const_int(1)])
          + call(MR_SWITCHCASE))
    m = setup_x() + lambda_x(
        typeof(T_INT32) + ldloc(0) + const_int(0)
        + tok_op(0xD0, 0x0A000000 | MR_EQUALS)
        + array_of(T_SWITCHCASE, [c1]) + call(MR_SWITCH5))
    methods.append(("BuildSwitchComparison", sig_void, m, []))

    # 8: Switch comparison 以參數傳入 -> partial
    c1 = (const_int(10) + array_of(T_EXPR, [const_int(1)])
          + call(MR_SWITCHCASE))
    m = setup_x() + lambda_x(
        ldloc(0) + const_int(0) + bytes([0x02])
        + array_of(T_SWITCHCASE, [c1]) + call(MR_SWITCH4))
    methods.append(("BuildSwitchPartial",
                    sig_void_methodinfo, m, ["comparison"]))

    # 9: Switch(value, cases)，SwitchCase 無 testValues
    c1 = (const_int(1) + array_of(T_EXPR, [])
          + call(MR_SWITCHCASE))
    m = setup_x() + lambda_x(
        ldloc(0) + array_of(T_SWITCHCASE, [c1])
        + call(MR_SWITCH2))
    methods.append(("BuildSwitchCaseEmpty", sig_void, m, []))

    # 10: Loop + Label("done")/Label() + IfThenElse/Break/
    #     Continue，Block 包覆
    m = bytearray(setup_x())
    m += tok_op(0x72, b.usidx("done")) + call(MR_LABEL_NAME)
    m += stloc(2)
    m += call(MR_LABEL_NONE) + stloc(3)
    cond = ldloc(0) + const_int(0) + call(MR_EQUAL)
    ifelse = (cond + ldloc(2) + call(MR_BREAK)
              + ldloc(3) + call(MR_CONTINUE)
              + call(MR_IFTHENELSE))
    block = (array_of(T_EXPR, [ifelse, assign_x(add_x(1))])
             + call(MR_BLOCK))
    m += lambda_x(block + ldloc(2) + ldloc(3) + call(MR_LOOP))
    methods.append(("BuildLoop", sig_void, bytes(m), []))

    # 11: Label(Type,"again") + Label 表達式/Goto/Return
    m = bytearray()
    m += typeof(T_INT32) + tok_op(0x72, b.usidx("again"))
    m += call(MR_LABEL_TYPE_NAME) + stloc(0)
    block = (array_of(T_EXPR, [
        ldloc(0) + const_int(5) + call(MR_LABEL_EXPR_VAL),
        ldloc(0) + call(MR_GOTO),
        ldloc(0) + const_int(9) + call(MR_RETURN),
    ]) + call(MR_BLOCK))
    m += block + array_of(T_PARAM, []) + call(MR_LAMBDA)
    m += bytes([0x26, 0x2A])
    methods.append(("BuildGotoLabel", sig_void, bytes(m), []))

    # 12: TryCatch handlers 以參數傳入 -> partial
    m = setup_x() + lambda_x(
        assign_x(add_x(1)) + bytes([0x02]) + call(MR_TRYCATCH))
    methods.append(("BuildTryPartial", sig_void_handlers, m,
                    ["handlers"]))

    # 13: Loop break label 以參數傳入 -> partial
    m = setup_x() + lambda_x(
        assign_x(add_x(1)) + bytes([0x02]) + bytes([0x14])
        + call(MR_LOOP))
    methods.append(("BuildLoopPartial", sig_void_label, m,
                    ["breakLabel"]))

    # 14: RuntimeVariables 仍未處理（計 unhandled）
    m = setup_x()
    m += ldloc(1) + call(MR_RUNTIMEVARS) + bytes([0x26, 0x2A])
    methods.append(("BuildUnhandled", sig_void, m, []))

    il_section = bytearray()
    method_rvas = []
    for _name, _sig, code, _params in methods:
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x3000 + len(il_section))
        il_section.extend(fat(code))
    extends_object = (1 << 2) | 1
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("Program"),
                    b.sidx("MyApp"), extends_object, 1, 1),
    ]
    param_rows = []
    param_lists = []
    for _name, _sig, _code, params in methods:
        param_lists.append(len(param_rows) + 1)
        for i, pname in enumerate(params):
            param_rows.append(struct.pack(
                "<HHH", 0, i + 1, b.sidx(pname)))
    b.rows[8] = param_rows or [struct.pack("<HHH", 0, 1,
                                           b.sidx("unused"))]
    b.rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, 0x96,
                    b.sidx(name), sig, param_lists[i])
        for i, (name, sig, _code, _p) in enumerate(methods)]
    return b.build(bytes(il_section))


class TestTrySwitchLoopSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = M.analyze_dotnet_exprtree(make_fixture())
        cls.by_method = {e["in_method"]: e
                         for e in cls.result["lambdas"]}

    def lam(self, name):
        self.assertIn(name, self.by_method)
        return self.by_method[name]

    def test_trycatch_catch_forms(self):
        e = self.lam("BuildTryCatch")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "try { x = x + 1 } "
            "catch (InvalidOperationException) { x = 0 } "
            "catch (ArgumentException ex) when (x == 0) "
            "{ x = 2 }", e["lambda"])

    def test_try_finally_fault_maketry(self):
        e = self.lam("BuildTryCatchFinally")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "catch (InvalidOperationException e) { x = 0 } "
            "finally { x = 3 }", e["lambda"])
        e = self.lam("BuildTryFinally")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("try { x = x + 1 } finally { x = 0 }",
                      e["lambda"])
        e = self.lam("BuildTryFault")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("try { x = x + 1 } /*fault*/ { x = 0 }",
                      e["lambda"])
        e = self.lam("BuildMakeTry")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "/*try type: int*/ try { x = x + 1 } "
            "catch (ArgumentException) { x = 0 } "
            "finally { x = 3 }", e["lambda"])

    def test_switch_forms(self):
        e = self.lam("BuildSwitch")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "switch (x) { case 1: case 2: 10; break; "
            "case 3: 20; break; default: 0; break; }",
            e["lambda"])
        e = self.lam("BuildSwitchComparison")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("/*switch type: int*/", e["lambda"])
        self.assertIn("/*comparison: Equals*/", e["lambda"])
        self.assertIn("switch (x) { case 1: 10; break; "
                      "default: 0; break; }", e["lambda"])

    def test_switch_partial_and_empty_case(self):
        e = self.lam("BuildSwitchPartial")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*comparison: comparison*/", e["lambda"])
        e = self.lam("BuildSwitchCaseEmpty")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*case ?:*/ 1; break;", e["lambda"])

    def test_loop_label_goto(self):
        e = self.lam("BuildLoop")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("while (true) /*break label: done*/",
                      e["lambda"])
        self.assertIn("if (x == 0) { break; } "
                      "else { continue; }", e["lambda"])
        e = self.lam("BuildGotoLabel")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "again: ; /*label type: int, label value: 5*/",
            e["lambda"])
        self.assertIn("goto again;", e["lambda"])
        self.assertIn("return 9;", e["lambda"])

    def test_partial_unknown_operands(self):
        e = self.lam("BuildTryPartial")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*handlers:handlers*/", e["lambda"])
        e = self.lam("BuildLoopPartial")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("while (true) /*break label: breakLabel*/",
                      e["lambda"])

    def test_stats_counts(self):
        s = self.result["stats"]
        # Try 系 6 處（TryCatch x2 含 partial、TryCatchFinally、
        # TryFinally、TryFault、MakeTry），完整 5
        self.assertEqual(s["try_sites"], 6)
        self.assertEqual(s["try_recovered"], 5)
        # Switch 4 處，完整 2（基本 + comparison 已知）
        self.assertEqual(s["switch_sites"], 4)
        self.assertEqual(s["switch_recovered"], 2)
        # Loop 2 處，完整 1
        self.assertEqual(s["loop_sites"], 2)
        self.assertEqual(s["loop_recovered"], 1)
        self.assertEqual(s["catch_sites"], 4)
        self.assertEqual(s["switch_case_sites"], 5)
        self.assertEqual(s["label_target_sites"], 3)
        self.assertEqual(s["goto_sites"], 1)
        # 第29輪 A 線已還原 RuntimeVariables（pseudo-C#
        # 明標推定），unhandled 由 1 降為 0
        self.assertEqual(s["unhandled_factory_calls"], 0)
        self.assertEqual(
            s["factory_by_name"].get("RuntimeVariables"), 1)


class TestRealSamples(unittest.TestCase):
    """真樣本量化：Try/Switch/Loop 工廠呼叫還原數/總數。

    沿用 round27 的 5 支真樣本（只靜態分析）。"""

    SAMPLE_LIST = [
        ("MahApps.Metro 2.4.10 net47",
         R25_SAMPLES / "MahApps.Metro.net47.dll"),
        ("KeePass 2.57", R25_SAMPLES / "KeePass.exe"),
        ("Newtonsoft netstandard2.0",
         SAMPLES / "Newtonsoft.Json.netstandard2.0.dll"),
        ("Newtonsoft net20",
         SAMPLES / "Newtonsoft.Json.net20.dll"),
        ("Serilog netstandard2.0",
         SAMPLES / "Serilog.netstandard2.0.dll"),
    ]

    def test_real_samples_try_switch_loop_counts(self):
        total = {"try": 0, "switch": 0, "loop": 0}
        for name, path in self.SAMPLE_LIST:
            if not path.exists():
                self.skipTest(f"樣本不存在: {path}")
            r = M.analyze_dotnet_exprtree(path.read_bytes())
            s = r["stats"]
            total["try"] += s["try_sites"]
            total["switch"] += s["switch_sites"]
            total["loop"] += s["loop_sites"]
            # 還原數不得超過總數（誠實分級不變量）
            self.assertLessEqual(s["try_recovered"],
                                 s["try_sites"], name)
            self.assertLessEqual(s["switch_recovered"],
                                 s["switch_sites"], name)
            self.assertLessEqual(s["loop_recovered"],
                                 s["loop_sites"], name)
            if "Newtonsoft netstandard" in name:
                # round27 基線不變：工廠 72、未處理 0、
                # Lambda 形式 7/7、完整 0/7
                self.assertEqual(s["factory_calls"], 72)
                self.assertEqual(s["unhandled_factory_calls"], 0)
                self.assertEqual(s["lambda_sites"], 7)
                self.assertEqual(s["lambdas_recovered"], 0)
                self.assertEqual(s["lambdas_partial"], 7)
        # 5 支真樣本皆無 Try/Switch/Loop 工廠呼叫
        # （分母為 0，不宣稱還原率；見 diag）
        self.assertEqual(total, {"try": 0, "switch": 0,
                                 "loop": 0})


class TestCLI(unittest.TestCase):
    def test_cli_exprtree_try_switch_loop(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = Path(td) / "Synthetic28.dll"
            fixture.write_bytes(make_fixture())
            out = subprocess.run(
                [sys.executable, str(TOOL), str(fixture),
                 "--dotnet-exprtree"],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("Try 6（完整 5）", out.stdout)
            self.assertIn("Switch 4（完整 2）", out.stdout)
            self.assertIn("Loop 2（完整 1）", out.stdout)
            self.assertIn("while (true)", out.stdout)
            out = subprocess.run(
                [sys.executable, str(TOOL), str(fixture),
                 "--dotnet-exprtree-json", "-"],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(out.returncode, 0, out.stderr)
            data = json.loads(out.stdout)
            self.assertEqual(data["stats"]["try_sites"], 6)
            self.assertEqual(data["stats"]["switch_sites"], 4)
            self.assertEqual(data["stats"]["loop_sites"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

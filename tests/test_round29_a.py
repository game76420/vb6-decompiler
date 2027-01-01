#!/usr/bin/env python3
# 第二十九輪 A 線：expression tree RuntimeVariables/Dynamic
# 還原。合成 fixture 覆蓋 RuntimeVariables（params 陣列/
# IEnumerable/未知變數 partial/空清單、Variable 區分、
# IRuntimeVariables 索引器）、Dynamic/MakeDynamic 依
# Microsoft.CSharp.RuntimeBinder.Binder 種類還原
# （GetMember/SetMember/InvokeMember 具名+ref+型別引數/
# Invoke/GetIndex/SetIndex/BinaryOperation 邏輯運算/
# UnaryOperation/Convert/IsEvent partial）、未知 binder/
# 未知成員名/參數資訊數量不符 partial、未處理工廠方法
# （Increment）仍計 unhandled。真樣本 5 支量化
# RuntimeVariables/Dynamic 工廠呼叫數（來源與雜湊見
# round25_a_diag.md）。只靜態分析，不執行樣本。
# 執行：python3 reports/round29_a_work/test_round29_a.py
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
ROOT = HERE.parent.parent if HERE.name == "round29_a_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round29_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round29_a_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round23_b_work" / "samples"
R25_SAMPLES = ROOT / "reports" / "round25_a_work" / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r29a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r29a"] = mod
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
 T_LAMBDA, T_IENUM, T_BINDER, T_ARGINFO, T_CALLSITEBINDER,
 T_VOID, T_BOOLEAN, T_FUNC1, T_IRUNTIMEVARS,
 T_CSHARPFLAGS, T_EXPRTYPE, T_ARGINFOFLAGS) = range(1, 19)
# MemberRef rid（依 make_fixture 內 b.rows[10] 順序）
(MR_PARAMETER, MR_VARIABLE, MR_CONSTANT, MR_ASSIGN,
 MR_LAMBDA, MR_GETTYPE, MR_BLOCK, MR_RUNTIMEVARS,
 MR_RUNTIMEVARS_IENUM, MR_DYNAMIC, MR_MAKEDYNAMIC,
 MR_BINDER_GETMEMBER, MR_BINDER_SETMEMBER,
 MR_BINDER_INVOKEMEMBER, MR_BINDER_INVOKE,
 MR_BINDER_GETINDEX, MR_BINDER_SETINDEX,
 MR_BINDER_BINARY, MR_BINDER_UNARY, MR_BINDER_CONVERT,
 MR_BINDER_ISEVENT, MR_ARGINFO_CREATE, MR_GET_ITEM,
 MR_INCREMENT) = range(1, 25)


def make_fixture():
    b = Builder("Synthetic29")
    b.rows[35] = [struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                              b.sidx("mscorlib"), 0, 0)]
    scope = (1 << 2) | 2
    typerefs = [
        ("Object", "System"), ("String", "System"),
        ("Int32", "System"), ("Type", "System"),
        ("Expression", "System.Linq.Expressions"),
        ("ParameterExpression", "System.Linq.Expressions"),
        ("LambdaExpression", "System.Linq.Expressions"),
        ("IEnumerable`1", "System.Collections.Generic"),
        ("Binder", "Microsoft.CSharp.RuntimeBinder"),
        ("CSharpArgumentInfo",
         "Microsoft.CSharp.RuntimeBinder"),
        ("CallSiteBinder",
         "System.Runtime.CompilerServices"),
        ("Void", "System"), ("Boolean", "System"),
        ("Func`1", "System"),
        ("IRuntimeVariables", "System.Linq.Expressions"),
        ("CSharpBinderFlags",
         "Microsoft.CSharp.RuntimeBinder"),
        ("ExpressionType", "System.Linq.Expressions"),
        ("CSharpArgumentInfoFlags",
         "Microsoft.CSharp.RuntimeBinder"),
    ]
    b.rows[1] = [struct.pack("<HHH", scope, b.sidx(n), b.sidx(ns))
                 for n, ns in typerefs]
    EXPR = class_sig(T_EXPR)
    PARAM = class_sig(T_PARAM)
    TYPE = class_sig(T_TYPE)
    BINDER = class_sig(T_CALLSITEBINDER)
    ARGINFO = class_sig(T_ARGINFO)
    FLAGS = class_sig(T_CSHARPFLAGS)
    ETYPE = class_sig(T_EXPRTYPE)
    AFLAGS = class_sig(T_ARGINFOFLAGS)
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_void_vars = b.bidx(method_sig(
        False, VOID, [szarray(PARAM)]))
    sig_void_binder = b.bidx(method_sig(
        False, VOID, [BINDER]))
    sig_void_string = b.bidx(method_sig(
        False, VOID, [STRING]))

    def ienum(elem):
        return (bytes([0x15]) + class_sig(T_IENUM)
                + bytes([1]) + elem)

    def mref(parent_rid, name, sig):
        return struct.pack("<HHH", (parent_rid << 3) | 1,
                           b.sidx(name), sig)

    def msig(ret, params, has_this=False):
        return b.bidx(method_sig(has_this, ret, params))

    b.rows[10] = [
        mref(T_EXPR, "Parameter", msig(PARAM, [TYPE, STRING])),
        mref(T_EXPR, "Variable", msig(PARAM, [TYPE, STRING])),
        mref(T_EXPR, "Constant", msig(EXPR, [OBJECT, TYPE])),
        mref(T_EXPR, "Assign", msig(EXPR, [EXPR, EXPR])),
        mref(T_EXPR, "Lambda",
             msig(class_sig(T_LAMBDA), [EXPR, szarray(PARAM)])),
        mref(T_TYPE, "GetTypeFromHandle",
             msig(TYPE, [class_sig(T_TYPE)])),
        mref(T_EXPR, "Block",
             msig(EXPR, [szarray(PARAM), szarray(EXPR)])),
        mref(T_EXPR, "RuntimeVariables",
             msig(EXPR, [szarray(PARAM)])),
        mref(T_EXPR, "RuntimeVariables",
             msig(EXPR, [ienum(PARAM)])),
        mref(T_EXPR, "Dynamic",
             msig(EXPR, [BINDER, TYPE, szarray(EXPR)])),
        mref(T_EXPR, "MakeDynamic",
             msig(EXPR, [TYPE, BINDER, szarray(EXPR)])),
        mref(T_BINDER, "GetMember",
             msig(BINDER, [FLAGS, STRING, TYPE,
                           ienum(ARGINFO)])),
        mref(T_BINDER, "SetMember",
             msig(BINDER, [FLAGS, STRING, TYPE,
                           ienum(ARGINFO)])),
        mref(T_BINDER, "InvokeMember",
             msig(BINDER, [FLAGS, STRING, ienum(TYPE), TYPE,
                           ienum(ARGINFO)])),
        mref(T_BINDER, "Invoke",
             msig(BINDER, [FLAGS, TYPE, ienum(ARGINFO)])),
        mref(T_BINDER, "GetIndex",
             msig(BINDER, [FLAGS, TYPE, ienum(ARGINFO)])),
        mref(T_BINDER, "SetIndex",
             msig(BINDER, [FLAGS, TYPE, ienum(ARGINFO)])),
        mref(T_BINDER, "BinaryOperation",
             msig(BINDER, [FLAGS, ETYPE, TYPE,
                           ienum(ARGINFO)])),
        mref(T_BINDER, "UnaryOperation",
             msig(BINDER, [FLAGS, ETYPE, TYPE,
                           ienum(ARGINFO)])),
        mref(T_BINDER, "Convert",
             msig(BINDER, [FLAGS, TYPE, TYPE])),
        mref(T_BINDER, "IsEvent",
             msig(BINDER, [FLAGS, STRING, TYPE])),
        mref(T_ARGINFO, "Create",
             msig(ARGINFO, [AFLAGS, STRING])),
        mref(T_IRUNTIMEVARS, "get_Item",
             msig(OBJECT, [I4], has_this=True)),
        mref(T_EXPR, "Increment", msig(EXPR, [EXPR])),
    ]

    def call(mr):
        return tok_op(0x28, 0x0A000000 | mr)

    def callvirt(mr):
        return tok_op(0x6F, 0x0A000000 | mr)

    def typeof(rid):
        return (tok_op(0xD0, 0x01000000 | rid)
                + call(MR_GETTYPE))

    def raw_int(v):
        if 0 <= v <= 8:
            return bytes([0x16 + v])
        return bytes([0x1F, v & 0xFF])

    def param_like(mr, rid, name):
        return (typeof(rid) + tok_op(0x72, b.usidx(name))
                + call(mr))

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

    def arginfo(flags, name):
        name_code = (tok_op(0x72, b.usidx(name)) if name
                     else bytes([0x14]))
        return raw_int(flags) + name_code \
            + call(MR_ARGINFO_CREATE)

    def arginfos(specs):
        return array_of(
            T_ARGINFO, [arginfo(f, n) for f, n in specs])

    def binder_member(mr, name, specs, flags=0):
        return (raw_int(flags) + tok_op(0x72, b.usidx(name))
                + typeof(T_OBJECT) + arginfos(specs)
                + call(mr))

    def binder_plain(mr, specs, flags=0):
        return (raw_int(flags) + typeof(T_OBJECT)
                + arginfos(specs) + call(mr))

    def dynamic(binder_code, return_rid, arg_codes):
        return (binder_code + typeof(return_rid)
                + array_of(T_EXPR, arg_codes)
                + call(MR_DYNAMIC))

    def setup_d():
        # loc0 = Parameter(object, "d")；loc1 = [d]
        return (param_like(MR_PARAMETER, T_OBJECT, "d")
                + stloc(0)
                + array_of(T_PARAM, [ldloc(0)]) + stloc(1))

    def lambda_d(body):
        return body + ldloc(1) + call(MR_LAMBDA) \
            + bytes([0x26, 0x2A])

    def dyn_getmember(member="Foo", specs=((0, None),)):
        return dynamic(
            binder_member(MR_BINDER_GETMEMBER, member,
                          list(specs)),
            T_OBJECT, [ldloc(0)])

    methods = []  # (name, sig, code, [param names])

    # 1: Block([x,y], Assign, RuntimeVariables([x,y]))
    m = bytearray()
    m += param_like(MR_VARIABLE, T_INT32, "x") + stloc(0)
    m += param_like(MR_VARIABLE, T_STRING, "y") + stloc(1)
    block = (array_of(T_PARAM, [ldloc(0), ldloc(1)])
             + array_of(T_EXPR, [
                 ldloc(0) + const_int(1) + call(MR_ASSIGN),
                 array_of(T_PARAM, [ldloc(0), ldloc(1)])
                 + call(MR_RUNTIMEVARS)])
             + call(MR_BLOCK))
    m += block + array_of(T_PARAM, []) + call(MR_LAMBDA)
    m += bytes([0x26, 0x2A])
    methods.append(("BuildRuntimeVariables", sig_void,
                    bytes(m), []))

    # 2: RuntimeVariables(IEnumerable) + Parameter 變數
    m = bytearray()
    m += param_like(MR_PARAMETER, T_INT32, "x") + stloc(0)
    m += array_of(T_PARAM, [ldloc(0)]) + stloc(1)
    m += (array_of(T_PARAM, [ldloc(0)])
          + call(MR_RUNTIMEVARS_IENUM))
    m += ldloc(1) + call(MR_LAMBDA) + bytes([0x26, 0x2A])
    methods.append(("BuildRuntimeVariablesIEnumerable",
                    sig_void, bytes(m), []))

    # 3: RuntimeVariables 變數以參數傳入 -> partial
    m = (bytes([0x02]) + call(MR_RUNTIMEVARS)
         + array_of(T_PARAM, []) + call(MR_LAMBDA)
         + bytes([0x26, 0x2A]))
    methods.append(("BuildRuntimeVariablesUnknown",
                    sig_void_vars, m, ["vars"]))

    # 4: RuntimeVariables 空清單
    m = (array_of(T_PARAM, []) + call(MR_RUNTIMEVARS)
         + array_of(T_PARAM, []) + call(MR_LAMBDA)
         + bytes([0x26, 0x2A]))
    methods.append(("BuildRuntimeVariablesEmpty", sig_void,
                    m, []))

    # 5: Dynamic GetMember
    m = setup_d() + lambda_d(dyn_getmember())
    methods.append(("BuildDynamicGetMember", sig_void, m, []))

    # 6: Dynamic InvokeMember（型別引數 + 具名 ref 參數）
    m = bytearray()
    m += param_like(MR_PARAMETER, T_OBJECT, "d") + stloc(0)
    m += param_like(MR_PARAMETER, T_INT32, "n") + stloc(1)
    m += array_of(T_PARAM, [ldloc(0), ldloc(1)]) + stloc(2)
    binder = (raw_int(0) + tok_op(0x72, b.usidx("Bar"))
              + array_of(T_TYPE, [typeof(T_INT32)])
              + typeof(T_OBJECT)
              + arginfos([(0, None), (12, "count"),
                          (0, None)])
              + call(MR_BINDER_INVOKEMEMBER))
    body = dynamic(binder, T_OBJECT,
                   [ldloc(0), ldloc(1), const_int(3)])
    m += body + ldloc(2) + call(MR_LAMBDA) \
        + bytes([0x26, 0x2A])
    methods.append(("BuildDynamicInvokeMember", sig_void,
                    bytes(m), []))

    # 7: Dynamic SetMember + SetIndex（Block 包覆）
    set_member = dynamic(
        binder_member(MR_BINDER_SETMEMBER, "Foo",
                      [(0, None), (0, None)]),
        T_VOID, [ldloc(0), const_int(1)])
    set_index = dynamic(
        binder_plain(MR_BINDER_SETINDEX,
                     [(0, None), (0, None), (0, None)]),
        T_VOID, [ldloc(0), const_int(0), const_int(2)])
    block = (array_of(T_PARAM, [])
             + array_of(T_EXPR, [set_member, set_index])
             + call(MR_BLOCK))
    m = setup_d() + lambda_d(block)
    methods.append(("BuildDynamicSet", sig_void, m, []))

    # 8: Dynamic BinaryOperation(And+Logical)/Unary/Convert
    binary = dynamic(
        raw_int(8) + raw_int(2) + typeof(T_OBJECT)
        + arginfos([(0, None), (0, None)])
        + call(MR_BINDER_BINARY),
        T_BOOLEAN, [dyn_getmember("Foo"),
                    dyn_getmember("Bar")])
    unary = dynamic(
        raw_int(0) + raw_int(34) + typeof(T_OBJECT)
        + arginfos([(0, None)]) + call(MR_BINDER_UNARY),
        T_BOOLEAN, [dyn_getmember("Foo")])
    convert = dynamic(
        raw_int(16) + typeof(T_INT32) + typeof(T_OBJECT)
        + call(MR_BINDER_CONVERT),
        T_INT32, [dyn_getmember("Foo")])
    block = (array_of(T_PARAM, [])
             + array_of(T_EXPR, [binary, unary, convert])
             + call(MR_BLOCK))
    m = setup_d() + lambda_d(block)
    methods.append(("BuildDynamicBinaryUnaryConvert",
                    sig_void, m, []))

    # 9: Dynamic Invoke + GetIndex
    invoke = dynamic(
        binder_plain(MR_BINDER_INVOKE,
                     [(0, None), (0, None)]),
        T_OBJECT, [ldloc(0), const_int(1)])
    get_index = dynamic(
        binder_plain(MR_BINDER_GETINDEX,
                     [(0, None), (0, None)]),
        T_OBJECT, [ldloc(0), const_int(0)])
    block = (array_of(T_PARAM, [])
             + array_of(T_EXPR, [invoke, get_index])
             + call(MR_BLOCK))
    m = setup_d() + lambda_d(block)
    methods.append(("BuildDynamicInvokeGetIndex", sig_void,
                    m, []))

    # 10: MakeDynamic(typeof(Func`1), GetMember, [d])
    m = setup_d() + lambda_d(
        typeof(T_FUNC1)
        + binder_member(MR_BINDER_GETMEMBER, "Baz",
                        [(0, None)])
        + array_of(T_EXPR, [ldloc(0)])
        + call(MR_MAKEDYNAMIC))
    methods.append(("BuildMakeDynamic", sig_void, m, []))

    # 11: Dynamic binder 以參數傳入 -> partial
    m = setup_d() + lambda_d(dynamic(
        bytes([0x02]), T_OBJECT, [ldloc(0)]))
    methods.append(("BuildDynamicUnknownBinder",
                    sig_void_binder, m, ["binder"]))

    # 12: Binder.GetMember 成員名以參數傳入 -> partial
    binder = (raw_int(0) + bytes([0x02]) + typeof(T_OBJECT)
              + arginfos([(0, None)])
              + call(MR_BINDER_GETMEMBER))
    m = setup_d() + lambda_d(
        dynamic(binder, T_OBJECT, [ldloc(0)]))
    methods.append(("BuildDynamicUnknownName",
                    sig_void_string, m, ["name"]))

    # 13: Dynamic IsEvent（無 C# 對應形式，partial 明標）
    binder = (raw_int(0) + tok_op(0x72, b.usidx("Changed"))
              + typeof(T_OBJECT) + call(MR_BINDER_ISEVENT))
    m = setup_d() + lambda_d(
        dynamic(binder, T_BOOLEAN, [ldloc(0)]))
    methods.append(("BuildDynamicIsEvent", sig_void, m, []))

    # 14: IRuntimeVariables 索引器（以 Constant 包覆呈現
    #     合成 fixture，驗證 get_Item -> [0] 還原）
    m = bytearray()
    m += param_like(MR_VARIABLE, T_INT32, "x") + stloc(0)
    m += (array_of(T_PARAM, [ldloc(0)])
          + call(MR_RUNTIMEVARS) + stloc(1))
    m += (ldloc(1) + raw_int(0) + callvirt(MR_GET_ITEM)
          + typeof(T_OBJECT) + call(MR_CONSTANT))
    m += array_of(T_PARAM, []) + call(MR_LAMBDA)
    m += bytes([0x26, 0x2A])
    methods.append(("BuildRuntimeVariablesIndex", sig_void,
                    bytes(m), []))

    # 15: Increment 仍未處理（計 unhandled）
    m = (const_int(1) + call(MR_INCREMENT)
         + array_of(T_PARAM, []) + call(MR_LAMBDA)
         + bytes([0x26, 0x2A]))
    methods.append(("BuildUnhandled", sig_void, m, []))

    # 16: Dynamic 參數資訊數量不符 -> partial
    m = setup_d() + lambda_d(
        dyn_getmember("Foo", specs=()))
    methods.append(("BuildDynamicArgInfoMismatch", sig_void,
                    m, []))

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


class TestRuntimeVariablesDynamicSynthetic(
        unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = M.analyze_dotnet_exprtree(make_fixture())
        cls.by_method = {e["in_method"]: e
                         for e in cls.result["lambdas"]}

    def lam(self, name):
        self.assertIn(name, self.by_method)
        return self.by_method[name]

    def test_runtime_variables_block(self):
        e = self.lam("BuildRuntimeVariables")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "{ int x; string y; x = 1; "
            "/*runtime variables: int x, string y*/ "
            "new IRuntimeVariables { x, y } }", e["lambda"])

    def test_runtime_variables_forms(self):
        e = self.lam("BuildRuntimeVariablesIEnumerable")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "x => /*runtime variables: int x*/ "
            "new IRuntimeVariables { x }", e["lambda"])
        e = self.lam("BuildRuntimeVariablesEmpty")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("/*runtime variables: (none)*/",
                      e["lambda"])
        e = self.lam("BuildRuntimeVariablesUnknown")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*var:vars*/", e["lambda"])
        e = self.lam("BuildRuntimeVariablesIndex")
        self.assertIn(
            "new IRuntimeVariables { x }[0]", e["lambda"])

    def test_dynamic_member_forms(self):
        e = self.lam("BuildDynamicGetMember")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("d => ((dynamic)d).Foo", e["lambda"])
        e = self.lam("BuildDynamicInvokeMember")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "((dynamic)d).Bar<int>(count: ref n, 3)",
            e["lambda"])
        e = self.lam("BuildDynamicSet")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("((dynamic)d).Foo = 1", e["lambda"])
        self.assertIn("((dynamic)d)[0] = 2", e["lambda"])
        e = self.lam("BuildDynamicInvokeGetIndex")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("((dynamic)d)(1)", e["lambda"])
        self.assertIn("((dynamic)d)[0]", e["lambda"])

    def test_dynamic_binary_unary_convert(self):
        e = self.lam("BuildDynamicBinaryUnaryConvert")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn(
            "/*dynamic type: bool*/ "
            "((dynamic)d).Foo && ((dynamic)d).Bar",
            e["lambda"])
        self.assertIn("!((dynamic)d).Foo", e["lambda"])
        self.assertIn(
            "/*dynamic type: int*/ (int)((dynamic)d).Foo",
            e["lambda"])

    def test_makedynamic_and_partial_forms(self):
        e = self.lam("BuildMakeDynamic")
        self.assertTrue(e["recovered"], e["lambda"])
        self.assertIn("/*dynamic delegate: Func*/",
                      e["lambda"])
        self.assertIn("((dynamic)d).Baz", e["lambda"])
        e = self.lam("BuildDynamicUnknownBinder")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*dynamic binder: binder*/ (d)",
                      e["lambda"])
        e = self.lam("BuildDynamicUnknownName")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*dynamic GetMember*/ (d)",
                      e["lambda"])
        e = self.lam("BuildDynamicIsEvent")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("/*dynamic IsEvent: Changed*/ d",
                      e["lambda"])
        e = self.lam("BuildDynamicArgInfoMismatch")
        self.assertFalse(e["recovered"], e["lambda"])
        self.assertIn("((dynamic)d).Foo", e["lambda"])

    def test_stats_counts(self):
        s = self.result["stats"]
        # RuntimeVariables 5 處（Block/IEnumerable/未知/
        # 空清單/索引器），完整 4，變數參照 2+1+1+0+1
        self.assertEqual(s["runtime_variables_sites"], 5)
        self.assertEqual(s["runtime_variables_recovered"], 4)
        self.assertEqual(s["runtime_variable_refs"], 5)
        # Variable 3 處（x、y、索引器 x）
        self.assertEqual(s["variable_sites"], 3)
        # Dynamic 18 處（含 MakeDynamic 1、方法 8 內嵌
        # GetMember 4 處），完整 14
        self.assertEqual(s["dynamic_sites"], 18)
        self.assertEqual(s["dynamic_recovered"], 14)
        self.assertEqual(s["factory_by_name"].get("Dynamic"),
                         17)
        self.assertEqual(
            s["factory_by_name"].get("MakeDynamic"), 1)
        self.assertEqual(
            s["factory_by_name"].get("RuntimeVariables"), 5)
        # Binder 17 處（未知 binder 1 處無 Binder 呼叫），
        # 完整 16（未知成員名 1 處 partial）
        self.assertEqual(s["binder_sites"], 17)
        self.assertEqual(s["binder_recovered"], 16)
        self.assertEqual(s["arg_info_sites"], 22)
        # 第三十一輪 E 更新：Increment 已還原（expression
        # tree 工廠全表，round31_e_diag），unhandled 1->0
        self.assertEqual(s["unhandled_factory_calls"], 0)
        self.assertEqual(s["lambda_sites"], 16)
        # Increment lambda 由 partial 轉完整：9/7 -> 10/6
        self.assertEqual(s["lambdas_recovered"], 10)
        self.assertEqual(s["lambdas_partial"], 6)


class TestRealSamples(unittest.TestCase):
    """真樣本量化：RuntimeVariables/Dynamic 工廠呼叫
    還原數/總數。沿用 round27/28 的 5 支真樣本
    （只靜態分析）。"""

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

    def test_real_samples_counts(self):
        total = {"runtime_variables": 0, "dynamic": 0,
                 "binder": 0}
        for name, path in self.SAMPLE_LIST:
            if not path.exists():
                self.skipTest(f"樣本不存在: {path}")
            r = M.analyze_dotnet_exprtree(path.read_bytes())
            s = r["stats"]
            total["runtime_variables"] += \
                s["runtime_variables_sites"]
            total["dynamic"] += s["dynamic_sites"]
            total["binder"] += s["binder_sites"]
            # 還原數不得超過總數（誠實分級不變量）
            self.assertLessEqual(
                s["runtime_variables_recovered"],
                s["runtime_variables_sites"], name)
            self.assertLessEqual(s["dynamic_recovered"],
                                 s["dynamic_sites"], name)
            self.assertLessEqual(s["binder_recovered"],
                                 s["binder_sites"], name)
            if "Newtonsoft netstandard" in name:
                # round27/28 基線不變：工廠 72、未處理 0、
                # Lambda 形式 7/7、完整 0/7；既有
                # Expression.Variable 1 處
                self.assertEqual(s["factory_calls"], 72)
                self.assertEqual(
                    s["unhandled_factory_calls"], 0)
                self.assertEqual(s["lambda_sites"], 7)
                self.assertEqual(s["lambdas_recovered"], 0)
                self.assertEqual(s["lambdas_partial"], 7)
                self.assertEqual(s["variable_sites"], 1)
        # 5 支真樣本皆無 RuntimeVariables/Dynamic/Binder
        # 呼叫（分母為 0，不宣稱還原率；見 diag）
        self.assertEqual(total, {"runtime_variables": 0,
                                 "dynamic": 0, "binder": 0})


class TestCLI(unittest.TestCase):
    def test_cli_exprtree_runtime_dynamic(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = Path(td) / "Synthetic29.dll"
            fixture.write_bytes(make_fixture())
            out = subprocess.run(
                [sys.executable, str(TOOL), str(fixture),
                 "--dotnet-exprtree"],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("RuntimeVariables 5（完整 4",
                          out.stdout)
            self.assertIn("Dynamic 18（完整 14）", out.stdout)
            self.assertIn("Binder 17（完整 16）", out.stdout)
            self.assertIn("((dynamic)d).Foo", out.stdout)
            out = subprocess.run(
                [sys.executable, str(TOOL), str(fixture),
                 "--dotnet-exprtree-json", "-"],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(out.returncode, 0, out.stderr)
            data = json.loads(out.stdout)
            self.assertEqual(
                data["stats"]["runtime_variables_sites"], 5)
            self.assertEqual(data["stats"]["dynamic_sites"],
                             18)
            self.assertEqual(data["stats"]["binder_sites"],
                             17)


if __name__ == "__main__":
    unittest.main(verbosity=2)

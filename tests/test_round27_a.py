#!/usr/bin/env python3
# 第二十七輪 A 線：expression tree 還原、BAML PropertyCustom
# 解碼、靜態資源鍵（AttributeInfo 成員表 + 系統資源表）。
# 合成 fixture 覆蓋 Parameter/Constant/Add/Multiply/Call/
# Property/Field(變數成員 partial)/New/Condition/Equal/
# MakeBinary/Lambda<T>/Compile，及 BAML 各 serializer 與
# x:Static 正/負 id。真樣本：Newtonsoft netstandard2.0
# expression tree、MahApps WPF（來源與雜湊見
# round25_a_diag.md）。只靜態分析，不執行樣本。
# 執行：python3 reports/round27_a_work/test_round27_a.py
# 整合後放入 tests/，以 VB6_TOOL=work/vb6_tool.py 執行；
# 樣本路徑以專案根推導（tests/ 與 reports/round27_a_work/
# 兩種位置皆可）。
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
ROOT = HERE.parent.parent if HERE.name == "round27_a_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round27_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round27_a_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round23_b_work" / "samples"
R25_SAMPLES = ROOT / "reports" / "round25_a_work" / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r27a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r27a"] = mod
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
T_OBJECT, T_STRING, T_INT32, T_TYPE = 1, 2, 3, 4
T_EXPR, T_PARAM, T_LAMBDA = 5, 6, 7
T_METHODINFO, T_FIELDINFO = 8, 9
T_CTORINFO, T_RTHANDLE, T_DELEGATE = 11, 13, 14
T_FUNC2, T_PERSON = 15, 16
# MemberRef rid
MR_PARAMETER, MR_CONSTANT, MR_ADD, MR_MULTIPLY = 1, 2, 3, 4
MR_CALL, MR_FIELD, MR_LAMBDA, MR_GETTYPE = 5, 6, 7, 8
MR_CONTAINS, MR_COMPILE, MR_PROPERTY = 9, 10, 11
MR_GET_NAME, MR_PERSON_CTOR, MR_NEW = 12, 13, 14
MR_CONDITION, MR_EQUAL, MR_MAKEBINARY = 15, 16, 17
MR_LAMBDA_GENERIC = 18


def make_fixture():
    b = Builder("Synthetic27")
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
        ("FieldInfo", "System.Reflection"),
        ("PropertyInfo", "System.Reflection"),
        ("ConstructorInfo", "System.Reflection"),
        ("MemberInfo", "System.Reflection"),
        ("RuntimeTypeHandle", "System"),
        ("Delegate", "System"),
        ("Func`2", "System"),
        ("Person", "MyApp"),
    ]
    b.rows[1] = [struct.pack("<HHH", scope, b.sidx(n), b.sidx(ns))
                 for n, ns in typerefs]
    EXPR = class_sig(T_EXPR)
    PARAM = class_sig(T_PARAM)
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_void_fieldinfo = b.bidx(method_sig(
        False, VOID, [class_sig(T_FIELDINFO)]))

    def mref(parent_rid, name, sig):
        return struct.pack("<HHH", (parent_rid << 3) | 1,
                           b.sidx(name), sig)

    b.rows[10] = [
        mref(T_EXPR, "Parameter", b.bidx(method_sig(
            False, PARAM, [class_sig(T_TYPE), STRING]))),
        mref(T_EXPR, "Constant", b.bidx(method_sig(
            False, EXPR, [OBJECT, class_sig(T_TYPE)]))),
        mref(T_EXPR, "Add", b.bidx(method_sig(
            False, EXPR, [EXPR, EXPR]))),
        mref(T_EXPR, "Multiply", b.bidx(method_sig(
            False, EXPR, [EXPR, EXPR]))),
        mref(T_EXPR, "Call", b.bidx(method_sig(
            False, EXPR, [EXPR, class_sig(T_METHODINFO),
                          szarray(EXPR)]))),
        mref(T_EXPR, "Field", b.bidx(method_sig(
            False, EXPR, [EXPR, class_sig(T_FIELDINFO)]))),
        mref(T_EXPR, "Lambda", b.bidx(method_sig(
            False, class_sig(T_LAMBDA),
            [EXPR, szarray(PARAM)]))),
        mref(T_TYPE, "GetTypeFromHandle", b.bidx(method_sig(
            False, class_sig(T_TYPE),
            [class_sig(T_RTHANDLE)]))),
        mref(T_STRING, "Contains", b.bidx(method_sig(
            True, BOOL, [STRING]))),
        mref(T_LAMBDA, "Compile", b.bidx(method_sig(
            True, class_sig(T_DELEGATE), []))),
        mref(T_EXPR, "Property", b.bidx(method_sig(
            False, EXPR, [EXPR, class_sig(T_METHODINFO)]))),
        mref(T_PERSON, "get_Name", b.bidx(method_sig(
            True, STRING, []))),
        mref(T_PERSON, ".ctor", b.bidx(method_sig(
            True, VOID, []))),
        mref(T_EXPR, "New", b.bidx(method_sig(
            False, EXPR, [class_sig(T_CTORINFO)]))),
        mref(T_EXPR, "Condition", b.bidx(method_sig(
            False, EXPR, [EXPR, EXPR, EXPR]))),
        mref(T_EXPR, "Equal", b.bidx(method_sig(
            False, EXPR, [EXPR, EXPR]))),
        mref(T_EXPR, "MakeBinary", b.bidx(method_sig(
            False, EXPR, [I4, EXPR, EXPR]))),
        mref(T_EXPR, "Lambda", b.bidx(method_sig(
            False, class_sig(T_LAMBDA),
            [EXPR, szarray(PARAM)], generic=1))),
    ]
    # MethodSpec 1: Lambda<Func<int, int>>
    func_int_int = (bytes([0x15]) + class_sig(T_FUNC2)
                    + bytes([2]) + I4 + I4)
    b.rows[43] = [struct.pack(
        "<HH", (MR_LAMBDA_GENERIC << 1) | 1,
        b.bidx(bytes([0x0A, 1]) + func_int_int))]

    def typeof(typeref_rid):
        return (tok_op(0xD0, 0x01000000 | typeref_rid)
                + tok_op(0x28, 0x0A000000 | MR_GETTYPE))

    def parameter(typeref_rid, name):
        return (typeof(typeref_rid)
                + tok_op(0x72, b.usidx(name))
                + tok_op(0x28, 0x0A000000 | MR_PARAMETER))

    def const_int(value):
        return (bytes([0x16 + value])  # ldc.i4.<value>（0..2）
                + tok_op(0x8C, 0x01000000 | T_INT32)  # box
                + typeof(T_INT32)
                + tok_op(0x28, 0x0A000000 | MR_CONSTANT))

    def param_array():
        return (bytes([0x17])  # ldc.i4.1
                + tok_op(0x8D, 0x01000000 | T_PARAM)  # newarr
                + bytes([0x25, 0x16, 0x06, 0xA2]))  # dup/0/ldloc0/stelem

    # 1: x => x * 2 + 1，Compile
    m1 = bytearray()
    m1 += parameter(T_INT32, "x") + bytes([0x0A])  # stloc.0
    m1 += param_array() + bytes([0x0B])            # stloc.1
    m1 += bytes([0x06]) + const_int(2)
    m1 += tok_op(0x28, 0x0A000000 | MR_MULTIPLY)
    m1 += const_int(1)
    m1 += tok_op(0x28, 0x0A000000 | MR_ADD)
    m1 += bytes([0x07])
    m1 += tok_op(0x28, 0x0A000000 | MR_LAMBDA)
    m1 += tok_op(0x6F, 0x0A000000 | MR_COMPILE)
    m1 += bytes([0x26, 0x2A])
    # 2: s => s.Contains("a")
    m2 = bytearray()
    m2 += parameter(T_STRING, "s") + bytes([0x0A])
    m2 += param_array() + bytes([0x0B])
    m2 += bytes([0x06])
    m2 += tok_op(0xD0, 0x0A000000 | MR_CONTAINS)  # ldtoken
    m2 += bytes([0x17]) + tok_op(0x8D, 0x01000000 | T_EXPR)
    m2 += bytes([0x25, 0x16])
    m2 += tok_op(0x72, b.usidx("a")) + typeof(T_STRING)
    m2 += tok_op(0x28, 0x0A000000 | MR_CONSTANT)
    m2 += bytes([0xA2])
    m2 += tok_op(0x28, 0x0A000000 | MR_CALL)
    m2 += bytes([0x07])
    m2 += tok_op(0x28, 0x0A000000 | MR_LAMBDA)
    m2 += bytes([0x26, 0x2A])
    # 3: o => o./*member:fieldInfo*/（partial）
    m3 = bytearray()
    m3 += parameter(T_OBJECT, "o") + bytes([0x0A])
    m3 += param_array() + bytes([0x0B])
    m3 += bytes([0x06, 0x02])  # ldloc.0, ldarg.0
    m3 += tok_op(0x28, 0x0A000000 | MR_FIELD)
    m3 += bytes([0x07])
    m3 += tok_op(0x28, 0x0A000000 | MR_LAMBDA)
    m3 += bytes([0x26, 0x2A])
    # 4: n => n + 1（MakeBinary + Lambda<Func<int,int>>）
    m4 = bytearray()
    m4 += parameter(T_INT32, "n") + bytes([0x0A])
    m4 += param_array() + bytes([0x0B])
    m4 += bytes([0x16, 0x06]) + const_int(1)  # Add=0
    m4 += tok_op(0x28, 0x0A000000 | MR_MAKEBINARY)
    m4 += bytes([0x07])
    m4 += tok_op(0x28, 0x2B000001)  # MethodSpec Lambda<T>
    m4 += bytes([0x26, 0x2A])
    # 5: person => person.Name
    m5 = bytearray()
    m5 += parameter(T_PERSON, "person") + bytes([0x0A])
    m5 += param_array() + bytes([0x0B])
    m5 += bytes([0x06])
    m5 += tok_op(0xD0, 0x0A000000 | MR_GET_NAME)
    m5 += tok_op(0x28, 0x0A000000 | MR_PROPERTY)
    m5 += bytes([0x07])
    m5 += tok_op(0x28, 0x0A000000 | MR_LAMBDA)
    m5 += bytes([0x26, 0x2A])
    # 6: () => new Person()
    m6 = bytearray()
    m6 += tok_op(0xD0, 0x0A000000 | MR_PERSON_CTOR)
    m6 += tok_op(0x28, 0x0A000000 | MR_NEW)
    m6 += bytes([0x16]) + tok_op(0x8D, 0x01000000 | T_PARAM)
    m6 += tok_op(0x28, 0x0A000000 | MR_LAMBDA)
    m6 += bytes([0x26, 0x2A])
    # 7: x => x == 0 ? 1 : 2
    m7 = bytearray()
    m7 += parameter(T_INT32, "x") + bytes([0x0A])
    m7 += param_array() + bytes([0x0B])
    m7 += bytes([0x06]) + const_int(0)
    m7 += tok_op(0x28, 0x0A000000 | MR_EQUAL)
    m7 += const_int(1) + const_int(2)
    m7 += tok_op(0x28, 0x0A000000 | MR_CONDITION)
    m7 += bytes([0x07])
    m7 += tok_op(0x28, 0x0A000000 | MR_LAMBDA)
    m7 += bytes([0x26, 0x2A])

    methods = [
        ("BuildAdd", sig_void, bytes(m1)),
        ("BuildContains", sig_void, bytes(m2)),
        ("BuildPartial", sig_void_fieldinfo, bytes(m3)),
        ("BuildGeneric", sig_void, bytes(m4)),
        ("BuildProperty", sig_void, bytes(m5)),
        ("BuildNew", sig_void, bytes(m6)),
        ("BuildCondition", sig_void, bytes(m7)),
    ]
    il_section = bytearray()
    method_rvas = []
    for _name, _sig, code in methods:
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x3000 + len(il_section))
        il_section.extend(fat(code))
    extends_object = (1 << 2) | 1
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("Program"),
                    b.sidx("MyApp"), extends_object, 1, 1),
    ]
    b.rows[8] = [struct.pack("<HHH", 0, 1, b.sidx("fieldInfo"))]
    param_lists = [1, 1, 1, 2, 2, 2, 2]
    b.rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, 0x96,
                    b.sidx(name), sig, param_lists[i])
        for i, (name, sig, _code) in enumerate(methods)]
    return b.build(bytes(il_section))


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
    size = len(payload) + len(_7bit(len(payload) + 1))
    return bytes([rec_type]) + _7bit(size) + payload


def _ser_id(name):
    return M._R26A_BAML_KNOWN_TYPES.index(name) + 1


def make_baml_bytes():
    out = bytearray()
    out += struct.pack("<i", 12)
    out += "MSBAML".encode("utf-16-le")
    for _ in range(3):
        out += struct.pack("<HH", 0, 96)
    out += bytes([1, 0]) + struct.pack("<i", -1) + bytes([0])
    # TypeInfo 0 = MyApp.MyControl；StringInfo 0 = BrandBrush
    out += _baml_var(29, struct.pack("<hh", 0, 0)
                     + _bw_str("MyApp.MyControl"))
    out += _baml_var(32, struct.pack("<h", 0)
                     + _bw_str("BrandBrush"))
    # AttributeInfo 0: MyControl.DefaultBrush（靜態成員）
    # AttributeInfo 1: Setter.Property（owner known -556）
    out += _baml_var(31, struct.pack("<hhB", 0, 0, 0)
                     + _bw_str("DefaultBrush"))
    out += _baml_var(31, struct.pack("<hhB", 1, -556, 0)
                     + _bw_str("Property"))
    # Grid（known -254）
    out += bytes([3]) + struct.pack("<hB", -254, 0)
    # Background={DynamicResource {x:Static
    #   SystemColors.ControlTextBrushKey}}（vid -10）
    out += bytes([35]) + struct.pack(
        "<hhh", -4, 189 | 0x2000, -10)
    # Width={DynamicResource {x:Static
    #   SystemParameters.HorizontalScrollBarButtonWidthKey}}
    out += bytes([35]) + struct.pack(
        "<hhh", -57, 189 | 0x2000, -107)
    # BorderBrush={x:Static MyControl.DefaultBrush}
    out += bytes([35]) + struct.pack("<hhh", -5, 602, 0)
    # Foreground={StaticResource BrandBrush}
    out += bytes([35]) + struct.pack("<hhh", -26, 603, 0)
    # Margin={DynamicResource {x:Static
    #   SystemColors.ControlTextBrush}}（資源本身推定）
    out += bytes([35]) + struct.pack(
        "<hhh", -49, 189 | 0x2000, -(232 + 10))
    # Padding 未解系統資源 id -999
    out += bytes([35]) + struct.pack(
        "<hhh", -49, 189 | 0x2000, -999)
    # OptimizedStaticResource 靜態成員 -219
    out += bytes([55, 2]) + struct.pack("<h", -219)
    # Setter + PropertyCustom DependencyPropertyConverter
    out += bytes([3]) + struct.pack("<hB", -556, 0)
    dp = _ser_id("DependencyPropertyConverter")
    out += _baml_var(6, struct.pack("<hh", 1, dp)
                     + struct.pack("<h", -24))
    out += _baml_var(6, struct.pack("<hh", 1, dp | 0x4000)
                     + struct.pack("<h", 0) + _bw_str("MyProp"))
    out += bytes([4])
    # Border + 各 serializer
    out += bytes([3]) + struct.pack("<hB", -50, 0)
    brush = _ser_id("XamlBrushSerializer")
    out += _baml_var(6, struct.pack("<hh", -4, brush)
                     + b"\x01" + struct.pack("<I", 0xFF112233))
    out += _baml_var(6, struct.pack("<hh", -5, brush)
                     + b"\x02" + _bw_str("#80FF0000"))
    out += _baml_var(
        6, struct.pack("<hh", -49,
                       _ser_id("BooleanConverter")) + b"\x01")
    out += _baml_var(
        6, struct.pack("<hh", -49, _ser_id("EnumConverter"))
        + struct.pack("<I", 3))
    out += _baml_var(
        6, struct.pack(
            "<hh", -49,
            _ser_id("XamlInt32CollectionSerializer"))
        + bytes([2]) + struct.pack("<i", 3) + bytes([1, 2, 3]))
    out += _baml_var(
        6, struct.pack(
            "<hh", -49,
            _ser_id("XamlInt32CollectionSerializer"))
        + bytes([1]) + struct.pack("<ii", 3, 5))
    # PointCollection: (0,10) (10.5,-1)
    points = (struct.pack("<I", 2) + b"\x01"
              + b"\x04" + struct.pack("<i", 10000000)
              + b"\x04" + struct.pack("<i", 10500000)
              + b"\x03")
    out += _baml_var(
        6, struct.pack(
            "<hh", -49,
            _ser_id("XamlPointCollectionSerializer")) + points)
    # PathData: M 0,0 L 10,0 L 10,10（F0）
    path = (bytes([0xD0]) + struct.pack("<ii", 0, 0)
            + bytes([0xD1]) + struct.pack("<ii", 10000000, 0)
            + bytes([0xD1])
            + struct.pack("<ii", 10000000, 10000000)
            + bytes([0x09, 0x08]))
    out += _baml_var(
        6, struct.pack("<hh", -49,
                       _ser_id("XamlPathDataSerializer")) + path)
    # 未支援 serializer（AccessText id 1）明標未解碼
    out += _baml_var(6, struct.pack("<hh", -49, 1) + b"\x00")
    out += bytes([4, 4, 2])
    return bytes(out)


class TestExprTreeSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = M.analyze_dotnet_exprtree(make_fixture())
        cls.by_method = {e["in_method"]: e
                         for e in cls.result["lambdas"]}

    def test_lambda_recovered(self):
        stats = self.result["stats"]
        self.assertEqual(stats["lambda_sites"], 7)
        self.assertEqual(stats["lambdas_recovered"], 6)
        self.assertEqual(stats["lambdas_partial"], 1)
        self.assertEqual(stats["unhandled_factory_calls"], 0)
        self.assertEqual(
            self.by_method["BuildAdd"]["lambda"],
            "x => x * 2 + 1")
        self.assertTrue(
            self.by_method["BuildAdd"]["recovered"])
        self.assertEqual(stats["compile_sites"], 1)

    def test_call_property_new_condition(self):
        self.assertEqual(
            self.by_method["BuildContains"]["lambda"],
            's => s.Contains("a")')
        self.assertEqual(
            self.by_method["BuildProperty"]["lambda"],
            "person => person.Name")
        self.assertEqual(
            self.by_method["BuildNew"]["lambda"],
            "() => new Person()")
        self.assertEqual(
            self.by_method["BuildCondition"]["lambda"],
            "x => x == 0 ? 1 : 2")

    def test_generic_lambda_and_makebinary(self):
        entry = self.by_method["BuildGeneric"]
        self.assertEqual(entry["lambda"], "n => n + 1")
        self.assertEqual(entry["delegate_type"],
                         "Func<int, int>")
        self.assertTrue(entry["recovered"])

    def test_partial_variable_member(self):
        entry = self.by_method["BuildPartial"]
        self.assertFalse(entry["recovered"])
        self.assertIn("/*member:fieldInfo*/", entry["lambda"])
        self.assertEqual(
            entry["parameters"],
            [{"name": "o", "type": "object"}])


class TestBamlCustomAndStatic(unittest.TestCase):
    def test_system_resource_table(self):
        self.assertEqual(
            M._r27a_system_resource_name(-10),
            ("SystemColors.ControlTextBrushKey", "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-107),
            ("SystemParameters."
             "HorizontalScrollBarButtonWidthKey", "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-143),
            ("SystemParameters."
             "VerticalScrollBarButtonHeightKey", "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-210),
            ("SystemParameters.ComboBoxPopupAnimationKey",
             "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-215),
            ("SystemParameters.FocusVisualStyleKey", "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-219),
            ("MenuItem.SeparatorStyleKey", "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-224),
            ("ToolBar.ButtonStyleKey", "key"))
        self.assertEqual(
            M._r27a_system_resource_name(-231),
            ("ToolBar.MenuStyleKey", "key"))
        # 標記 id 不還原
        for marker in (-61, -62, -93, -94, -214, -218, -232):
            self.assertIsNone(
                M._r27a_system_resource_name(marker), marker)
        self.assertEqual(
            M._r27a_system_resource_name(-(232 + 10)),
            ("SystemColors.ControlTextBrush", "resource"))
        self.assertEqual(
            len(M._R27A_SYSTEM_RESOURCE_TABLE), 225)

    def test_baml_custom_and_static(self):
        doc = M.parse_baml(make_baml_bytes())
        self.assertTrue(doc["ok"], doc["errors"])
        xaml = "\n".join(doc["xaml_lines"])
        self.assertIn(
            "{DynamicResource {x:Static "
            "SystemColors.ControlTextBrushKey}}", xaml)
        self.assertIn(
            "SystemParameters."
            "HorizontalScrollBarButtonWidthKey", xaml)
        self.assertIn("{x:Static MyControl.DefaultBrush}",
                      xaml)
        self.assertIn("{StaticResource BrandBrush}", xaml)
        self.assertIn("MenuItem.SeparatorStyleKey", xaml)
        self.assertIn("SystemColors.ControlTextBrush "
                      "/*資源本身，推定偏移*/", xaml)
        self.assertIn("Member#-999", xaml)
        self.assertIn('Property="Control.Background '
                      "/*custom serializer "
                      'DependencyPropertyConverter*/"', xaml)
        self.assertIn('Property="MyControl.MyProp ', xaml)
        self.assertIn('Background="#FF112233 ', xaml)
        self.assertIn('BorderBrush="#80FF0000 ', xaml)
        self.assertIn('Margin="True ', xaml)
        self.assertIn("3 /*enum 值，成員名未解*/", xaml)
        self.assertIn('Margin="1 2 3 ', xaml)
        self.assertIn('Margin="5 6 7 ', xaml)
        self.assertIn('Margin="0,10 10.5,-1 ', xaml)
        self.assertIn('Margin="F0 M 0,0 L 10,0 L 10,10 ', xaml)
        self.assertIn("bytes 未解碼", xaml)
        stats = doc["known_name_stats"]
        # fixture 實有 PropertyCustom 11 筆（Setter 2 + Border
        # 9）、靜態成員引用 6 筆（PropertyWithExtension 靜態
        # 5 + OptimizedStaticResource 1）；前版期望 10/7 為
        # 手算錯誤，依紀錄數更正（見 round27_a_diag.md）
        self.assertEqual(stats["custom_total"], 11)
        self.assertEqual(stats["custom_decoded"], 10)
        self.assertEqual(stats["custom_undecoded"], 1)
        self.assertEqual(stats["static_member_refs"], 6)
        self.assertEqual(stats["static_member_resolved"], 5)
        self.assertEqual(stats["static_member_unresolved"], 1)
        self.assertEqual(stats["system_resource_refs"], 5)
        self.assertEqual(stats["system_resource_resolved"], 4)
        self.assertEqual(
            stats["system_resource_resource_block"], 1)


class TestRealSamples(unittest.TestCase):
    def load(self, base, name):
        path = base / name
        if not path.exists():
            self.skipTest(f"樣本不存在 {path}")
        return path.read_bytes()

    def test_newtonsoft_exprtree(self):
        data = self.load(
            SAMPLES, "Newtonsoft.Json.netstandard2.0.dll")
        result = M.analyze_dotnet_exprtree(data)
        stats = result["stats"]
        self.assertEqual(stats["expr_related_calls"], 111)
        self.assertEqual(stats["factory_calls"], 72)
        self.assertEqual(stats["unhandled_factory_calls"], 0)
        self.assertEqual(stats["lambda_sites"], 7)
        # 真樣本 lambda 本體依賴 runtime MethodInfo/
        # PropertyInfo 變數與輔助方法，完整還原 0、partial 7
        #（形式還原 7/7），誠實分級不灌分
        self.assertEqual(stats["lambdas_recovered"], 0)
        self.assertEqual(stats["lambdas_partial"], 7)
        self.assertEqual(stats["compile_sites"], 7)
        texts = [e["lambda"] for e in result["lambdas"]]
        self.assertTrue(any(t.startswith("args =>")
                            for t in texts))
        self.assertTrue(any(t.startswith("(target, args) =>")
                            for t in texts))
        self.assertTrue(any("/*member:fieldInfo*/" in t
                            for t in texts))

    def test_other_samples_no_exprtree(self):
        for base, name in (
                (R25_SAMPLES, "MahApps.Metro.net47.dll"),
                (R25_SAMPLES, "KeePass.exe"),
                (SAMPLES, "Newtonsoft.Json.net20.dll"),
                (SAMPLES, "Serilog.netstandard2.0.dll")):
            result = M.analyze_dotnet_exprtree(
                self.load(base, name))
            self.assertEqual(
                result["stats"]["factory_calls"], 0, name)
            self.assertEqual(
                result["stats"]["lambda_sites"], 0, name)

    def test_mahapps_baml_custom_static(self):
        data = self.load(R25_SAMPLES, "MahApps.Metro.net47.dll")
        stats = M.analyze_dotnet_wpf(data)["stats"]
        self.assertEqual(stats["baml_errors"], 0)
        self.assertEqual(stats["custom_total"], 5391)
        self.assertEqual(stats["custom_decoded"], 5391)
        self.assertEqual(stats["custom_decode_rate"], 1.0)
        self.assertEqual(
            stats["custom_by_serializer"]
            ["DependencyPropertyConverter"],
            {"total": 5187, "decoded": 5187})
        self.assertEqual(
            stats["custom_by_serializer"]
            ["XamlBrushSerializer"],
            {"total": 152, "decoded": 152})
        self.assertEqual(
            stats["custom_by_serializer"]
            ["XamlPathDataSerializer"],
            {"total": 51, "decoded": 51})
        # 57 系統資源鍵 + 213 AttributeInfo 靜態成員
        self.assertEqual(stats["static_member_refs"], 270)
        self.assertEqual(stats["static_member_resolved"], 270)
        self.assertEqual(
            stats["static_member_resolution_rate"], 1.0)
        self.assertEqual(stats["system_resource_refs"], 57)
        self.assertEqual(stats["system_resource_resolved"], 57)
        self.assertEqual(
            stats["extension_static_unresolved"], 0)


class TestCLI(unittest.TestCase):
    def run_cli(self, data, *args):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.dll"
            path.write_bytes(data)
            return subprocess.run(
                [sys.executable, str(TOOL), str(path), *args],
                capture_output=True, text=True, timeout=300)

    def test_cli_exprtree(self):
        proc = self.run_cli(make_fixture(), "--dotnet-exprtree")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("x => x * 2 + 1", proc.stdout)
        self.assertIn("Lambda 建立點 7", proc.stdout)
        proc = self.run_cli(make_fixture(),
                            "--dotnet-exprtree-json", "-")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["stats"]["lambda_sites"], 7)
        proc = self.run_cli(b"MZ not dotnet",
                            "--dotnet-exprtree")
        self.assertEqual(proc.returncode, 1)

    def test_cli_help(self):
        proc = subprocess.run(
            [sys.executable, str(TOOL), "--help"],
            capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--dotnet-exprtree", proc.stdout)
        self.assertIn("expression tree", proc.stdout)


class TestGuiEntryPresent(unittest.TestCase):
    def test_gui_view_wired(self):
        source = TOOL.read_text(encoding="utf-8")
        self.assertIn("expression tree（推定）", source)
        self.assertIn("analyze_dotnet_exprtree(raw)", source)
        self.assertIn("format_dotnet_exprtree_text", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)

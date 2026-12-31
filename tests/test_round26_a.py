#!/usr/bin/env python3
# 第二十六輪 A 線：delegate 型別推論、WPF known type/property
# 名稱表、.NET Analytic 行為分類。
# 合成 fixture 覆蓋 delegate 宣告（含泛型 variance）、ldftn/
# newobj 建立點、快取欄位、lambda 參數型別、簽章使用點分級、
# BAML known 名稱/TemplateBinding/serializer/表外 id、
# Analytic 八分類呼叫點/P/Invoke/TypeRef-only/字串線索。
# 真樣本：MahApps WPF、KeePass、Newtonsoft、Serilog
# （來源與雜湊見 round25_a_diag.md）。只靜態分析，不執行樣本。
# 執行：python3 reports/round26_a_work/test_round26_a.py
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
ROOT = HERE.parent.parent if HERE.name == "round26_a_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round26_a_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round26_a_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = ROOT / "reports" / "round23_b_work" / "samples"
R25_SAMPLES = ROOT / "reports" / "round25_a_work" / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r26a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r26a"] = mod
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
INTPTR = b"\x18"
VAR0 = b"\x13\x00"


def class_sig(typeref_rid):
    return bytes([0x12, (typeref_rid << 2) | 1])


def typedef_sig(typedef_rid):
    return bytes([0x12, (typedef_rid << 2) | 0])


def method_sig(has_this, ret, params):
    conv = 0x20 if has_this else 0x00
    return bytes([conv, len(params)]) + ret + b"".join(params)


def tok_op(opcode, token):
    return bytes([opcode]) + struct.pack("<I", token)


def make_fixture():
    b = Builder("Synthetic26")
    b.rows[35] = [struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                              b.sidx("mscorlib"), 0, 0)]
    scope = (1 << 2) | 2
    typerefs = [
        ("Object", "System"), ("MulticastDelegate", "System"),
        ("EventHandler", "System"), ("Action`1", "System"),
        ("Func`2", "System"), ("File", "System.IO"),
        ("Registry", "Microsoft.Win32"),
        ("Process", "System.Diagnostics"),
        ("Assembly", "System.Reflection"),
        ("SHA256", "System.Security.Cryptography"),
        ("Environment", "System"), ("WebClient", "System.Net"),
        ("TcpListener", "System.Net.Sockets"),
        ("MyEventHandler", "MyApp"),
    ]
    b.rows[1] = [struct.pack("<HHH", scope, b.sidx(n), b.sidx(ns))
                 for n, ns in typerefs]
    # TypeSpec 1: Func<string, bool>
    b.rows[27] = [struct.pack("<H", b.bidx(
        bytes([0x15, 0x12, (5 << 2) | 1, 2]) + STRING + BOOL))]
    sig_void = b.bidx(method_sig(False, VOID, []))
    sig_delegate_ctor = b.bidx(
        method_sig(True, VOID, [OBJECT, INTPTR]))
    sig_invoke = b.bidx(method_sig(True, BOOL, [STRING, I4]))
    sig_helper = b.bidx(method_sig(False, BOOL, [STRING]))
    sig_write = b.bidx(method_sig(False, VOID, [STRING, STRING]))
    sig_reg = b.bidx(method_sig(
        False, VOID, [STRING, STRING, OBJECT]))
    sig_process = b.bidx(method_sig(False, class_sig(8), [STRING]))
    sig_load = b.bidx(method_sig(False, class_sig(9), [STRING]))
    sig_sha = b.bidx(method_sig(False, class_sig(10), []))
    sig_machine = b.bidx(method_sig(False, STRING, []))
    sig_download = b.bidx(method_sig(True, STRING, [STRING]))
    sig_native = b.bidx(method_sig(False, I4, [STRING]))
    sig_register = b.bidx(method_sig(False, VOID, [class_sig(3)]))
    sig_generic_invoke = b.bidx(method_sig(True, VAR0, [VAR0]))

    def mref(parent_coded, name, sig):
        return struct.pack("<HHH", parent_coded,
                           b.sidx(name), sig)
    b.rows[10] = [
        mref((3 << 3) | 0, ".ctor", sig_delegate_ctor),
        mref((1 << 3) | 4, ".ctor", sig_delegate_ctor),
        mref((6 << 3) | 1, "WriteAllText", sig_write),
        mref((7 << 3) | 1, "SetValue", sig_reg),
        mref((8 << 3) | 1, "Start", sig_process),
        mref((9 << 3) | 1, "Load", sig_load),
        mref((10 << 3) | 1, "Create", sig_sha),
        mref((11 << 3) | 1, "get_MachineName", sig_machine),
        mref((12 << 3) | 1, "DownloadString", sig_download),
    ]
    # Fields: 1 Program.handler Action<string>,
    # 2 Program.callback MyEventHandler（推定）,
    # 3 <>c.<>9__0_0 MyHandler
    b.rows[4] = [
        struct.pack("<HHH", 0x01, b.sidx("handler"), b.bidx(
            bytes([0x06, 0x15, 0x12, (4 << 2) | 1, 1]) + STRING)),
        struct.pack("<HHH", 0x01, b.sidx("callback"), b.bidx(
            bytes([0x06]) + class_sig(14))),
        struct.pack("<HHH", 0x16, b.sidx("<>9__0_0"), b.bidx(
            bytes([0x06]) + typedef_sig(3))),
    ]
    # Property / Event 使用點
    b.rows[21] = [struct.pack("<HH", 2, 1)]
    b.rows[23] = [struct.pack(
        "<HHH", 0, b.sidx("Handler"),
        b.bidx(bytes([0x08, 0]) + class_sig(3)))]
    b.rows[18] = [struct.pack("<HH", 2, 1)]
    b.rows[20] = [struct.pack(
        "<HHH", 0, b.sidx("Changed"), (3 << 2) | 0)]
    # P/Invoke: kernel32!VirtualAlloc -> MethodDef 4
    b.rows[26] = [struct.pack("<H", b.sidx("kernel32.dll"))]
    b.rows[28] = [struct.pack(
        "<HHHH", 0, (4 << 1) | 1, b.sidx("VirtualAlloc"), 1)]
    # GenericParam: Converter2`1 的 T（out）
    b.rows[42] = [struct.pack("<HHH", 0, 1, (5 << 1) | 0,
                              )[:0] + struct.pack(
        "<HHHH", 0, 1, (5 << 1) | 0, b.sidx("T"))]

    # Methods: 1 Main, 2 UseAnalytic, 3 Helper, 4 NativeCreateFile,
    # 5 Register, 6 MyHandler.Invoke, 7 MyHandler..ctor,
    # 8 <>c.<Main>b__0, 9 Converter2.Invoke
    main = bytearray()
    main += bytes([0x14])                       # ldnull
    main += bytes([0xFE, 0x06]) + struct.pack(
        "<I", 0x06000008)                       # ldftn lambda
    main += tok_op(0x73, 0x0A000001)            # newobj MyHandler
    main += bytes([0x25])                       # dup
    main += tok_op(0x80, 0x04000003)            # stsfld <>9__0_0
    main += bytes([0x26, 0x14])                 # pop; ldnull
    main += bytes([0xFE, 0x06]) + struct.pack(
        "<I", 0x06000003)                       # ldftn Helper
    main += tok_op(0x73, 0x0A000002)            # newobj Func
    main += bytes([0x26])                       # pop
    main += tok_op(0x72, b.usidx("https://example.invalid/x"))
    main += bytes([0x26])                       # pop
    main += tok_op(0x72, b.usidx("a.txt"))
    main += tok_op(0x28, 0x06000004)            # call pinvoke
    main += bytes([0x26, 0x2A])                 # pop; ret
    analytic = bytearray()
    analytic += tok_op(0x72, b.usidx("a.txt"))
    analytic += tok_op(0x72, b.usidx("hello"))
    analytic += tok_op(0x28, 0x0A000003)        # File.WriteAllText
    analytic += tok_op(0x72, b.usidx(
        "HKEY_CURRENT_USER\\Software\\X"))
    analytic += tok_op(0x72, b.usidx("Run"))
    analytic += tok_op(0x72, b.usidx("x"))
    analytic += tok_op(0x28, 0x0A000004)        # Registry.SetValue
    analytic += tok_op(0x72, b.usidx("notepad"))
    analytic += tok_op(0x28, 0x0A000005)        # Process.Start
    analytic += bytes([0x26])
    analytic += tok_op(0x72, b.usidx("Foo"))
    analytic += tok_op(0x28, 0x0A000006)        # Assembly.Load
    analytic += bytes([0x26])
    analytic += tok_op(0x28, 0x0A000007)        # SHA256.Create
    analytic += bytes([0x26])
    analytic += tok_op(0x28, 0x0A000008)        # get_MachineName
    analytic += bytes([0x26, 0x14])
    analytic += tok_op(0x72, b.usidx("https://example.invalid/"))
    analytic += tok_op(0x6F, 0x0A000009)        # DownloadString
    analytic += bytes([0x26])
    analytic += tok_op(0x72, b.usidx("powershell -enc AAAA"))
    analytic += bytes([0x26, 0x2A])
    methods = [
        ("Main", sig_void, 0x96, fat(bytes(main))),
        ("UseAnalytic", sig_void, 0x96, fat(bytes(analytic))),
        ("Helper", sig_helper, 0x96,
         tiny(bytes([0x17, 0x2A]))),
        ("NativeCreateFile", sig_native, 0x96,
         tiny(bytes([0x16, 0x2A]))),
        ("Register", sig_register, 0x96, tiny(bytes([0x2A]))),
        ("Invoke", sig_invoke, 0xC6, b""),
        (".ctor", sig_delegate_ctor, 0xC6, b""),
        ("<Main>b__0", sig_invoke, 0x86,
         tiny(bytes([0x17, 0x2A]))),
        ("Invoke", sig_generic_invoke, 0xC6, b""),
    ]
    il_section = bytearray()
    method_rvas = []
    for _name, _sig, _flags, body in methods:
        if not body:
            method_rvas.append(0)
            continue
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x3000 + len(il_section))
        il_section.extend(body)
    extends_object = (1 << 2) | 1
    extends_delegate = (2 << 2) | 1
    # TypeDef: 1 <Module>, 2 Program, 3 MyHandler, 4 <>c,
    # 5 Converter2`1
    b.rows[2] = [
        struct.pack("<IHHHHH", 0, b.sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, b.sidx("Program"),
                    b.sidx("MyApp"), extends_object, 1, 1),
        struct.pack("<IHHHHH", 0x100101, b.sidx("MyHandler"),
                    b.sidx("MyApp"), extends_delegate, 3, 6),
        struct.pack("<IHHHHH", 0x100100, b.sidx("<>c"), 0,
                    extends_object, 3, 8),
        struct.pack("<IHHHHH", 0x100101, b.sidx("Converter2`1"),
                    b.sidx("MyApp"), extends_delegate, 4, 9),
    ]
    b.rows[41] = [struct.pack("<HH", 4, 2)]
    # Param: Invoke(name,count)、lambda(name,count)、
    # Converter Invoke(input)
    b.rows[8] = [
        struct.pack("<HHH", 0, 1, b.sidx("name")),
        struct.pack("<HHH", 0, 2, b.sidx("count")),
        struct.pack("<HHH", 0, 1, b.sidx("name")),
        struct.pack("<HHH", 0, 2, b.sidx("count")),
        struct.pack("<HHH", 0, 1, b.sidx("input")),
    ]
    param_lists = [1, 1, 1, 1, 1, 1, 3, 3, 5]
    b.rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, flags,
                    b.sidx(name), sig, param_lists[i])
        for i, (name, sig, flags, _body) in enumerate(methods)]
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


def make_baml_bytes():
    out = bytearray()
    out += struct.pack("<i", 12)
    out += "MSBAML".encode("utf-16-le")
    for _ in range(3):
        out += struct.pack("<HH", 0, 96)
    out += bytes([1, 0]) + struct.pack("<i", -1) + bytes([0])
    # StringInfo 0 = "BrandBrush"
    out += _baml_var(32, struct.pack("<h", 0)
                     + _bw_str("BrandBrush"))
    # Grid（known -254）
    out += bytes([3]) + struct.pack("<hB", -254, 0)
    # ContentProperty Panel.Children（known -213）
    out += bytes([46]) + struct.pack("<h", -213)
    # Border（known -50），Margin=-49、Grid.Column=-61、
    # Background TemplateBinding Control.Background（-24）、
    # BorderBrush StaticResource BrandBrush、
    # Width PropertyCustom serializer XamlBrushSerializer(744)
    out += bytes([3]) + struct.pack("<hB", -50, 0)
    out += _baml_var(5, struct.pack("<h", -49) + _bw_str("0 5"))
    out += _baml_var(5, struct.pack("<h", -61) + _bw_str("1"))
    out += bytes([35]) + struct.pack("<hhh", -4, 634, -24)
    out += bytes([35]) + struct.pack("<hhh", -5, 603, 0)
    out += _baml_var(6, struct.pack("<hh", -57, 744)
                     + b"\x01\x02\x03\x04\x05")
    out += bytes([4])
    # 表外 known id 明標
    out += bytes([3]) + struct.pack("<hB", -999, 0)
    out += _baml_var(5, struct.pack("<h", -999) + _bw_str("x"))
    out += bytes([4, 4, 2])
    return bytes(out)


class TestDelegateSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_fixture()
        cls.result = M.analyze_dotnet_delegates(cls.data)

    def test_declarations_recovered(self):
        stats = self.result["stats"]
        self.assertEqual(stats["delegate_typedefs"], 2)
        self.assertEqual(stats["declarations_recovered"], 2)
        decls = [d["declaration"]
                 for d in self.result["delegate_typedefs"]]
        self.assertIn(
            "delegate bool MyHandler(string name, int count);",
            decls)
        self.assertIn(
            "delegate T Converter2<out T>(T input);", decls)

    def test_creation_sites_and_lambda(self):
        stats = self.result["stats"]
        self.assertEqual(stats["ldftn_total"], 2)
        self.assertEqual(
            stats["creation_sites_with_delegate_type"], 2)
        self.assertEqual(stats["cached_field_assignments"], 1)
        self.assertEqual(stats["compatibility"].get("exact"), 2)
        lam = self.result["lambdas"][0]
        self.assertEqual(
            [(p["type"], p["name"]) for p in lam["params"]],
            [("string", "name"), ("int", "count")])
        self.assertEqual(lam["delegate_types"],
                         ["MyApp.MyHandler"])
        sites = {s["delegate_type"]: s
                 for s in self.result["creation_sites"]}
        self.assertIn("System.Func<string, bool>", sites)
        self.assertTrue(
            sites["MyApp.MyHandler"]["cached_field"])

    def test_signature_usages_graded(self):
        usages = self.result["signature_usages"]
        by_member = {(u["kind"], u["member"]): u
                     for u in usages}
        self.assertEqual(
            by_member[("field", "handler")]["confidence"], "證實")
        self.assertEqual(
            by_member[("field", "callback")]["confidence"],
            "推定")
        self.assertEqual(
            by_member[("property", "Handler")]["confidence"],
            "證實")
        self.assertEqual(
            by_member[("event", "Changed")]["type"],
            "MyApp.MyHandler")
        self.assertTrue(any(
            u["kind"] == "method_param"
            and u["type"] == "System.EventHandler"
            for u in usages))


class TestBamlKnownNames(unittest.TestCase):
    def test_known_tables_spot_ids(self):
        self.assertEqual(len(M._R26A_BAML_KNOWN_TYPES), 759)
        self.assertEqual(
            M._r26a_baml_known_type_name(-20), "Binding")
        self.assertEqual(
            M._r26a_baml_known_type_name(-46),
            "BooleanConverter")
        self.assertEqual(
            M._r26a_baml_known_type_name(-195), "EnumConverter")
        self.assertEqual(
            M._r26a_baml_known_type_name(-578), "SolidColorBrush")
        self.assertEqual(
            M._r26a_baml_known_type_name(-615), "StringConverter")
        self.assertIsNone(M._r26a_baml_known_type_name(-999))
        self.assertEqual(
            M._r26a_baml_known_property(-49),
            ("FrameworkElement", "Margin"))
        self.assertEqual(
            M._r26a_baml_known_property(-61), ("Grid", "Column"))
        self.assertIsNone(M._r26a_baml_known_property(-137))

    def test_baml_xaml_names(self):
        doc = M.parse_baml(make_baml_bytes())
        self.assertTrue(doc["ok"], doc["errors"])
        xaml = "\n".join(doc["xaml_lines"])
        self.assertIn("<Grid", xaml)
        self.assertIn("ContentProperty Panel.Children", xaml)
        self.assertIn('<Border Margin="0 5" Grid.Column="1"',
                      xaml)
        self.assertIn(
            'Background="{TemplateBinding Background}"', xaml)
        self.assertIn(
            'BorderBrush="{StaticResource BrandBrush}"', xaml)
        self.assertIn("custom serializer XamlBrushSerializer",
                      xaml)
        self.assertIn("<KnownType#999", xaml)
        self.assertIn('KnownProperty#999="x"', xaml)
        stats = doc["known_name_stats"]
        self.assertEqual(stats["known_type_resolved"],
                         stats["known_type_refs"] - 1)
        self.assertEqual(stats["serializer_resolved"], 1)


class TestAnalyticSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = M.analyze_dotnet_analytic(make_fixture())

    def test_categories_confirmed(self):
        summary = self.result["summary"]
        for cat in ("file", "registry", "network", "process",
                    "reflection", "crypto", "sysinfo",
                    "interop"):
            self.assertGreaterEqual(
                summary[cat]["confirmed"], 1, cat)
        titles = [f["title"] for f in self.result["findings"]]
        self.assertTrue(any("System.IO.File::WriteAllText" in t
                            for t in titles))
        self.assertTrue(any("kernel32.dll!VirtualAlloc" in t
                            for t in titles))

    def test_pinvoke_and_typeref_and_strings(self):
        stats = self.result["stats"]
        self.assertEqual(stats["pinvoke_declarations"], 1)
        self.assertEqual(stats["pinvoke_with_call_sites"], 1)
        # TcpListener 僅 TypeRef -> 推定
        inferred = [f for f in self.result["findings"]
                    if f["confidence"] == "推定"]
        self.assertTrue(any("TcpListener" in f["title"]
                            for f in inferred))
        patterns = {h["pattern"]
                    for h in self.result["string_hits"]}
        self.assertIn("url", patterns)
        self.assertIn("shell_command", patterns)
        self.assertIn("registry_path", patterns)


class TestRealSamples(unittest.TestCase):
    def load(self, base, name):
        path = base / name
        if not path.exists():
            self.skipTest(f"樣本不存在 {path}")
        return path.read_bytes()

    def test_mahapps_wpf_known_names(self):
        data = self.load(R25_SAMPLES, "MahApps.Metro.net47.dll")
        result = M.analyze_dotnet_wpf(data)
        stats = result["stats"]
        self.assertEqual(stats["baml_errors"], 0)
        self.assertEqual(stats["known_type_resolution_rate"], 1.0)
        self.assertEqual(
            stats["known_property_resolution_rate"], 1.0)
        self.assertEqual(stats["serializer_resolution_rate"], 1.0)
        self.assertEqual(
            stats["xaml_lines_with_unresolved_known"], 0)
        dlg = M.analyze_dotnet_delegates(data)
        self.assertGreaterEqual(
            dlg["stats"]["creation_sites_with_delegate_type"],
            900)
        self.assertGreaterEqual(
            dlg["stats"]["lambdas_with_delegate_type"], 250)
        self.assertNotIn("mismatch",
                         dlg["stats"]["compatibility"])

    def test_keepass_delegate_analytic(self):
        data = self.load(R25_SAMPLES, "KeePass.exe")
        dlg = M.analyze_dotnet_delegates(data)
        self.assertGreaterEqual(
            dlg["stats"]["declarations_recovered"], 50)
        ana = M.analyze_dotnet_analytic(data)
        self.assertGreaterEqual(
            ana["stats"]["pinvoke_declarations"], 100)
        self.assertGreaterEqual(
            ana["stats"]["pinvoke_with_call_sites"], 100)
        for cat in ("file", "registry", "network", "process",
                    "reflection", "crypto"):
            self.assertGreaterEqual(
                ana["summary"][cat]["confirmed"], 1, cat)

    def test_serilog_newtonsoft_delegate(self):
        data = self.load(SAMPLES, "Serilog.netstandard2.0.dll")
        dlg = M.analyze_dotnet_delegates(data)
        self.assertGreaterEqual(
            dlg["stats"]["lambdas_with_delegate_type"], 50)
        ana = M.analyze_dotnet_analytic(data)
        self.assertGreaterEqual(
            ana["summary"]["reflection"]["confirmed"], 1)
        data = self.load(
            SAMPLES, "Newtonsoft.Json.netstandard2.0.dll")
        dlg = M.analyze_dotnet_delegates(data)
        self.assertEqual(
            dlg["stats"]["declarations_recovered"],
            dlg["stats"]["delegate_typedefs"])
        self.assertGreaterEqual(
            dlg["stats"]["cached_field_assignments"], 1)


class TestCLI(unittest.TestCase):
    def run_cli(self, data, *args):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sample.dll"
            path.write_bytes(data)
            return subprocess.run(
                [sys.executable, str(TOOL), str(path), *args],
                capture_output=True, text=True, timeout=300)

    def test_cli_delegate_analytic(self):
        data = make_fixture()
        proc = self.run_cli(data, "--dotnet-delegate")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("delegate bool MyHandler", proc.stdout)
        proc = self.run_cli(data, "--dotnet-analytic")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("檔案操作", proc.stdout)
        self.assertIn("登錄操作", proc.stdout)
        proc = self.run_cli(data, "--dotnet-delegate-json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["stats"]["delegate_typedefs"], 2)
        proc = self.run_cli(data, "--dotnet-analytic-json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertGreaterEqual(
            parsed["stats"]["findings_confirmed"], 8)
        proc = self.run_cli(b"MZ not dotnet", "--dotnet-delegate")
        self.assertEqual(proc.returncode, 1)
        proc = self.run_cli(b"MZ not dotnet", "--dotnet-analytic")
        self.assertEqual(proc.returncode, 1)


class TestGuiEntryPresent(unittest.TestCase):
    def test_gui_views_wired(self):
        source = TOOL.read_text(encoding="utf-8")
        for text in ("delegate 型別推論",
                     ".NET Analytic 行為分類",
                     "analyze_dotnet_delegates(raw)",
                     "analyze_dotnet_analytic(raw)"):
            self.assertIn(text, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)

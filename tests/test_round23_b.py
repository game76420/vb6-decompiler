#!/usr/bin/env python3
# 第二十三輪 B 線：.NET IL 反組譯 + C# 偽碼還原子集。
# 合成 .NET PE fixture（tiny/fat header、locals、EH small 子句、
# switch、ldstr #US、MemberRef/MethodDef/Field token）逐項對照；
# 真樣本（NuGet 公開下載 Newtonsoft.Json 13.0.3 / Serilog 4.2.0
# netstandard2.0，見 round23_b_diag.md 來源與雜湊）全量解碼斷言：
# 未知 opcode 0、未解析 token 0、無效分支目標 0。
# 全部只靜態分析，不執行樣本。
# 執行：python3 reports/round23_b_work/test_round23_b.py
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
    HERE / "vb6_tool.py"
    if (HERE / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))
SAMPLES = (HERE / "samples" if (HERE / "samples").exists()
           else ROOT / "reports" / "round23_b_work" / "samples")


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r23b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r23b"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def make_pe(sections, dirs=None):
    """合成 PE32：sections=[(name, vsize, va, content, chars)]。"""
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


def make_dotnet_il():
    """合成 .NET 組件：7 方法（tiny/fat/EH/switch/無本體）、
    1 欄位、3 TypeRef、2 MemberRef、locals 簽章、#US 2 字串。"""
    strings = bytearray(b"\0")
    soff = {}

    def sidx(s):
        if s not in soff:
            soff[s] = len(strings)
            strings.extend(s.encode() + b"\0")
        return soff[s]

    blob = bytearray(b"\0")
    boff = {}

    def bidx(raw):
        if raw not in boff:
            boff[raw] = len(blob)
            assert len(raw) < 0x80
            blob.append(len(raw))
            blob.extend(raw)
        return boff[raw]

    for s in ["Synthetic.dll", "mscorlib", "System", "Object",
              "Console", "Exception", "<Module>", "Program",
              "MyApp", "count", "Main", "Add", ".ctor", "Complex",
              "Switchy", "Eh", "Abstract", "WriteLine", "a", "b",
              "x", "Synthetic"]:
        sidx(s)
    sig_void = bidx(bytes([0x00, 0x00, 0x01]))
    sig_add = bidx(bytes([0x00, 0x02, 0x08, 0x08, 0x08]))
    sig_ctor = bidx(bytes([0x20, 0x00, 0x01]))
    sig_switchy = bidx(bytes([0x00, 0x01, 0x08, 0x08]))
    sig_writeline = bidx(bytes([0x00, 0x01, 0x01, 0x0E]))
    sig_field_int = bidx(bytes([0x06, 0x08]))
    sig_locals = bidx(bytes([0x07, 0x02, 0x08, 0x0E]))

    us = bytearray(b"\0")
    us_offsets = []
    for text in ["Hello 合成", "second\nline"]:
        us_offsets.append(len(us))
        raw = text.encode("utf-16-le") + b"\x01"
        us.append(len(raw))
        us.extend(raw)

    # 方法本體（.il 區段 VA 0x2000）
    main_code = (
        bytes([0x72]) + struct.pack("<I", 0x70000000 | us_offsets[0])
        + bytes([0x28]) + struct.pack("<I", 0x0A000001)  # call WriteLine
        + bytes([0x17, 0x18])                            # ldc.i4.1, .2
        + bytes([0x28]) + struct.pack("<I", 0x06000002)  # call Add
        + bytes([0x80]) + struct.pack("<I", 0x04000001)  # stsfld count
        + bytes([0x7E]) + struct.pack("<I", 0x04000001)  # ldsfld count
        + bytes([0x26, 0x2A]))                           # pop, ret
    add_code = bytes([0x02, 0x03, 0x58, 0x2A])
    ctor_code = (bytes([0x02, 0x28])
                 + struct.pack("<I", 0x0A000002) + bytes([0x2A]))
    complex_code = (
        bytes([0x1F, 0xFB, 0x0A])                        # ldc.i4.s -5; stloc.0
        + bytes([0x72]) + struct.pack("<I", 0x70000000 | us_offsets[1])
        + bytes([0x0B])                                  # stloc.1
        + bytes([0x06, 0x16, 0x31, 0x08])                # ldloc.0; ldc.i4.0; ble.s +7
        + bytes([0x07, 0x28]) + struct.pack("<I", 0x0A000001)
        + bytes([0x2B, 0x00, 0x2A]))                     # br.s +0; ret
    # switch: ldarg.0; switch(c0,c1); ldc.i4.m1; ret; c0: ldc.i4.0; ret; c1: ldc.i4.1; ret
    switch_code = (
        bytes([0x02, 0x45]) + struct.pack("<I", 2)
         + struct.pack("<i", 2) + struct.pack("<i", 4)
        + bytes([0x15, 0x2A, 0x16, 0x2A, 0x17, 0x2A]))
    eh_code = (
        bytes([0x72]) + struct.pack("<I", 0x70000000 | us_offsets[0])
        + bytes([0x28]) + struct.pack("<I", 0x0A000001)
        + bytes([0xDE, 0x03, 0x26, 0xDE, 0x00, 0x2A]))
    eh_section = (
        bytes([0x01, 16, 0, 0])
        + struct.pack("<HHBHBI", 0, 0, 12, 12, 3, 0x01000003))
    bodies = [
        tiny(main_code),
        tiny(add_code),
        tiny(ctor_code),
        fat(complex_code, max_stack=2, local_token=0x11000001),
        tiny(switch_code),
        fat(eh_code, max_stack=1, init_locals=False,
            eh_section=eh_section),
        None,  # Abstract 無本體
    ]
    il_section = bytearray()
    method_rvas = []
    for body in bodies:
        if body is None:
            method_rvas.append(0)
            continue
        il_section.extend(b"\0" * ((-len(il_section)) % 4))
        method_rvas.append(0x2000 + len(il_section))
        il_section.extend(body)

    rows = {}
    rows[0] = [struct.pack("<HHHHH", 0, sidx("Synthetic.dll"),
                           1, 0, 0)]
    scope_asmref = (1 << 2) | 2
    rows[1] = [
        struct.pack("<HHH", scope_asmref, sidx("Object"),
                    sidx("System")),
        struct.pack("<HHH", scope_asmref, sidx("Console"),
                    sidx("System")),
        struct.pack("<HHH", scope_asmref, sidx("Exception"),
                    sidx("System")),
    ]
    extends_object = (1 << 2) | 1
    rows[2] = [
        struct.pack("<IHHHHH", 0, sidx("<Module>"), 0, 0, 1, 1),
        struct.pack("<IHHHHH", 0x100001, sidx("Program"),
                    sidx("MyApp"), extends_object, 1, 1),
    ]
    rows[4] = [struct.pack("<HHH", 0x16, sidx("count"),
                           sig_field_int)]
    method_defs = [
        ("Main", sig_void, 0x96, 1),
        ("Add", sig_add, 0x96, 1),
        (".ctor", sig_ctor, 0x1886, 3),
        ("Complex", sig_void, 0x96, 3),
        ("Switchy", sig_switchy, 0x96, 3),
        ("Eh", sig_void, 0x96, 4),
        ("Abstract", sig_void, 0x5C6, 4),
    ]
    rows[6] = [
        struct.pack("<IHHHHH", method_rvas[i], 0, flags,
                    sidx(name), sig, param_list)
        for i, (name, sig, flags, param_list)
        in enumerate(method_defs)]
    rows[8] = [
        struct.pack("<HHH", 0, 1, sidx("a")),
        struct.pack("<HHH", 0, 2, sidx("b")),
        struct.pack("<HHH", 0, 1, sidx("x")),
    ]
    rows[10] = [
        struct.pack("<HHH", (2 << 3) | 1, sidx("WriteLine"),
                    sig_writeline),
        struct.pack("<HHH", (1 << 3) | 1, sidx(".ctor"),
                    sig_ctor),
    ]
    rows[17] = [struct.pack("<H", sig_locals)]
    rows[32] = [struct.pack("<IHHHHIHHH", 0x8004, 1, 0, 0, 0, 0,
                            0, sidx("Synthetic"), 0)]
    rows[35] = [struct.pack("<HHHHIHHHH", 4, 0, 0, 0, 0, 0,
                            sidx("mscorlib"), 0, 0)]
    valid = 0
    for tid in rows:
        valid |= 1 << tid
    tables = bytearray()
    tables.extend(struct.pack("<IBBBBQQ", 0, 2, 0, 0, 0, valid, 0))
    for tid in sorted(rows):
        tables.extend(struct.pack("<I", len(rows[tid])))
    for tid in sorted(rows):
        for r in rows[tid]:
            tables.extend(r)
    streams_data = [("#~", bytes(tables)),
                    ("#Strings", bytes(strings)),
                    ("#US", bytes(us)),
                    ("#GUID", b"\0" * 16),
                    ("#Blob", bytes(blob))]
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
        stream_headers.extend(struct.pack("<II", cur, len(blob_data)))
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
    struct.pack_into("<II", clr, 16, 1, 0x06000001)
    text_section = bytes(clr) + bytes(meta)
    return make_pe(
        [(".text", 0x1000, 0x1000, text_section, 0x60000020),
         (".il", 0x1000, 0x2000, bytes(il_section), 0x60000020)],
        dirs={14: (0x1000, 72)})


class TestOpcodeTable(unittest.TestCase):
    def test_known_opcode_values(self):
        single = M._R23B_IL_OPCODES
        fe = M._R23B_IL_OPCODES_FE
        # ECMA-335 已知錨點（真樣本全量解碼亦驗證）
        self.assertEqual(single[0x28][0], "call")
        self.assertEqual(single[0x29][0], "calli")
        self.assertEqual(single[0x6F][0], "callvirt")
        self.assertEqual(single[0x72][0], "ldstr")
        self.assertEqual(single[0x73][0], "newobj")
        self.assertEqual(single[0x2A][0], "ret")
        self.assertEqual(single[0x25][0], "dup")
        self.assertEqual(single[0x26][0], "pop")
        self.assertEqual(single[0x45], ("switch", "switch"))
        self.assertEqual(fe[0x01][0], "ceq")
        self.assertEqual(fe[0x16], ("constrained.", "token"))
        self.assertGreaterEqual(len(single) + len(fe), 190)


class TestSyntheticIL(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = make_dotnet_il()
        cls.il = M.disassemble_dotnet_il(cls.data)
        cls.by_name = {m["name"]: m for m in cls.il["methods"]}

    def test_stats(self):
        self.assertTrue(self.il["is_dotnet"], self.il.get("error"))
        st = self.il["stats"]
        self.assertEqual(st["methods_total"], 7)
        self.assertEqual(st["tiny"], 4)
        self.assertEqual(st["fat"], 2)
        self.assertEqual(st["no_body"], 1)
        self.assertEqual(st["unknown_opcodes"], 0)
        self.assertEqual(st["unresolved_tokens"], 0)
        self.assertEqual(st["invalid_branch_targets"], 0)
        self.assertEqual(st["eh_clauses"], 1)
        self.assertEqual(st["methods_with_errors"], 0)

    def test_main_token_resolution(self):
        main = self.by_name["Main"]
        ops = [i["opcode"] for i in main["instructions"]]
        self.assertEqual(
            ops, ["ldstr", "call", "ldc.i4.1", "ldc.i4.2", "call",
                  "stsfld", "ldsfld", "pop", "ret"])
        self.assertIn("Hello 合成",
                      main["instructions"][0]["operand_text"])
        self.assertIn("System.Console::WriteLine(string)",
                      main["instructions"][1]["operand_text"])
        self.assertIn("MyApp.Program::Add(int, int)",
                      main["instructions"][4]["operand_text"])
        self.assertIn("int MyApp.Program::count",
                      main["instructions"][5]["operand_text"])

    def test_signatures_and_locals(self):
        self.assertEqual(
            self.by_name["Add"]["signature"],
            "int MyApp.Program::Add(int, int)")
        complex_m = self.by_name["Complex"]
        self.assertEqual(complex_m["header"], "fat")
        self.assertEqual(complex_m["locals"], ["int", "string"])
        self.assertTrue(complex_m["init_locals"])
        self.assertEqual(complex_m["max_stack"], 2)
        ops = [i["opcode"] for i in complex_m["instructions"]]
        self.assertIn("ldc.i4.s", ops)
        self.assertIn("ble.s", ops)
        ble = next(i for i in complex_m["instructions"]
                   if i["opcode"] == "ble.s")
        self.assertEqual(ble["branch_targets"],
                         [complex_m["code_size"] - 1])

    def test_switch_and_eh(self):
        switchy = self.by_name["Switchy"]
        sw = next(i for i in switchy["instructions"]
                  if i["opcode"] == "switch")
        self.assertEqual(len(sw["branch_targets"]), 2)
        eh = self.by_name["Eh"]
        self.assertEqual(len(eh["eh_clauses"]), 1)
        clause = eh["eh_clauses"][0]
        self.assertEqual(clause["kind"], "catch")
        self.assertEqual(clause["catch_type"], "System.Exception")
        self.assertEqual(
            (clause["try_offset"], clause["try_length"],
             clause["handler_offset"], clause["handler_length"]),
            (0, 12, 12, 3))

    def test_filter_and_text(self):
        filtered = M.disassemble_dotnet_il(
            self.data, method_filter="Add")
        self.assertEqual(filtered["stats"]["methods_selected"], 1)
        text = M.format_dotnet_il_text(self.il, "synthetic.dll")
        self.assertIn(".method /*0x06000002*/", text)
        self.assertIn("IL_0000: ldarg.0", text)

    def test_unknown_opcode_honest_error(self):
        mutated = bytearray(self.data)
        pos = mutated.find(bytes([0x02, 0x03, 0x58, 0x2A]))
        self.assertGreater(pos, 0)
        mutated[pos] = 0x24  # ECMA 保留值，非有效 opcode
        result = M.disassemble_dotnet_il(bytes(mutated),
                                         method_filter="Add")
        self.assertEqual(result["stats"]["unknown_opcodes"], 1)
        self.assertTrue(result["methods"][0]["errors"])

    def test_non_dotnet(self):
        data = make_pe([(".text", 0x1000, 0x1000,
                         b"\x31\xc0\xc3" + b"\0" * 0x1FD,
                         0x60000020)])
        result = M.disassemble_dotnet_il(data)
        self.assertFalse(result["is_dotnet"])
        self.assertIn("非 .NET", result["error"])
        cs = M.decompile_dotnet_csharp_pseudo(data)
        self.assertFalse(cs["is_dotnet"])


class TestSyntheticCSharp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cs = M.decompile_dotnet_csharp_pseudo(make_dotnet_il())
        cls.by_name = {m["name"]: m for m in cls.cs["methods"]}

    def lines(self, name):
        return "\n".join(self.by_name[name]["lines"])

    def test_main_and_add(self):
        main = self.lines("Main")
        self.assertIn("public static void Main()", main)
        self.assertIn('System.Console.WriteLine("Hello 合成");',
                      main)
        self.assertIn("MyApp.Program.count = "
                      "MyApp.Program.Add(1, 2);", main)
        add = self.lines("Add")
        self.assertIn("public static int Add(int a, int b)", add)
        self.assertIn("return (a + b);", add)

    def test_ctor_switch_eh_abstract(self):
        self.assertIn("public Program()", self.lines(".ctor"))
        switchy = self.lines("Switchy")
        self.assertIn("switch (x)", switchy)
        self.assertIn("case 0: goto IL_", switchy)
        eh = self.lines("Eh")
        self.assertIn("EH catch System.Exception", eh)
        self.assertIn("/*exception*/ ex;", eh)
        self.assertIn("無 IL 本體", self.lines("Abstract"))
        self.assertIn("推定", self.cs["note"])
        self.assertIn("不宣稱完整 C#", self.cs["note"])


class TestRealSamples(unittest.TestCase):
    def load(self, name):
        path = SAMPLES / name
        if not path.exists():
            self.skipTest(f"真樣本不存在: {path}")
        return path.read_bytes()

    def test_newtonsoft_full_decode(self):
        data = self.load("Newtonsoft.Json.netstandard2.0.dll")
        il = M.disassemble_dotnet_il(data)
        st = il["stats"]
        self.assertEqual(st["methods_total"], 4185)
        self.assertGreater(st["instructions"], 90000)
        self.assertEqual(st["unknown_opcodes"], 0)
        self.assertEqual(st["unresolved_tokens"], 0)
        self.assertEqual(st["invalid_branch_targets"], 0)
        self.assertEqual(st["methods_with_errors"], 0)
        self.assertGreater(st["eh_clauses"], 300)
        self.assertGreaterEqual(st["distinct_opcodes"], 130)

    def test_serilog_csharp_known_method(self):
        data = self.load("Serilog.netstandard2.0.dll")
        cs = M.decompile_dotnet_csharp_pseudo(
            data, method_filter="Log::Information",
            max_methods=1)
        self.assertEqual(cs["stats"]["methods_selected"], 1)
        text = "\n".join(cs["methods"][0]["lines"])
        self.assertIn(
            "public static void Information(string messageTemplate)",
            text)
        self.assertIn("Serilog.Log.Write(2, messageTemplate);",
                      text)
        self.assertEqual(cs["methods"][0]["fallback"], 0)

    def test_csharp_fallback_ratio_low(self):
        data = self.load("Serilog.netstandard2.0.dll")
        il = M.disassemble_dotnet_il(data)
        cs = M.decompile_dotnet_csharp_pseudo(data)
        self.assertLess(
            cs["stats"]["fallback_instructions"]
            / max(1, il["stats"]["instructions"]), 0.01)


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), *args],
            capture_output=True, text=True, timeout=300)

    def test_cli_il_csharp_json_info(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "synthetic.dll"
            sample.write_bytes(make_dotnet_il())
            r = self.run_cli(str(sample), "--dotnet-il",
                             "--dotnet-method", "Add")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("IL_0002: add", r.stdout)
            r = self.run_cli(str(sample), "--dotnet-csharp",
                             "--dotnet-method", "Add")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("return (a + b);", r.stdout)
            out_json = Path(td) / "il.json"
            r = self.run_cli(str(sample), "--dotnet-il-json",
                             str(out_json))
            self.assertEqual(r.returncode, 0, r.stderr)
            parsed = json.loads(out_json.read_text(
                encoding="utf-8"))
            self.assertTrue(parsed["is_dotnet"])
            self.assertEqual(parsed["stats"]["methods_total"], 7)
            r = self.run_cli(str(sample), "--dotnet-info")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("--dotnet-il", r.stdout)

    def test_cli_non_dotnet_rc(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "native.exe"
            sample.write_bytes(make_pe(
                [(".text", 0x1000, 0x1000,
                  b"\x31\xc0\xc3" + b"\0" * 0x1FD, 0x60000020)]))
            r = self.run_cli(str(sample), "--dotnet-il")
            self.assertEqual(r.returncode, 1)
            self.assertIn("非 .NET", r.stdout)


class TestGuiEntryPresent(unittest.TestCase):
    def test_dotnet_tab_wiring_in_source(self):
        # GUI 無法在此環境互動驗證；以源碼接線斷言防迴歸，
        # 真機 GUI 未驗證（見 diag 未解）。
        src = TOOL.read_text(encoding="utf-8")
        self.assertIn('left_nb.add(dotnet_page, text=".NET IL")',
                      src)
        self.assertIn('"dotnet": 9', src)
        self.assertIn('"dotnet", "designer"', src)


if __name__ == "__main__":
    unittest.main(verbosity=2)

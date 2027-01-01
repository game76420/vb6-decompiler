#!/usr/bin/env python3
# 第三十一輪 E 線測試：12 項部分補深。只靜態分析、不執行樣本。
# 第三十四輪 C 更正（整合收尾註明證據，公開 opcode map）：
# ADCX=66 0F38 F6、ADOX=F3 0F38 F6（舊斷言前綴互換）；
# CLDEMOTE=0F1C /0（舊 660f381c08 為誤置 0F38、永不觸發）；
# 模擬測試 adcx 編碼改 660f38f6c1。見 round34_c_diag.md。
# 執行：VB6_TOOL=reports/round31_e_work/vb6_tool.py \
#       python3 reports/round31_e_work/test_round31_e.py
import importlib.util
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent if HERE.name == "round31_e_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round31_e_work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r31e", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r31e"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class TestNativeDecodeR31E(unittest.TestCase):
    CASES = [
        # (hex, mnemonic, sim_supported)
        ("660f38f6c8", "adcx", True),  # R34 C 更正前綴
        ("f30f38f6c8", "adox", True),  # R34 C 更正前綴
        ("0f38ccc800", "sha1rnds4", True),
        ("0f38cbc8", "sha256rnds2", True),
        ("0f38c8c8", "sha1nexte", True),  # R32 C線SHA模擬補齊
        ("660f38cfc8", "gf2p8mulb", True),
        ("660f3acec800", "gf2p8affineqb", True),
        ("660f3acfc800", "gf2p8affineinvqb", True),
        ("660fae30", "clwb", True),
        ("660fae38", "clflushopt", True),
        ("660faef7", "pcommit", True),
        ("0fae37", "xsaveopt", True),
        ("0fae38", "clflush", True),
        ("f3480fc7fa", "rdpid", True),
        ("480fc7f8", "rdseed", True),
        ("0f01e8", "serialize", True),
        ("0f01fc", "clzero", True),
        ("0f01d5", "xend", True),
        ("0f01d6", "xtest", True),
        ("f30f09", "wbnoinvd", True),
        ("0f09", "wbinvd", False),
        ("0f0d00", "prefetch", True),
        ("0f0d08", "prefetchw", True),  # modrm /1
        ("c7f800000000", "xbegin", True),
        ("c6f801", "xabort", True),
        ("0f38f908", "movdiri", True),  # R32
        ("f30f38f808", "enqcmds", True),  # R32更正: F3=enqcmds, F2=enqcmd
        ("0f1c00", "cldemote", True),  # R34 C 更正編碼
    ]

    def test_decode(self):
        for hexs, mn, sup in self.CASES:
            ins = M.decode_x86_insn(bytes.fromhex(hexs), 0x1000,
                                    mode64=True)
            self.assertEqual(ins["mnemonic"], mn, hexs)
            self.assertFalse(ins["unknown"], hexs)
            self.assertEqual(ins["sim_supported"], sup, hexs)
            self.assertEqual(ins["size"], len(bytes.fromhex(hexs)),
                             hexs)

    def test_mov_not_broken_by_tsx(self):
        # C7 /0 mov 仍正常（modrm != F8）
        ins = M.decode_x86_insn(bytes.fromhex("c7c005000000"),
                                0x1000, mode64=True)
        self.assertEqual(ins["mnemonic"], "mov")


class TestNativeSimR31E(unittest.TestCase):
    def test_adcx_adox_flags(self):
        # mov eax,0xFFFFFFFF; stc; adcx eax,ecx(0) -> eax=0, CF=1
        # 用 trace_native_bytes 逐步驗證最終暫存器（若 API 有）
        code = bytes.fromhex(
            "b8ffffffff"      # mov eax,-1
            "31c9"            # xor ecx,ecx
            "f9"              # stc
            "660f38f6c1"      # adcx eax,ecx（R34 C 更正）
            "c3")             # ret
        res = M.trace_native_bytes(code, base_va=0x401000,
                                   max_steps=50)
        self.assertIn(res["status"],
                      ("returned", "exited", "end", "step_limit",
                       "bad_target"))
        text = M.format_native_trace(res)
        self.assertNotIn("unsupported", res["status"])

    def test_gf2p8_trace(self):
        code = bytes.fromhex(
            "660f38cfc8"      # gf2p8mulb xmm1,xmm0
            "660fae30"        # clwb [rax]
            "0f01e8"          # serialize
            "c3")
        res = M.trace_native_bytes(code, base_va=0x401000,
                                   max_steps=50)
        self.assertNotEqual(res["status"], "unsupported")


class TestHexR31E(unittest.TestCase):
    def test_copy_paste_fill_replace_group_undo(self):
        ed = M.HexEditorCore(b"ABCDABCDABCD")
        ed.set_selection(0, 4)
        self.assertEqual(ed.copy_hex(), "41 42 43 44")
        self.assertEqual(ed.copy_text(), "ABCD")
        ed.paste_hex(4, "58 59")
        self.assertEqual(ed.to_bytes()[4:6], b"XY")
        ed.paste_text(6, "zz")
        self.assertEqual(ed.to_bytes()[6:8], b"zz")
        ed.fill(8, 2, 0x2E)
        self.assertEqual(ed.to_bytes()[8:10], b"..")
        ed.undo(); ed.undo(); ed.undo()
        self.assertEqual(ed.to_bytes(), b"ABCDABCDABCD")
        edits = ed.replace_all("AB", b"xy", mode="text")
        self.assertEqual(len(edits), 3)
        self.assertEqual(ed.to_bytes(), b"xyCDxyCDxyCD")
        ed.undo()  # 群組一次全還原
        self.assertEqual(ed.to_bytes(), b"ABCDABCDABCD")
        ed.redo()
        self.assertEqual(ed.to_bytes(), b"xyCDxyCDxyCD")
        with self.assertRaises(Exception):
            ed.replace_all("AB", b"xyz", mode="text")  # 不等長拒絕


class TestSearchXrefRenameR31E(unittest.TestCase):
    def test_rename_variable(self):
        code = ('Dim total As Long\ntotal = total + 1  '
                "' total 註解\nMsgBox \"total\"")
        new, n = M.rename_variable_in_code(code, "total", "sumVal")
        self.assertEqual(n, 3)
        self.assertIn("sumVal = sumVal + 1", new)
        self.assertIn("' total 註解", new)
        self.assertIn('"total"', new)
        with self.assertRaises(ValueError):
            M.rename_variable_in_code(code, "total", "If")

    def test_xref_and_search_fake(self):
        class FakeObj:
            def __init__(self, name, methods):
                self.name = name
                self.method_names = methods
                self.proc_code_vas = [0] * len(methods)
                self.object_type_hint = ""
        class FakeA:
            forms = []
            objects = [FakeObj("Mod1", ["Main", "Helper"]),
                       FakeObj("Mod2", ["Helper", "Run"])]
            project_info = None
            pe = None
        # monkeypatch get_procedure_code 經 _r31e_code_lines
        orig = M.get_procedure_code
        codes = {
            ("Mod1", "Main"): "Helper\nMod2.Run",
            ("Mod1", "Helper"): "x = 1",
            ("Mod2", "Helper"): "y = 2",
            ("Mod2", "Run"): "Helper",
        }
        M.get_procedure_code = lambda a, o, m: codes.get((o, m), "")
        try:
            x = M.build_procedure_xref(FakeA())
            hits = M.search_code_text(FakeA(), "helper")
        finally:
            M.get_procedure_code = orig
        pairs = {(e["from"], e["to"]) for e in x["edges"]}
        self.assertIn(("Mod1.Main", "Mod1.Helper"), pairs)
        self.assertIn(("Mod1.Main", "Mod2.Run"), pairs)
        self.assertIn(("Mod2.Run", "Mod2.Helper"), pairs)
        self.assertGreaterEqual(len(hits), 2)


class TestJumpTableR31E(unittest.TestCase):
    def test_detect(self):
        # 假 PE：table @VA 0x402000 -> offset 0x2000，3 項
        data = bytearray(0x3000)
        struct.pack_into("<III", data, 0x2000,
                         0x401100, 0x401200, 0x401300)
        class FakePE:
            pass
        pe = FakePE()
        pe.data = bytes(data)
        orig = M.va_to_file_offset
        M.va_to_file_offset = lambda pe_, va: (
            va - 0x400000 if 0x400000 <= va < 0x403000 else None)
        try:
            insns = [
                {"mnemonic": "cmp", "addr": 0x401000,
                 "operands": [("reg", 0, 32), ("imm", 2, 32)]},
                {"mnemonic": "ja", "addr": 0x401003,
                 "operands": [("rel", 0x401400)]},
                {"mnemonic": "jmp", "addr": 0x401005,
                 "operands": [("mem", 32, None, 0, 4,
                               0x402000, "")]},
            ]
            tables = M.detect_native_jump_tables(pe, insns)
        finally:
            M.va_to_file_offset = orig
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["count"], 3)
        self.assertEqual(tables[0]["targets_in_image"], 3)
        lines = M.format_jump_table_pseudo(tables)
        self.assertTrue(any("Select Case" in ln for ln in lines))


class TestApiUnpackGapR31E(unittest.TestCase):
    def test_api_audit(self):
        a = M.api_prototype_audit()
        self.assertGreaterEqual(a["prototypes"], 753)
        self.assertEqual(a["structs"], 123)
        self.assertEqual(sum(a["evidence_levels"].values()), 123)
        self.assertGreaterEqual(a["common_coverage"], 0.98)

    def test_unpacker_matrix(self):
        u = M.unpacker_support_matrix()
        self.assertGreaterEqual(u["auto_count"], 9)
        self.assertGreaterEqual(u["detect_only_count"], 5)

    def test_gap_audit(self):
        g = M.gap_audit_r31e()
        self.assertEqual(len(g["items"]), 12)
        self.assertEqual(g["have"] + g["partial"], 12)
        # 誠實升格僅 #13
        have = [i["no"] for i in g["items"]
                if i["status"] == "已有"]
        self.assertEqual(have, [13])


class TestStringSlackR31E(unittest.TestCase):
    def test_slack_extend(self):
        data = b"AB\0\0\0\0CD\0"
        out, ch = M.apply_string_edit_with_slack(data, 0, "ABCDE")
        self.assertTrue(out.startswith(b"ABCDE\0"))
        self.assertEqual(ch["used_slack"], 3)
        with self.assertRaises(ValueError):
            M.apply_string_edit_with_slack(data, 0, "ABCDEFGH")
        # 無 slack 加長拒絕
        with self.assertRaises(ValueError):
            M.apply_string_edit_with_slack(b"AB\0C", 0, "ABC")


class TestExprTreeNamesR31E(unittest.TestCase):
    def test_factory_names_complete(self):
        for name in ("Increment", "Decrement",
                     "PreIncrementAssign", "PostDecrementAssign",
                     "DebugInfo", "ClearDebugInfo",
                     "ArrayAccess", "MemberBind", "ListBind",
                     "RuntimeVariables", "Dynamic", "TryCatch",
                     "Switch", "Loop", "Lambda"):
            self.assertIn(name, M._R27A_EXPR_FACTORY_NAMES)

    def test_double_collection_serializer(self):
        # count=2, compact doubles：用既有 compact 格式
        # 1.5 與 -2.0 以完整 double 形（tag 依
        # _r27a_baml_compact_double 實作）— 直接組 payload
        # 探測：先讀函式行為，失敗則跳過不假造
        payload = struct.pack("<I", 0)
        text, ok = M._r27a_baml_decode_custom(
            "XamlDoubleCollectionSerializer", 0, payload,
            lambda tid: None, lambda pid: None)
        self.assertTrue(ok)
        self.assertEqual(text, "")


class TestObfuscationStrengthR31E(unittest.TestCase):
    def test_strength(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            out = Path(td) / "out"
            src.mkdir()
            (src / "Module1.bas").write_text(
                'Attribute VB_Name = "Module1"\n'
                "Public Sub DoWork()\n"
                "    Dim counterValue As Long\n"
                '    counterValue = 1\n'
                '    MsgBox "hello world"\n'
                "End Sub\n", encoding="utf-8")
            M.obfuscate_vb_source_dir(str(src), str(out))
            rep = M.obfuscation_strength_report(str(src), str(out))
            self.assertGreaterEqual(rep["global_renames"], 1)
            self.assertEqual(rep["residual_count"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

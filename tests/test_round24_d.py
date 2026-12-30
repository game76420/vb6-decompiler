#!/usr/bin/env python3
# 第二十四輪 D 線：API 原型庫＋雙方案/Fast＋原始碼混淆器測試。
# 合成資料為主；真樣本（P-Code AddressOMatic）存在時做整合實測，
# 只靜態分析、不執行樣本。整合前以
# VB6_TOOL=reports/round24_d_work/vb6_tool.py 執行。
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r24d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r24d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class SchemeRestore(unittest.TestCase):
    def tearDown(self):
        M.set_decompile_scheme("stack", False)


class TestApiPrototypes(unittest.TestCase):
    def test_count_and_dll_coverage(self):
        self.assertGreaterEqual(len(M._API_PROTOTYPES), 600)
        dlls = {p["dll"] for p in M._API_PROTOTYPES.values()}
        for dll in ("kernel32", "user32", "gdi32", "advapi32",
                    "shell32", "ole32", "oleaut32", "winmm",
                    "comctl32", "comdlg32", "ws2_32", "wininet",
                    "shlwapi"):
            self.assertIn(dll, dlls)
        names = [r[0] for r in M._API_PROTO_RAW]
        self.assertEqual(len(names), len(set(names)), "原型表有重複名")

    def test_param_structure(self):
        p = M.api_prototype("MessageBoxA")
        self.assertEqual(p["dll"], "user32")
        self.assertEqual(p["return"], "Long")
        self.assertEqual([x["name"] for x in p["params"]],
                         ["hwnd", "lpText", "lpCaption", "wType"])
        self.assertEqual([x["type"] for x in p["params"]],
                         ["Long", "String", "String", "Long"])
        self.assertTrue(all(x["byval"] for x in p["params"]))
        sub = M.api_prototype("Sleep")
        self.assertIsNone(sub["return"])
        self.assertEqual(sub["kind"], "Sub")
        byref = M.api_prototype("RegOpenKeyExA")
        self.assertFalse(byref["params"][-1]["byval"])
        self.assertEqual(byref["params"][-1]["name"], "phkResult")

    def test_lookup_vb_name_and_case(self):
        self.assertEqual(M.api_prototype("MessageBox")["name"],
                         "MessageBoxA")
        self.assertEqual(M.api_prototype("getwindowtext")["name"],
                         "GetWindowTextA")
        self.assertIsNone(M.api_prototype("NoSuchApiXYZ"))
        self.assertIsNone(M.api_prototype(""))

    def test_declare_line(self):
        self.assertEqual(
            M.api_declare_line("MessageBoxA"),
            'Public Declare Function MessageBox Lib "user32" '
            'Alias "MessageBoxA" (ByVal hwnd As Long, '
            'ByVal lpText As String, ByVal lpCaption As String, '
            'ByVal wType As Long) As Long')
        self.assertIn('Alias "select"', M.api_declare_line("select"))
        self.assertIn("api_select", M.api_declare_line("select"))
        self.assertIsNone(M.api_declare_line("NoSuchApiXYZ"))

    def test_format_and_list(self):
        txt = M.format_api_prototype("GetTickCount")
        self.assertIn("kernel32", txt)
        self.assertIn("回傳: Long", txt)
        kern = M.api_prototype_names("kernel32")
        self.assertIn("GetTickCount", kern)
        self.assertNotIn("MessageBoxA", kern)
        self.assertEqual(len(M.api_prototype_names()),
                         len(M._API_PROTOTYPES))

    def test_annotate(self):
        lines = [
            "    x = GetTickCount()",
            "    Sleep 100",
            '    MsgBox "GetTickCount()"',
            "' GetTickCount()",
            "    y = obj.GetTickCount()",
            "    Select Case x",
            "    Beep",
            'Public Declare Function GetTickCount Lib "kernel32" '
            "() As Long",
            "    z = UnknownFunc()",
        ]
        out = M.annotate_api_call_lines(lines)
        self.assertIn("[API原型] GetTickCount", out[0])
        self.assertIn("[API原型] Sleep", out[1])
        for i in (2, 3, 4, 5, 6, 7, 8):
            self.assertNotIn("[API原型]", out[i], lines[i])
        # 冪等：再標一次不重複
        self.assertEqual(M.annotate_api_call_lines(out), out)

    def test_declare_recovery_uses_prototype(self):
        # 字串池相鄰 dll/api 對（後備路徑）→ Declare 應帶完整原型，
        # 不再是舊版無參數骨架
        data = (b"\x09\x00\x00\x00advapi32\x00"
                b"\x0d\x00\x00\x00RegOpenKeyExA\x00" + b"\x00" * 64)
        sec = M.Section(name=".text", virtual_address=0x1000,
                        virtual_size=len(data), raw_ptr=0,
                        raw_size=len(data))
        pe = M.PEInfo(data=data, image_base=0x400000,
                      entry_rva=0x1000, sections=[sec], imports=[])
        found = M.recover_dll_declares_from_binary(pe)
        decls = [d for _dll, _api, d in found]
        self.assertTrue(any("RegOpenKeyEx" in d and "phkResult" in d
                            for d in decls), decls)


class TestSchemeAndFast(SchemeRestore):
    def _insns(self):
        return M.disassemble_pcode(
            bytes.fromhex("fd0a 0500 14 f402 fcc9 14"))

    def test_stack_vs_nostack(self):
        ins = self._insns()
        M.set_decompile_scheme("stack", False)
        stack_lines = M.decompile_pcode_to_vb(ins, "TestProc")
        M.set_decompile_scheme("nostack", False)
        nostack_lines = M.decompile_pcode_to_vb(ins, "TestProc")
        self.assertIn("GoSub loc_0005", "\n".join(stack_lines))
        self.assertTrue(nostack_lines[0].startswith(
            "' [nostack 方案]"))
        # 1:1 譯行：標頭 + 每指令一行，皆為註解
        self.assertEqual(len(nostack_lines), len(ins) + 1)
        self.assertTrue(all(ln.startswith("'")
                            for ln in nostack_lines))
        self.assertNotEqual(stack_lines, nostack_lines)

    def test_invalid_scheme(self):
        with self.assertRaises(ValueError):
            M.set_decompile_scheme("bogus")

    def test_fast_skips_structuring(self):
        ins = self._insns()
        calls = []
        orig = M.structure_pcode_vb_statements

        def counting(lines):
            calls.append(1)
            return orig(lines)

        M.structure_pcode_vb_statements = counting
        try:
            M.set_decompile_scheme("stack", False)
            M.decompile_pcode_to_vb(ins, "TestProc")
            full_calls = len(calls)
            M.set_decompile_scheme("stack", True)
            M.decompile_pcode_to_vb(ins, "TestProc")
            self.assertGreater(full_calls, 0)
            self.assertEqual(len(calls), full_calls,
                             "fast 仍呼叫控制流結構化")
        finally:
            M.structure_pcode_vb_statements = orig
        self.assertTrue(M.FAST_SKIPPED_ANALYSES)


BAS_SRC = '''Attribute VB_Name = "Module1"
Option Explicit
Public Declare Function GetTickCount Lib "kernel32" () As Long
Public gCounter As Long
Private Const SecretKey As String = "keep-me-const"
Public Function ComputeTotal(ByVal baseValue As Long) As Long
    Dim tempSum As Long
    tempSum = baseValue + gCounter
    MsgBox "合計 Total: " & tempSum
    ComputeTotal = tempSum
End Function
Sub Main()
    gCounter = GetTickCount()
    Debug.Print ComputeTotal(42)
End Sub
'''

FRM_SRC = '''VERSION 5.00
Begin VB.Form Form1
   Caption         =   "My Caption"
   Begin VB.CommandButton cmdGo
      Caption         =   "Go"
   End
End
Attribute VB_Name = "Form1"
Option Explicit
Private mClicks As Long
Private Sub cmdGo_Click()
    mClicks = mClicks + 1
    cmdGo.Caption = "Clicked " & mClicks
    Call HelperShow("你好世界")
End Sub
Private Sub HelperShow(ByVal msgText As String)
    MsgBox msgText & "!"
End Sub
Private Sub Form_Load()
    mClicks = 0
End Sub
'''

CLS_SRC = '''VERSION 1.0 CLASS
Attribute VB_Name = "CThing"
Option Explicit
Private mValue As Long
Private WithEvents mSink As CThing
Public Property Get Value() As Long
    Value = mValue
End Property
Private Function DoubleIt() As Long
    DoubleIt = mValue * 2
End Function
'''


class TestObfuscator(unittest.TestCase):
    def _make_src(self, root: Path) -> Path:
        src = root / "src"
        src.mkdir()
        (src / "Module1.bas").write_text(BAS_SRC, encoding="utf-8")
        (src / "Form1.frm").write_text(FRM_SRC, encoding="utf-8")
        (src / "CThing.cls").write_text(CLS_SRC, encoding="utf-8")
        (src / "notes.txt").write_text("plain", encoding="utf-8")
        return src

    def test_xor_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = self._make_src(root)
            before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in src.iterdir()}
            out = root / "out"
            res = M.obfuscate_vb_source_dir(str(src), str(out))
            after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in src.iterdir()}
            self.assertEqual(before, after, "原檔被修改")
            self.assertGreater(res["global_renamed"], 0)
            self.assertGreater(res["local_renamed"], 0)
            self.assertGreater(res["strings_encoded"], 0)
            bas = (out / "Module1.bas").read_text(encoding="utf-8")
            frm = (out / "Form1.frm").read_text(encoding="utf-8")
            cls = (out / "CThing.cls").read_text(encoding="utf-8")
            # 保留：事件/控件/API/Declare/Main/設計器/公開成員/WithEvents
            self.assertIn("cmdGo_Click", frm)
            self.assertIn("Form_Load", frm)
            self.assertIn("cmdGo.Caption", frm)
            self.assertIn('"My Caption"', frm)
            self.assertIn("GetTickCount", bas)
            self.assertIn("Sub Main()", bas)
            self.assertIn("Property Get Value", cls)
            self.assertIn("mSink", cls)
            # 改名：使用者程序/變數/區域/參數/常數名
            for gone in ("ComputeTotal", "gCounter", "baseValue",
                         "tempSum", "SecretKey", "HelperShow",
                         "mClicks", "DoubleIt", "mValue"):
                self.assertNotIn(gone, bas + frm + cls, gone)
            # 字串加密：明文不在輸出（Const 字串除外）、解碼器注入
            self.assertNotIn("合計 Total", bas)
            self.assertNotIn("你好世界", frm)
            self.assertIn("keep-me-const", bas)
            self.assertIn("ObfDec24", bas)
            self.assertEqual((out / "notes.txt").read_text(
                encoding="utf-8"), "plain")
            # 對照表與還原驗證
            rmap = json.loads((out / "obfuscation_map.json")
                              .read_text(encoding="utf-8"))
            self.assertIn("ComputeTotal", rmap["global_rename"])
            vr = M.verify_obfuscation(str(src), str(out))
            self.assertTrue(vr["ok"], vr["failures"])
            self.assertGreater(vr["checks"], 0)

    def test_chr_mode(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = self._make_src(root)
            out = root / "out"
            M.obfuscate_vb_source_dir(str(src), str(out),
                                      string_mode="chr")
            bas = (out / "Module1.bas").read_text(encoding="utf-8")
            self.assertIn("ChrW$(", bas)
            self.assertNotIn("ObfDec24", bas)
            vr = M.verify_obfuscation(str(src), str(out))
            self.assertTrue(vr["ok"], vr["failures"])

    def test_verify_detects_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = self._make_src(root)
            out = root / "out"
            res = M.obfuscate_vb_source_dir(str(src), str(out))
            new_name = res["rename_map"]["global_rename"]["ComputeTotal"]
            bas = out / "Module1.bas"
            bas.write_text(bas.read_text(encoding="utf-8")
                           .replace(new_name, "ComputeTotal"),
                           encoding="utf-8")
            vr = M.verify_obfuscation(str(src), str(out))
            self.assertFalse(vr["ok"])

    def test_reject_same_or_nested_out(self):
        with tempfile.TemporaryDirectory() as td:
            src = self._make_src(Path(td))
            with self.assertRaises(ValueError):
                M.obfuscate_vb_source_dir(str(src), str(src))
            with self.assertRaises(ValueError):
                M.obfuscate_vb_source_dir(str(src), str(src / "sub"))


class TestCli(SchemeRestore):
    def _main(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = M.main(argv)
        return rc, buf.getvalue()

    def test_api_proto_cli(self):
        rc, out = self._main(["--api-proto", "MessageBox"])
        self.assertEqual(rc, 0)
        self.assertIn("MessageBoxA", out)
        rc, out = self._main(["--api-proto-list", "kernel32"])
        self.assertEqual(rc, 0)
        self.assertIn("GetTickCount", out)
        self.assertNotIn("MessageBoxA（user32", out)

    def test_obfuscate_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "src"
            src.mkdir()
            (src / "Module1.bas").write_text(BAS_SRC, encoding="utf-8")
            rc, out = self._main(["--obfuscate-src", str(src),
                                  "--obfuscate-out", str(root / "out")])
            self.assertEqual(rc, 0)
            self.assertIn("還原驗證: 通過", out)
            self.assertIn("不保證可編譯", out)
            rc, out = self._main(["--obfuscate-src", str(src),
                                  "--obfuscate-out", str(root / "out"),
                                  "--obfuscate-verify"])
            self.assertEqual(rc, 0)


class TestRealSample(SchemeRestore):
    SAMPLE = ROOT / "samples" / "badcodes_HardcodeVB_AddressOMatic.exe"

    def test_decompile_schemes_and_obfuscate(self):
        if not self.SAMPLE.exists():
            self.skipTest("真樣本不存在")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            counts = {}
            for label, scheme, fast in (("stack", "stack", False),
                                        ("nostack", "nostack", False),
                                        ("fast", "stack", True)):
                M.set_decompile_scheme(scheme, fast)
                a = M.analyze_vb6(str(self.SAMPLE))
                written = M.decompile_to_source(a, str(root / label))
                counts[label] = sum(
                    len(Path(f).read_bytes().splitlines())
                    for f in written
                    if Path(f).suffix.lower() in (".bas", ".frm", ".cls"))
            self.assertGreater(counts["stack"], 0)
            self.assertNotEqual(counts["stack"], counts["nostack"])
            # decompile 輸出原始碼實測混淆+還原
            M.set_decompile_scheme("stack", False)
            res = M.obfuscate_vb_source_dir(str(root / "stack"),
                                            str(root / "obf"))
            vr = M.verify_obfuscation(str(root / "stack"),
                                      str(root / "obf"))
            self.assertTrue(vr["ok"], vr["failures"])
            self.assertGreater(res["global_renamed"]
                               + res["local_renamed"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

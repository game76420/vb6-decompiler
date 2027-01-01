#!/usr/bin/env python3
# 第二十六輪 D 線測試：API 原型抽驗修正＋VB 語法檢查器
# （混淆產出編譯驗證替代路徑，非真 VB6 編譯）＋Fast 開關形狀。
# 整合前以 VB6_TOOL=reports/round26_d_work/vb6_tool.py 執行；
# 整合後移至 tests/test_round26_d.py。
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round26_d_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round26_d_work" / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r26d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r26d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class TestApiAuditFixes(unittest.TestCase):
    def test_seterrorinfo_returns_hresult(self):
        p = M.api_prototype("SetErrorInfo")
        self.assertEqual(p["kind"], "Function")
        self.assertEqual(p["return"], "Long")
        self.assertEqual(p["dll"], "oleaut32")
        self.assertEqual(len(p["params"]), 2)

    def test_wide_string_params_are_long_not_string(self):
        # LPCWSTR 參數以 VB String 宣告會被 ANSI 轉換，須 Long/StrPtr
        for name, params in (("SHObjectProperties",
                              ("lpObject", "lpPage")),
                             ("IsValidURL", ("szURL",))):
            p = M.api_prototype(name)
            by_name = {x["name"]: x for x in p["params"]}
            for pn in params:
                self.assertEqual(by_name[pn]["type"], "Long",
                                 f"{name}.{pn}")

    def test_point_by_value_convention_kept(self):
        # POINT 以值傳遞 = 2 個 Long（VB6 Declare 慣例，非錯誤）
        self.assertEqual(len(M.api_prototype("WindowFromPoint")
                             ["params"]), 2)
        self.assertEqual(len(M.api_prototype("ChildWindowFromPoint")
                             ["params"]), 3)

    def test_prototype_count_and_no_wide_string(self):
        self.assertEqual(len(M._API_PROTOTYPES), 1224)  # R35 C 擴充 1113->1224
        for name, p in M._API_PROTOTYPES.items():
            if name.endswith("W"):
                for prm in p["params"]:
                    self.assertNotEqual(prm["type"], "String",
                                        f"{name}.{prm['name']}")


GOOD = """VERSION 5.00
Begin VB.Form Form1
   Begin VB.CommandButton cmdOk
      Caption = "OK"
   End
End
Attribute VB_Name = "Form1"
Option Explicit
Private Declare Function GetTickCount Lib "kernel32" () As Long
Private Sub cmdOk_Click()
    Dim i As Long
    For i = 1 To 10
        If i > 5 Then
            MsgBox "big: " & i
        ElseIf i = 5 Then
            GoTo Done
        Else
            Debug.Print i
        End If
    Next i
Done:
    Select Case i
        Case 1, 2
            Debug.Print "low"
        Case Else
            Debug.Print Format(#12:01:00 AM#, "Hh:Nn")
    End Select
    Do While i < 20
        i = i + 1
        If i = 15 Then Exit Do
    Loop
    With cmdOk
        .Caption = "Done"
    End With
End Sub
Public Property Get Title() As String
    Title = "x"
End Property
Public Property Let Title(ByVal v As String)
End Property
"""


class TestVbSyntaxChecker(unittest.TestCase):
    def check(self, text):
        return M.validate_vb_syntax_text(text, "t.frm")

    def test_good_source_passes(self):
        r = self.check(GOOD)
        self.assertTrue(r["ok"], r["errors"])
        self.assertGreater(r["checks"], 20)

    def test_unclosed_if_detected(self):
        r = self.check("Sub A()\nIf True Then\nDebug.Print 1\nEnd Sub\n")
        self.assertFalse(r["ok"])
        self.assertTrue(any("未閉合" in e or "無對應" in e
                            for e in r["errors"]), r["errors"])

    def test_end_if_without_if_detected(self):
        r = self.check("Sub A()\nEnd If\nEnd Sub\n")
        self.assertFalse(r["ok"])

    def test_unterminated_string_detected(self):
        r = self.check('Sub A()\nMsgBox "abc\nEnd Sub\n')
        self.assertFalse(r["ok"], r)

    def test_missing_goto_label_detected(self):
        r = self.check("Sub A()\nGoTo Nowhere\nEnd Sub\n")
        self.assertFalse(r["ok"])
        self.assertTrue(any("標籤不存在" in e for e in r["errors"]))

    def test_duplicate_proc_detected_property_pair_ok(self):
        r = self.check("Sub A()\nEnd Sub\nSub A()\nEnd Sub\n")
        self.assertFalse(r["ok"])
        r2 = self.check(GOOD)  # Property Get/Let 同名合法
        self.assertTrue(r2["ok"], r2["errors"])

    def test_declare_without_lib_detected(self):
        r = self.check("Private Declare Function Foo () As Long\n")
        self.assertFalse(r["ok"])

    def test_case_outside_select_detected(self):
        r = self.check("Sub A()\nCase 1\nEnd Sub\n")
        self.assertFalse(r["ok"])

    def test_designer_unbalanced_detected(self):
        r = self.check("Begin VB.Form Form1\n   Begin VB.Label L1\n"
                       "   End\nSub A()\nEnd Sub\n")
        self.assertFalse(r["ok"])

    def test_obfuscated_output_passes_and_undefined_ref_fails(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"; out = Path(td) / "out"
            src.mkdir()
            (src / "Module1.bas").write_text(
                'Attribute VB_Name = "Module1"\n'
                "Public Function Greet(ByVal who As String) As String\n"
                '    Dim msg As String\n'
                '    msg = "Hello " & who\n'
                "    Greet = msg\n"
                "End Function\n"
                "Public Sub Main()\n"
                '    MsgBox Greet("World")\n'
                "End Sub\n", encoding="utf-8")
            M.obfuscate_vb_source_dir(str(src), str(out))
            vr = M.verify_obfuscation(str(src), str(out))
            self.assertTrue(vr["ok"], vr["failures"])
            self.assertIn("syntax", vr)
            self.assertTrue(vr["syntax"]["ok"], vr["syntax"])
            self.assertIn("非真 VB6 編譯", vr["syntax"]["note"])
            # 破壞：引用未定義的混淆全域名須被抓
            bad = Path(td) / "bad"; bad.mkdir()
            (bad / "Module1.bas").write_text(
                "Public Sub Main()\n    MsgBox ObfG9999()\nEnd Sub\n",
                encoding="utf-8")
            r = M.validate_vb_syntax_dir(str(bad))
            self.assertFalse(r["ok"])
            self.assertTrue(any("無定義" in e for e in r["errors"]))


    def test_interleaved_if_select_detected(self):
        # 反編譯產出實例形狀：If 與 Select Case 交錯閉合
        r = self.check(
            "Sub A()\nSelect Case x\nCase 1\nIf y Then\n"
            "Case 0\nEnd Select\nEnd If\nEnd Sub\n")
        self.assertFalse(r["ok"])

    def test_verify_differential_preexisting_syntax(self):
        # 來源本身語法錯誤不算混淆失敗；完整清單仍揭露
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"; out = Path(td) / "out"
            src.mkdir()
            (src / "Module1.bas").write_text(
                'Attribute VB_Name = "Module1"\n'
                "Public Sub Broken()\n"
                "    Select Case x\n    Case 1\n    If y Then\n"
                "    Case 0\n    End Select\n    End If\n"
                "End Sub\n", encoding="utf-8")
            M.obfuscate_vb_source_dir(str(src), str(out))
            vr = M.verify_obfuscation(str(src), str(out))
            self.assertTrue(vr["ok"], vr["failures"])
            self.assertFalse(vr["syntax"]["ok"])
            self.assertFalse(vr["syntax_source"]["ok"])
            self.assertEqual(len(vr["syntax"]["errors"]),
                             len(vr["syntax_source"]["errors"]))


class TestFastSwitchShape(unittest.TestCase):
    def tearDown(self):
        M.set_decompile_scheme("stack", False)

    def test_fast_flag_roundtrip(self):
        M.set_decompile_scheme("stack", True)
        self.assertEqual(M.get_decompile_scheme(), ("stack", True))
        self.assertGreaterEqual(len(M.FAST_SKIPPED_ANALYSES), 5)
        M.set_decompile_scheme("stack", False)
        self.assertEqual(M.get_decompile_scheme(), ("stack", False))


if __name__ == "__main__":
    unittest.main()

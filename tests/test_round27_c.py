#!/usr/bin/env python3
# 第二十七輪 C 線測試：API 參數逐支核對修正（MessageBoxA/W
# VB 名碰撞）＋混淆器真編譯驗證路徑（編譯前檢查清單＋Windows
# 一鍵診斷產生器；明標非真編譯、本機無 Wine 未真編譯）。
# 整合前：VB6_TOOL=reports/round27_c_work/vb6_tool.py 執行；
# 整合後放 tests/，預設對 work/vb6_tool.py（開發副本不存在時）
# 或以 VB6_TOOL=work/vb6_tool.py 指定。
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent if HERE.name == "round27_c_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round27_c_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round27_c_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r27c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r27c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()

GOOD_BAS = (
    'Attribute VB_Name = "Module1"\n'
    "Option Explicit\n"
    'Private Declare Function GetTickCount Lib "kernel32" '
    "() As Long\n"
    "Public Sub Main()\n"
    '    MsgBox "tick " & GetTickCount()\n'
    "End Sub\n")


class TestApiParamAuditFixes(unittest.TestCase):
    def test_messagebox_a_w_vb_names_distinct(self):
        # R27 C 真錯誤修正：A/W 原皆映射 VB 名 MessageBox，
        # 同模組同時宣告重名；W 版保留全名
        a = M.api_prototype("MessageBoxA")
        w = M.api_prototype("MessageBoxW")
        self.assertEqual(a["vb_name"], "MessageBox")
        self.assertEqual(a["alias"], "MessageBoxA")
        self.assertEqual(w["vb_name"], "MessageBoxW")
        self.assertIsNone(w["alias"])
        self.assertNotEqual(M.api_declare_line("MessageBoxA"),
                            M.api_declare_line("MessageBoxW"))
        self.assertIn("Function MessageBoxW Lib",
                      M.api_declare_line("MessageBoxW"))
        # 查詢：通用名 -> A 版，全名 -> W 版
        self.assertEqual(M.api_prototype("MessageBox")["name"],
                         "MessageBoxA")
        self.assertEqual(M.api_prototype("MessageBoxW")["name"],
                         "MessageBoxW")
        # 字串參數：A 版 String、W 版 Long（StrPtr）
        self.assertEqual(a["params"][1]["type"], "String")
        self.assertEqual(w["params"][1]["type"], "Long")

    def test_no_vb_name_collisions_in_library(self):
        seen = {}
        for name, p in M._API_PROTOTYPES.items():
            key = p["vb_name"].lower()
            self.assertNotIn(key, seen,
                             f"{name} 與 {seen.get(key)} VB 名碰撞")
            seen[key] = name
        self.assertEqual(len(M._API_PROTOTYPES), 1224)  # R35 C 擴充 1113->1224

    def test_audited_conventions_kept(self):
        # 逐支稽核裁決為慣例、不修的代表項
        sm = M.api_prototype("SendMessageA")
        lparam = [x for x in sm["params"]
                  if x["name"] == "lParam"][0]
        self.assertEqual((lparam["type"], lparam["byval"]),
                         ("Any", False))  # API Viewer 慣例
        wc = M.api_prototype("WriteConsoleA")
        buf = [x for x in wc["params"]
               if x["name"] == "lpBuffer"][0]
        self.assertEqual(buf["type"], "String")  # ANSI 文字緩衝
        self.assertEqual(
            M.api_prototype("GetTickCount64")["return"],
            "Currency")  # 64 位元回傳同寬慣例
        self.assertEqual(len(M.api_prototype("WindowFromPoint")
                             ["params"]), 2)  # POINT 拆 2 Long
        # W 版函式不得有 String 參數（寬字串 ANSI 轉換錯誤）
        for name, p in M._API_PROTOTYPES.items():
            if name.endswith("W"):
                for prm in p["params"]:
                    self.assertNotEqual(prm["type"], "String",
                                        f"{name}.{prm['name']}")


class TestCompileEnvCheck(unittest.TestCase):
    def test_env_check_shape_and_no_execution(self):
        env = M.vb6_compile_env_check()
        for key in ("platform", "is_windows", "wine",
                    "vb6_exe_found", "can_true_compile_here",
                    "reasons", "note"):
            self.assertIn(key, env)
        self.assertIn("未執行", env["note"])
        if not env["is_windows"] and not env["wine"]:
            self.assertFalse(env["can_true_compile_here"])
            self.assertTrue(env["reasons"])


class TestPrecompileChecklist(unittest.TestCase):
    def _project(self, td, vbp_extra="", bas=GOOD_BAS,
                 vbp=True):
        src = Path(td) / "proj"
        src.mkdir()
        (src / "Module1.bas").write_text(bas, encoding="utf-8")
        if vbp:
            (src / "Project1.vbp").write_text(
                "Type=Exe\nModule=Module1; Module1.bas\n"
                'Startup="Sub Main"\n' + vbp_extra,
                encoding="utf-8")
        return src

    def test_good_project_passes_not_true_compile(self):
        with tempfile.TemporaryDirectory() as td:
            src = self._project(td)
            r = M.vb6_precompile_checklist(str(src))
            self.assertTrue(r["ok"], r["items"])
            self.assertEqual(r["counts"]["fail"], 0)
            self.assertFalse(r["true_compile"])
            self.assertIn("非真 VB6 編譯", r["note"])
            names = {i["name"] for i in r["items"]}
            self.assertIn("專案檔 .vbp", names)
            self.assertIn("VB 語法/結構檢查", names)
            self.assertIn("本機真編譯環境", names)

    def test_missing_referenced_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            src = self._project(
                td, vbp_extra="Form=Missing.frm\n")
            r = M.vb6_precompile_checklist(str(src))
            self.assertFalse(r["ok"])
            self.assertTrue(any(
                i["status"] == "fail" and "Missing.frm" in
                i["detail"] for i in r["items"]), r["items"])

    def test_no_vbp_is_warn_not_fail(self):
        with tempfile.TemporaryDirectory() as td:
            src = self._project(td, vbp=False)
            r = M.vb6_precompile_checklist(str(src))
            self.assertTrue(r["ok"], r["items"])
            self.assertTrue(any(
                i["name"] == "專案檔 .vbp"
                and i["status"] == "warn" for i in r["items"]))

    def test_missing_frx_and_syntax_error_fail(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proj"; src.mkdir()
            (src / "Form1.frm").write_text(
                "VERSION 5.00\nBegin VB.Form Form1\n"
                '   Picture = "Form1.frx":0000\nEnd\n'
                'Attribute VB_Name = "Form1"\n'
                "Private Sub Form_Load()\n"
                "    If True Then\n"
                "End Sub\n", encoding="utf-8")
            r = M.vb6_precompile_checklist(str(src))
            self.assertFalse(r["ok"])
            details = " ".join(i["detail"] for i in r["items"]
                               if i["status"] == "fail")
            self.assertIn("Form1.frx", details)

    def test_frx_case_insensitive(self):
        # Windows 檔名不分大小寫：REALCALC.FRX vs Realcalc.frx
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proj"; src.mkdir()
            (src / "REALCALC.FRX").write_bytes(b"\x00")
            (src / "Realcalc.frm").write_text(
                "VERSION 5.00\nBegin VB.Form Form1\n"
                '   Picture = "Realcalc.frx":0000\nEnd\n'
                'Attribute VB_Name = "Form1"\n',
                encoding="utf-8")
            r = M.vb6_precompile_checklist(str(src))
            self.assertTrue(r["ok"], r["items"])

    def test_obfuscated_output_checklist(self):
        with tempfile.TemporaryDirectory() as td:
            src = self._project(td)
            out = Path(td) / "obf"
            M.obfuscate_vb_source_dir(str(src), str(out))
            r = M.vb6_precompile_checklist(str(out))
            self.assertTrue(r["ok"], r["items"])
            self.assertTrue(any(
                i["name"] == "混淆對照表"
                and i["status"] == "warn" for i in r["items"]))


class TestCompileDiagnosticWriter(unittest.TestCase):
    def test_write_diagnostic_files(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "diag"
            r = M.write_vb6_compile_diagnostic(str(out))
            self.assertFalse(r["true_compile"])
            self.assertIn("尚未真編譯", r["note"])
            bat = Path(r["bat"]).read_bytes()
            self.assertIn(b"\r\n", bat)  # Windows CRLF
            text = bat.decode("ascii")
            self.assertIn("/make", text)
            self.assertIn("VB6_EXE", text)
            self.assertIn("VB6_compile_report.txt", text)
            self.assertIn("does NOT run the compiled exe", text)
            readme = Path(r["readme"]).read_text(
                encoding="utf-8-sig")
            self.assertIn("真編譯", readme)
            self.assertIn("不執行編譯出的 exe", readme)
            self.assertIn("不打包", readme)


class TestCli(unittest.TestCase):
    def test_cli_help_and_env_and_diagnostic(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with self.assertRaises(SystemExit) as cm:
                M.main(["--help"])
        self.assertEqual(cm.exception.code, 0)
        help_text = buf.getvalue()
        for opt in ("--vb-precompile-check",
                    "--vb-compile-env-check",
                    "--write-vb6-compile-diagnostic"):
            self.assertIn(opt, help_text)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = M.main(["--vb-compile-env-check"])
        self.assertEqual(rc, 0)
        self.assertIn("可在此真編譯", buf.getvalue())
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proj"; src.mkdir()
            (src / "Module1.bas").write_text(
                GOOD_BAS, encoding="utf-8")
            (src / "Project1.vbp").write_text(
                "Type=Exe\nModule=Module1; Module1.bas\n"
                'Startup="Sub Main"\n', encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = M.main(["--vb-precompile-check", str(src)])
            self.assertEqual(rc, 0, buf.getvalue())
            self.assertIn("編譯前檢查清單", buf.getvalue())
            self.assertIn("非真 VB6 編譯", buf.getvalue())
            diag = Path(td) / "diag"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = M.main(["--write-vb6-compile-diagnostic",
                             str(diag)])
            self.assertEqual(rc, 0, buf.getvalue())
            self.assertTrue(
                (diag / "VB6_compile_check.bat").exists())


if __name__ == "__main__":
    unittest.main()

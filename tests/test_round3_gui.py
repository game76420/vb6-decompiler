#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三輪 GUI 邏輯測試：專案樹分組 / 程序搜尋 / Code 檢視可用性 /
語法著色 / HEX 唯讀檢視 / 字串・匯入篩選 / 狀態列 / 程序清單匯出。
只測純函式與資料組裝，不依賴顯示；tkinter 無顯示時 GUI 煙霧測試 skip。
不執行任何樣本 exe（合成資料為主，樣本僅靜態 analyze）。"""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r3gui", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r3gui"] = m
spec.loader.exec_module(m)


def make_analysis(native=False):
    form = m.VBForm(name="frmMain", caption="主表單")
    form.controls = [
        m.VBControl(name="cmdGo", class_name="VB.CommandButton", caption="開始"),
        m.VBControl(name="txtName", class_name="VB.TextBox"),
    ]
    form.event_handlers = ["cmdGo_Click", "Form_Load"]
    ctl_form = m.VBForm(name="ctlWidget")
    objects = [
        m.VBObject(0, "frmMain", 2, ["cmdGo_Click", "Form_Load"],
                   0, "Form", [0x401000, 0x401100], 0),
        m.VBObject(1, "ctlWidget", 1, ["UserControl_Initialize"],
                   0, "UserControl", [0x402000], 0),
        m.VBObject(2, "modUtil", 2, ["Helper", "DoWork"],
                   0, "Module", [0x403000, 0x403100], 0),
        m.VBObject(3, "clsThing", 1, ["Run"], 0, "Class", [0x404000], 0),
        m.VBObject(4, "frmOrphan", 1, ["Form_Load"], 0, "Form", [0x405000], 0),
    ]
    a = m.VBAnalysis(path="C:/demo/Demo.exe", pe=None)  # type: ignore[arg-type]
    a.forms = [form, ctl_form]
    a.objects = objects
    a.project_name = "Demo"
    a.strings = [(0x100, "Hello"), (0x200, "hello world"), (0x300, "其他")]
    a.api_imports = [("kernel32", "CreateFileA"), ("kernel32", "CloseHandle"),
                     ("user32", "MessageBoxA")]
    a.project_info = m.ProjectInfo(
        version=0, object_table_va=0, code_start_va=0, code_end_va=0,
        data_size=0, native_code_va=0x401000 if native else 0,
        external_table_va=0, external_count=0, path_info="",
        file_offset=0, is_native=native)
    return a


class TestProjectGroups(unittest.TestCase):
    def test_groups_order_and_counts(self):
        g = m.gui_project_groups(make_analysis())
        self.assertEqual(list(g), list(m.GUI_PROJECT_GROUPS))
        self.assertEqual([i.name for _k, i in g["Forms"]],
                         ["frmMain", "frmOrphan"])  # 無表單的 Form 物件也列入
        self.assertEqual([i.name for _k, i in g["UserControls"]], ["ctlWidget"])
        self.assertEqual([i.name for _k, i in g["Modules"]], ["modUtil"])
        self.assertEqual([i.name for _k, i in g["Classes"]], ["clsThing"])
        self.assertEqual(g["Procedures"], [])  # 懶載入佔位

    def test_object_group_hint_priority(self):
        a = make_analysis()
        by_name = {o.name: o for o in a.objects}
        self.assertEqual(m.gui_object_group(by_name["modUtil"]), "Modules")
        self.assertEqual(m.gui_object_group(by_name["ctlWidget"]), "UserControls")
        self.assertTrue(m.gui_is_usercontrol_name("ctlX"))
        self.assertFalse(m.gui_is_usercontrol_name("frmMain"))


class TestProceduresAndSearch(unittest.TestCase):
    def test_all_procedures(self):
        procs = m.gui_all_procedures(make_analysis())
        self.assertEqual(len(procs), 7)
        self.assertEqual(procs[0], {"object": "frmMain", "method": "cmdGo_Click",
                                    "va": 0x401000, "group": "Forms"})

    def test_search_kinds(self):
        a = make_analysis()
        hits = m.gui_search_procedures(a, "cmdgo")
        kinds = {h["kind"] for h in hits}
        self.assertIn("procedure", kinds)
        self.assertIn("control", kinds)
        self.assertIn("event", kinds)
        self.assertEqual(m.gui_search_procedures(a, ""), [])
        self.assertEqual(m.gui_search_procedures(a, "不存在xyz"), [])
        self.assertLessEqual(len(m.gui_search_procedures(a, "o", limit=3)), 3)

    def test_procedure_list_text(self):
        text = m.gui_procedure_list_text(make_analysis())
        self.assertIn("frmMain.cmdGo_Click\t0x00401000\tForms", text)
        self.assertIn("自有格式", text)


class TestCodeViewAvailability(unittest.TestCase):
    def test_pcode_file(self):
        av = m.gui_code_view_availability(make_analysis(native=False))
        self.assertTrue(av["vb"][0])
        self.assertTrue(av["pcode"][0])
        self.assertFalse(av["native"][0])
        self.assertIn("P-Code", av["native"][1])

    def test_native_file(self):
        av = m.gui_code_view_availability(make_analysis(native=True))
        self.assertTrue(av["native"][0])
        self.assertFalse(av["pcode"][0])

    def test_no_analysis(self):
        av = m.gui_code_view_availability(None)
        self.assertTrue(all(not ok for ok, _ in av.values()))


class TestSyntaxSpans(unittest.TestCase):
    def test_vb_spans(self):
        text = 'Private Sub cmdGo_Click()\n    MsgBox "hi" &H10 \' 註解\nEnd Sub'
        spans = m.gui_syntax_spans(text, "vb")
        tags = {(ln, tag) for ln, _a, _b, tag in spans}
        self.assertIn((0, "proc"), tags)
        self.assertIn((0, "keyword"), tags)
        self.assertIn((1, "string"), tags)
        self.assertIn((1, "number"), tags)
        self.assertIn((1, "comment"), tags)
        # 字串內的關鍵字不著色、註解內的引號不開字串
        spans2 = m.gui_syntax_spans('x = "Dim" \' "If', "vb")
        self.assertEqual([t for _l, _a, _b, t in spans2], ["string", "comment"])

    def test_asm_and_pcode_spans(self):
        spans = m.gui_syntax_spans("0x00401000:  push ebp  ; kernel32.CreateFileA",
                                   "native")
        tags = {t for _l, _a, _b, t in spans}
        self.assertTrue({"address", "opcode", "comment"} <= tags)
        spans = m.gui_syntax_spans("00401000  LitStr \"abc\" ; 載入", "pcode")
        tags = {t for _l, _a, _b, t in spans}
        self.assertTrue({"address", "opcode", "string", "comment"} <= tags)

    def test_line_limit(self):
        text = "\n".join(["Dim x"] * 10)
        spans = m.gui_syntax_spans(text, "vb", max_lines=3)
        self.assertTrue(all(ln < 3 for ln, _a, _b, _t in spans))


class TestHex(unittest.TestCase):
    def test_dump(self):
        out = m.gui_hex_dump(b"MZ\x90\x00hello", 0, 16)
        self.assertTrue(out.startswith("00000000  4D 5A 90 00"))
        self.assertIn("|MZ..hello|", out)
        self.assertEqual(m.gui_hex_dump(b""), "(無資料)")
        # offset 超界夾限不崩潰
        self.assertIn("00000003", m.gui_hex_dump(b"abcd", 999, 16))

    def test_search_hex_and_text(self):
        data = b"xxMZyyMZzz"
        self.assertEqual(m.gui_hex_search(data, "4D 5A"), [2, 6])
        self.assertEqual(m.gui_hex_search(data, "4d5a"), [2, 6])
        self.assertEqual(m.gui_hex_search(data, "yy"), [4])
        self.assertEqual(m.gui_hex_search(data, ""), [])
        self.assertEqual(m.gui_hex_search(data, "QQ"), [])


class TestListsAndStatus(unittest.TestCase):
    def test_filter_strings(self):
        a = make_analysis()
        rows, total = m.gui_filter_strings(a.strings, "hello")
        self.assertEqual((len(rows), total), (2, 2))
        rows, total = m.gui_filter_strings(a.strings, "", limit=2)
        self.assertEqual((len(rows), total), (2, 3))

    def test_import_groups(self):
        a = make_analysis()
        groups = m.gui_import_groups(a.api_imports)
        self.assertEqual(groups["kernel32"], ["CreateFileA", "CloseHandle"])
        groups = m.gui_import_groups(a.api_imports, "message")
        self.assertEqual(groups, {"user32": ["MessageBoxA"]})

    def test_status_text(self):
        text = m.gui_status_text(make_analysis(), "frmMain.cmdGo_Click")
        for frag in ("Demo", "P-Code", "表單 2", "物件 5", "方法 7",
                     "字串 3", "匯入 3", "frmMain.cmdGo_Click"):
            self.assertIn(frag, text)
        self.assertIn("Native", m.gui_status_text(make_analysis(native=True)))
        self.assertIn("就緒", m.gui_status_text(None))


class TestRealSampleStatic(unittest.TestCase):
    """真樣本靜態 analyze（不執行）：分組/搜尋/狀態列與 GUI 資料一致。"""

    def test_wbloggar_groups(self):
        sample = (Path(__file__).resolve().parent.parent
                  / "samples" / "b_wbloggar.exe")
        if not sample.exists():
            self.skipTest("樣本不存在")
        a = m.analyze_vb6(str(sample))
        g = m.gui_project_groups(a)
        # 第五輪口徑修正：HtmlEdit 分類為 UserControl，Forms 21->20 + UC 1
        self.assertEqual(len(g["Forms"]), 20)
        self.assertEqual(len(g["UserControls"]), 1)
        self.assertGreater(len(g["Modules"]), 0)
        self.assertGreater(len(g["Classes"]), 0)
        self.assertTrue(m.gui_code_view_availability(a)["pcode"][0])
        hits = m.gui_search_procedures(a, "Form_Load")
        self.assertTrue(any(h["kind"] == "procedure" for h in hits))


class TestGuiSmoke(unittest.TestCase):
    def test_tkinter_available_or_skip(self):
        if not os.environ.get("DISPLAY"):
            self.skipTest("無 DISPLAY，略過 GUI 煙霧測試")
        try:
            import tkinter as tk
        except ImportError:
            self.skipTest("無 tkinter")
        root = tk.Tk()
        root.withdraw()
        root.destroy()


if __name__ == "__main__":
    unittest.main()

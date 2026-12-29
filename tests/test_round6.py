#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第六輪測試：VB5 真樣本、Native thunk 身分、敘述渲染、Tracing。
樣本僅靜態 analyze，絕不執行；Lite/原始碼僅作 ground-truth 斷言。"""
import importlib.util
import os
import re
import struct
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r6", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r6"] = m
spec.loader.exec_module(m)

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
_CACHE = {}


def analyze(name):
    if name not in _CACHE:
        p = SAMPLES / name
        if not p.exists():
            raise unittest.SkipTest(f"樣本不存在 {name}")
        _CACHE[name] = m.analyze_vb6(str(p))
    return _CACHE[name]


def method_va(a, obj_name, meth_name):
    for o in a.objects:
        if o.name == obj_name:
            for name, va in zip(o.method_names or [], o.proc_code_vas or []):
                if name == meth_name:
                    return va
    return None


def ins(offset, name, operands=b"", opcode=0):
    return m.TraceInsn(offset=offset, opcode=opcode,
                       size=1 + len(operands), name=name,
                       operands=operands, text=name)


def w(v):
    return struct.pack("<H", v & 0xFFFF)


class TestVB5(unittest.TestCase):
    def test_vb5_samples_detect_and_classify(self):
        expect = {
            "vb5_pcode_SFTHVR32.ocx": ("clsDrawPictures", "Class"),
            "vb5_native_bw5z397s.ocx": ("MaqZip", "UserControl"),
        }
        for name in ("vb5_pcode_SFTHVR32.ocx", "vb5_native_Mapedit.exe",
                     "vb5_native_aimwas.exe", "vb5_native_bw5z397s.ocx"):
            a = analyze(name)
            self.assertEqual(a.vb_runtime, "VB5", name)
            self.assertTrue(a.objects, name)
            if name in expect:
                obj_name, kind = expect[name]
                obj = next(o for o in a.objects if o.name == obj_name)
                self.assertEqual(obj.object_type_hint, kind, name)

    def test_classify_version_parameter(self):
        self.assertEqual(
            m.classify_object_kind("clsX", 0x18003, [], runtime="VB5"),
            "Class")
        self.assertEqual(
            m.classify_object_kind("frmX", 0x18003, [], runtime="VB6"),
            "Form")
        self.assertEqual(
            m.classify_object_kind("MaqZip", 0x1DA843, []), "UserControl")
        # 0x40 遮罩不可全域：VB6 0x18041 不得變 Module
        self.assertNotEqual(
            m.classify_object_kind("X", 0x18041, [], runtime="VB6"),
            "Module")

    def test_vb5_opcode_table_subset(self):
        vb6 = m.pcode_ops_for_runtime("VB6")
        vb5 = m.pcode_ops_for_runtime("VB5")
        self.assertEqual(len(vb6) - len(vb5), 20)
        for op in m.VB6_ONLY_OPCODES:
            self.assertIn(op, vb6)
            self.assertNotIn(op, vb5)
        code = bytes([0xFF, 0x3D, 0, 0, 0, 0, 0, 0])
        self.assertTrue(m.disassemble_pcode(code, runtime="VB5")[0]
                        .name.startswith("Unk_"))
        self.assertEqual(m.disassemble_pcode(code, runtime="VB6")[0].name,
                         "VarLateMemLdRfVar")

    def test_vb5_ordinal_table(self):
        self.assertEqual(len(m.MSVBVM50_ORDINALS), 600)
        self.assertEqual(m.resolve_msvbvm_name("#110", runtime="VB5"),
                         "__vbaStrErrVarCopy")
        self.assertNotEqual(m.resolve_msvbvm_name("#110", runtime="VB6"),
                            "__vbaStrErrVarCopy")
        self.assertEqual(
            m.resolve_msvbvm_name("#110", dll="MSVBVM50.DLL"),
            "__vbaStrErrVarCopy")

    def test_load_msvbvm50_dispatch(self):
        dll = TOOL.parent / "msvbvm50.dll"
        if not dll.exists():
            self.skipTest("msvbvm50.dll 不在工具旁")
        self.assertTrue(m.load_msvbvm50(str(dll)))
        self.assertEqual(len(m._MSVBVM50_DISPATCH), 1332)
        self.assertEqual(m.msvbvm50_handler_va(0xFF3D),
                         m._MSVBVM50_INVALID_HANDLER)
        self.assertEqual(m.msvbvm_handler_va(0xFF3D, runtime="VB5"),
                         m._MSVBVM50_INVALID_HANDLER)

    def test_project_info_path_utf16(self):
        a = analyze("vb5_native_Mapedit.exe")
        self.assertIn("Mapedit.vbp", a.project_info.path_info)
        self.assertTrue(a.project_info.path_info.startswith("*\\A"))

    def test_vb5_pcode_unknown_rate(self):
        a = analyze("vb5_pcode_SFTHVR32.ocx")
        unk = tot = 0
        for o in a.objects:
            for va in o.proc_code_vas or []:
                if not va:
                    continue
                code, base = m.extract_pcode_for_method(a.pe, va)
                if not code:
                    continue
                insns = m.disassemble_pcode(code, base, runtime="VB5")
                u, t = m.pcode_unknown_stats(insns)
                unk += u
                tot += t
        self.assertGreater(tot, 1000)
        self.assertLess(unk / tot, 0.001)


class TestNativeMapping(unittest.TestCase):
    def test_wbloggar_accessor_names(self):
        a = analyze("b_wbloggar.exe")
        # UndoRedo 六支欄位 accessor（第五輪缺名構成之一）
        self.assertIsNotNone(method_va(a, "UndoRedo", "SelStartGet"))
        self.assertIsNotNone(method_va(a, "UndoRedo", "TextPut"))
        self.assertEqual(method_va(a, "frmPost", "cmdMore_Click"),
                         0x47FCC4)

    def test_sovereign_native_alignment(self):
        a = analyze("Sovereign_Sovereign.exe")
        self.assertEqual(method_va(a, "menuForm", "Form_Load"), 0x4E5690)
        # 公開在前對齊後錯位歸零的代表：cwSovereign 公開方法
        vas = [va for o in a.objects if o.name == "cwSovereign"
               for va in (o.proc_code_vas or []) if va]
        self.assertTrue(vas)

    def test_extraflv_sink_dual_candidate(self):
        a = analyze("tw_ExtraFLV.exe")
        # OI+0x50==1 物件（ExtraButton/ExtraTab）sink 雙候選修復後
        # 內部事件應有命名（非全 UnknownEvent）
        names = [n for o in a.objects
                 if o.name in ("ExtraButton", "ExtraTab")
                 for n in (o.method_names or [])]
        self.assertTrue(any("_" in n and "UnknownEvent" not in n
                            for n in names))

    def test_property_kinds_class_only(self):
        a = analyze("tw_ExtraFLV.exe")
        for o in a.objects:
            kinds = getattr(o, "_property_kinds", {})
            if o.object_type_hint != "Class":
                self.assertEqual(kinds, {}, o.name)
        class_kinds = [getattr(o, "_property_kinds", {})
                       for o in a.objects
                       if o.object_type_hint == "Class"]
        self.assertTrue(any(class_kinds))

    def test_stub_classification_forms(self):
        a = analyze("b_wbloggar.exe")
        forms = set()
        for o in a.objects:
            for st in m._vtable_stubs(a.pe, o):
                forms.add(st["form"])
        self.assertIn("accessor81", forms)
        self.assertIn("wrapper58_global", forms)


class TestRendering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = analyze("b_wbloggar.exe")

    def test_cmdmore_show_statement(self):
        code = m.get_procedure_code(self.a, "frmPost", "cmdMore_Click")
        self.assertIn("frmAdvanced.Show vbModal, Me", code)

    def test_show_hide_msgbox_identifiers(self):
        cases = [
            ("frmLogin", "mnuEdit_Click", "frmAccount.Show vbModal, Me"),
            ("frmCustom", "ShowForm", "Me.Show vbModal, frmPost"),
            ("frmPost", "cmdCategories_Click", "frmCategories.Show vbModal"),
            ("frmImage", "cmdButton_Click", "Me.Hide"),
            ("frmImage", "cmdButton_Click", "vbInformation"),
        ]
        for obj, meth, expect in cases:
            code = m.get_procedure_code(self.a, obj, meth) or ""
            self.assertIn(expect, code, f"{obj}.{meth}")

    def test_msgbox_const_name(self):
        self.assertEqual(m.msgbox_const_name(64), "vbInformation")
        self.assertEqual(m.msgbox_const_name(0), "vbOKOnly")
        self.assertEqual(m.msgbox_const_name(1 + 32),
                         "vbOKCancel + vbQuestion")
        self.assertIsNone(m.msgbox_const_name(9999))


class TestTracingSemantics(unittest.TestCase):
    def test_arithmetic_and_store(self):
        seq = [ins(0, "LitI2_Byte", bytes([6])),
               ins(2, "LitI2_Byte", bytes([7])),
               ins(4, "MulI2"), ins(5, "FStI2", w(0xFF70)),
               ins(8, "FLdI2", w(0xFF70)), ins(11, "ExitProcI2")]
        r = m.trace_pcode(seq, m.TraceConfig(proc_name="t"))
        self.assertEqual(r.status, "exited")
        self.assertEqual(r.return_value, 42)

    def test_branch_and_string_concat(self):
        seq = [ins(0, "LitStr", w(1)), ins(3, "LitStr", w(2)),
               ins(6, "ConcatStr"), ins(7, "FStStr", w(0xFF70)),
               ins(10, "LitI2_Byte", bytes([0])),
               ins(12, "BranchF", w(18)),
               ins(15, "LitI2_Byte", bytes([1])), ins(17, "PopAd"),
               ins(18, "ExitProcHresult")]
        cfg = m.TraceConfig(
            litstr_resolver=lambda i: {1: "繁體", 2: "中文"}.get(i))
        r = m.trace_pcode(seq, cfg)
        self.assertEqual(r.final_frame[0xFF70], "繁體中文")

    def test_for_next_loop(self):
        seq = [ins(0, "LitI4", struct.pack("<i", 0)),
               ins(5, "FLdRfVar", w(0xFF78)),
               ins(8, "LitI4", struct.pack("<i", 2)),
               ins(13, "ForI4", w(0xFF68) + w(40)),
               ins(19, "FLdI2", w(0xFF70)),
               ins(22, "ILdRf", w(0xFF78)), ins(25, "AddI4"),
               ins(26, "FStI2", w(0xFF70)),
               ins(29, "FLdRfVar", w(0xFF78)),
               ins(32, "NextI4", w(0xFF68) + w(19)),
               ins(38, "LargeBos", bytes([0])),
               ins(40, "ExitProcHresult")]
        r = m.trace_pcode(seq, m.TraceConfig(initial_frame={0xFF70: 0}))
        self.assertEqual(r.status, "exited")
        self.assertEqual(r.final_frame[0xFF70], 3)
        self.assertEqual(r.final_frame[0xFF78], 3)

    def test_on_error_resume_next(self):
        seq = [ins(0, "OnErrorGoto", w(0xFFFF)),
               ins(3, "LitI2_Byte", bytes([1])),
               ins(5, "LitI2_Byte", bytes([0])), ins(7, "IDvI2"),
               ins(8, "ExitProcHresult")]
        r = m.trace_pcode(seq)
        self.assertEqual(r.status, "exited")
        self.assertEqual(r.on_error_state, "Resume Next")

    def test_step_limit_loop_protection(self):
        r = m.trace_pcode([ins(0, "Branch", w(0))],
                          m.TraceConfig(max_steps=50))
        self.assertEqual(r.status, "step_limit")
        self.assertEqual(r.step_count, 50)

    def test_vcall_stub_dest_ref(self):
        seq = [ins(0, "FLdRfVar", w(0xFF72)),
               ins(3, "LitI2_Byte", bytes([2])),
               ins(5, "FLdPrThis"),
               ins(6, "VCallHresult", w(0x0138) + w(0x0013)),
               ins(11, "ExitProcHresult")]
        cfg = m.TraceConfig(stub_specs={
            "VCallHresult:0x0138:0x0013": m.StubSpec(
                argc=1, dest_ref=True, return_value=-1,
                label="Selected(c) get")})
        r = m.trace_pcode(seq, cfg)
        self.assertEqual(r.final_frame[0xFF72], -1)
        self.assertEqual(r.stub_calls[0].args, [2])
        self.assertIn("模擬值", repr(r.stub_calls[0]))

    def test_stub_return_queue(self):
        seq = [ins(i * 5, "ImpAdCallI2", w(0x10) + w(0))
               for i in range(3)] + [ins(15, "ExitProcHresult")]
        cfg = m.TraceConfig(stub_specs={
            "ImpAdCallI2:0x0010": m.StubSpec(
                argc=0, return_value=[10, 20, 30], label="Seq")})
        r = m.trace_pcode(seq, cfg)
        self.assertEqual([c.return_value for c in r.stub_calls],
                         [10, 20, 30])

    def test_cmdmore_trace_acceptance(self):
        a = analyze("b_wbloggar.exe")
        r, err = m.run_trace_for_target(a, "frmPost.cmdMore_Click")
        self.assertEqual(err, "")
        self.assertEqual(r.status, "exited")
        self.assertEqual(r.step_count, 9)
        text = m.format_trace(r)
        self.assertIn("frmAdvanced.Show(Variant(1)", text)
        self.assertIn("模擬執行，非執行樣本", text)


class TestTracingSafety(unittest.TestCase):
    def test_tracing_section_no_external_effects(self):
        src = TOOL.read_text(encoding="utf-8")
        seg = src[src.index("第六輪 A2：P-Code Tracing"):
                  src.index("GUI_CODE_VIEWS")]
        for pat in (r"^\s*(import|from)\s+(subprocess|ctypes|socket|"
                    r"urllib|requests|winreg|shutil|pathlib)\b",
                    r"\bopen\s*\(", r"\bexec\s*\(", r"\beval\s*\(",
                    r"__import__", r"\bPopen\b", r"\bCDLL\b",
                    r"os\.system", r"create_connection"):
            self.assertIsNone(re.search(pat, seg, re.M), pat)

    def test_external_opcodes_stubbed(self):
        seq = [ins(0, "OpenFile", w(1) + w(2)),
               ins(5, "PrintFile", w(1)),
               ins(8, "FLdPrThis"),
               ins(9, "VCallHresult", w(0x50) + w(0x10)),
               ins(14, "ImpAdCallHresult", w(0x20) + w(0)),
               ins(19, "ExitProcHresult")]
        r = m.trace_pcode(seq)
        self.assertEqual(r.status, "exited")
        names = [c.name for c in r.stub_calls]
        for n in ("OpenFile", "PrintFile", "VCallHresult",
                  "ImpAdCallHresult"):
            self.assertIn(n, names)

    def test_unsupported_stops_and_marks(self):
        seq = [ins(0, "LitI2_Byte", bytes([1])),
               ins(2, "InvalidExcode", bytes([3])),
               ins(4, "ExitProcHresult")]
        r = m.trace_pcode(seq)
        self.assertEqual(r.status, "unsupported")
        self.assertEqual(r.unsupported_name, "InvalidExcode")
        self.assertEqual(r.step_count, 2)

    def test_coverage_tiers(self):
        cov = m.opcode_coverage(
            ["LitI4", "BranchF", "VCallHresult", "SelectCaseByte",
             "WMemLdVar"],
            {"LitI4": 10, "VCallHresult": 5, "SelectCaseByte": 1})
        # 第八輪：SelectCaseByte 已升級為 semantic（handler 證據）
        self.assertEqual(cov["unsupported_kinds"], 0)
        self.assertEqual(cov["sample_unsupported"], 0)


class TestNegative(unittest.TestCase):
    def test_trace_missing_and_native(self):
        a = analyze("b_wbloggar.exe")
        r, err = m.run_trace_for_target(a, "不存在.程序")
        self.assertIsNone(r)
        self.assertIn("找不到", err)
        b = analyze("tw_ExtraFLV.exe")
        r, err = m.run_trace_for_target(b, "frmMain.Form_Load")
        self.assertIsNone(r)
        self.assertIn("Native", err)

    def test_trace_stub_spec_parse_error(self):
        with self.assertRaises(ValueError):
            m.parse_trace_stub_specs("沒有等號")
        with self.assertRaises(ValueError):
            m.parse_trace_stub_specs("VCallHresult=99")
        specs = m.parse_trace_stub_specs(
            "VCallHresult:0x02B0=2::0:frmAdvanced.Show")
        self.assertEqual(specs["VCallHresult:0x02B0"].argc, 2)
        self.assertEqual(specs["VCallHresult:0x02B0"].label,
                         "frmAdvanced.Show")

    def test_cli_trace_bad_steps(self):
        rc = m.main([str(SAMPLES / "b_wbloggar.exe"),
                     "--trace", "frmPost.cmdMore_Click",
                     "--trace-steps", "0"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

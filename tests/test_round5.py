#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第五輪測試：事件程序對應、LitStr、Analytic、AI Helper、
UserControl 分類、控件實例、加殼偵測。
樣本僅靜態 analyze，絕不執行；Lite/原始碼僅作 ground-truth 斷言。"""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r5", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r5"] = m
spec.loader.exec_module(m)

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def analyze(name):
    p = SAMPLES / name
    if not p.exists():
        raise unittest.SkipTest(f"樣本不存在 {name}")
    return m.analyze_vb6(str(p))


def method_va(a, obj_name, meth_name):
    for o in a.objects:
        if o.name == obj_name:
            for name, va in zip(o.method_names or [], o.proc_code_vas or []):
                if name == meth_name:
                    return va
    return None


class TestEventMapping(unittest.TestCase):
    def test_cmdmore_address_and_body(self):
        a = analyze("b_wbloggar.exe")
        self.assertEqual(method_va(a, "frmPost", "cmdMore_Click"), 0x47FCC4)
        self.assertEqual(method_va(a, "frmPost", "Form_Load"), 0x4B7914)
        self.assertEqual(method_va(a, "frmPost", "Form_Initialize"), 0x47F780)
        self.assertEqual(method_va(a, "frmPost", "cmdCategories_Click"), 0x47F650)
        code = m.get_procedure_code(a, "frmPost", "cmdMore_Click") or ""
        # 高階敘述尚未渲染出 frmAdvanced.Show（報告明標），
        # 但本體必須是短程序，不得掛上舊版長本體。
        self.assertLess(len(code), 2000)

    def test_pcode_source_samples_events(self):
        # BitBlast / AddressOMatic 原始碼事件位址由結構化對應定名，
        # 至少事件名存在且位址非零（量化 14/14、5/5 見報告）。
        for sample, expect in (
            ("badcodes_HardcodeVB_BitBlast.exe", "Form_Load"),
            ("badcodes_HardcodeVB_AddressOMatic.exe", "cmdNew_Click"),
        ):
            a = analyze(sample)
            hits = [(o.name, va) for o in a.objects
                    for name, va in zip(o.method_names or [],
                                        o.proc_code_vas or [])
                    if name == expect and va]
            self.assertTrue(hits, sample)

    def test_native_sink_priority_menu(self):
        a = analyze("Sovereign_Sovereign.exe")
        self.assertEqual(method_va(a, "menuForm", "Form_Load"), 0x4E5690)

    def test_sovereign_prefs_not_truncated(self):
        a = analyze("Sovereign_Sovereign.exe")
        for o in a.objects:
            if o.name == "sovereignPrefs":
                self.assertGreaterEqual(len(o.method_names or []), 128)
                return
        self.skipTest("無 sovereignPrefs")


class TestLitStr(unittest.TestCase):
    def test_wbloggar_litstr_no_str_placeholder(self):
        a = analyze("b_wbloggar.exe")
        code = m.get_procedure_code(a, "frmPost", "cmdCategories_Click") or ""
        self.assertNotIn("Str_0200", code)


class TestClassificationControls(unittest.TestCase):
    def test_usercontrol_classification(self):
        a = analyze("b_wbloggar.exe")
        kinds = {}
        for o in a.objects:
            kinds[o.object_type_hint] = kinds.get(o.object_type_hint, 0) + 1
        self.assertEqual(kinds.get("Form"), 20)
        self.assertEqual(kinds.get("UserControl"), 1)

    def test_control_counts_match_lite(self):
        for sample, expect in (
            ("b_wbloggar.exe", 474),
            ("Sovereign_Sovereign.exe", 216),
            ("tw_ExtraFLV.exe", 517),
        ):
            a = analyze(sample)
            total = sum(len(f.controls) for f in a.forms)
            self.assertEqual(total, expect, sample)

    def test_classify_flags(self):
        self.assertEqual(m.classify_object_kind("X", 0x001DA003, []), "UserControl")
        self.assertEqual(m.classify_object_kind("X", 0x001DA803, []), "UserControl")
        self.assertEqual(m.classify_object_kind("X", 0x00158803, []), "PropertyPage")
        self.assertEqual(m.classify_object_kind("frmX", 0x00018083, []), "Form")


class TestPackedDetect(unittest.TestCase):
    def test_sovereign_info_not_warning(self):
        a = analyze("Sovereign_Sovereign.exe")
        warns = [e for e in a.errors if "疑似加殼" in e]
        self.assertEqual(warns, [])

    def test_entropy(self):
        self.assertAlmostEqual(m._shannon_entropy(b"\x00" * 100), 0.0)
        self.assertGreater(m._shannon_entropy(bytes(range(256))), 7.9)


class TestAnalytic(unittest.TestCase):
    def test_wbloggar_categories(self):
        a = analyze("b_wbloggar.exe")
        r = m.build_analytic_result(a)
        self.assertGreater(len(r["findings"]), 100)
        cats = {f["category"] for f in r["findings"]}
        self.assertIn("network", cats)
        self.assertIn("registry", cats)
        for f in r["findings"]:
            self.assertIn(f["confidence"], ("證實", "推定"))

    def test_single_string_not_claimed(self):
        # 單一字串線索不得升格為證實發現
        a = analyze("tw_ExtraFLV.exe")
        r = m.build_analytic_result(a)
        for c in r["clues"]:
            self.assertNotEqual(c.get("confidence"), "證實")


class TestAIHelper(unittest.TestCase):
    def test_mock_explain(self):
        cfg = m.resolve_ai_config({"backend": "mock"})
        resp = m.call_ai(cfg, m.build_ai_prompt(
            "explain", "frmPost.cmdMore_Click", "Private Sub X()\nEnd Sub"))
        self.assertTrue(resp.get("ok"))
        self.assertIn("mock", (resp.get("text") or "").lower())

    def test_no_key_graceful(self):
        old = os.environ.pop("VB6_AI_API_KEY", None)
        try:
            cfg = m.resolve_ai_config(
                {"backend": "openai", "endpoint": "http://127.0.0.1:9/v1",
                 "model": "x"})
            resp = m.call_ai(cfg, m.build_ai_prompt("explain", "A.B", "code"))
            self.assertFalse(resp.get("ok"))
        finally:
            if old is not None:
                os.environ["VB6_AI_API_KEY"] = old

    def test_public_config_masks_key(self):
        cfg = m.resolve_ai_config({"backend": "mock"})
        cfg["api_key"] = "SECRET-TEST-VALUE"
        pub = m.ai_config_public(cfg)
        self.assertNotIn("SECRET-TEST-VALUE", str(pub))

    def test_rename_parse_and_confirm(self):
        text = '[{"old": "Private_1", "new": "LoadSettings"},' \
               ' {"old": "bad name", "new": "X"}]' 
        sug = m.parse_ai_rename_suggestions(text)
        merged = m.apply_rename_suggestions({}, sug, confirmed=[])
        self.assertEqual(merged, {})
        merged = m.apply_rename_suggestions({}, sug, confirmed=sug)
        self.assertEqual(merged.get("Private_1"), "LoadSettings")


if __name__ == "__main__":
    unittest.main()


class TestVB5Detect(unittest.TestCase):
    def test_detect_by_import(self):
        class FakePE:
            imports = [("MSVBVM50.DLL", ["ThunRTMain"])]
            iat_map = {}
        self.assertEqual(m.detect_vb_runtime_version(FakePE()), "VB5")
        FakePE.imports = [("MSVBVM60.DLL", ["ThunRTMain"])]
        self.assertEqual(m.detect_vb_runtime_version(FakePE()), "VB6")
        FakePE.imports = []
        self.assertEqual(m.detect_vb_runtime_version(FakePE()), "")

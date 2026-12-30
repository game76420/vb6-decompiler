# -*- coding: utf-8 -*-
"""第十六輪 A 線測試：locale 預設字體專案證據判定、
R16 量測錨點。樣本只靜態分析（本檔不開樣本）。"""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# 同檔可放 reports/round16_a/ 或 tests/，兩處皆定位專案根；
# 解壓包內無基線目錄時以 tests 上層為根，不無限迴圈
BASE = HERE
while not os.path.isdir(os.path.join(BASE, "round15_baseline")):
    _parent = os.path.dirname(BASE)
    if _parent == BASE:
        BASE = os.path.dirname(HERE)
        break
    BASE = _parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _pick_tool():
    # 整合後優先 work 版；整合前 work 為基線（無證據函式）
    # 時 fallback 到 A 線副本；再 fallback 到包根 vb6_tool.py
    for cand in (os.path.join(BASE, "work", "vb6_tool.py"),
                 os.path.join(BASE, "reports", "round16_a",
                              "vb6_tool.py"),
                 os.path.join(BASE, "vb6_tool.py")):
        if not os.path.exists(cand):
            continue
        mod = load("vb6_tool_r16a_%d" % abs(hash(cand)), cand)
        if hasattr(mod, "vb_locale_default_font_evidence"):
            return mod
    raise unittest.SkipTest("vb_locale_default_font_evidence 未整合")


vt = _pick_tool()
sys.path.insert(0, os.path.join(BASE, "reports"))


class _Ctrl:
    def __init__(self, name, caption, width, height, extra=None,
                 parent="", index=-1, cls="Label"):
        self.name = name
        self.caption = caption
        self.width = width
        self.height = height
        self.extra = extra or {"auto_size": True}
        self.parent = parent
        self.index = index
        self.class_name = cls


class _Form:
    def __init__(self, controls, font_name=None):
        self.name = "frm"
        self.controls = controls
        self.font_name = font_name


def _cjk_label(name, caption):
    w, h = vt.vb_autosize_label_twips(caption, "宋体", 9.0)
    return _Ctrl(name, caption, int(w), int(h))


class TestLocaleEvidence(unittest.TestCase):
    def test_proven_two_exact_cjk(self):
        forms = [_Form([_cjk_label("Label1", "用户资料:"),
                        _cjk_label("Label2", "城市(&I):")])]
        ev = vt.vb_locale_default_font_evidence(forms, 0x804)
        self.assertTrue(ev["proven"])
        self.assertEqual(ev["exact"], 2)
        self.assertEqual(ev["discriminating_exact"], 2)
        self.assertEqual(ev["family"], "宋体")

    def test_single_char_not_discriminating(self):
        # 第十九輪 A 更新：'#' 寬兩預設同 90，但高 180（CJK 9pt）
        # vs 195（MS Sans Serif 8.25）本身鑑別（GT 語料雙峰證據，
        # round19_a_diag.md §1），故 SetFile 型現轉正 proven。
        forms = [_Form([_cjk_label("Label1", "#"),
                        _cjk_label("Label2", "#")])]
        ev = vt.vb_locale_default_font_evidence(forms, 0x404)
        self.assertEqual(ev["exact"], 2)
        self.assertTrue(ev["proven"])  # R19-M1 高度鑑別

    def test_ratio_below_80_not_proven(self):
        # AnyLook 型：3 全等 + 2 寬度不符（寬模型高估）；
        # 第十九輪 A 高度路徑：5/5 高全等 180 -> proven（§1）
        ctrls = [_cjk_label("Label%d" % i, "用户资料:")
                 for i in range(3)]
        ctrls += [_Ctrl("LabelX", "Folder", 450, 180),
                  _Ctrl("LabelY", "Folder", 450, 180)]
        ev = vt.vb_locale_default_font_evidence(
            [_Form(ctrls)], 0x804)
        self.assertEqual(ev["evidence_controls"], 5)
        self.assertTrue(ev["proven"])  # R19-M1 高度路徑
        self.assertEqual(ev["path"], "height")

    def test_explicit_font_not_evidence(self):
        c = _cjk_label("Label1", "用户资料:")
        c.extra = {"auto_size": True, "font_name": "宋体",
                   "font_size": 9.0}
        c2 = _cjk_label("Label2", "城市(&I):")
        ev = vt.vb_locale_default_font_evidence(
            [_Form([c, c2])], 0x804)
        self.assertEqual(ev["evidence_controls"], 1)
        self.assertEqual(ev["explicit_family"], 1)
        self.assertFalse(ev["proven"])

    def test_inherited_font_not_evidence(self):
        frame = _Ctrl("Frame1", "", 3000, 1000,
                      extra={"font_name": "Arial",
                             "font_size": 12.0}, cls="Frame")
        c = _cjk_label("Label1", "用户资料:")
        c.parent = "Frame1"
        c2 = _cjk_label("Label2", "城市(&I):")
        ev = vt.vb_locale_default_font_evidence(
            [_Form([frame, c, c2])], 0x804)
        self.assertEqual(ev["evidence_controls"], 1)
        self.assertFalse(ev["proven"])

    def test_english_lid_no_evidence(self):
        forms = [_Form([_cjk_label("Label1", "用户资料:"),
                        _cjk_label("Label2", "城市(&I):")])]
        ev = vt.vb_locale_default_font_evidence(forms, 0x409)
        self.assertFalse(ev["proven"])
        self.assertIsNone(ev["family"])

    def test_ms_sans_sized_labels_not_exact(self):
        # MS Sans Serif 8.25 尺寸（高 195）不得誤判 CJK 證據
        ctrls = []
        for i, cap in enumerate(("用户资料:", "城市(&I):")):
            w, h = vt.vb_autosize_label_twips(
                cap, "MS Sans Serif", 8.25)
            ctrls.append(_Ctrl("Label%d" % i, cap, int(w), int(h)))
        ev = vt.vb_locale_default_font_evidence(
            [_Form(ctrls)], 0x804)
        self.assertEqual(ev["exact"], 0)
        self.assertFalse(ev["proven"])


class TestMeasureAnchors(unittest.TestCase):
    def test_r16_measure_compiles(self):
        qpath = os.path.join(BASE, "reports", "round16_a",
                             "quantify.py")
        if not os.path.exists(qpath):
            self.skipTest("round16_a quantify.py not packaged")
        os.environ.setdefault(
            "R13A_CACHE", os.path.join(BASE, "reports",
                                       "round14_cache"))
        import round15_final_quantify as r15q
        import round11_reconcile as r11
        # 唯一模組名依路徑載入，避免 sys.modules 撞名
        q16 = load("quantify_r16a", qpath)
        r15q.install_measure(r15=True)
        src = q16.apply_r16_measure(r11._measure_source())
        compile(src, "<r16measure>", "exec")
        self.assertIn("R16-M1", src)
        self.assertIn("_r16_locale_evidence", src)


if __name__ == "__main__":
    unittest.main()

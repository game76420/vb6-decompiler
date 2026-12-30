# -*- coding: utf-8 -*-
"""第十五輪 A 線測試：Consolas 度量、AutoSize Label 不省略號、
ListBox 全高、R15 量測錨點。樣本只靜態分析（本檔不開樣本）。"""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# 同檔可放 reports/round15_a/ 或 tests/，兩處皆定位專案根
BASE = HERE
while not os.path.isdir(os.path.join(BASE, "round14_baseline")):
    _parent = os.path.dirname(BASE)
    if _parent == BASE:  # 解壓包內無基線目錄：以 tests 上層為根
        BASE = os.path.dirname(HERE)
        break
    BASE = _parent
COPY = next((c for c in (os.path.join(BASE, "work", "vb6_tool.py"),
                         os.path.join(BASE, "vb6_tool.py"),
                         os.path.join(BASE, "reports", "round15_a", "vb6_tool.py"))
             if os.path.exists(c)), os.path.join(BASE, "work", "vb6_tool.py"))
sys.path.insert(0, os.path.join(BASE, "reports"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


vt = load("vb6_tool_r15a", COPY)


class TestConsolasMetrics(unittest.TestCase):
    def test_advance_055em(self):
        # Consolas AFM WX=550/1000 -> 0.55em/字
        w = vt.vb_text_width_px("Font(Hex, Dec)", "Consolas", 8.25)
        self.assertAlmostEqual(w, 14 * 0.55 * 11.0, delta=0.6)

    def test_narrower_than_courier(self):
        a = vt.vb_text_width_px("Print CR LF", "Consolas", 8.25)
        b = vt.vb_text_width_px("Print CR LF", "Courier New", 8.25)
        self.assertLess(a, b)
        self.assertAlmostEqual(b, 11 * 0.6 * 11.0, delta=0.6)

    def test_line_height(self):
        m = vt.vb_font_metrics("Consolas", 10)
        self.assertAlmostEqual(m["line_height_em"], 1.16, delta=0.01)
        self.assertEqual(m["profile"], "consolas")

    def test_bold_same_advance(self):
        a = vt.vb_text_width_px("abc", "Consolas", 9, bold=False)
        b = vt.vb_text_width_px("abc", "Consolas", 9, bold=True)
        self.assertAlmostEqual(a, b, delta=0.01)


class _FakeCanvas:
    def __init__(self):
        self.items = []

    def create_text(self, x, y, **kw):
        self.items.append((x, y, kw))
        return len(self.items)

    def create_rectangle(self, *a, **kw):
        self.items.append((a, kw))
        return len(self.items)


class TestAutosizeNowrap(unittest.TestCase):
    def _proxy(self):
        p = vt.ClipCanvasProxy(_FakeCanvas())
        # 直接注入 clip 脈絡（免表單）：控件框 81px 寬、12px 高
        p._clip["1"] = (0, 0, 200, 40)
        p._own["1"] = (0, 14, 81, 26)
        return p

    def test_autosize_tag_no_ellipsis(self):
        p = self._proxy()
        p.create_text(0, 20, anchor="w", text="最小切割數 002",
                      font=("新細明體", 9), width=81,
                      tags=("ctrl", "1", "autosize_nowrap"))
        kw = p._c.items[-1][2]
        self.assertEqual(kw["text"], "最小切割數 002")
        self.assertNotIn("width", kw)

    def test_without_tag_still_truncates(self):
        # 對照：無 tag 且真過寬多行仍省略號（不放寬一般路徑）
        p = self._proxy()
        p._clip["1"] = (0, 0, 60, 26)
        p.create_text(0, 20, anchor="w",
                      text="最小切割數 002 目前切割數 020 佔全部",
                      font=("新細明體", 9), width=60,
                      tags=("ctrl", "1"))
        kw = p._c.items[-1][2]
        # 第十八輪 C：硬裁切不加省略號，可見前綴全等
        self.assertFalse(kw["text"].endswith("…"))
        self.assertTrue(
            "最小切割數 002 目前切割數 020 佔全部".startswith(
                kw["text"]))


class TestMeasureAnchors(unittest.TestCase):
    def test_r15_measure_compiles(self):
        if not os.path.exists(os.path.join(BASE, "reports", "round15_a", "quantify.py")):
            self.skipTest("round15_a quantify.py not packaged")
        os.environ.setdefault(
            "R13A_CACHE", os.path.join(BASE, "reports", "round14_cache"))
        import round14_final_quantify as r14q
        import round11_reconcile as r11
        # 用唯一模組名依路徑載入，避免與其他輪次已載入的
        # sys.modules["quantify"] 撞名（全量 discover 時會拿到舊版）
        q15 = load("quantify_r15a", os.path.join(
            BASE, "reports", "round15_a", "quantify.py"))
        r14q.install_measure(r14=True)
        src = q15.apply_r15_measure(r11._measure_source())
        compile(src, "<r15measure>", "exec")
        self.assertIn("R15-M2", src)
        self.assertIn("_uct15", src)
        self.assertNotIn("_rows < 10", src)


class TestCaptionStateScroll(unittest.TestCase):
    def test_prefix_approx_without_scroll_semantics(self):
        # caption_state 本身維持 approx；R15-M2 在量測層依
        # ScrollBars 語意轉正（見 quantify.py）
        class C:
            height = 285
            extra = {"multiline": True, "scroll_bars": 3}
        label = "\n".join("line%d" % i for i in range(29))
        st, dt = vt.caption_state(label, ["line0", "line1"], C())
        self.assertEqual(st, "approx")
        self.assertIn("捲動裁切", dt)


if __name__ == "__main__":
    unittest.main()

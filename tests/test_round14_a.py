# -*- coding: utf-8 -*-
"""第十四輪 A 線測試：TabOne 面板證據/交換、caption 度量、
fitting_lines 度量、Label inset 幾何證據、量化量測 patch。
樣本只靜態分析，不執行、不載入。"""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE) if os.path.basename(HERE)=="tests" else os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(BASE, "reports"))
sys.path.insert(0, HERE)


def load_vt():
    spec = importlib.util.spec_from_file_location(
        "vt14a", os.path.join(BASE, "work", "vb6_tool.py") if os.path.basename(HERE)=="tests" else os.path.join(HERE, "vb6_tool.py"))
    vt = importlib.util.module_from_spec(spec)
    sys.modules["vt14a"] = vt
    spec.loader.exec_module(vt)
    return vt


vt = load_vt()


class Ctrl:
    def __init__(self, name, cls, left=0, top=0, width=0, height=0,
                 parent=None, index=-1, extra=None, caption=""):
        self.name, self.class_name = name, cls
        self.left, self.top = left, top
        self.width, self.height = width, height
        self.parent, self.index = parent, index
        self.extra = extra or {}
        self.caption = caption


def make_tabone(tabs=3, parked_lefts=(9270, 9570)):
    tab = Ctrl("tabPost", "SizerOneLibCtl.TabOne", 60, 525, 8565, 3510,
               extra={"tabs": tabs,
                      "tab_captions": ["Editor", "More", "Preview"][:tabs]})
    vis = Ctrl("pnlEditor", "ElasticOne", 105, 375, 8355, 3030,
               parent="tabPost")
    parked = [Ctrl(f"pnl{i}", "ElasticOne", left, 375, 8355, 3030,
                   parent="tabPost")
              for i, left in enumerate(parked_lefts)]
    return tab, vis, parked


class TestTabOnePanels(unittest.TestCase):
    def test_evidence_order(self):
        tab, vis, parked = make_tabone()
        panels = vt.tabone_panels(tab, [tab, parked[1], vis, parked[0]])
        self.assertEqual([p.name for p in panels],
                         ["pnlEditor", "pnl0", "pnl1"])

    def test_left_parked(self):
        # frmBlog 型：停放左側負座標
        tab = Ctrl("tabIndex", "TabOne", 105, 120, 4950, 5355,
                   extra={"tabs": 3, "tab_captions": ["a", "b", "c"]})
        vis = Ctrl("p9", "ElasticOne", 195, 480, 4560, 4680,
                   parent="tabIndex")
        p1 = Ctrl("p1", "ElasticOne", -5355, 480, 4560, 4680,
                  parent="tabIndex")
        p2 = Ctrl("p2", "ElasticOne", -5655, 480, 4560, 4680,
                  parent="tabIndex")
        panels = vt.tabone_panels(tab, [tab, p2, p1, vis])
        self.assertEqual([p.name for p in panels], ["p9", "p1", "p2"])

    def test_reject_count_mismatch(self):
        tab, vis, parked = make_tabone()
        self.assertEqual(vt.tabone_panels(tab, [tab, vis, parked[0]]), [])

    def test_reject_two_inside(self):
        tab, vis, parked = make_tabone(parked_lefts=(200, 9570))
        self.assertEqual(
            vt.tabone_panels(tab, [tab, vis] + parked), [])

    def test_reject_size_mismatch(self):
        tab, vis, parked = make_tabone()
        parked[0].width = 4000
        self.assertEqual(
            vt.tabone_panels(tab, [tab, vis] + parked), [])

    def test_reject_non_tabone(self):
        tab, vis, parked = make_tabone()
        tab.class_name = "SSTab"
        self.assertEqual(
            vt.tabone_panels(tab, [tab, vis] + parked), [])

    def test_effective_left_swap(self):
        tab, vis, parked = make_tabone()
        controls = [tab, vis] + parked
        by_name = {c.name: c for c in controls}
        by_key = {(c.name, c.index): c for c in controls}
        ov = {str(id(tab)): 1}
        self.assertEqual(
            vt.tabone_effective_left(parked[0], by_name, by_key, ov), 105)
        self.assertEqual(
            vt.tabone_effective_left(vis, by_name, by_key, ov), 9270)
        self.assertEqual(
            vt.tabone_effective_left(parked[1], by_name, by_key, ov), 9570)

    def test_effective_left_default_unchanged(self):
        tab, vis, parked = make_tabone()
        controls = [tab, vis] + parked
        by_name = {c.name: c for c in controls}
        by_key = {(c.name, c.index): c for c in controls}
        for ov in (None, {}, {str(id(tab)): 0}):
            self.assertEqual(
                vt.tabone_effective_left(parked[0], by_name, by_key, ov),
                9270)

    def test_state_index_clamp(self):
        tab, vis, parked = make_tabone()
        controls = [tab, vis] + parked
        self.assertEqual(vt.tabone_state_index(tab, controls, {}), 0)
        self.assertEqual(
            vt.tabone_state_index(tab, controls, {str(id(tab)): 99}), 2)

    def test_ancestor_clip_swap(self):
        tab, vis, parked = make_tabone()
        kid = Ctrl("txt", "TextBox", 100, 100, 1000, 300,
                   parent="pnl0")
        controls = [tab, vis] + parked + [kid]
        by_name = {c.name: c for c in controls}
        by_key = {(c.name, c.index): c for c in controls}
        clip0, own0 = vt.ancestor_clip_twips(kid, by_name, by_key)
        clip1, own1 = vt.ancestor_clip_twips(
            kid, by_name, by_key, tabone_pages={str(id(tab)): 1})
        # 家狀態：子控件絕對位置移入框內（左移 9165 twips）
        self.assertEqual(own0[0] - own1[0], 9270 - 105)
        self.assertIsNotNone(clip1)


class FakeFont:
    def __init__(self, family, size, weight="normal"):
        self.family, self.size, self.weight = family, size, weight
        self.slant = "roman"


class FakeCanvas:
    def __init__(self):
        self.items = []

    def create_text(self, x, y, **kw):
        self.items.append((x, y, kw))
        return len(self.items)

    def create_rectangle(self, *c, **kw):
        self.items.append((c, kw))
        return len(self.items)


class TestCaptionMetrics(unittest.TestCase):
    def _proxy(self):
        canvas = FakeCanvas()
        proxy = vt.ClipCanvasProxy(canvas)
        parent = Ctrl("fra", "Frame", 0, 0, 720, 360)
        ctrl = Ctrl("lbl", "Label", 0, 0, 720, 360, parent="fra")
        form = type("F", (), {"controls": [parent, ctrl]})()
        proxy.set_form_context(form, 0, 0, 15.0)
        return canvas, proxy, ctrl

    def test_exact_fit_cjk_not_truncated(self):
        # lblTtTime 型：720tw=48px、細明體 9 數字 8 字 x6px=48
        canvas, proxy, ctrl = self._proxy()
        proxy.create_text(
            0, 12, anchor="w", text="00:00:00",
            font=FakeFont("細明體", 9), width=48,
            tags=("ctrl", str(id(ctrl))))
        self.assertEqual(canvas.items[-1][2]["text"], "00:00:00")

    def test_exact_fit_label_caption(self):
        canvas, proxy, ctrl = self._proxy()
        proxy.create_text(
            0, 12, anchor="w", text="登录:",
            font=FakeFont("宋体", 9), width=30,
            tags=("ctrl", str(id(ctrl))))
        self.assertEqual(canvas.items[-1][2]["text"], "登录:")

    def test_truly_overwide_still_ellipsis(self):
        canvas, proxy, ctrl = self._proxy()
        proxy.create_text(
            0, 12, anchor="w", text="這是一個很長的標題文字放不下",
            font=FakeFont("新細明體", 9), width=48,
            tags=("ctrl", str(id(ctrl))))
        # 第十八輪 C：硬裁切不加省略號（VB Label WordWrap=0
        # 語意），可見前綴為原文字前綴
        _t = canvas.items[-1][2]["text"]
        self.assertFalse(_t.endswith("…"))
        self.assertTrue("這是一個很長的標題文字放不下".startswith(_t))


class TestFittingLines(unittest.TestCase):
    def test_cjk_line_height(self):
        # 宋体 9pt 行高 1.0em=12px；框高 180tw=12px 容 1 行級
        ctrl = Ctrl("txt", "TextBox", 0, 0, 3000, 1800,
                    extra={"font_name": "宋体", "font_size": 9,
                           "scroll_bars": 2})
        # (120-0-4)//12 = 9
        self.assertEqual(vt.fitting_lines(ctrl), 9)


class TestQuantifyMeasurePatch(unittest.TestCase):
    def test_apply_r14_anchors(self):
        sys.path.insert(0, os.path.join(BASE, "reports", "round14_a"))
        import quantify as q
        import round13_final_quantify as r13q
        import round11_reconcile as r11
        r13q.install_measure(r13=True)
        src = r11._measure_source()
        out = q.apply_r14_measure(src)
        self.assertIn("_r14_tabone_eff_left", out)
        self.assertIn("ambient font 經子控件文字驗證", out)
        self.assertIn("透明容器虛線邊界在裁切內", out)
        compile(out, "<r14measure>", "exec")


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""第十六輪 C 線測試：PhotoDemon designer 卡頓修復（字串引用
索引延遲建立＋快取）、字體度量（Times AFM 表/MS Sans 尺寸
斜坡/小字收縮/Sitka 行高/圈號全形）、座標守住（幾何路徑未動
之函式級驗證；全量座標量化見 reports/round16_c/quantify.py）。
執行: python3 test_round16_c.py
載入順序：reports/round16_c 副本（本線交付）→ work/（整合後）。"""
import importlib.util
import inspect
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.dirname(HERE)
_CANDIDATES = [
    os.path.join(_BASE, "reports", "round16_c", "vb6_tool.py"),
    os.path.join(_BASE, "work", "vb6_tool.py"),
    os.path.join(_BASE, "vb6_tool.py"),
    os.path.join(HERE, "vb6_tool.py"),
]
_TOOL = next(p for p in _CANDIDATES if os.path.exists(p))
spec = importlib.util.spec_from_file_location("vt_r16c", _TOOL)
vt = importlib.util.module_from_spec(spec)
sys.modules["vt_r16c"] = vt
spec.loader.exec_module(vt)


class TestXrefCache(unittest.TestCase):
    def _fake_analysis(self):
        return types.SimpleNamespace(pe=object(), strings=[],
                                     objects=[])

    def test_second_call_uses_cache(self):
        calls = []
        orig = vt._build_string_xrefs_impl
        def stub(a):
            calls.append(1)
            return {"strings": [{"value": "x", "refs": []}],
                    "stats": {"referenced_string_entries": 1,
                              "referenced_refs_total": 0,
                              "pcode": {}, "native": {}}}
        vt._build_string_xrefs_impl = stub
        try:
            a = self._fake_analysis()
            x1 = vt.build_string_xrefs(a)
            x2 = vt.build_string_xrefs(a)
            self.assertEqual(len(calls), 1)  # 第二次不重掃
            self.assertIs(x1["strings"], x2["strings"])
            self.assertEqual(x1["stats"]["referenced_strings"], 1)
            # stats 為淺拷貝，呼叫端改動不污染快取
            x2["stats"]["referenced_strings"] = 999
            x3 = vt.build_string_xrefs(a)
            self.assertEqual(x3["stats"]["referenced_strings"], 1)
            self.assertEqual(len(calls), 1)
        finally:
            vt._build_string_xrefs_impl = orig

    def test_force_rebuild(self):
        calls = []
        orig = vt._build_string_xrefs_impl
        def stub(a):
            calls.append(1)
            return {"strings": [], "stats": {"pcode": {}, "native": {}}}
        vt._build_string_xrefs_impl = stub
        try:
            a = self._fake_analysis()
            vt.build_string_xrefs(a)
            vt.build_string_xrefs(a, force_rebuild=True)
            self.assertEqual(len(calls), 2)
        finally:
            vt._build_string_xrefs_impl = orig

    def test_none_analysis_unchanged(self):
        x = vt.build_string_xrefs(None)
        self.assertEqual(x["strings"], [])
        self.assertEqual(x["stats"]["total_refs"], 0)


class TestGuiLazyXref(unittest.TestCase):
    """GUI 接線檢查（原始碼層級；真渲染以 Xvfb 驗證見 diag）。"""

    @classmethod
    def setUpClass(cls):
        cls.src = inspect.getsource(vt.run_gui)

    def test_load_file_does_not_build_xref_eagerly(self):
        i = self.src.index("def load_file")
        j = self.src.index("def on_open", i)
        body = self.src[i:j]
        # 載入路徑只標記 dirty，不同步 refresh_strings
        # （initial_strings_query 的明確搜尋除外，位置在
        # designer 預覽繪製之後）
        k = body.index("draw_form_preview(first)")
        self.assertNotIn("refresh_strings()", body[:k])
        self.assertIn('xref_state["dirty"] = True', body[:k])

    def test_tab_change_builds_when_dirty(self):
        i = self.src.index("def _on_left_tab_changed")
        body = self.src[i:i + 900]
        self.assertIn("strings_page", body)
        self.assertIn('xref_state.get("dirty")', body)
        self.assertIn("refresh_strings()", body)

    def test_refresh_strings_clears_dirty(self):
        i = self.src.index("def refresh_strings")
        body = self.src[i:i + 300]
        self.assertIn('xref_state["dirty"] = False', body)


class TestFontMetrics16(unittest.TestCase):
    def test_times_bold_table(self):
        m = vt.vb_font_metrics("Times New Roman", 12, bold=True)
        self.assertEqual(m["char_table"], "times")
        self.assertEqual(m["bold_scale"], 1.0)
        # Times-Bold AFM: 'W'=1.0em, 'i'=0.278em（Helvetica 表
        # W=0.944/i=0.222，形狀不同）
        w = vt.vb_text_width_px("W", "Times New Roman", 12, bold=True)
        self.assertEqual(w, round(1.0 * 16 * 1.01))
        w_i = vt.vb_text_width_px("iiii", "Times New Roman", 12,
                                  bold=True)
        self.assertEqual(w_i, round(4 * 0.278 * 16 * 1.01))

    def test_times_roman_table_narrower(self):
        # Roman 'a'=0.444em vs Bold 'a'=0.556em
        wr = vt.vb_text_width_px("aaaa", "Times New Roman", 12)
        wb = vt.vb_text_width_px("aaaa", "Times New Roman", 12,
                                 bold=True)
        self.assertLess(wr, wb)

    def test_goudy_sitka_use_times_table(self):
        for fam in ("Goudy Old Style", "Sitka Text"):
            self.assertEqual(
                vt.vb_font_metrics(fam, 12)["char_table"], "times")
        # Titling/Georgia 字面寬，維持 Helvetica 表
        for fam in ("Felix Titling", "Georgia", "Palatino Linotype",
                    "Tahoma", "Arial"):
            self.assertIsNone(
                vt.vb_font_metrics(fam, 12)["char_table"])

    def test_sitka_line_height(self):
        # GT: 12pt 高 23px、14.25pt 高 28px
        self.assertEqual(
            vt.vb_font_metrics("Sitka Text", 12)["line_height_px"], 23)
        self.assertEqual(
            vt.vb_font_metrics("Sitka Text", 14.25)["line_height_px"],
            28)

    def test_ms_sans_size_ramp(self):
        m825 = vt.vb_font_metrics("MS Sans Serif", 8.25)
        m12 = vt.vb_font_metrics("MS Sans Serif", 12, bold=True)
        m24 = vt.vb_font_metrics("MS Sans Serif", 24, bold=True)
        # 8.25pt 不變（profile 0.97 × 小字收縮 3%）
        self.assertAlmostEqual(m825["family_scale"],
                               0.97 * (1 - 0.03 * 1.0), places=6)
        # 12pt: +0.7%*3.75=+2.625%；24pt 上限 +4%
        self.assertAlmostEqual(m12["family_scale"],
                               0.97 * 1.02625, places=6)
        self.assertAlmostEqual(m24["family_scale"], 0.97 * 1.04,
                               places=6)

    def test_small_size_shrink_3pct(self):
        m = vt.vb_font_metrics("Tahoma", 8.25)
        self.assertAlmostEqual(m["family_scale"], 0.97, places=6)
        m12 = vt.vb_font_metrics("Tahoma", 12)
        self.assertAlmostEqual(m12["family_scale"], 1.0, places=6)

    def test_cjk_enclosed_fullwidth(self):
        # GT '弊模/華⑹:' @9pt 寬 60px
        self.assertEqual(
            vt.vb_text_width_px("弊模/華⑹:", "冼极", 9), 60)
        self.assertEqual(vt._vb_char_em("①", "cjk"), 1.0)
        # 非 CJK 類別不套用
        self.assertNotEqual(vt._vb_char_em("①", "sans"), 1.0)


class TestCoordUnchanged(unittest.TestCase):
    """座標路徑守住：DPI/Scale 函式行為與第十五輪一致。"""

    def test_pixel_scale_integer(self):
        form = types.SimpleNamespace(
            name="F", root_kind="Form", client_width=9660,
            client_height=6672, scale_mode=3, scale_left=None,
            scale_top=None, scale_width=None, scale_height=None,
            controls=[])
        sv = vt.frm_scale_values(form)
        self.assertEqual(sv["ScaleWidth"], round(sv["ScaleWidth"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)

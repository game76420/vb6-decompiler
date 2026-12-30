#!/usr/bin/env python3
# 第二十輪整合線測試：量測同步（R20-M1 locale 明示高度
# 交叉、R20-M2 ceiling 逐實例、R20-M3 Frame 裁切期望）、
# B 線 fail 繪製修復（SSTab extent 裁切、ImageList 首圖、
# 選單頂層葉）。合成控件驗證通用規則，不加樣本專用模板；
# 樣本只靜態分析不執行（本檔不開樣本 exe）。
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reports"))

TOOL = ROOT / "work" / "vb6_tool.py"
if not TOOL.exists():
    TOOL = ROOT / "vb6_tool.py"  # 交付包版面


def load_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r20final", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r20final"] = mod
    spec.loader.exec_module(mod)
    return mod


class TestRound20FinalDraw(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()
        cls.src = TOOL.read_text(encoding="utf-8")

    def test_sstab_tab_height_clipped_to_extent(self):
        # TabHeight 520 twips > 控件高 375 twips（25px）：
        # plan 聯集高不得超出 extent
        extra = {"tabs": 3, "tabs_per_row": 3, "curr_tab": 1,
                 "tab_height": 520, "style": 1,
                 "tab_captions": ["Channel", "Friends", "Clan"]}
        plan = self.mod.ocx_internal_draw_plan(
            "SSTab", extra, 0, 0, 247, 25)
        ys = []
        for p in plan:
            co = p["coords"]
            ys += [co[i] for i in range(1, len(co), 2)]
        self.assertLessEqual(max(ys), 25.01)
        self.assertGreaterEqual(min(ys), -0.01)

    def test_sstab_normal_tab_height_unchanged(self):
        extra = {"tabs": 2, "tabs_per_row": 2, "curr_tab": 0,
                 "tab_height": 300, "style": 0,
                 "tab_captions": ["A", "B"]}
        plan = self.mod.ocx_internal_draw_plan(
            "SSTab", extra, 0, 0, 200, 100)
        page = [p for p in plan if p["role"] == "tab_page"]
        self.assertTrue(page)
        # 內容區 top = 300/15 = 20px
        self.assertAlmostEqual(page[0]["coords"][1], 20.0)

    def test_imagelist_plan_thumb_and_early_branch(self):
        # plan 路徑首圖縮圖（既有）＋早期圖示分支採用
        # ocx_pictures（第二十輪 B 修復，原始碼證據）
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (16, 16), (255, 0, 0)).save(buf, "BMP")
        extra = {"ocx_pictures": [buf.getvalue()],
                 "image_width": 16, "image_height": 16,
                 "num_images": 1}
        plan = self.mod.ocx_internal_draw_plan(
            "ImageList", extra, 0, 0, 38, 38)
        self.assertTrue(any(p["kind"] == "image_ref"
                            for p in plan))
        self.assertIn("_il_pics = _ex18.get(\"ocx_pictures\")",
                      self.src)

    def test_menu_top_leaf_root(self):
        # parent 空即頂層（不論 is_popup=has_children）
        self.assertIn("top = is_popup is True or not parent",
                      self.src)


@unittest.skipUnless((ROOT / "reports"
                      / "round20_final_quantify.py").exists(),
                     "無量化腳本（交付包外）")
class TestRound20FinalMeasure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import round20_final_quantify as r20q
        cls.q = r20q
        cls.mod = load_tool()

    def _analysis(self, controls, lid=0x404):
        form = SimpleNamespace(
            name="frm", root_kind="", font_name=None,
            font_size=None, controls=controls)
        return SimpleNamespace(
            forms=[form],
            vb_header=SimpleNamespace(language_id=lid))

    def _label(self, name, caption, height, font=None, size=None):
        ex = {"auto_size": True}
        if font:
            ex["font_name"] = font
            ex["font_size"] = size
        return SimpleNamespace(
            name=name, index=-1, class_name="Label",
            caption=caption, width=1500, height=height,
            parent=None, extra=ex)

    def test_locale_explicit_height_measure(self):
        ctrls = [
            self._label("l1", "sinner.aa@gmail.com", 180,
                        "新細明體", 9.0),
            self._label("l2", "http://example.com/", 180,
                        "PMingLiU", 9.0),
        ]
        ev = self.q.locale_evidence_r20(
            self.mod, self._analysis(ctrls))
        self.assertTrue(ev["proven"], ev)
        self.assertEqual(ev["path"], "explicit_height")

    def test_locale_explicit_height_single_not_proven(self):
        ctrls = [self._label("l1", "abc@example.com", 180,
                             "新細明體", 9.0)]
        ev = self.q.locale_evidence_r20(
            self.mod, self._analysis(ctrls))
        self.assertFalse(ev["proven"], ev)

    def test_locale_explicit_ms_height_not_proven(self):
        ctrls = [
            self._label("l1", "a@example.com", 195,
                        "新細明體", 9.0),
            self._label("l2", "b@example.com", 195,
                        "新細明體", 9.0),
        ]
        ev = self.q.locale_evidence_r20(
            self.mod, self._analysis(ctrls))
        self.assertFalse(ev["proven"], ev)

    def test_ceiling_measure_matches_tool(self):
        cases = [
            ("Adodc", {"caption": "Data"}, "", 3000),
            ("Adodc", {}, "", 3000),
            ("ProgressBar", {"min": 0, "max": 100}, "", 3000),
            ("Slider", {"min": 0, "max": 10}, "", 3000),
            ("Slider", {"min": 0, "max": 10, "value": 5},
             "", 3000),
            ("SSTab", {"tabs": 2, "tabs_per_row": 2,
                       "curr_tab": 0, "style": 0,
                       "tab_captions": ["A", "B"]}, "", 3000),
            ("SSTab", {"tabs": 2, "tabs_per_row": 2,
                       "curr_tab": 0, "style": 1,
                       "tab_captions": ["A", "B"]}, "", 3000),
            ("Toolbar", {"buttons": [{"caption": "A"}],
                         "button_width": 487,
                         "button_height": 466}, "", 8400),
            ("MSFlexGrid", {"cols": 3}, "", 3000),
            ("TreeView", {"indentation": 300, "style": 7},
             "", 3000),
        ]
        for cls, ex, cap, w in cases:
            mine = self.q._ceiling_instance_state_r20(
                cls, ex, cap, w)[0]
            tool = self.mod.ocx_ceiling_instance_state(
                cls, ex, cap, w)[0]
            self.assertEqual(mine, tool, (cls, ex))

    def test_frame_measure_patch_anchor(self):
        src = (
            '            elif main is not None:\n'
            '                mx, my = main["coords"][0], '
            'main["coords"][1]\n'
            '                if cls == "Frame":\n'
            '                    my -= 6  # 框體下移 6px 畫標題\n'
            '                    mw = abs(main["coords"][2] - '
            'main["coords"][0])\n'
            '                    mh = abs(main["coords"][3] - '
            'main["coords"][1])\n'
            '                    if cls == "Frame":\n'
            '                        mh += 6\n')
        out = self.q.apply_r20_measure(src)
        self.assertIn("R20-M3", out)
        self.assertNotIn("my -= 6", out)
        self.assertNotIn("mh += 6", out)


if __name__ == "__main__":
    unittest.main()

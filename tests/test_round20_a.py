#!/usr/bin/env python3
# 第二十輪 A 線：approx 殘餘轉正（locale 明示高度交叉、
# HIMETRIC 單位修正、ceiling 逐實例依值驗證、Adodc
# caption 硬裁切）。
# 整合前以 VB6_TOOL=reports/round20_a_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py。
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))  # 交付包版面：根目錄
SAMPLES = ROOT / "samples"


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r20a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r20a"] = mod
    spec.loader.exec_module(mod)
    return mod


def _label(name, caption, width, height, font=None, size=None,
           auto=True):
    ex = {"auto_size": auto}
    if font:
        ex["font_name"] = font
        ex["font_size"] = size
    return SimpleNamespace(name=name, index=-1, class_name="Label",
                           caption=caption, width=width, height=height,
                           parent=None, extra=ex)


def _form(controls, font=None):
    return SimpleNamespace(name="frmMain", controls=controls,
                           font_name=font, font_size=None)


class TestRound20ALocale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_explicit_height_path_extracpu_type(self):
        # ExtraCPU 型：明示新細明體 9pt AutoSize 兩筆，
        # ASCII 長 Caption 寬模型高估（1575 vs 1710、
        # 2520 vs 3150）但高全等 180，高度交叉 proven
        forms = [_form([
            _label("a", "sinner.aa@gmail.com", 1575, 180,
                   font="新細明體", size=9.0),
            _label("b", "http://www.atlas-zone.com/software/",
                   2520, 180, font="新細明體", size=9.0),
            _label("c", "確定", 720, 315, auto=False)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertTrue(ev["proven"])
        self.assertEqual(ev["path"], "explicit_height")
        self.assertEqual(ev["explicit_locale9"], 2)
        self.assertEqual(ev["explicit_autosize_height_exact"], 2)

    def test_explicit_single_not_proven(self):
        # 單筆明示不轉（1cbackup 型：明示 11.25 粗體一筆）
        forms = [_form([
            _label("a", "標題", 1000, 225,
                   font="新細明體", size=11.25)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertFalse(ev["proven"])

    def test_explicit_ms_height_not_proven(self):
        # 明示 AutoSize 高 195（MS 行高）不作交叉證據
        forms = [_form([
            _label("a", "abc@example.com", 1575, 195,
                   font="新細明體", size=9.0),
            _label("b", "http://example.com/", 2520, 195,
                   font="新細明體", size=9.0)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertFalse(ev["proven"])
        self.assertEqual(ev["explicit_autosize_height_exact"], 0)

    def test_explicit_non_locale_size_not_proven(self):
        # EasyCal 型：明示新細明體 16.2 一筆、無 ambient
        forms = [_form([
            _label("a", "", 2532, 420,
                   font="新細明體", size=16.2, auto=False)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertFalse(ev["proven"])
        self.assertEqual(ev["explicit_locale9"], 0)

    def test_explicit_alias_pmingliu(self):
        forms = [_form([
            _label("a", "a@b.com", 900, 180,
                   font="PMingLiU", size=9.0),
            _label("b", "c@d.com", 900, 180,
                   font="PMingLiU", size=9.0)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertTrue(ev["proven"])

    @unittest.skipUnless((SAMPLES / "tw_ExtraCPU.exe").exists(),
                         "無 ExtraCPU 樣本")
    def test_real_samples(self):
        cases = [("tw_ExtraCPU.exe", True),
                 ("tw_EasyCal.exe", False),
                 ("r9_icode_iCode.dll", False),
                 ("r19_tw_1cbackup.exe", False)]
        for fn, want in cases:
            if not (SAMPLES / fn).exists():
                continue
            a = self.mod.analyze_vb6(str(SAMPLES / fn))
            ev = self.mod.vb_locale_default_font_evidence(
                a.forms, a.vb_header.language_id)
            self.assertEqual(ev["proven"], want, (fn, ev))
            if fn == "tw_ExtraCPU.exe":
                self.assertEqual(ev["path"], "explicit_height")


class TestRound20AHimetric(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_toolbar_button_himetric_no_overflow(self):
        # Edwina 型：ButtonWidth=487 HIMETRIC=18.4px，
        # 21 鈕在 560px 內不溢出、無假 overflow chevron
        btns = [{"caption": "", "image_index": i + 1, "style": 0}
                for i in range(15)]
        btns += [{"caption": "", "style": 3}] * 6
        plan = self.mod.ocx_internal_draw_plan(
            "Toolbar",
            {"buttons": btns, "button_width": 487.0,
             "button_height": 466.0},
            0, 0, 560, 40)
        roles = [p["role"] for p in plan]
        self.assertNotIn("overflow_chevron", roles)
        self.assertEqual(roles.count("button"), 15)
        btn = [p for p in plan if p["role"] == "button"][0]
        self.assertAlmostEqual(btn["coords"][2] - btn["coords"][0],
                               487 * 96 / 2540, places=1)

    def test_statusbar_panel_himetric(self):
        # Edwina 型：Panel Width=2469 HIMETRIC=93.3px
        plan = self.mod.ocx_internal_draw_plan(
            "StatusBar",
            {"panels": [{"text": "Line:  3000 / 3000",
                         "width": 2469, "bevel_candidate": 1},
                        {"text": "Column:  100 / 100",
                         "width": 2611, "bevel_candidate": 1}]},
            0, 0, 560, 30)
        panels = [p for p in plan if p["role"] == "panel"]
        self.assertEqual(len(panels), 2)
        self.assertAlmostEqual(
            panels[0]["coords"][2] - panels[0]["coords"][0],
            2469 * 96 / 2540, delta=2)

    def test_listview_column_himetric(self):
        # Othello 型：欄寬 2540 HIMETRIC=96px（非 169px）
        plan = self.mod.ocx_internal_draw_plan(
            "ListView",
            {"lv_columns": [{"text": "名字", "width": 2540},
                            {"text": "断线率", "width": 2540}],
             "hide_column_headers": False},
            0, 0, 244, 214)
        cells = [p for p in plan if p["role"] == "header_cell"]
        self.assertTrue(cells)
        self.assertAlmostEqual(
            cells[0]["coords"][2] - cells[0]["coords"][0],
            96.0, delta=1)

    def test_adodc_caption_under_nav_buttons(self):
        # caption 全文保留、先畫，導覽鈕後畫覆蓋兩端
        plan = self.mod.ocx_internal_draw_plan(
            "Adodc", {"caption": "Adodc1"}, 0, 0, 80, 22,
            caption="Adodc1")
        roles = [p["role"] for p in plan]
        caps = [p for p in plan if p["role"] == "caption"]
        self.assertEqual(len(caps), 1)
        self.assertEqual(caps[0]["text"], "Adodc1")
        self.assertLess(roles.index("caption"),
                        roles.index("nav_button"))


class TestRound20ACeiling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def state(self, cls_name, extra, **kw):
        return self.mod.ocx_ceiling_instance_state(
            cls_name, extra, **kw)[0]

    def test_correct_instances(self):
        self.assertEqual(self.state(
            "Adodc", {"caption": "Adodc1"}), "correct")
        self.assertEqual(self.state(
            "DataGrid",
            {"column_count": 2,
             "grid_columns": [{"caption": "Kode", "width": 840},
                              {"caption": "Nama", "width": 1740}]}),
            "correct")
        self.assertEqual(self.state(
            "ProgressBar", {"min": 0.0, "max": 100.0}), "correct")
        self.assertEqual(self.state(
            "Slider", {"min": 5, "max": 220, "value": 100}),
            "correct")
        self.assertEqual(self.state(
            "SSTab", {"tabs": 2, "tab_captions": ["A", "B"],
                      "tabs_per_row": 2, "curr_tab": 0,
                      "style": 0}), "correct")
        self.assertEqual(self.state(
            "StatusBar",
            {"panels": [{"text": "x", "width": 2469}]}), "correct")
        self.assertEqual(self.state(
            "Toolbar",
            {"buttons": [{"caption": "", "style": 0}] * 15,
             "button_width": 487.0, "button_height": 466.0},
            width_twips=8400), "correct")
        self.assertEqual(self.state(
            "TreeView", {"indentation": 618, "style": 7}),
            "correct")

    def test_approx_instances(self):
        # MSComctlLib Slider：value 缺席（VH 型）不轉
        self.assertEqual(self.state(
            "Slider", {"max": 100, "tick_frequency": 10}), "approx")
        # SSTab style=1 / 資料不全（pcmania71 型）不轉
        self.assertEqual(self.state(
            "SSTab", {"tabs": 2, "tab_captions": ["A", "B"],
                      "tabs_per_row": 2, "curr_tab": 0,
                      "style": 1}), "approx")
        self.assertEqual(self.state(
            "SSTab", {"tabs": 12,
                      "tab_captions": ["&Tama"] * 12}), "approx")
        # DataGrid 欄位空（Coba/Stock 型）不轉
        self.assertEqual(self.state(
            "DataGrid", {"column_count": 2, "grid_columns": []}),
            "approx")
        # Adodc Caption 缺（febritecno 型）不轉
        self.assertEqual(self.state("Adodc", {}), "approx")
        # 整類不轉：TabStrip/ListView/MSFlexGrid/ImageCombo
        for cls_name in ("TabStrip", "ListView", "MSFlexGrid",
                         "ImageCombo"):
            self.assertEqual(self.state(cls_name, {}), "approx",
                             cls_name)

    def test_toolbar_overflow_approx(self):
        self.assertEqual(self.state(
            "Toolbar",
            {"buttons": [{"caption": "", "style": 0}] * 40,
             "button_width": 1032.0, "button_height": 1005.0},
            width_twips=5160), "approx")


if __name__ == "__main__":
    unittest.main()

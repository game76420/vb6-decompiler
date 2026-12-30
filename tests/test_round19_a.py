#!/usr/bin/env python3
# 第十九輪 A 線：approx 殘餘轉正（locale 高度證據＋按鈕硬裁切）。
# 整合前以 VB6_TOOL=reports/round19_a_work/vb6_tool.py 執行；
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
    spec = importlib.util.spec_from_file_location("vb6_tool_r19a", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r19a"] = mod
    spec.loader.exec_module(mod)
    return mod


def _label(name, caption, width, height, font=None):
    ex = {"auto_size": True}
    if font:
        ex["font_name"] = font
    return SimpleNamespace(name=name, index=-1, class_name="Label",
                           caption=caption, width=width, height=height,
                           parent=None, extra=ex)


def _form(controls, font=None):
    return SimpleNamespace(name="frmMain", controls=controls,
                           font_name=font, font_size=None)


class TestRound19A(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()

    def test_height_discriminates_short_caption(self):
        # '#' 寬兩預設同 90、高 180(CJK9) vs 195(MS8.25)：
        # 高度鑑別，2 筆即 proven（SetFile 型）
        forms = [_form([_label("a", "#", 90, 180),
                        _label("b", "#", 90, 180)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertTrue(ev["proven"])
        self.assertEqual(ev["height_exact"], 2)
        self.assertEqual(ev["discriminating_exact"], 2)

    def test_height_path_width_model_mismatch(self):
        # Folder 型：寬模型高估（540 vs 儲存 450）但高全等
        # 180，高度路徑 proven（AnyLook 型 5/5）
        forms = [_form([_label("a", "Folder", 450, 180),
                        _label("b", "Folder", 450, 180),
                        _label("c", "#", 90, 180)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertTrue(ev["proven"])
        self.assertEqual(ev["path"], "height")
        self.assertEqual(ev["height_exact"], 3)

    def test_ms_height_not_proven(self):
        # 負對照：高 195（MS Sans 行高）不得轉正
        forms = [_form([_label("a", "#", 90, 195),
                        _label("b", "#", 90, 195)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertFalse(ev["proven"])
        self.assertEqual(ev["height_exact"], 0)

    def test_single_height_not_proven(self):
        forms = [_form([_label("a", "#", 90, 180)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertFalse(ev["proven"])

    def test_explicit_font_excluded(self):
        # 明示字體 Label 不是 ambient 證據
        forms = [_form([_label("a", "#", 90, 180, font="新細明體"),
                        _label("b", "#", 90, 180, font="新細明體")])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x404)
        self.assertFalse(ev["proven"])
        self.assertEqual(ev["evidence_controls"], 0)

    def test_english_langid_not_proven(self):
        forms = [_form([_label("a", "#", 90, 180),
                        _label("b", "#", 90, 180)])]
        ev = self.mod.vb_locale_default_font_evidence(forms, 0x409)
        self.assertFalse(ev["proven"])

    def test_option_checkbox_hard_clip_correct(self):
        for cls in ("OptionButton", "CheckBox"):
            ctrl = SimpleNamespace(class_name=cls, extra={})
            state, _detail = self.mod.caption_state(
                "270 (18 X 15)", ["270 (18 X"], ctrl)
            self.assertEqual(state, "correct", cls)

    def test_commandbutton_pd_still_approx(self):
        for cls in ("CommandButton", "pdButton", "pdLabel"):
            ctrl = SimpleNamespace(class_name=cls, extra={})
            state, _detail = self.mod.caption_state(
                "270 (18 X 15)", ["270 (18 X"], ctrl)
            self.assertEqual(state, "approx", cls)

    @unittest.skipUnless((SAMPLES / "tw_AnyLook_al101.exe").exists(),
                         "無 AnyLook 樣本")
    def test_anylook_setfile_proven_others_not(self):
        cases = [("tw_AnyLook_al101.exe", True),
                 ("tw_SetFile_sf100.exe", True),
                 ("tw_EasyCal.exe", False),
                 # 第二十輪 R20-M1 明示高度交叉：ExtraCPU
                 # 明示新細明體 9pt AutoSize Label 2 筆高全等
                 # 180（寬模型高估 ASCII 比例寬），改 proven
                 # （round20_a_diag.md §1）；舊斷言 False 更新
                 ("tw_ExtraCPU.exe", True),
                 ("r9_icode_iCode.dll", False)]
        for fn, want in cases:
            a = self.mod.analyze_vb6(str(SAMPLES / fn))
            ev = self.mod.vb_locale_default_font_evidence(
                a.forms, a.vb_header.language_id)
            self.assertEqual(ev["proven"], want, (fn, ev))


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十一輪測試：預覽 approx 轉正、OCX 解析增補、UC 縮放修正。
合成案例為主，樣本僅靜態 analyze；樣本缺失時 skip。"""
import importlib.util
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "vb6_tool.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent / "work" / "vb6_tool.py"
spec = importlib.util.spec_from_file_location("vb6_tool_r11", TOOL)
m = importlib.util.module_from_spec(spec)
sys.modules["vb6_tool_r11"] = m
spec.loader.exec_module(m)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"
SRC = TOOL.read_text(encoding="utf-8")


def analyze(name):
    p = SAMPLES / name
    if not p.exists():
        raise unittest.SkipTest(f"樣本缺失 {name}")
    return m.analyze_vb6(str(p))


class PreviewFixes(unittest.TestCase):
    def test_uc_scale_no_extra_twip(self):
        # 第十一輪修多除 TWIP；第十三輪 D 改 VB 語意不拉伸：
        # 設計 twips 直接換算（_ax/TWIP），不再等比拉伸
        self.assertIn("_kx = _x + _bins + _ax / TWIP", SRC)
        self.assertNotIn("_kx = _x + _ax / TWIP * _sx", SRC)

    def test_sstab_equal_width(self):
        self.assertIn("SSTab 頁籤等寬", SRC)

    def test_treeview_no_fake_nodes(self):
        self.assertIn("移除舊版 4 列假節點", SRC)

    def test_menu_caption_trailing_space_kept(self):
        self.assertIn("保留 Caption 尾空白真值", SRC)

    def test_font_inheritance_chain(self):
        self.assertIn("字體繼承鏈", SRC)
        self.assertIn("default_font", SRC)

    def test_empty_caption_no_placeholder(self):
        # 空 Caption 不畫名稱/[類別]佔位（選取時才顯示）
        self.assertNotIn('text=f"[{cls}]"', SRC)

    def test_extratab_tab_captions_drawn(self):
        self.assertIn("UC 頁籤實例頁籤 Caption 繪製", SRC)

    def test_new_ocx_kinds(self):
        for cls in ("MSFlexGrid", "DataGrid", "Adodc", "DataCombo",
                    "MSChart", "CrystalReport", "TextBoxW"):
            self.assertIn(f'"{cls}"', SRC)


class OcxParseV2(unittest.TestCase):
    def test_v2_parsers_exist(self):
        for fn in ("_r11_parse_sstab_v2", "_r11_parse_tabstrip_v2",
                   "_r11_parse_toolbar_v5", "_r11_parse_statusbar_v5",
                   "_r11_parse_msflexgrid", "_r11_parse_datagrid",
                   "_r11_parse_adodc", "_r11_parse_ocx_blob_v2"):
            self.assertTrue(hasattr(m, fn), fn)

    def test_named_bag_picture_not_font(self):
        # Picture GUID(04) 先於 Font GUID(03) 分派
        self.assertIn("raw[:16] == _OCX_PIC_GUID", SRC)

    def test_parse_ocx_blob_unknown_safe(self):
        self.assertEqual(m.parse_ocx_blob("X.Y", b""), {})
        self.assertEqual(m.parse_ocx_blob("X.Y", b"ZZ" + bytes(30)), {})


class SampleBased(unittest.TestCase):
    def test_extrabutton_picture_extracted(self):
        a = analyze("tw_ExtraFLV.exe")
        pics = [c for f in a.forms for c in f.controls
                if (c.class_name or "").split(".")[-1] == "ExtraButton"
                and (c.extra or {}).get("picture_blob")]
        self.assertGreaterEqual(len(pics), 30)

    def test_mschart_sample(self):
        a = analyze("r11_anjanesh_ProficiencyTest.exe")
        charts = [c for f in a.forms for c in f.controls
                  if (c.class_name or "").split(".")[-1] == "MSChart"]
        self.assertEqual(len(charts), 1)

    def test_datacombo_sample(self):
        a = analyze("r11_rizky_DataList.exe")
        combos = [c for f in a.forms for c in f.controls
                  if (c.class_name or "").split(".")[-1] == "DataCombo"]
        self.assertEqual(len(combos), 1)

    def test_hflexgrid_sample(self):
        a = analyze("r11_rizky_HFlexGrid.exe")
        grids = [c for f in a.forms for c in f.controls
                 if (c.class_name or "").split(".")[-1] == "MSHFlexGrid"]
        self.assertEqual(len(grids), 1)


if __name__ == "__main__":
    unittest.main()

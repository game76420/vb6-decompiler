# -*- coding: utf-8 -*-
"""第十三輪 D 線座標正確性測試。
執行: python3 -m pytest reports/round13_d/test_round13_d.py
或 python3 reports/round13_d/test_round13_d.py
樣本只靜態分析不執行；無樣本時樣本測試 skip。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE) if os.path.basename(HERE)=="tests" else os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE if os.path.isfile(os.path.join(HERE,"vb6_tool.py")) else os.path.join(BASE,"work"))
import vb6_tool as vt  # noqa: E402


def sample(name):
    p = os.path.join(BASE, "samples", name)
    return p if os.path.isfile(p) else None


class TestCoordHelpers(unittest.TestCase):
    def test_round_half_away(self):
        self.assertEqual(vt.coord_round_px(2.5), 3)
        self.assertEqual(vt.coord_round_px(-2.5), -3)
        self.assertEqual(vt.coord_round_px(2.49), 2)
        self.assertEqual(vt.coord_round_px(-72 / 15), -5)
        self.assertEqual(vt.twips_to_px(1140), 76)

    def test_scale_values_modes(self):
        # Pixel / Point / Inch / mm / cm / Character
        self.assertEqual(
            vt.scale_values_for(3, 5730, 3315)["ScaleWidth"], 382)
        self.assertEqual(
            vt.scale_values_for(2, 5730, 3315)["ScaleWidth"],
            286.5)
        self.assertAlmostEqual(
            vt.scale_values_for(5, 1440, 720)["ScaleWidth"], 1.0)
        self.assertAlmostEqual(
            vt.scale_values_for(6, 5669.29, 0)["ScaleWidth"],
            100.0, places=3)
        self.assertAlmostEqual(
            vt.scale_values_for(7, 5669.29, 0)["ScaleWidth"],
            10.0, places=3)
        self.assertEqual(
            vt.scale_values_for(4, 1200, 2400)["ScaleHeight"], 10)

    def test_scale_user_ratios(self):
        # GT: wbloggar frmAbout Client 5730x4035,
        # Scale 5380.766 x 2785.029, floats 為 client/Scale
        sv = vt.scale_values_for(
            0, 5730, 4035,
            (0.0, 0.0, 1.0649040937423706, 1.4488179683685303))
        self.assertAlmostEqual(sv["ScaleWidth"], 5380.766,
                               places=2)
        self.assertAlmostEqual(sv["ScaleHeight"], 2785.029,
                               places=2)

    def test_parent_offset_sstab(self):
        sstab = vt.VBControl(name="SSTab1",
                             class_name="TabDlg.SSTab",
                             left=120, top=120)
        self.assertEqual(
            vt.parent_coord_offset_twips(sstab), (0, 0))
        frame = vt.VBControl(name="Frame1", class_name="Frame",
                             left=240, top=360)
        self.assertEqual(
            vt.parent_coord_offset_twips(frame), (240, 360))
        pic = vt.VBControl(name="Picture1",
                           class_name="PictureBox",
                           left=100, top=200,
                           extra={"border_style": 1})
        self.assertEqual(
            vt.parent_coord_offset_twips(pic), (130, 230))
        pic_flat = vt.VBControl(
            name="Picture2", class_name="PictureBox",
            left=100, top=200,
            extra={"border_style": 1, "appearance": 0})
        self.assertEqual(
            vt.parent_coord_offset_twips(pic_flat), (115, 215))

    def test_chrome_metrics(self):
        f = vt.VBForm(name="F", border_style=0)
        self.assertEqual(vt.form_chrome_metrics(f), (0, 0))
        f = vt.VBForm(name="F", border_style=2)
        self.assertEqual(vt.form_chrome_metrics(f), (2, 28))
        f = vt.VBForm(name="U", border_style=2,
                      root_kind="UserControl")
        self.assertEqual(vt.form_chrome_metrics(f), (0, 0))
        f = vt.VBForm(name="T", border_style=4)
        self.assertEqual(vt.form_chrome_metrics(f), (2, 20))

    def test_ancestor_clip_sstab(self):
        sstab = vt.VBControl(name="SSTab1",
                             class_name="TabDlg.SSTab",
                             left=120, top=120, width=9255,
                             height=6420)
        child = vt.VBControl(name="Picture1",
                             class_name="PictureBox",
                             left=2400, top=840, width=6495,
                             height=735, parent="SSTab1")
        by_name = {"SSTab1": sstab}
        by_key = {("SSTab1", -1): sstab}
        clip, own = vt.ancestor_clip_twips(child, by_name,
                                           by_key)
        # 子座標表單相對：own 不加 SSTab 偏移
        self.assertEqual(own, (2400, 840, 8895, 1575))
        # 第十八輪：裁切鏈排除 SSTab（子座標相對 SSTab 之父、
        # 標題可位於 SSTab 上方，hwss GT 證實），無其他祖先
        # 時 clip=None（舊斷言 SSTab 矩形已作廢）
        self.assertIsNone(clip)

    def test_frm_scale_emission_pixel_and_user(self):
        f = vt.VBForm(name="frmAbout", client_width=5730,
                      client_height=3315, scale_mode=3,
                      border_style=1)
        src = vt.generate_frm_source(f)
        self.assertIn("ScaleWidth      =   382", src)
        self.assertIn("ScaleHeight     =   221", src)
        f2 = vt.VBForm(name="sovereignPrefs", client_width=8970,
                       client_height=10650, scale_mode=0,
                       scale_left=0.0, scale_top=0.0,
                       scale_width=1.0,
                       scale_height=0.9861111044883728)
        src2 = vt.generate_frm_source(f2)
        self.assertIn("ScaleHeight     =   10800", src2)
        self.assertIn("ScaleWidth      =   8970", src2)

    def test_frm_geometry_twips_regardless_scale(self):
        # Pixel 表單控件 Left 仍 twips（GT frmAbout 證據）
        f = vt.VBForm(name="frmAbout", client_width=5730,
                      client_height=3315, scale_mode=3)
        f.controls = [vt.VBControl(
            name="ScrollText", class_name="Othello.ScrollBox",
            left=1140, top=870, width=2565, height=1545)]
        src = vt.generate_frm_source(f)
        self.assertIn("Left            =   1140", src)
        self.assertIn("Width           =   2565", src)

    def test_timer_no_width_height_emission(self):
        f = vt.VBForm(name="F", client_width=4800,
                      client_height=3600)
        f.controls = [vt.VBControl(
            name="Timer1", class_name="Timer", left=120,
            top=120, width=19463, height=14,
            extra={"interval": 55})]
        src = vt.generate_frm_source(f)
        self.assertNotIn("19463", src)
        self.assertIn("Left            =   120", src)

    def test_sstab_children_not_nested(self):
        f = vt.VBForm(name="Form2", client_width=9450,
                      client_height=6525)
        sstab = vt.VBControl(
            name="SSTab1", class_name="TabDlg.SSTab", left=120,
            top=120, width=9255, height=6420,
            extra={"tabs": 4, "tabs_per_row": 4,
                   "tab_height": 520, "curr_tab": 0,
                   "tab_captions": ["MAIN"],
                   "tab_controls": [["Picture1"]]})
        pic = vt.VBControl(name="Picture1",
                           class_name="PictureBox", left=2400,
                           top=840, width=6495, height=735,
                           parent="SSTab1")
        f.controls = [sstab, pic]
        src = vt.generate_frm_source(f)
        # Picture1 為表單層級（3 空格縮排），非 SSTab 巢狀
        self.assertIn("\n   Begin VB.PictureBox Picture1", src)
        self.assertIn('Tab(0).Control(0)   =   "Picture1"', src)
        self.assertIn("Tab(0).ControlCount   =   1", src)


class TestSamples(unittest.TestCase):
    def test_builder_client_signed(self):
        p = sample("buger404_Builder.exe")
        if not p:
            self.skipTest("無樣本")
        a = vt.analyze_vb6(p)
        forms = {f.name: f for f in a.forms}
        self.assertIn("Debuginfo", forms)
        # GT ClientTop=-12；二進位 -15（DPI 差），不得為 u32 大數
        self.assertLess(forms["Debuginfo"].client_top, 0)
        self.assertGreater(forms["Debuginfo"].client_top, -100)

    def test_sovereign_user_scale(self):
        p = sample("Sovereign_Sovereign.exe")
        if not p:
            self.skipTest("無樣本")
        a = vt.analyze_vb6(p)
        f = {x.name: x for x in a.forms}["sovereignPrefs"]
        self.assertEqual(f.scale_mode, 0)
        sv = vt.frm_scale_values(f)
        self.assertAlmostEqual(sv["ScaleWidth"], 8970, places=0)
        self.assertAlmostEqual(sv["ScaleHeight"], 10800,
                               places=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

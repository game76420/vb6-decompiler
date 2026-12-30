#!/usr/bin/env python3
# 第二十三輪 C 線測試草稿：零控件表單不得消失 +
# StartUpPosition 強證據不被 Icon 內 0x2A 假陽性覆寫。
# 真樣本 r23_connect4（GT InterfaceWindow 零控件、
# Client 45,330,4680x3195、StartUpPosition=2）只靜態分析。
# 整合時移至 tests/test_round23_c.py；工具路徑可用
# VB6_TOOL 環境變數指定（副本驗證用）。
import importlib.util
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = Path(os.environ.get("VB6_TOOL") or ROOT / "work" / "vb6_tool.py")
SAMPLE = ROOT / "samples" / "r23_connect4.exe"
AGENDA = ROOT / "samples" / "r23_agenda.exe"


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r23c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r23c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


@unittest.skipUnless(SAMPLE.exists(), "r23_connect4 樣本不在本地")
class TestZeroControlForm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = M.analyze_vb6(str(SAMPLE))

    def test_form_not_dropped(self):
        self.assertEqual([f.name for f in self.a.forms],
                         ["InterfaceWindow"])
        self.assertEqual(len(self.a.forms[0].controls), 0)

    def test_geometry_matches_gt(self):
        f = self.a.forms[0]
        self.assertEqual((f.client_left, f.client_top,
                          f.client_width, f.client_height),
                         (45, 330, 4680, 3195))
        self.assertEqual(f.border_style, 1)
        self.assertEqual(f.scale_mode, 3)
        self.assertEqual(f.back_color, 0xFF0000)
        self.assertTrue(f.auto_redraw)
        self.assertTrue(f.key_preview)
        self.assertFalse(f.max_button)

    def test_startup_not_overwritten_by_icon(self):
        # GT StartUpPosition=2（CenterScreen）；修前 Icon 位元流
        # 內 2A 00 弱掃描覆寫為 0，且表單整體被丟棄。
        self.assertEqual(self.a.forms[0].start_up_position, 2)


@unittest.skipUnless(AGENDA.exists(), "r23_agenda 樣本不在本地")
class TestNormalFormUnaffected(unittest.TestCase):
    def test_agenda_still_parses(self):
        a = M.analyze_vb6(str(AGENDA))
        self.assertEqual([f.name for f in a.forms], ["MainWindow"])
        self.assertEqual(len(a.forms[0].controls), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)

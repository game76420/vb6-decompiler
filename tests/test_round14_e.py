# -*- coding: utf-8 -*-
"""第十四輪接手測試：UC 字體 weight 粗體判定、MSComm 非視覺
語意（解析面）。樣本只靜態分析，不執行、不載入。"""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = (os.path.dirname(HERE) if os.path.basename(HERE) == "tests"
        else HERE)
_TOOL = (os.path.join(BASE, "work", "vb6_tool.py")
         if os.path.basename(HERE) == "tests"
         else os.path.join(BASE, "vb6_tool.py"))
if not os.path.isfile(_TOOL):
    _TOOL = os.path.join(BASE, "vb6_tool.py")
spec = importlib.util.spec_from_file_location("vt_r14e", _TOOL)
vt = importlib.util.module_from_spec(spec)
sys.modules["vt_r14e"] = vt
spec.loader.exec_module(vt)


class TestUcFontBold(unittest.TestCase):
    def test_weight_700_is_bold(self):
        self.assertTrue(vt.uc_font_is_bold(
            {}, {"name": "Consolas", "size": 12.0, "weight": 700}))

    def test_weight_400_not_bold(self):
        self.assertFalse(vt.uc_font_is_bold({}, {"weight": 400}))

    def test_flags(self):
        self.assertTrue(vt.uc_font_is_bold({"fontbold": True}, {}))
        self.assertTrue(vt.uc_font_is_bold({}, {"bold": True}))
        self.assertFalse(vt.uc_font_is_bold({}, {}))
        self.assertFalse(vt.uc_font_is_bold(None, None))

    def test_bad_weight(self):
        self.assertFalse(vt.uc_font_is_bold({}, {"weight": "x"}))


class TestSerialConsoleParse(unittest.TestCase):
    def test_mscomm_and_uc_font(self):
        path = os.path.join(
            BASE, "samples", "r14_jucko13_SerialConsole.exe")
        if not os.path.isfile(path):
            self.skipTest("樣本缺席（打包環境）")
        a = vt.analyze_vb6(path)
        comm = None
        btn = None
        for f in a.forms:
            for c in f.controls:
                if c.name == "comm":
                    comm = c
                if c.name == "cmdConnect":
                    btn = c
        self.assertIsNotNone(comm)
        self.assertEqual(
            (comm.class_name or "").split(".")[-1], "MSComm")
        # 非視覺控件無 Width/Height（GT .frm 亦無）
        # 第十八輪 B：MSComm 納入 icon-only，width/height 為
        # extent 設計尺寸 570 twips=38px（GT .frm 仍抑制
        # Width/Height 輸出）
        self.assertEqual((comm.width or 0, comm.height or 0),
                         (570, 570))
        self.assertIsNotNone(btn)
        fd = (btn.extra or {}).get("uc_props", {}).get("font", {})
        self.assertEqual(fd.get("name"), "Consolas")
        self.assertTrue(vt.uc_font_is_bold({}, fd))


if __name__ == "__main__":
    unittest.main()

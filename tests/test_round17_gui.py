#!/usr/bin/env python3
# 第十七輪 GUI 版面測試：框架不切內容、右專案面板不被擠出。
# 根因（第十六輪）：左 Notebook 需求寬 2010px、Panedwindow 無
# minsize，1380 視窗右面板只剩 77px、960 視窗被擠出畫面。
import importlib.util
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "work" / "vb6_tool.py"
if not TOOL.exists():  # 解壓包內：vb6_tool.py 在根目錄
    TOOL = ROOT / "vb6_tool.py"


@unittest.skipUnless(os.environ.get("DISPLAY"), "無 DISPLAY，跳過 GUI 版面測試")
class TestRound17Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tkinter as tk
        cls.tk = tk
        spec = importlib.util.spec_from_file_location("vb6_tool_r17", TOOL)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["vb6_tool_r17"] = mod
        spec.loader.exec_module(mod)
        captured = {}
        orig = tk.Tk.mainloop
        tk.Tk.mainloop = lambda self: captured.__setitem__("root", self)
        try:
            mod.run_gui()
        finally:
            tk.Tk.mainloop = orig
        cls.root = captured["root"]
        cls.root.update_idletasks()
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def walk(self, w):
        yield w
        for c in w.winfo_children():
            yield from self.walk(c)

    def main_panes(self):
        for w in self.walk(self.root):
            if w.winfo_class() == "Panedwindow" and w.master is self.root:
                return w.winfo_children()
        self.fail("找不到主 Panedwindow")

    def test_root_request_width_sane(self):
        # 修復前 2280，修復後約 1028
        self.assertLessEqual(self.root.winfo_reqwidth(), 1150)

    def test_right_panel_visible_all_widths(self):
        for width in (1380, 1100, 960):
            self.root.geometry(f"{width}x840+0+0")
            self.root.update_idletasks(); self.root.update()
            left, right = self.main_panes()
            self.assertGreaterEqual(right.winfo_width(), 230,
                                    f"{width}: 右面板 {right.winfo_width()}")
            self.assertGreaterEqual(left.winfo_width(), 480,
                                    f"{width}: 左窗格 {left.winfo_width()}")
            self.assertLessEqual(
                right.winfo_rootx() - self.root.winfo_rootx()
                + right.winfo_width(), width + 2)

    def test_no_overflow_any_tab_small_window(self):
        self.root.geometry("960x700+0+0")
        self.root.update_idletasks(); self.root.update()
        nb = None
        for w in self.walk(self.root):
            if w.winfo_class() == "TNotebook":
                nb = w
                break
        self.assertIsNotNone(nb)
        for tab in nb.tabs():
            nb.select(tab)
            self.root.update_idletasks(); self.root.update()
            for w in self.walk(self.root):
                if w.winfo_class() == "Menu" or not w.winfo_ismapped():
                    continue
                right = (w.winfo_rootx() - self.root.winfo_rootx()
                         + w.winfo_width())
                self.assertLessEqual(
                    right, 962,
                    f"分頁 {nb.tab(tab, 'text')} {w.winfo_class()} "
                    f"右緣 {right} 超出 960 視窗")

    def test_form_preview_props_minsize(self):
        self.root.geometry("960x700+0+0")
        self.root.update_idletasks(); self.root.update()
        for w in self.walk(self.root):
            if w.winfo_class() == "TLabelframe":
                try:
                    text = w.cget("text")
                except Exception:
                    continue
                if text.startswith("Designer"):
                    self.assertGreaterEqual(w.winfo_width(), 330)
                if text == "Properties":
                    self.assertGreaterEqual(w.winfo_width(), 240)


if __name__ == "__main__":
    unittest.main()

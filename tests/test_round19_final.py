#!/usr/bin/env python3
# 第十九輪整合線測試：量測同步（R19-M1 locale 高度證據、
# R19-M2 iconbox 分類器）、多 SSTab harness、B 線 fail
# 繪製修復（零尺寸 UC 圖示框、ambient Font 轉發）。
# 合成控件驗證通用規則，不加樣本專用模板；樣本只靜態
# 分析不執行（本檔不開樣本）。
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reports"))

import round13_final_quantify as r13q  # noqa: E402
import round19_final_quantify as r19q  # noqa: E402

TOOL = ROOT / "work" / "vb6_tool.py"


def load_tool():
    return r13q.load_module("r19finaltest", str(TOOL))


class Ctrl:
    def __init__(self, name, cls, left=0, top=0, width=3000,
                 height=600, caption="", parent="", extra=None):
        self.name, self.class_name = name, cls
        self.left, self.top = left, top
        self.width, self.height = width, height
        self.caption, self.parent = caption, parent
        self.extra = extra or {}
        self.index = -1
        self.tab_index = 0


class Root:
    def __init__(self, name, controls=(), back=0xFFFFFF,
                 font="Tahoma", fsize=8.25, cw=9000, ch=6000,
                 kind="Form"):
        self.name, self.controls = name, list(controls)
        self.caption = ""
        self.client_width, self.client_height = cw, ch
        self.client_left = self.client_top = 0
        self.back_color, self.fore_color = back, None
        self.border_style = 2
        self.font_name, self.font_size = font, fsize
        self.font_weight = 400
        self.font_bold = self.font_italic = False
        self.font_underline = False
        self.font_charset = None
        self.picture_blob = None
        self.icon_blob = None
        self.event_handlers = []
        self.menus = []
        self.menu_tree = []
        self.root_kind = kind
        self.extra = {}


class TestLocaleEvidenceR19(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vt = load_tool()

    def _a(self, labels, lid=0x404):
        form = Root("frmMain", labels)
        form.font_name = None
        return SimpleNamespace(
            forms=[form],
            vb_header=SimpleNamespace(language_id=lid))

    def _label(self, name, cap, w, h):
        return Ctrl(name, "Label", width=w, height=h, caption=cap,
                    extra={"auto_size": True})

    def test_height_path_proven(self):
        # Folder 型寬模型高估、高全等 180 -> 高度路徑 proven
        a = self._a([self._label("a", "Folder", 450, 180),
                     self._label("b", "Folder", 450, 180),
                     self._label("c", "#", 90, 180)])
        ev = r19q.locale_evidence_r19(self.vt, a)
        self.assertTrue(ev["proven"], ev)
        self.assertEqual(ev["path"], "height")
        self.assertEqual(ev["height_exact"], 3)

    def test_short_caption_width_path(self):
        # '#' 寬高全等、高 180 鑑別 -> width 路徑 proven
        a = self._a([self._label("a", "#", 90, 180),
                     self._label("b", "#", 90, 180)])
        ev = r19q.locale_evidence_r19(self.vt, a)
        self.assertTrue(ev["proven"], ev)
        self.assertEqual(ev["discriminating_exact"], 2)

    def test_ms_height_not_proven(self):
        a = self._a([self._label("a", "#", 90, 195),
                     self._label("b", "#", 90, 195)])
        ev = r19q.locale_evidence_r19(self.vt, a)
        self.assertFalse(ev["proven"], ev)

    def test_single_not_proven(self):
        a = self._a([self._label("a", "#", 90, 180)])
        self.assertFalse(
            r19q.locale_evidence_r19(self.vt, a)["proven"])


class TestClassifierR19(unittest.TestCase):
    def test_iconbox_consistency(self):
        ctrls = [Ctrl("c%d" % i, cls) for i, cls in enumerate(
            ("CommonDialog", "MSComm", "SysInfo", "MAPISession",
             "MAPIMessages", "PictureClip", "OLE"))]
        a = SimpleNamespace(forms=[Root("frmMain", ctrls)])
        cons, ceil, _extra, by_cls = \
            r19q.classifier_moves_r19(None, a)
        # 五類 iconbox 轉正；PictureClip/OLE 不入（A 線 §4）
        self.assertEqual(cons, 5, by_cls)
        self.assertEqual(ceil, 5, by_cls)
        for cls in ("CommonDialog", "MSComm", "SysInfo",
                    "MAPISession", "MAPIMessages"):
            self.assertEqual(by_cls[cls], 1)


class TestMultiSSTabHarness(unittest.TestCase):
    def _analysis(self):
        tab_a = Ctrl("tabA", "SSTab", width=6000, height=4000,
                     extra={"curr_tab": 1,
                            "tab_controls": [["a0"], ["a1"],
                                             ["a2"]]})
        tab_b = Ctrl("tabB", "SSTab", top=4500, width=6000,
                     height=4000,
                     extra={"curr_tab": 0,
                            "tab_controls": [["b0"], ["b1"]]})
        ctrls = [tab_a, tab_b,
                 Ctrl("a0", "Label", parent="tabA"),
                 Ctrl("a2", "Label", parent="tabA"),
                 Ctrl("b1", "Label", parent="tabB")]
        form = Root("frmMain", ctrls)
        return SimpleNamespace(forms=[form]), tab_a, tab_b

    def test_curr_state_exists(self):
        a, tab_a, tab_b = self._analysis()
        states = r19q.sstab_states_r19(a)
        self.assertEqual(states[0], {str(id(tab_a)): 1,
                                     str(id(tab_b)): 0})

    def test_merge_home_states(self):
        a, tab_a, tab_b = self._analysis()
        results = []
        for st in r19q.sstab_states_r19(a):
            def rec(name, ok):
                return {"form": "frmMain", "name": name,
                        "index": -1, "cls": "Label",
                        "item": "caption_text",
                        "state": "correct" if ok else "fail",
                        "detail": ""}
            pv = {"all_records": [
                rec("a0", st[str(id(tab_a))] == 0),
                rec("a2", st[str(id(tab_a))] == 2),
                rec("b1", st[str(id(tab_b))] == 1)],
                "items": {},
                "overall": {"correct": 0, "approx": 0,
                            "fail": 3, "denominator": 3}}
            results.append(((st, {}), pv))
        merged = r19q.merge_states_r19(a, results)
        self.assertEqual(merged["overall"]["fail"], 0, merged)
        self.assertEqual(merged["overall"]["correct"], 3)


class TestDrawFixesB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vt = load_tool()
        _draw, cls.canvas, cls.ns = r13q.setup_draw(
            cls.vt, str(TOOL))
        cls.draw = staticmethod(_draw)

    def _items(self, controls, roots):
        inner = getattr(self.canvas, "_canvas", self.canvas)
        inner.items = []
        if hasattr(inner, "_next"):
            inner._next = 1
        self.ns["preview_zoom"]["z"] = 1.0
        self.ns["preview_zoom"]["sstab_pages"] = {}
        self.ns["preview_zoom"]["tabone_pages"] = {}
        form = Root("frmMain", controls)
        self.ns["analysis"] = {"current": SimpleNamespace(
            forms=[form] + list(roots))}
        self.draw(form, all_forms=[form] + list(roots))
        return inner.items

    def test_zero_size_uc_icon_kid_iconbox(self):
        # DownLoad 型：零尺寸 UC、構成控件僅 Inet 圖示類
        root = Root("myDL", controls=[
            Ctrl("I1", "InetCtlsObjects.Inet", 600, 480, 570, 570)],
            cw=480, ch=480, kind="UserControl")
        inst = Ctrl("dl1", "VH.myDL", 4440, 0, 0, 0,
                    extra={"uc_props": {"_extentx": 847,
                                        "_extenty": 847}})
        items = self._items([inst], [root])
        rects = [it for it in items if it["kind"] == "rectangle"
                 and abs((it["coords"][2] - it["coords"][0])
                         - 32) < 0.6
                 and abs((it["coords"][3] - it["coords"][1])
                         - 32) < 0.6]
        self.assertTrue(rects, items)
        texts = [str(it["kwargs"].get("text") or "")
                 for it in items if it["kind"] == "text"]
        self.assertIn("UC", texts)

    def test_uc_ambient_font_forwarding(self):
        # BottoGrid 型：實例 Font 11.25、構成 Label 無明示
        # 字體 -> 子控件文字以 ambient 實例字體繪製
        root = Root("myGrid", controls=[
            Ctrl("Label1", "Label", 135, 90, 855, 180,
                 caption="ucImageList")],
            font="新細明體", fsize=9.0, kind="UserControl")
        inst = Ctrl("g1", "IHateSpam.myGrid", 0, 1920, 10455,
                    3375,
                    extra={"uc_props": {"font": {
                        "name": "新細明體", "size": 11.25,
                        "weight": 400, "charset": 136}},
                        "font_name": "新細明體",
                        "font_size": 11.25})
        items = self._items([inst], [root])
        hits = [it for it in items if it["kind"] == "text"
                and it["kwargs"].get("text") == "ucImageList"]
        self.assertTrue(hits, items)
        font = hits[0]["kwargs"].get("font")
        self.assertEqual(font[0], "新細明體")
        self.assertEqual(font[1], 11)

    def test_uc_kid_intrinsic_font_overridden_by_instance(self):
        # 第三十輪 D 線規則 (a)（round30_d_diag §1，GT 證據
        # ucDTPicker MappingInfo 映射 txtInput、ReadProperties
        # 以實例屬性袋覆寫）：實例明示 Font 覆寫 intrinsic
        # 文字構成控件（含 Label），即使構成控件有明示
        # font_name。舊 R19 斷言（期望 root 字級 9）與此
        # 新規則衝突，第三十輪全量測試時更新。
        root = Root("myGrid", controls=[
            Ctrl("Label1", "Label", 135, 90, 855, 180,
                 caption="ucImageList",
                 extra={"font_name": "Tahoma",
                        "font_size": 8.25})],
            font="新細明體", fsize=9.0, kind="UserControl")
        inst = Ctrl("g1", "IHateSpam.myGrid", 0, 1920, 10455,
                    3375,
                    extra={"uc_props": {"font": {
                        "name": "新細明體", "size": 11.25,
                        "weight": 400}}})
        items = self._items([inst], [root])
        hits = [it for it in items if it["kind"] == "text"
                and it["kwargs"].get("text") == "ucImageList"]
        self.assertTrue(hits, items)
        self.assertEqual(hits[0]["kwargs"].get("font")[0],
                         "新細明體")
        self.assertEqual(hits[0]["kwargs"].get("font")[1], 11)


if __name__ == "__main__":
    unittest.main()

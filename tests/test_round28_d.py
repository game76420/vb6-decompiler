# -*- coding: utf-8 -*-
"""第二十八輪 D 線測試：named-bag 屬性證據 kind、假 Max=22514
移除（真 Max 保留）、字體 charset。證據 r28 新樣本 GT。
class_appearance 量測口徑不變（仍 approx）。
執行：VB6_TOOL=reports/round28_d_work/vb6_tool.py python3 -m pytest tests/test_round28_d.py
整合後預設讀 work/vb6_tool.py。
"""
import ast
import collections
import copy
import importlib.util
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
while not os.path.isdir(os.path.join(ROOT, "samples")) and \
        os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
TOOL = os.environ.get("VB6_TOOL") or (
    os.path.join(HERE, "vb6_tool.py")
    if os.path.exists(os.path.join(HERE, "vb6_tool.py"))
    else os.path.join(ROOT, "work", "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r28d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r28d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def make_bag(entries):
    """entries: [(vt, name, value_bytes)]；LB 表頭+93B2 命名袋。"""
    body = b""
    for idx, (vt, name, val) in enumerate(entries):
        nb = name.encode("utf-16-le")
        cb = 12 + len(nb) + len(val)
        if idx == len(entries) - 1:
            cb = -cb
        body += struct.pack("<HHIi", vt, len(name), 0, cb) + nb + val
    total = 16 + len(body)
    return b"LB\x09\x00" + struct.pack("<I", total) + \
        b"\x93\xb2\x00\x00" + struct.pack("<I", total) + body


def vt8(s):
    return struct.pack("<I", len(s)) + s.encode("utf-16-le")



class TestEvidenceKind(unittest.TestCase):
    def test_treeview_evidence(self):
        blob = make_bag([(3, "indent", struct.pack("<i", 19)),
                         (3, "itemheight", struct.pack("<i", 17)),
                         (3, "treeviewstyle", struct.pack("<i", 1))])
        out = M.parse_ocx_blob("SomeLib.SomeTree", blob)
        self.assertEqual(out["evidence_kind"], "treeview")

    def test_label_and_edit_evidence(self):
        blob = make_bag([(8, "url", vt8("https://example.com")),
                         (8, "text", vt8("Link"))])
        self.assertEqual(M.parse_ocx_blob("L.C", blob)["evidence_kind"],
                         "label")
        blob = make_bag([(3, "labelposition", struct.pack("<i", 1)),
                         (11, "labelvisible", struct.pack("<h", -1))])
        self.assertEqual(M.parse_ocx_blob("L.C", blob)["evidence_kind"],
                         "edit")

    def test_no_evidence_no_kind(self):
        blob = make_bag([(3, "indent", struct.pack("<i", 19)),
                         (8, "caption", vt8("x"))])
        self.assertNotIn("evidence_kind", M.parse_ocx_blob("L.C", blob))
        # imagelist 型不判定（避免 font 分母虛增）
        blob = make_bag([(3, "colourdepth", struct.pack("<i", 24)),
                         (3, "size", struct.pack("<i", 13776))])
        self.assertNotIn("evidence_kind", M.parse_ocx_blob("L.C", blob))


class TestRealSamples(unittest.TestCase):
    def _ctrls(self, fname):
        path = os.path.join(ROOT, "samples", fname)
        if not os.path.exists(path):
            self.skipTest(fname + " 樣本不存在")
        a = M.analyze_vb6(path)
        return [c for f in a.forms for c in f.controls]

    def test_fake_max_removed_named_bag(self):
        # GT 無 Max 屬性（Form1.frm/frmHyperlink.frm 核對）
        for fname in ("r28_supertext_test.exe",
                      "r28_hyperlink_sample.exe",
                      "r28_gdidtester.exe"):
            for c in self._ctrls(fname):
                self.assertNotEqual(c.extra.get("max"), 22514,
                                    (fname, c.name))

    def test_fake_max_removed_intrinsic(self):
        for c in self._ctrls("r28_extvw_ocx.ocx"):
            if c.class_name in ("Label", "CommandButton"):
                self.assertNotIn("max", c.extra, c.name)

    def test_true_max_retained_updown(self):
        # GT Max=0（frmMain.frm udnLeft/udnTop）
        ups = [c for c in self._ctrls("r28_movecontrols.dll")
               if c.class_name.endswith("UpDown")]
        self.assertEqual(len(ups), 2)
        for c in ups:
            self.assertEqual(c.extra.get("max"), 0)

    def test_evidence_kind_real(self):
        eks = {(c.name, c.extra.get("evidence_kind"))
               for c in self._ctrls("r28_extvw_browse.exe")}
        self.assertIn(("ExTvw", "treeview"), eks)
        eks = {c.extra.get("evidence_kind")
               for c in self._ctrls("r28_supertext_test.exe")}
        self.assertIn("edit", eks)
        eks = {c.extra.get("evidence_kind")
               for c in self._ctrls("r28_hyperlink_sample.exe")}
        self.assertIn("label", eks)

    def test_font_charset_gt(self):
        # Wingdings 3 charset=2、superText charset=162（GT 全等）
        cs = {c.extra.get("font_charset")
              for c in self._ctrls("r28_movecontrols.dll")
              if c.extra.get("font_name") == "Wingdings 3"}
        self.assertEqual(cs, {2})
        cs = {c.extra.get("font_charset")
              for c in self._ctrls("r28_supertext_test.exe")
              if c.extra.get("font_name")}
        self.assertEqual(cs, {162})

    def test_pcode_techdemo(self):
        # 德文 P-Code 樣本（NativeCodeStart=0，LangID 0x407）
        path = os.path.join(ROOT, "samples", "r28_extvw_techdemo.exe")
        if not os.path.exists(path):
            self.skipTest("techdemo 不存在")
        a = M.analyze_vb6(path)
        self.assertFalse(a.project_info.is_native)
        self.assertEqual(a.vb_header.language_id, 0x407)


# ------------------------------------------------------------ 繪製
# loader 同 test_round13_c（AST 抽預覽繪製、fake canvas）
class _FakeFont:
    def __init__(self, family=None, size=None, weight=None,
                 slant=None, underline=None, **kw):
        self.family, self.size, self.weight = family, size, weight
        self.slant, self.underline = slant, underline


class _FakeTk:
    NW = "nw"; N = "n"; NE = "ne"; W = "w"; CENTER = "center"
    E = "e"; SW = "sw"; S = "s"; SE = "se"; ARC = "arc"

    class PhotoImage:
        def __init__(self, file=None, **kw):
            self._w = self._h = 0

        def width(self):
            return self._w

        def height(self):
            return self._h

        def subsample(self, x, y):
            return self


class _FakeCanvas:
    def __init__(self):
        self.items = []
        self._next = 1
        self.handlers = {}
        self.item_map = {}
        self._photos = []
        self._menu_expanded = None

    def _add(self, kind, coords, kwargs):
        iid = self._next
        self._next += 1
        tags = kwargs.get("tags") or ()
        if isinstance(tags, str):
            tags = (tags,)
        self.items.append({
            "id": iid, "kind": kind,
            "coords": [float(x) for x in coords],
            "kwargs": {k: v for k, v in kwargs.items()
                       if k != "tags"},
            "tags": list(tags), "order": len(self.items)})
        return iid

    def create_rectangle(self, *c, **kw):
        return self._add("rectangle", c, kw)

    def create_oval(self, *c, **kw):
        return self._add("oval", c, kw)

    def create_line(self, *c, **kw):
        return self._add("line", c, kw)

    def create_text(self, *c, **kw):
        return self._add("text", c, kw)

    def create_image(self, *c, **kw):
        return self._add("image", c, kw)

    def create_arc(self, *c, **kw):
        return self._add("arc", c, kw)

    def create_polygon(self, *c, **kw):
        return self._add("polygon", c, kw)

    def delete(self, *a):
        pass

    def bbox(self, *a):
        return (0, 0, 800, 600)

    def configure(self, **kw):
        pass

    def winfo_width(self):
        return 0

    def winfo_height(self):
        return 0

    def bind(self, *a, **kw):
        pass

    def find_overlapping(self, *a):
        return []

    def gettags(self, *a):
        return ()

    def canvasx(self, x):
        return x

    def canvasy(self, y):
        return y


class _Var:
    def set(self, v):
        self.value = v

    def get(self):
        return getattr(self, "value", "")


def _load_draw():
    src = open(TOOL, encoding="utf-8").read()
    tree = ast.parse(src)
    wanted = {"_ctrl_style", "_ctrl_font", "_extract_picture_bytes",
              "_photoimage_from_blob", "_abs_pos",
              "_colorref_to_hex", "_icon_photo_from_blob",
              "draw_form_preview", "rect_intersect", "clip_segment",
              "clip_polygon", "ancestor_clip_twips",
              "draw_edit_preview", "fitting_lines", "caption_state",
              "item_bbox", "clipping_state", "ClipCanvasProxy",
              "_CroppedPhoto", "vb_color_to_hex", "is_designer_root",
              "designer_preview_plan", "sstab_hidden_ids",
              "sstab_state_page", "_sstab_on_page",
              "sstab_effective_left", "menu_context_roots",
              "uc_font_is_bold", "vb_locale_default_font_evidence"}
    by_name = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) \
                and node.name in wanted:
            if node.name not in by_name or \
                    node.col_offset < by_name[node.name].col_offset:
                by_name[node.name] = node
    canvas = _FakeCanvas()
    ns = {"tk": _FakeTk,
          "tkfont": type("FT", (), {"Font": _FakeFont}),
          "preview_canvas": canvas, "preview_zoom": {"z": 1.0},
          "_collections_r10": collections,
          "selected_form": {"form": None, "control": None},
          "zoom_info_var": _Var(),
          "show_properties": lambda form, ctrl=None: None,
          "Optional": object, "Dict": dict, "Any": object,
          "Tuple": tuple, "List": list}

    def _exec(name):
        node = copy.deepcopy(by_name[name])
        node.decorator_list = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.arg):
                sub.annotation = None
            if isinstance(sub, ast.FunctionDef):
                sub.returns = None
        mod = ast.Module(body=[node], type_ignores=[])
        ast.fix_missing_locations(mod)
        exec(compile(mod, f"<r27d:{name}>", "exec"), ns)

    for name in ("vb_color_to_hex", "is_designer_root",
                 "designer_preview_plan", "rect_intersect",
                 "clip_segment", "clip_polygon",
                 "ancestor_clip_twips", "_CroppedPhoto",
                 "ClipCanvasProxy", "draw_edit_preview",
                 "fitting_lines", "caption_state", "item_bbox",
                 "clipping_state", "_ctrl_style", "_ctrl_font",
                 "_extract_picture_bytes", "_photoimage_from_blob",
                 "_abs_pos", "_colorref_to_hex",
                 "_icon_photo_from_blob", "_sstab_on_page",
                 "sstab_state_page", "sstab_hidden_ids",
                 "sstab_effective_left", "menu_context_roots",
                 "uc_font_is_bold",
                 "vb_locale_default_font_evidence",
                 "draw_form_preview"):
        if name in by_name:
            _exec(name)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name)
                and t.id in ("ICON_ONLY_CLASSES",)
                for t in node.targets):
            mod = ast.Module(body=[copy.deepcopy(node)],
                             type_ignores=[])
            ast.fix_missing_locations(mod)
            exec(compile(mod, "<r27d:const>", "exec"), ns)
    ns.setdefault("is_designer_root", lambda f: False)
    ns.setdefault("designer_preview_plan", lambda f: [])
    ns["DESIGNER_ROOT_KINDS"] = ("DataReport", "DataEnvironment")
    ns["preview_canvas"] = ns["ClipCanvasProxy"](
        canvas, mode="designer")
    _exec("draw_form_preview")
    return ns["draw_form_preview"], canvas, ns


class _Ctrl:
    def __init__(self, name, cls, extra=None):
        self.name, self.class_name = name, cls
        self.left, self.top = 0, 0
        self.width, self.height = 6000, 2400
        self.caption, self.parent = "", ""
        self.extra = extra or {}
        self.index = -1
        self.tab_index = 0


class _Root:
    def __init__(self, controls):
        self.name = "frmMain"
        self.controls = controls
        self.caption = ""
        self.client_width, self.client_height = 9000, 6000
        self.client_left = self.client_top = 0
        self.back_color = 0xFFFFFF
        self.fore_color = None
        self.border_style = 2
        self.font_name, self.font_size = "Tahoma", 8.25
        self.font_weight = 400
        self.font_underline = False
        self.picture_blob = None
        self.icon_blob = None
        self.event_handlers = []
        self.menus = []
        self.menu_tree = []
        self.root_kind = "Form"
        self.extra = {}



class TestEvidenceDrawing(unittest.TestCase):
    _cache = None

    def _draw(self, ctrl):
        if TestEvidenceDrawing._cache is None:
            TestEvidenceDrawing._cache = _load_draw()
        draw, canvas, ns = TestEvidenceDrawing._cache
        canvas.items.clear()
        form = _Root([ctrl])
        ns["analysis"] = {"current": type("A", (), {
            "forms": [form]})()}
        draw(form, None, all_forms=[form])
        return canvas.items

    def test_treeview_evidence_draws_white_client(self):
        ctrl = _Ctrl("Tree1", "SomeLib.SomeTree",
                     extra={"evidence_kind": "treeview"})
        items = self._draw(ctrl)
        whites = [it for it in items if it["kind"] == "rectangle"
                  and it["kwargs"].get("fill") == "#ffffff"]
        # 表單底 1 個 + treeview 客戶區 1 個
        self.assertGreaterEqual(len(whites), 2,
                                "treeview 證據應畫白底客戶區")

    def test_no_evidence_no_white_client(self):
        ctrl = _Ctrl("Tree1", "SomeLib.SomeTree", extra={})
        items = self._draw(ctrl)
        whites = [it for it in items if it["kind"] == "rectangle"
                  and it["kwargs"].get("fill") == "#ffffff"]
        # 僅表單底 1 個，無 treeview 客戶區
        self.assertEqual(len(whites), 1)


if __name__ == "__main__":
    unittest.main()

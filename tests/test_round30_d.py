# -*- coding: utf-8 -*-
"""第三十輪 D 線測試：UC 構成繪製字體/前景繼承（fail 3 修復）。

證據（GT 原始碼）：
- ucDTPicker：Font/ForeColor 以 MappingInfo 映射 txtInput，
  ReadProperties 以實例屬性袋覆寫 txtInput 設計字體/前景。
- LabelW/ComboBoxW/CheckBoxW：無明示 Font 時繼承 Ambient.Font，
  明示者保留；ComboBoxW Style=2 設計期顯示 Ambient.DisplayName。
規則：實例明示 Font/ForeColor 覆寫 intrinsic 文字構成控件；
無明示構成控件繼承 ambient（實例值優先，其次定義 root）；
巢狀 UC 明示值保留。量測口徑不變。
執行：VB6_TOOL=reports/round30_d_work/vb6_tool.py \
  python3 -m pytest tests/test_round30_d.py
整合後預設讀 work/vb6_tool.py。
"""
import ast
import collections
import copy
import importlib.util
import os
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
if not os.path.isabs(TOOL):
    TOOL = os.path.join(ROOT, TOOL)


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r30d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r30d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class _FakeFont:
    def __init__(self, family=None, size=None, weight=None,
                 slant=None, underline=None, **kw):
        self.family, self.size, self.weight = family, size, weight
        self.slant, self.underline = slant, underline


class _FakeTkFont:
    Font = _FakeFont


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
              "designer_preview_plan",
              # 第二十三輪整合修復：draw_form_preview 後續輪次
              # 新增 sstab_hidden_ids 依賴，抽取清單同步補上
              # （基線工具同樣 1/16，屬既有 harness 過時）
              "sstab_hidden_ids", "sstab_state_page",
              "_sstab_on_page", "sstab_effective_left",
              "menu_context_roots", "uc_font_is_bold",
              "vb_locale_default_font_evidence"}
    by_name = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) \
                and node.name in wanted:
            if node.name not in by_name or \
                    node.col_offset < by_name[node.name].col_offset:
                by_name[node.name] = node
    canvas = _FakeCanvas()
    ns = {"tk": _FakeTk, "tkfont": _FakeTkFont,
          "preview_canvas": canvas, "preview_zoom": {"z": 1.0},
          "_collections_r10": collections,
          "selected_form": {"form": None, "control": None},
          "zoom_info_var": _Var(),
          "show_properties": lambda form, ctrl=None: None,
          "Optional": object, "Dict": dict, "Any": object,
          "Tuple": tuple, "List": list}
    order = ("vb_color_to_hex", "is_designer_root",
             "designer_preview_plan", "rect_intersect", "clip_segment",
             "clip_polygon", "ancestor_clip_twips", "_CroppedPhoto",
             "ClipCanvasProxy", "draw_edit_preview", "fitting_lines",
             "caption_state", "item_bbox", "clipping_state",
             "_ctrl_style", "_ctrl_font", "_extract_picture_bytes",
             "_photoimage_from_blob", "_abs_pos", "_colorref_to_hex",
             "_icon_photo_from_blob", "_sstab_on_page",
             "sstab_state_page", "sstab_hidden_ids",
             "sstab_effective_left", "menu_context_roots",
             "uc_font_is_bold",
             "vb_locale_default_font_evidence",
             "draw_form_preview")
    for name in order:
        if name not in by_name:
            continue
        node = copy.deepcopy(by_name[name])
        node.decorator_list = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.arg):
                sub.annotation = None
            if isinstance(sub, ast.FunctionDef):
                sub.returns = None
        mod = ast.Module(body=[node], type_ignores=[])
        ast.fix_missing_locations(mod)
        exec(compile(mod, f"<r13c:{name}>", "exec"), ns)
    # 頂層常數依賴（同上 harness 同步）：直接抽取賦值節點
    for node in tree.body:
        _targets = node.targets if isinstance(
            node, ast.Assign) else [node.target] if isinstance(
            node, ast.AnnAssign) else []
        if _targets and any(
                isinstance(t, ast.Name)
                and t.id in ("ICON_ONLY_CLASSES", "VB_SYSTEM_COLORS",
                             "TWIP")
                for t in _targets):
            mod = ast.Module(body=[copy.deepcopy(node)],
                             type_ignores=[])
            ast.fix_missing_locations(mod)
            exec(compile(mod, "<r13c:const>", "exec"), ns)
    ns.setdefault("is_designer_root", lambda f: False)
    ns.setdefault("designer_preview_plan", lambda f: [])
    ns["DESIGNER_ROOT_KINDS"] = ("DataReport", "DataEnvironment")
    proxy = ns["ClipCanvasProxy"](canvas, mode="designer")
    ns["preview_canvas"] = proxy
    # draw_form_preview 需以 proxy 為 canvas 重抽（閉包全域）
    node = copy.deepcopy(by_name["draw_form_preview"])
    node.decorator_list = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.arg):
            sub.annotation = None
        if isinstance(sub, ast.FunctionDef):
            sub.returns = None
    mod = ast.Module(body=[node], type_ignores=[])
    ast.fix_missing_locations(mod)
    exec(compile(mod, "<r13c:draw>", "exec"), ns)
    return ns["draw_form_preview"], canvas, ns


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
    def __init__(self, name, controls=(), back=None, fore=None,
                 border=2, font="Tahoma", fsize=8.25,
                 cw=6000, ch=1200, kind="UserControl"):
        self.name, self.controls = name, list(controls)
        self.caption = ""
        self.client_width, self.client_height = cw, ch
        self.client_left = self.client_top = 0
        self.back_color, self.fore_color = back, fore
        self.border_style = border
        self.font_name, self.font_size = font, fsize
        self.font_weight = 400
        self.font_underline = False
        self.picture_blob = None
        self.icon_blob = None
        self.event_handlers = []
        self.menus = []
        self.menu_tree = []
        self.root_kind = kind
        self.extra = {}




_DRAW_CACHE = None


def _draw_form(form, roots):
    global _DRAW_CACHE
    if _DRAW_CACHE is None:
        _DRAW_CACHE = _load_draw()
    draw, canvas, ns = _DRAW_CACHE
    canvas.items = []
    canvas._next = 1
    ns["preview_zoom"]["z"] = 1.0
    ns["analysis"] = {"current": type("A", (), {
        "forms": [form] + list(roots)})()}
    draw(form, None, all_forms=[form] + list(roots))
    return canvas.items


def _draw(controls, roots):
    form = Root("frmMain", controls, back=0xFFFFFF,
                cw=9000, ch=6000, kind="Form")
    form.font_name, form.font_size = "Tahoma", 8.25
    return _draw_form(form, roots)


def _uc_ctrl(name, cls, props, **kw):
    extra = {"uc_props": props}
    if "forecolor" in props:
        extra["fore_color"] = props["forecolor"]
    if isinstance(props.get("font"), dict):
        extra["font_name"] = props["font"].get("name")
        extra["font_size"] = props["font"].get("size")
    return Ctrl(name, cls, extra=extra, **kw)


def _font_of(item):
    f = item["kwargs"].get("font")
    if isinstance(f, (tuple, list)) and len(f) >= 2:
        return f[0], f[1]
    return getattr(f, "family", None), getattr(f, "size", None)


def _texts(items, ctrl=None):
    out = []
    for it in items:
        if it["kind"] != "text":
            continue
        if ctrl is not None and str(id(ctrl)) not in it["tags"]:
            continue
        out.append(it)
    return out


def _find(items, text, ctrl=None):
    return [it for it in _texts(items, ctrl)
            if str(it["kwargs"].get("text") or "") == text]


class TestRealSamples(unittest.TestCase):
    def test_wenote_instance_font_fore_override_textbox(self):
        a = M.analyze_vb6(os.path.join(
            ROOT, "samples", "r29_wenote.exe"))
        form = next(f for f in a.forms if f.name == "frmNote")
        ctrl = next(c for c in form.controls
                    if c.name == "ucDTPicker1")
        items = _draw_form(form, a.forms)
        hits = _find(items, "1899-12-30", ctrl)
        self.assertTrue(hits, "txtInput 文字未畫出")
        fam, size = _font_of(hits[0])
        self.assertEqual(fam, "微软雅黑")
        self.assertEqual(size, 10)  # 9.75 捨入（量測同口徑）
        self.assertEqual(
            str(hits[0]["kwargs"].get("fill")).lower(), "#404040")

    def test_colorselector_ambient_combo_and_explicit_label(self):
        a = M.analyze_vb6(os.path.join(
            ROOT, "samples", "r29_colorcontrols.ocx"))
        form = next(f for f in a.forms
                    if f.name == "frmColorDialog")
        ctrl = next(c for c in form.controls
                    if c.name == "ColorSelector1")
        items = _draw_form(form, a.forms)
        combo = _find(items, "cboColorSystem", ctrl)
        self.assertTrue(combo, "Style=2 構成下拉設計名稱未畫出")
        self.assertEqual(_font_of(combo[0]), ("Segoe UI", 9))
        mode = _find(items, "Mode:", ctrl)
        self.assertTrue(mode)
        # 巢狀 UC 明示字體保留（7.2 -> 7），不被 ambient 覆寫
        self.assertEqual(_font_of(mode[0]), ("Segoe UI", 7))


class TestSyntheticInheritance(unittest.TestCase):
    def test_instance_overrides_intrinsic_text_kid(self):
        root = Root("myPicker", controls=[
            Ctrl("txtIn", "TextBox", 0, 0, 2000, 300,
                 extra={"text": "2024-01-01",
                        "font_name": "MS Sans Serif",
                        "font_size": 8.25,
                        "fore_color": 0xF9894D})],
            font="宋体", fsize=9.0, cw=2400, ch=400)
        c = _uc_ctrl("picker1", "myPicker", {
            "forecolor": 0x404040,
            "font": {"name": "微软雅黑", "size": 9.75,
                     "weight": 400}},
            width=2400, height=400)
        items = _draw([c], [root])
        hits = _find(items, "2024-01-01", c)
        self.assertTrue(hits)
        self.assertEqual(_font_of(hits[0]), ("微软雅黑", 10))
        self.assertEqual(
            str(hits[0]["kwargs"].get("fill")).lower(), "#404040")

    def test_no_instance_font_kid_inherits_root_ambient(self):
        root = Root("myPanel", controls=[
            Ctrl("cboMode", "ComboBoxW", 0, 300, 1400, 336,
                 extra={"uc_props": {"style": 2}}),
            Ctrl("lblCap", "Label", 0, 0, 1400, 240,
                 caption="標題")],
            font="Segoe UI", fsize=9.0, cw=3000, ch=900)
        combo_root = Root("ComboBoxW", font=None, fsize=None)
        c = _uc_ctrl("panel1", "myPanel", {},
                     width=3000, height=900)
        items = _draw([c], [root, combo_root])
        combo = _find(items, "cboMode", c)
        self.assertTrue(combo)
        self.assertEqual(_font_of(combo[0]), ("Segoe UI", 9))
        cap = _find(items, "標題", c)
        self.assertTrue(cap)
        self.assertEqual(_font_of(cap[0]), ("Segoe UI", 9))

    def test_nested_uc_explicit_font_retained(self):
        root = Root("myOuter", controls=[
            Ctrl("lblIn", "LabelW", 0, 0, 1400, 240,
                 caption="Mode:",
                 extra={"uc_props": {
                     "caption": "Mode:",
                     "font": {"name": "Segoe UI", "size": 7.2,
                              "weight": 400}},
                     "font_name": "Segoe UI",
                     "font_size": 7.2})],
            font="Segoe UI", fsize=9.0, cw=3000, ch=600)
        label_root = Root("LabelW", font=None, fsize=None)
        # 實例明示字體亦不覆寫巢狀 UC 明示字體
        c = _uc_ctrl("outer1", "myOuter", {
            "font": {"name": "Arial", "size": 12.0,
                     "weight": 400}},
            width=3000, height=600)
        items = _draw([c], [root, label_root])
        hits = _find(items, "Mode:", c)
        self.assertTrue(hits)
        self.assertEqual(_font_of(hits[0]), ("Segoe UI", 7))

    def test_combo_style_not2_no_design_name(self):
        root = Root("myPanel2", controls=[
            Ctrl("cboEdit", "ComboBoxW", 0, 0, 1400, 336,
                 extra={"uc_props": {"style": 0}})],
            font="Segoe UI", fsize=9.0, cw=3000, ch=600)
        combo_root = Root("ComboBoxW", font=None, fsize=None)
        c = _uc_ctrl("panel1", "myPanel2", {},
                     width=3000, height=600)
        items = _draw([c], [root, combo_root])
        self.assertFalse(_find(items, "cboEdit", c))


class TestQuantifyScriptInterface(unittest.TestCase):
    def test_round30_quantify_sets(self):
        path = os.path.join(ROOT, "reports",
                            "round30_final_quantify.py")
        if not os.path.exists(path):
            self.skipTest("round30_final_quantify.py 不存在")
        spec = importlib.util.spec_from_file_location(
            "r30q", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["r30q"] = mod
        spec.loader.exec_module(mod)
        all219, vb4, combos = mod.load_all_specs()
        self.assertEqual(len(all219), 219)
        self.assertEqual(len(combos["all219"]), 219)
        self.assertEqual(len(combos["all188"]), 188)
        # VB4 清單整合時填入：介面存在且與 all219 不重疊
        self.assertEqual(combos["vb4new"],
                         [s["label"] for s in vb4])
        self.assertFalse(set(combos["vb4new"])
                         & set(combos["all219"]))


if __name__ == "__main__":
    unittest.main()

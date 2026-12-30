# -*- coding: utf-8 -*-
"""第十三輪 C 線測試：pd*/UC 繪製品質深化（屬性真值 glyph）。

自帶 fake canvas，AST 抽取副本 vb6_tool.py 的預覽繪製函式
headless 執行（同 reconcile 量測 loader 作法）。合成控件驗證
通用規則，不看樣本專用名稱；class_appearance 口徑不在本測試
範圍（owner-drawn 維持 approx，不灌 glyph 分）。
執行：python3 -m pytest test_round13_c.py 或 python3 test_round13_c.py
"""
import ast
import collections
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "vb6_tool.py")
if not os.path.exists(TOOL):  # 整合進 tests/ 後的備援路徑
    TOOL = os.path.join(os.path.dirname(HERE),
                        "work", "vb6_tool.py")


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
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name)
                and t.id in ("ICON_ONLY_CLASSES",)
                for t in node.targets):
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


def _draw(controls, roots, form_back=0xFFFFFF):
    global _DRAW_CACHE
    if _DRAW_CACHE is None:
        _DRAW_CACHE = _load_draw()
    draw, canvas, ns = _DRAW_CACHE
    canvas.items = []
    canvas._next = 1
    ns["preview_zoom"]["z"] = 1.0
    form = Root("frmMain", controls, back=form_back,
                cw=9000, ch=6000, kind="Form")
    form.font_name, form.font_size = "Tahoma", 8.25
    ns["analysis"] = {"current": type("A", (), {
        "forms": [form] + list(roots)})()}
    draw(form, None, all_forms=[form] + list(roots))
    return canvas.items


def _texts(items):
    return [str(it["kwargs"].get("text") or "")
            for it in items if it["kind"] == "text"]


def _uc_ctrl(name, cls, props, **kw):
    extra = {"uc_props": props}
    if "backcolor" in props:
        extra["back_color"] = props["backcolor"]
    if "forecolor" in props:
        extra["fore_color"] = props["forecolor"]
    if props.get("enabled") is False:
        extra["enabled"] = False
    return Ctrl(name, cls, extra=extra, **kw)


# --------------------------------------------------------------- 測試
def test_check_without_caption_draws_box():
    root = Root("myCheckBox")
    c = _uc_ctrl("chk1", "myCheckBox",
                 {"caption": "", "value": False})
    items = _draw([c], [root])
    rects = [it for it in items if it["kind"] == "rectangle"]
    assert len(rects) >= 2, "無 caption 勾選框應畫出"


def test_radio_oval_and_mark():
    root = Root("myRadioButton")
    c = _uc_ctrl("opt1", "myRadioButton",
                 {"caption": "選項", "value": True})
    items = _draw([c], [root])
    assert any(it["kind"] == "oval" for it in items)
    assert "選項" in _texts(items)


def test_radio_without_value_draws_empty_oval():
    root = Root("myRadioButton")
    c = _uc_ctrl("opt1", "myRadioButton", {"caption": "選項"})
    items = _draw([c], [root])
    assert any(it["kind"] == "oval" for it in items)


def test_title_arrow_from_value():
    root = Root("myTitle")
    c = _uc_ctrl("t1", "myTitle",
                 {"caption": "區段", "value": False})
    items = _draw([c], [root])
    assert "▶" in _texts(items) and "區段" in _texts(items)


def test_slider_value_text_sigdigits_and_notch():
    root = Root("mySlider", controls=[
        Ctrl("ss", "mySliderStandalone", 0, 300, 4000, 300),
        Ctrl("sp", "mySpinner", 4500, 300, 1200, 300)],
        cw=6000, ch=900)
    sub1 = Root("mySliderStandalone")
    sub2 = Root("mySpinner")
    c = _uc_ctrl("s1", "mySlider",
                 {"caption": "強度", "min": 0.0, "max": 1.0,
                  "value": 0.5, "sigdigits": 2,
                  "notchvaluecustom": 0.25},
                 width=6000, height=900)
    items = _draw([c], [root, sub1, sub2])
    assert "0.50" in _texts(items), _texts(items)
    assert any(it["kind"] == "line" for it in items), "notch 刻度"


def test_spinner_sigdigits_format():
    root = Root("mySpinner")
    c = _uc_ctrl("sp1", "mySpinner",
                 {"min": 0.0, "max": 10.0, "value": 2.5,
                  "sigdigits": 3})
    items = _draw([c], [root])
    assert "2.500" in _texts(items)


def test_dropdown_without_caption_arrow():
    root = Root("myDropDown")
    c = _uc_ctrl("d1", "myDropDown", {})
    items = _draw([c], [root])
    assert "▼" in _texts(items)


def test_root_fore_and_host_back_fallback():
    root = Root("myLabel", back=None, fore=0x404040)
    c = _uc_ctrl("l1", "myLabel", {"caption": "標籤"})
    items = _draw([c], [root], form_back=0x112233)
    main = [it for it in items if it["kind"] == "rectangle"
            and "ctrl" in it["tags"]][0]
    assert main["kwargs"].get("fill") == "#332211", main
    txt = [it for it in items if it["kind"] == "text"
           and it["kwargs"].get("text") == "標籤"][0]
    assert txt["kwargs"].get("fill") == "#404040", txt


def test_borderless_and_border_style():
    root = Root("myListBoxOD", border=1)
    c = _uc_ctrl("lb1", "myListBoxOD",
                 {"caption": "清單", "borderlessmode": True})
    items = _draw([c], [root])
    main = [it for it in items if it["kind"] == "rectangle"
            and "ctrl" in it["tags"]][0]
    assert main["kwargs"].get("outline") == "", main
    root2 = Root("myPanel", border=1)
    c2 = _uc_ctrl("p1", "myPanel", {"caption": "面板"})
    items2 = _draw([c2], [root2])
    main2 = [it for it in items2 if it["kind"] == "rectangle"
             and "ctrl" in it["tags"]][0]
    assert main2["kwargs"].get("outline") == "#606060", main2


def test_hyperlink_underline_and_alignment():
    root = Root("myHyperlink")
    c = _uc_ctrl("h1", "myHyperlink",
                 {"caption": "連結", "url": "https://example.invalid",
                  "alignment": 2})
    items = _draw([c], [root])
    txt = [it for it in items if it["kind"] == "text"
           and it["kwargs"].get("text") == "連結"][0]
    font = txt["kwargs"].get("font")
    style = font[2] if isinstance(font, tuple) else ""
    assert "underline" in style, font
    assert txt["kwargs"].get("anchor") == "center", txt


def test_textbox_multiline_scrollbars_password():
    root = Root("myTextBox", border=0)
    c = _uc_ctrl("t1", "myTextBox",
                 {"text": "secret", "passwordchar": "*",
                  "scrollbars": 2, "multiline": True},
                 height=1200)
    items = _draw([c], [root])
    assert "******" in _texts(items)
    assert "secret" not in _texts(items)


def test_curcolor_swatch_reserves_caption():
    root = Root("myColorSelector")
    c = _uc_ctrl("cs1", "myColorSelector",
                 {"caption": "顏色", "curcolor": 0x0000FF})
    items = _draw([c], [root])
    assert any(it["kind"] == "rectangle"
               and it["kwargs"].get("fill") == "#ff0000"
               for it in items)


def test_gradient_colors_band():
    root = Root("myGradientSelector")
    c = _uc_ctrl("g1", "myGradientSelector",
                 {"caption": "漸層",
                  "gradientcolorleft": 0x000000,
                  "gradientcolormiddle": 0x808080,
                  "gradientcolorright": 0xFFFFFF},
                 height=900)
    items = _draw([c], [root])
    fills = {it["kwargs"].get("fill") for it in items
             if it["kind"] == "rectangle"}
    assert {"#000000", "#808080", "#ffffff"} <= fills, fills


def test_container_kid_glyph_recursion():
    # 容器子控件為勾選葉型：遞迴 glyph 畫勾選框+caption
    kid_root = Root("myCheckBox")
    cont = Root("myPanel", controls=[
        Ctrl("chk", "myCheckBox", 0, 0, 3000, 450,
             extra={"uc_props": {"caption": "子選項",
                                 "value": True}})],
        cw=6000, ch=900)
    c = _uc_ctrl("p1", "myPanel", {"caption": "面板"},
                 width=6000, height=900)
    items = _draw([c], [cont, kid_root])
    assert "子選項" in _texts(items)
    assert any(it["kind"] == "line" and it["kwargs"].get("width") == 2
               for it in items), "子控件勾記"


def test_disabled_button_grey():
    root = Root("myButton")
    c = _uc_ctrl("b1", "myButton",
                 {"caption": "確定", "enabled": False})
    items = _draw([c], [root])
    txt = [it for it in items if it["kind"] == "text"
           and it["kwargs"].get("text") == "確定"][0]
    assert txt["kwargs"].get("fill") == "#808080", txt


def test_no_sample_specific_names():
    src = open(TOOL, encoding="utf-8").read()
    i = src.index("第十三輪 C：繪製品質依屬性真值深化")
    j = src.index('if kind == "ocx":', i)
    seg = src[i:j]
    assert "pd" not in seg.replace("approx", ""), \
        "UC glyph 規則不應寫死 pd 樣本名"


if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in fns:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as e:
            failed += 1
            print(f"FAIL {name}: {e!r}")
    print(f"{len(fns) - failed}/{len(fns)} PASS")
    sys.exit(1 if failed else 0)

#!/usr/bin/env python3
# 第十九輪 icon 線：專案樹 icon 映射、assets 載入、缺檔退回重繪。
# 整合前以 VB6_TOOL=reports/round19_icon_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py。
import hashlib
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))  # 交付包版面：根目錄
EXTRACTOR = ROOT / "tools" / "extract_vb6_icons.py"
VB6_EXE = ROOT / "reference" / "vb6_archive" / "pe" / "VB6.EXE"
REFERENCE_TREE = ROOT / "reference" / "vb6_icons" / "tree"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakePhoto:
    """假 PhotoImage：記錄 put/transparency，不需顯示器。"""

    def __init__(self, master=None, file=None, width=None, height=None):
        self.file = file
        self.width = width
        self.height = height
        self.puts = []
        self.transparent = []

    def put(self, data, to=None):
        self.puts.append((data, to))

    def transparency_set(self, x, y, value):
        self.transparent.append((x, y, value))


class TestRound19Icons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("vb6_tool_r19icon", TOOL)

    # ── 映射 ──────────────────────────────────────────────
    def test_icon_keys_cover_strip_and_redraw_only(self):
        m = self.mod
        self.assertEqual(len(m.GUI_TREE_ICON_KEYS), 23)
        self.assertEqual(m.GUI_TREE_ICON_REDRAW_ONLY,
                         ("event", "procedure"))
        for key in ("project", "form", "module", "class",
                    "usercontrol", "mdi_form", "property_page",
                    "data_report", "designer", "dataenvironment",
                    "folder", "folder_open", "resource",
                    "related_document"):
            self.assertIn(key, m.GUI_TREE_ICON_KEYS)

    def test_form_icon_by_root_kind(self):
        m = self.mod
        cases = {"Form": "form", "MDIForm": "mdi_form",
                 "UserControl": "usercontrol",
                 "PropertyPage": "property_page",
                 "DataReport": "data_report",
                 "DataEnvironment": "dataenvironment",
                 "UserDocument": "related_document"}
        for root_kind, key in cases.items():
            form = SimpleNamespace(name="frmX", root_kind=root_kind)
            self.assertEqual(
                m.gui_tree_icon_key_for_form(form, "Forms"), key,
                root_kind)

    def test_form_icon_fallbacks(self):
        m = self.mod
        uc = SimpleNamespace(name="ctlWidget", root_kind="")
        self.assertEqual(
            m.gui_tree_icon_key_for_form(uc, "UserControls"),
            "usercontrol")
        plain = SimpleNamespace(name="frmMain", root_kind="")
        self.assertEqual(
            m.gui_tree_icon_key_for_form(plain, "Forms"), "form")
        self.assertEqual(
            m.gui_tree_icon_key_for_form(plain, ""), "form")

    def test_object_icon_by_hint_and_designer_flags(self):
        m = self.mod
        cases = {"Module": "module", "Class": "class",
                 "Interface": "class", "Form": "form",
                 "UserControl": "usercontrol",
                 "PropertyPage": "property_page",
                 "Designer": "designer"}
        for hint, key in cases.items():
            obj = SimpleNamespace(name="Obj", object_type_hint=hint,
                                  type_flags=0)
            self.assertEqual(
                m.gui_tree_icon_key_for_object(obj, "Classes"), key, hint)
        dr = SimpleNamespace(name="rptX", object_type_hint="Designer",
                             type_flags=0x01018083)
        self.assertEqual(
            m.gui_tree_icon_key_for_object(dr, "Designers"),
            "data_report")
        de = SimpleNamespace(name="deX", object_type_hint="Designer",
                             type_flags=0x03018083)
        self.assertEqual(
            m.gui_tree_icon_key_for_object(de, "Designers"),
            "dataenvironment")
        no_hint = SimpleNamespace(name="modMain", object_type_hint="",
                                  type_flags=0)
        self.assertEqual(
            m.gui_tree_icon_key_for_object(no_hint, "Modules"),
            "module")

    def test_group_and_node_icons(self):
        m = self.mod
        for grp in m.GUI_PROJECT_GROUPS:
            self.assertEqual(m.gui_tree_icon_key_for_group(grp), "folder")
            self.assertEqual(
                m.gui_tree_icon_key_for_group(grp, is_open=True),
                "folder_open")
        self.assertEqual(m.gui_tree_icon_key_for_node("root"), "project")
        self.assertEqual(m.gui_tree_icon_key_for_node("ctrl"),
                         "form_controls")
        self.assertEqual(m.gui_tree_icon_key_for_node("event"), "event")
        self.assertEqual(m.gui_tree_icon_key_for_node("method"),
                         "procedure")
        self.assertEqual(m.gui_tree_icon_key_for_node("note"), "unknown")
        self.assertIsNone(m.gui_tree_icon_key_for_node("lazy"))

    def test_filetype_icons(self):
        m = self.mod
        cases = {"proj.vbp": "project", "frmMain.frm": "form",
                 "modMain.bas": "module", "clsX.cls": "class",
                 "ctlX.ctl": "usercontrol", "pagX.pag": "property_page",
                 "dsrX.dsr": "designer", "app.res": "resource",
                 "readme.txt": "related_document",
                 ".res": "resource", "x.unknown": "unknown", "": "unknown"}
        for name, key in cases.items():
            self.assertEqual(m.gui_tree_icon_key_for_filetype(name), key,
                             name)

    # ── assets 判定與退回 ──────────────────────────────────
    def test_asset_name_and_source(self):
        m = self.mod
        self.assertEqual(m.gui_tree_icon_asset_name("form"),
                         "tree_form.png")
        self.assertIsNone(m.gui_tree_icon_asset_name("event"))
        self.assertIsNone(m.gui_tree_icon_asset_name("nope"))
        with tempfile.TemporaryDirectory() as td:
            adir = Path(td)
            # 缺檔 → redrawn
            self.assertEqual(m.gui_tree_icon_source("form", adir),
                             "redrawn")
            # 損壞檔（非 PNG 簽名）→ redrawn
            (adir / "tree_form.png").write_bytes(b"not a png")
            self.assertEqual(m.gui_tree_icon_source("form", adir),
                             "redrawn")
            # 有效 PNG 簽名 → asset
            (adir / "tree_form.png").write_bytes(
                b"\x89PNG\r\n\x1a\n" + b"\0" * 32)
            self.assertEqual(m.gui_tree_icon_source("form", adir),
                             "asset")
            # 自繪專用恆 redrawn
            self.assertEqual(m.gui_tree_icon_source("event", adir),
                             "redrawn")

    def test_assets_dir_resolution(self):
        m = self.mod
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(m.gui_tree_assets_dir(td),
                             Path(td) / "assets")

    def test_redraw_rows_all_keys(self):
        m = self.mod
        for key in m.GUI_TREE_ICON_ALL_KEYS:
            rows = m.gui_tree_icon_redraw_rows(key)
            self.assertEqual(len(rows), 16, key)
            for row in rows:
                self.assertEqual(len(row), 16, key)
                for ch in row:
                    self.assertIn(ch, m.GUI_TREE_ICON_PALETTE, key)
            # 每張重繪圖至少有非透明像素
            self.assertTrue(
                any(ch != "." for row in rows for ch in row), key)
        # 未知 key 退回 unknown 圖
        self.assertEqual(m.gui_tree_icon_redraw_rows("nope"),
                         m.gui_tree_icon_redraw_rows("unknown"))

    def test_load_icons_missing_assets_all_redrawn(self):
        m = self.mod
        with tempfile.TemporaryDirectory() as td:
            icons = m.gui_load_tree_icons(
                assets_dir=Path(td) / "no_such_dir",
                photo_factory=FakePhoto)
        self.assertEqual(set(icons), set(m.GUI_TREE_ICON_ALL_KEYS))
        for key, (photo, source) in icons.items():
            self.assertEqual(source, "redrawn", key)
            self.assertEqual(len(photo.puts), 16, key)

    def test_load_icons_asset_preferred_and_corrupt_fallback(self):
        m = self.mod
        with tempfile.TemporaryDirectory() as td:
            adir = Path(td)
            (adir / "tree_form.png").write_bytes(
                b"\x89PNG\r\n\x1a\n" + b"\0" * 32)
            icons = m.gui_load_tree_icons(assets_dir=adir,
                                          photo_factory=FakePhoto)
        photo, source = icons["form"]
        self.assertEqual(source, "asset")
        self.assertTrue(photo.file.endswith("tree_form.png"))
        self.assertEqual(icons["module"][1], "redrawn")
        self.assertEqual(icons["event"][1], "redrawn")

    def test_load_icons_factory_failure_no_crash(self):
        m = self.mod

        def bad_factory(**kwargs):
            raise RuntimeError("no display")

        with tempfile.TemporaryDirectory() as td:
            icons = m.gui_load_tree_icons(assets_dir=td,
                                          photo_factory=bad_factory)
        self.assertEqual(icons, {})

    def test_load_icons_asset_load_failure_falls_back(self):
        m = self.mod
        calls = []

        def flaky_factory(master=None, file=None, width=None,
                          height=None):
            calls.append(file)
            if file is not None:
                raise RuntimeError("corrupt png")
            return FakePhoto(master=master, width=width, height=height)

        with tempfile.TemporaryDirectory() as td:
            adir = Path(td)
            (adir / "tree_form.png").write_bytes(
                b"\x89PNG\r\n\x1a\n" + b"\0" * 32)
            icons = m.gui_load_tree_icons(assets_dir=adir,
                                          photo_factory=flaky_factory)
        self.assertEqual(icons["form"][1], "redrawn")
        self.assertEqual(set(icons), set(m.GUI_TREE_ICON_ALL_KEYS))


@unittest.skipUnless((ROOT / "work" / "assets").is_dir(),
                     "本地 work/assets 不存在（公開包無原版 icon）")
class TestLocalAssets(unittest.TestCase):
    def test_work_assets_complete_and_match_reference(self):
        assets = ROOT / "work" / "assets"
        names = sorted(p.name for p in assets.glob("*.png"))
        self.assertEqual(len([n for n in names
                              if n.startswith("tree_")]), 23)
        self.assertEqual(len([n for n in names
                              if n.startswith("filetype_")]), 22)
        if REFERENCE_TREE.is_dir():
            for name in names:
                ref = REFERENCE_TREE / name
                self.assertTrue(ref.is_file(), name)
                self.assertEqual(
                    hashlib.sha256((assets / name).read_bytes()).hexdigest(),
                    hashlib.sha256(ref.read_bytes()).hexdigest(), name)


@unittest.skipUnless(EXTRACTOR.is_file() and VB6_EXE.is_file(),
                     "提取工具或 reference VB6.EXE 不存在")
class TestExtractor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ext = load_module("extract_vb6_icons_r19", EXTRACTOR)
        cls.pe = cls.ext.PEResources(VB6_EXE.read_bytes())

    def test_extract_tree_icons_match_reference_pixels(self):
        extracted = self.ext.extract_tree_icons(self.pe)
        self.assertEqual(len(extracted), 23)
        if REFERENCE_TREE.is_dir():
            for name, result in self.ext.verify_against(
                    extracted, REFERENCE_TREE):
                self.assertEqual(result, "逐像素相同", name)

    def test_extract_filetype_icons_match_reference_pixels(self):
        extracted = self.ext.extract_filetype_icons(self.pe)
        self.assertEqual(len(extracted), 22)
        if REFERENCE_TREE.is_dir():
            for name, result in self.ext.verify_against(
                    extracted, REFERENCE_TREE):
                self.assertEqual(result, "逐像素相同", name)

    def test_extractor_rejects_non_pe(self):
        with self.assertRaises(self.ext.ExtractError):
            self.ext.PEResources(b"not a pe file at all........")


if __name__ == "__main__":
    unittest.main()

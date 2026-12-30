#!/usr/bin/env python3
# 第二十五輪 D 線測試：無表單專案不捏造表單、空 Caption
# 頂層選單、點陣字型免小字收縮、WMP blob 解析。
# 真樣本只靜態分析。整合時移至 tests/test_round25_d.py；
# 工具路徑可用 VB6_TOOL 環境變數指定（副本驗證用）。
import importlib.util
import os
import struct
import sys
import unittest
from pathlib import Path

_here = Path(__file__).resolve()
ROOT = next(p for p in _here.parents if (p / "samples").is_dir())
TOOL = Path(os.environ.get("VB6_TOOL") or ROOT / "work" / "vb6_tool.py")


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r25d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r25d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()
S = ROOT / "samples"


@unittest.skipUnless((S / "r25_getenvinfo.exe").exists(), "樣本不在本地")
class TestNoFormProject(unittest.TestCase):
    def test_module_only_no_invented_form(self):
        # GT：GetEnvironmentInformationProgram 僅 CoreModule、
        # Startup="Sub Main"、無表單。修前 GUITable 硬讀垃圾
        # 條目捏造 CoreModule 表單+CommandButton。
        a = M.analyze_vb6(str(S / "r25_getenvinfo.exe"))
        self.assertEqual(a.vb_header.form_count, 0)
        self.assertEqual(a.forms, [])

    def test_other_module_only_stay_empty(self):
        for name in ("r25_directorytree", "r25_listprocesses",
                     "r25_shortcutreader"):
            a = M.analyze_vb6(str(S / f"{name}.exe"))
            self.assertEqual(a.forms, [], name)

    def test_parse_gui_table_zero_count(self):
        a = M.analyze_vb6(str(S / "r25_getenvinfo.exe"))
        self.assertEqual(M.parse_gui_table(a.pe, a.vb_header), [])

    def test_normal_form_unaffected(self):
        a = M.analyze_vb6(str(S / "r25_vb6ball.exe"))
        self.assertEqual([f.name for f in a.forms], ["InterfaceWindow"])
        self.assertEqual(len(a.forms[0].controls), 1)


@unittest.skipUnless((S / "r25_calendar.exe").exists(), "樣本不在本地")
class TestEmptyCaptionMenu(unittest.TestCase):
    def test_tray_root_caption_empty(self):
        a = M.analyze_vb6(str(S / "r25_calendar.exe"))
        tray = next(f for f in a.forms if f.name == "frmSystemTray")
        root = tray.menu_tree["roots"][0]
        self.assertEqual(root["name"], "mnuSystemTray")
        self.assertEqual(root["caption"], "")
        self.assertEqual([c["caption"] for c in root["children"]],
                         ["&Show", "&Hide", "E&xit"])


class TestBitmapFont(unittest.TestCase):
    def test_ms_sans_no_small_shrink(self):
        m = M.vb_font_metrics("MS Sans Serif", 8.25)
        # profile 0.97、無 3% 收縮（修前 0.97*0.97=0.9409）
        self.assertAlmostEqual(m["family_scale"], 0.97, places=6)

    def test_tahoma_keeps_small_shrink(self):
        m = M.vb_font_metrics("Tahoma", 8.25)
        self.assertAlmostEqual(m["family_scale"], 0.97, places=6)

    def test_ms_sans_width_closer_to_gt(self):
        # GT AutoSize：'Password' MS Sans 8.25 非粗寬 46px
        # （aimSignOn Label2，繼承預設字型）
        w = M.vb_text_width_px("Password", "MS Sans Serif", 8.25)
        self.assertLessEqual(abs(w - 46), 3)


class TestWmpBlob(unittest.TestCase):
    def _blob(self):
        vals = [(8, ""), (5, 1.0), (3, 0), (5, 0.0), (8, ""),
                (3, 1), (11, -1), (3, 0), (11, -1), (8, ""),
                (3, 50), (11, 0), (8, "full"), (11, 0), (11, 0),
                (11, -1), (11, -1), (11, 0), (8, ""), (8, ""),
                (8, ""), (8, ""), (11, 0)]
        b = b"LB" + struct.pack("<H", 9) + struct.pack("<I", 164)
        b += struct.pack("<I", 0x30000)
        for vt, v in vals:
            b += struct.pack("<H", vt)
            if vt == 3:
                b += struct.pack("<i", v)
            elif vt == 5:
                b += struct.pack("<d", v)
            elif vt == 11:
                b += struct.pack("<h", v)
            else:
                raw = (v + "\x00").encode("utf-16-le")
                b += struct.pack("<I", len(raw)) + raw
        b += struct.pack("<ii", 767, 767)
        return b

    def test_parse_fields(self):
        out = M.parse_ocx_blob("WMPLibCtl.WindowsMediaPlayer",
                               self._blob())
        self.assertEqual(out["ui_mode"], "full")
        self.assertEqual(out["volume"], 50)
        self.assertEqual(out["rate"], 1.0)
        self.assertEqual(out["auto_start"], -1)
        self.assertEqual(out["extent_x"], 767)
        self.assertEqual(out["ocx_family"], "wmp_variant")

    def test_vt_mismatch_rejected(self):
        b = bytearray(self._blob())
        b[12:14] = struct.pack("<H", 3)  # URL 應為 vt8
        self.assertIsNone(M._r25_parse_wmp(bytes(b)))

    def test_ceiling_stays_approx(self):
        state, _ = M.ocx_ceiling_instance_state(
            "WindowsMediaPlayer", {"ui_mode": "full"})
        self.assertEqual(state, "approx")


@unittest.skipUnless((S / "r25_ezhengyin.exe").exists(), "樣本不在本地")
class TestWmpRealSample(unittest.TestCase):
    def test_real_instance(self):
        a = M.analyze_vb6(str(S / "r25_ezhengyin.exe"))
        wmp = next(c for f in a.forms for c in f.controls
                   if "WindowsMediaPlayer" in (c.class_name or ""))
        self.assertEqual(wmp.extra["ui_mode"], "full")
        self.assertEqual(wmp.extra["volume"], 50)
        self.assertEqual(wmp.extra["extent_x"], 767)
        self.assertIs(wmp.extra["visible"], False)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# 第十八輪 C 線：UpDown Enabled 證據＋caption 硬裁切＋approx 殘餘。
# 整合前以 VB6_TOOL=reports/round18_c_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py。
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))  # 交付包版面：根目錄
SAMPLE = ROOT / "samples" / "r17_homeworld_hwss.exe"


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r18c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r18c"] = mod
    spec.loader.exec_module(mod)
    return mod


class TestRound18C(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_tool()
        # 交付包不含樣本：無 samples/ 時樣本相依測試跳過
        cls.has_samples = (ROOT / "samples").is_dir()

    def test_cls255_tag6_enabled_candidate(self):
        # 推定條目：與 Visible(tag7) 同路徑；無實例證據明標，
        # 本測試只驗解碼路徑，不宣稱 hwss 已解出。
        self.assertEqual(self.mod.VB_TAG_TABLE.get((255, 6)),
                         ("Enabled", "b"))
        self.assertEqual(self.mod.VB_TAG_TABLE.get((255, 7)),
                         ("Visible", "b"))
        # 合成 cls255 body：ProgID + tag6=0 + FF
        pid = b"MSComCtl2.UpDown"
        body = bytes([255, len(pid), 0]) + pid + b"\x00\x06\x00\xff"
        cls_b, entries, _cons, status = self.mod.parse_body_tlv(
            body, 0, len(body))
        self.assertEqual(status, "ok")
        self.assertIn(("Enabled", 0),
                      [(e["name"], e["value"]) for e in entries])

    @unittest.skipUnless(SAMPLE.exists(), "無 r17 hwss 樣本")
    def test_hwss_updown_enabled_not_persisted(self):
        # 證據鎖定：GT Enabled 0x3/-1x1，但 TLV 無 tag6/7、
        # ole_blob 除 extent_y/尾端外全等 => enabled 維持 None，
        # 不得臆測寫入（與 test_round17_b 一致）。
        a = self.mod.analyze_vb6(str(SAMPLE))
        ups = [c for f in a.forms for c in f.controls
               if (c.class_name or "").endswith("UpDown")]
        self.assertEqual(len(ups), 4)
        for c in ups:
            self.assertIsNone((c.extra or {}).get("enabled"))
            self.assertIsNone((c.extra or {}).get("visible"))

    def test_updown_disabled_grey_glyph(self):
        plan_on = self.mod.ocx_internal_draw_plan(
            "UpDown", {}, 0, 0, 17, 33)
        plan_off = self.mod.ocx_internal_draw_plan(
            "UpDown", {"enabled": False}, 0, 0, 17, 33)
        glyph_on = [p["fill"] for p in plan_on
                    if p["role"] == "spin_glyph"]
        glyph_off = [p["fill"] for p in plan_off
                     if p["role"] == "spin_glyph"]
        self.assertEqual(glyph_on, ["#000000", "#000000"])
        self.assertEqual(glyph_off,
                         [self.mod._OCX_SHADOW] * 2)

    def test_caption_hard_clip_prefix_semantics(self):
        label = SimpleNamespace(class_name="Label", extra={})
        st, detail = self.mod.caption_state(
            "REPORT AREA", ["REPORT"], label)
        self.assertEqual(st, "correct")
        self.assertIn("硬裁切", detail)
        # WordWrap 明示者不適用硬裁切 correct
        wrap = SimpleNamespace(class_name="Label",
                               extra={"word_wrap": True})
        st, _ = self.mod.caption_state(
            "REPORT AREA", ["REPORT"], wrap)
        self.assertEqual(st, "approx")
        # pd*：AutoFit/Clipped、省略號未證，維持 approx
        for cls_name in ("pdLabel", "pdButton"):
            pd = SimpleNamespace(class_name=cls_name, extra={})
            st, detail = self.mod.caption_state(
                "quick start", ["quick"], pd)
            self.assertEqual(st, "approx", cls_name)
            self.assertIn("pd*", detail)
        # 舊省略號呈現仍 approx，不因硬裁切改版灌分
        st, _ = self.mod.caption_state(
            "REPORT AREA", ["REPORT…"], label)
        self.assertEqual(st, "approx")
        # 人工截斷長度（40）仍 fail，不被前綴分支掩蓋
        long_label = "A" * 60
        st, _ = self.mod.caption_state(
            long_label, [long_label[:40]], label)
        self.assertEqual(st, "fail")

    def test_label_wordwrap_tag_decodes(self):
        # cls1 tag0x1E WordWrap（第九輪建表）須落入 extra 路徑：
        # 此處驗 tag 表與 caption_state 介面，extra 寫入由
        # TLV 套用端 bool 分支負責（整合回歸覆蓋）。
        self.assertEqual(self.mod.VB_TAG_TABLE.get((1, 0x1E)),
                         ("WordWrap", "b"))

    def test_clip_canvas_no_ellipsis(self):
        # ClipCanvasProxy 垂直溢出硬裁切：文字不得以 … 結尾
        drawn = []

        class FakeCanvas:
            def create_text(self, x, y, **kw):
                drawn.append(kw.get("text"))
                return 1

        proxy = self.mod.ClipCanvasProxy(FakeCanvas())
        proxy._clip["1"] = (0, 0, 40, 12)
        proxy._own["1"] = (0, 0, 40, 12)
        proxy.create_text(
            0, 0, anchor="nw", width=40,
            text="a very long caption that cannot fit",
            font=("MS Sans Serif", 8), tags=("ctrl", "1"))
        self.assertTrue(drawn)
        self.assertFalse(str(drawn[0]).endswith("…"))


if __name__ == "__main__":
    unittest.main()

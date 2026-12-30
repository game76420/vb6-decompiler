#!/usr/bin/env python3
# 第十七輪 B 線：UpDown 真樣本（八類缺口首支）解析與樣式。
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "work" / "vb6_tool.py"
if not TOOL.exists():
    TOOL = ROOT / "vb6_tool.py"
SAMPLE = ROOT / "samples" / "r17_homeworld_hwss.exe"


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r17b", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r17b"] = mod
    spec.loader.exec_module(mod)
    return mod


class TestRound17B(unittest.TestCase):
    def test_updown_style_not_overwritten(self):
        # _ctrl_style 在 run_gui 內，改以原始碼檢查無重複鍵覆寫
        src = TOOL.read_text(encoding="utf-8")
        self.assertEqual(src.count('"UpDown": ("#d4d0c8", "#000000", "slider")'), 0)
        self.assertEqual(src.count('"UpDown": ("#d4d0c8"'), 1)

    @unittest.skipUnless(SAMPLE.exists(), "無 r17 hwss 樣本")
    def test_hwss_updown_instances(self):
        mod = load_tool()
        a = mod.analyze_vb6(str(SAMPLE))
        ups = [c for f in a.forms for c in f.controls
               if (c.class_name or "").endswith("UpDown")]
        self.assertEqual(len(ups), 4)
        idx = sorted(c.index for c in ups
                     if c.name == "updnBnkLutEditSeqOffsetNum")
        self.assertEqual(idx, [0, 1, 2])
        # GT 幾何：陣列三支 255x255 twips、aifr 195x495
        for c in ups:
            if c.name == "updnBnkLutEditSeqOffsetNum":
                self.assertEqual((c.width, c.height), (255, 255))
            else:
                self.assertEqual((c.width, c.height), (195, 495))
        # Enabled：TLV 無 Enabled 條目、blob 無差異證據，
        # 不得臆測寫入（維持未解，明標）
        for c in ups:
            self.assertIsNone((c.extra or {}).get("enabled"))


if __name__ == "__main__":
    unittest.main()

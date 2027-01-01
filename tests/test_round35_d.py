#!/usr/bin/env python3
"""第三十五輪 D：新真樣本 19 支與大/小表單 Client 尺寸、置中文字裁切測試。

對象：VB6_TOOL 環境變數指定者，預設 D 線副本
reports/round35_d_work/vb6_tool.py（整合後可改指 work/）。
樣本只靜態分析、絕不執行。執行：python3 tests/test_round35_d.py
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "reports", "round35_d_work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool_r35d", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r35d"] = v
_spec.loader.exec_module(v)

SAMPLES = os.path.join(ROOT, "samples")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


class _FakeCanvas:
    def __init__(self):
        self.texts = []

    def create_text(self, x, y, **kw):
        self.texts.append((x, y, kw))
        return len(self.texts)


def main():
    # 1. 大表單 Client 尺寸（GT frmViewer 20730x12405、
    # frmMain 18630x14505；舊上限 16000x12000 誤判覆寫）
    a = v.analyze_vb6(os.path.join(SAMPLES, "r35_cbm_v2.exe"))
    sizes = {f.name: (f.client_width, f.client_height)
             for f in a.forms}
    check("cbm_v2_viewer_client",
          sizes.get("frmViewer") == (20730, 12405), str(sizes))
    check("cbm_v2_main_client",
          sizes.get("frmMain") == (18630, 14505), str(sizes))
    # 小高表單（GT frmMenu 8100x195；舊下限 ch>=300 拒絕）
    check("cbm_v2_menu_client",
          sizes.get("frmMenu") == (8100, 195), str(sizes))
    check("cbm_v2_all_forms_sized",
          len(sizes) == 10 and all(w and h for w, h in sizes.values()),
          str(sizes))

    # 2. 置中文字中心在容器外：可見前綴硬裁切、不整段丟棄
    fake = _FakeCanvas()
    proxy = v.ClipCanvasProxy(fake)
    proxy._clip["1"] = (0, 0, 100, 40)
    proxy._own["1"] = (80, 10, 130, 30)
    proxy.create_text(102, 20, text="=C=", anchor="center",
                      font=("MS Sans Serif", 9),
                      tags=("ctrl", "1"))
    check("center_text_prefix_visible",
          len(fake.texts) == 1 and
          fake.texts[0][2]["text"] in ("=", "=C") and
          "clipped" in fake.texts[0][2]["tags"], str(fake.texts))
    # 完全在外仍丟棄
    fake2 = _FakeCanvas()
    proxy2 = v.ClipCanvasProxy(fake2)
    proxy2._clip["1"] = (0, 0, 100, 40)
    proxy2._own["1"] = (200, 10, 250, 30)
    proxy2.create_text(225, 20, text="=C=", anchor="center",
                       font=("MS Sans Serif", 9),
                       tags=("ctrl", "1"))
    check("center_text_fully_outside_dropped", not fake2.texts)
    # 左側溢出：可見後綴
    fake3 = _FakeCanvas()
    proxy3 = v.ClipCanvasProxy(fake3)
    proxy3._clip["1"] = (0, 0, 100, 40)
    proxy3._own["1"] = (-30, 10, 20, 30)
    proxy3.create_text(-2, 20, text="=C=", anchor="center",
                       font=("MS Sans Serif", 9),
                       tags=("ctrl", "1"))
    check("center_text_suffix_visible",
          len(fake3.texts) == 1 and
          fake3.texts[0][2]["text"] in ("C=", "="), str(fake3.texts))

    # 3. 新樣本靜態：簡中 Native（明標非繁中）、德文 P-Code DLL、
    # 西文 OCX
    a = v.analyze_vb6(os.path.join(SAMPLES, "r35_clswindow.exe"))
    check("clswindow_chs_native",
          a.vb_header is not None and
          a.vb_header.language_id == 2052 and
          a.project_info is not None and a.project_info.is_native,
          f"{a.vb_header.language_id if a.vb_header else None}")
    a = v.analyze_vb6(os.path.join(SAMPLES, "r35_sbrowser.ocx"))
    check("sbrowser_chs_ocx",
          a.vb_header is not None and
          a.vb_header.language_id == 2052 and len(a.forms) == 1)
    a = v.analyze_vb6(os.path.join(SAMPLES, "r35_vbwidgets.dll"))
    check("vbwidgets_de_pcode",
          a.vb_header is not None and
          a.vb_header.language_id == 1031 and
          a.project_info is not None and
          not a.project_info.is_native,
          f"native={a.project_info.is_native if a.project_info else None}")
    a = v.analyze_vb6(os.path.join(SAMPLES, "r35_datainter.ocx"))
    check("datainter_es_ocx",
          a.vb_header is not None and
          a.vb_header.language_id == 3082 and len(a.forms) == 1)
    a = v.analyze_vb6(os.path.join(SAMPLES, "r35_myanmar.exe"))
    check("myanmar_forms", len(a.forms) == 4 and
          sum(len(f.controls) for f in a.forms) > 700,
          str([(f.name, len(f.controls)) for f in a.forms]))

    print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

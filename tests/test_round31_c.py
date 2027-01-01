#!/usr/bin/env python3
"""第三十一輪 C：新真樣本（FlatScrollBar/繁中/VB4）與三修復測試。

對象：VB6_TOOL 環境變數指定者，預設 reports/round31_c_work/vb6_tool.py
（C 線副本；整合後改指 work/vb6_tool.py 亦應全過）。
樣本只靜態分析、絕不執行。執行：python3 tests/test_round31_c.py
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "reports", "round31_c_work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool_r31c", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r31c"] = v
_spec.loader.exec_module(v)

SAMPLES = os.path.join(ROOT, "samples")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def analyze(name):
    return v.analyze_vb6(os.path.join(SAMPLES, name))


def find(a, form, ctrl):
    for f in a.forms:
        if f.name == form:
            for c in f.controls:
                if c.name == ctrl:
                    return c
    return None


def main():
    # 1. FlatScrollBar 新編譯樣本（glorylands MapEdit，2 實例）
    a = analyze("r31c_mapedit.exe")
    flats = [(f.name, c) for f in a.forms for c in f.controls
             if "FlatScrollBar" in (c.class_name or "")]
    check("flat_count", len(flats) == 2, str([c.name for _, c in flats]))
    vs = find(a, "ctlObjectBrowser", "vScroll1")
    check("flat_vscroll1", vs is not None
          and vs.extra.get("max") == 1
          and vs.extra.get("appearance") == 1
          and (vs.left, vs.top, vs.width, vs.height)
          == (3900, 0, 255, 1455),
          str(vs.extra if vs else None))
    sv = find(a, "frmMain", "scrlValue")
    check("flat_scrlvalue", sv is not None
          and sv.extra.get("max") == 32767
          and sv.extra.get("appearance") == 1
          and sv.extra.get("small_large_change_candidate") == [10, 1])

    # 2. 繁中樣本（LangID 0x404；Native，非 P-Code，明標）
    a = analyze("r31c_cdiubeatup.exe")
    check("cdiu_forms", len(a.forms) == 4, str([f.name for f in a.forms]))
    check("cdiu_upx", any("UPX" in str(e) for e in a.errors))

    # 3. VB4 Timer 幾何/Interval（GT 兩實例）
    a = analyze("r31c_planman.exe")
    t = find(a, "frmLoading", "Timer1")
    check("vb4_timer_planman", t is not None
          and (t.left, t.top, t.width, t.height) == (3840, 600, 480, 480)
          and t.extra.get("interval") == 1,
          str((t.left, t.top, t.extra) if t else None))
    a = analyze("r31c_sd.exe")
    t = find(a, "frmLoading", "Timer1")
    check("vb4_timer_sd", t is not None
          and (t.left, t.top) == (1680, 720)
          and t.extra.get("interval") == 1000)

    # 4. VB4 Caption 垃圾過濾（OCX blob 誤讀）
    p = find(a, "frmWorking", "prgWork")
    check("vb4_progress_caption_clean", p is not None
          and v._is_printable_text(p.caption or ""),
          repr(p.caption if p else None))
    garbage = []
    for fn in ("r31c_planman.exe", "r31c_sd.exe"):
        aa = analyze(fn)
        for f in aa.forms:
            for c in f.controls:
                if c.caption and not v._is_printable_text(c.caption):
                    garbage.append((fn, f.name, c.name))
    check("vb4_no_garbage_caption", not garbage, str(garbage[:5]))
    # 真 Caption 不誤殺
    a = analyze("r31c_planman.exe")
    lab = find(a, "frmLoading", "Label6")
    check("vb4_real_caption_kept", lab is not None
          and "licenced" in (lab.caption or ""), repr(lab.caption if lab else None))

    # 5. VB4 OLE DLL header（DllMain wrapper 入口掃描）
    a = analyze("r31c_bitvectr.dll")
    check("vb4_dll_header", a.project_name == "Project1"
          and not any("簽名驗證失敗" in str(e) for e in a.errors),
          f"{a.project_name} {a.errors[:2]}")
    a = analyze("r31c_easyrg32.dll")
    check("vb4_dll_easyrg", len(a.forms) == 1, str(len(a.forms)))

    # 6. VB4-16 GT 樣本只偵測（明標未支援）
    a = analyze("r31c_vb4dde_src.exe")
    check("vb4_16_detect_only",
          any("16 位元" in str(e) for e in a.errors), str(a.errors[:1]))

    # 7. 無 GT 靜態樣本不崩潰
    for fn, min_forms in [("r31c_align32.exe", 4), ("r31c_copycode.exe", 13),
                          ("r31c_codead32.exe", 22),
                          ("r31c_pa32project.exe", 21),
                          ("r31c_certify.exe", 1)]:
        aa = analyze(fn)
        check(f"static_{fn}", len(aa.forms) >= min_forms,
              f"forms={len(aa.forms)}")

    print(f"{len(PASS)}/{len(PASS) + len(FAIL)} PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

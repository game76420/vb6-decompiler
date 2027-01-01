#!/usr/bin/env python3
"""第三十輪 C：VB4 32 位元事件/預覽/GUI-CLI 整合測試。

對象：VB6_TOOL 環境變數指定者，預設 work/vb6_tool.py（整合後）。
樣本只靜態分析、絕不執行。執行：python3 tests/test_round30_c.py
"""
import importlib.util
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool"] = v
_spec.loader.exec_module(v)

SAMPLES = os.path.join(ROOT, "samples")
PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def analyze(name):
    return v.analyze_vb6(os.path.join(SAMPLES, name))


# script-style：包進 main() 避免 unittest discover import
# 時執行並 sys.exit（loader ERROR）；discover 無 TestCase
# 回 rc=5，round30_run_tests.py 改以腳本執行並解析
# "N/N PASS" 計入（同 test_round13_c 慣例）。
def main():
    # 1. 偵測與標籤
    a = analyze("r30c_3dmaze.exe")
    check("vb4_detect", a.vb_runtime == "VB4", a.vb_runtime)
    check("vb4_label", "VB4 32 位元（VB40032.DLL）" in v.compile_mode_label(a),
          v.compile_mode_label(a))
    check("vb4_status", "VB4 32 位元（VB40032.DLL）" in v.gui_status_text(a),
          v.gui_status_text(a))
    check("vb4_report_label",
          "VB4 32 位元（VB40032.DLL）" in v.format_report(a))
    avail = v.gui_code_view_availability(a)
    # 整合後 B 線 VB4 opcode 表已接，P-Code 檢視可用
    check("vb4_code_views", avail["vb"][0] and avail["pcode"][0]
          and not avail["native"][0], str(avail))

    # 2. 表單/控件/事件（GT 量化見 reports/round30_c_diag.md）
    check("3dmaze_forms", [f.name for f in a.forms] == ["frm3DMaze", "frmParms"],
          str([f.name for f in a.forms]))
    check("3dmaze_ctrls", sum(len(f.controls) for f in a.forms) == 32)
    check("3dmaze_events", sum(len(f.event_handlers) for f in a.forms) == 18)
    frm = a.forms[0]
    for ev in ("Form_KeyDown", "Form_Load", "Form_Paint", "Form_Resize",
               "Form_Unload", "VScroll1_Change", "VScroll1_Scroll",
               "Picture1_Paint", "mnuActionItem_Click", "Timer1_Timer"):
        check(f"3dmaze_event_{ev}", ev in frm.event_handlers)
    parms = a.forms[1]
    check("frmparms_caption", parms.caption == "Parameters", parms.caption)
    check("frmparms_client",
          (parms.client_width, parms.client_height) == (5844, 2136))
    ok_btn = next(c for c in parms.controls if c.name == "cmdOk")
    check("cmdok_geo_cap", ok_btn.caption == "Ok"
          and (ok_btn.left, ok_btn.top, ok_btn.width, ok_btn.height)
          == (480, 1560, 1212, 372), f"{ok_btn.caption} {ok_btn.left}")

    for name, nforms, nctrls, nevents in (
            ("r30c_milltime.exe", 4, 98, 5),
            ("r30c_easyc.exe", 3, 223, 119),
            # 第三十一輪 A：Dir/Drive GUID 更正+EyePiece GUID
            # 進位修正，dswin 事件 108->112（round31_a_diag）
            ("r30c_dswin.exe", 14, 437, 112),
            ("r30c_blakes7scr.scr", 1, 6, 3),
            ("r30c_puffer.scr", 1, 6, 4),
            # 第三十一輪 A：同上 GUID 進位修正，siemu 56->60
            ("r30c_siemu.exe", 18, 139, 60)):
        x = analyze(name)
        check(f"{name}_summary",
              x.vb_runtime == "VB4" and len(x.forms) == nforms
              and sum(len(f.controls) for f in x.forms) == nctrls
              and sum(len(f.event_handlers) for f in x.forms) == nevents,
              f"{x.vb_runtime} {len(x.forms)} "
              f"{sum(len(f.controls) for f in x.forms)} "
              f"{sum(len(f.event_handlers) for f in x.forms)}")

    # 3. decompile 產出（.vbp/.frm 能到哪明標、.bas 不假造）
    tmp = tempfile.mkdtemp(prefix="r30c_")
    try:
        written = v.decompile_to_source(a, tmp)
        names = sorted(os.path.basename(w) for w in written)
        check("decompile_files",
              names == ["Project1.vbp", "README_還原說明.txt",
                        "decompile_report.txt", "frm3DMaze.frm",
                        "frmParms.frm"], str(names))
        frm_src = open(os.path.join(tmp, "frm3DMaze.frm"),
                       encoding="latin1").read()
        check("frm_version4", frm_src.startswith("VERSION 4.00"))
        check("frm_handlers_exact",
              frm_src.count("Private Sub") == 14
              and "Private Sub Form_Resize()" in frm_src
              and "Private Sub Form_Unload(Cancel As Integer)" in frm_src
              and "Label2_Click" not in frm_src)
        # 第三十一輪 B 更新：事件程序體已產出（舊期望
        # "body not recovered" 已不成立，見 round31_b_diag）
        check("frm_stub_note", "VB4 event stub VA" in frm_src
              and "body not recovered" not in frm_src)
        readme = open(os.path.join(tmp, "README_還原說明.txt"),
                      encoding="utf-8").read()
        # 第三十一輪 B/D 更新：.bas 已產出（模組骨架+未歸屬
        # 一般程序池明標）、VB4-16 表單已解析（round31_b/d_diag）
        check("readme_honest", ".bas" in readme and "未歸屬" in readme
              and "16 位元" in readme)
        vbp = open(os.path.join(tmp, "Project1.vbp"),
                   encoding="latin1").read()
        check("vbp_vb4", "Form=frm3DMaze.frm" in vbp
              and "Reference=" not in vbp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 4. VB5/VB6 回歸抽驗（與基線輸出一致，見 diag）
    for name, runtime, nctrls in (("vb5_native_aimwas.exe", "VB5", 7),
                                  ("r27_fontlist.exe", "VB6", 2),
                                  ("r25_scrolllistbox.exe", "VB6", 1)):
        x = analyze(name)
        check(f"regression_{name}",
              x.vb_runtime == runtime
              and sum(len(f.controls) for f in x.forms) == nctrls,
              f"{x.vb_runtime} {sum(len(f.controls) for f in x.forms)}")

    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    print(f"{len(PASS)}/{len(PASS) + len(FAIL)} PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

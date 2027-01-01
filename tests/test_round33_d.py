#!/usr/bin/env python3
"""第三十三輪 D：GUI/CLI 版本明示與匯出（呈現層）測試。

以合成 AnalysisResult（VBAnalysis）測呈現邏輯，假設 A 線
已填 vb_runtime/forms/objects/偽 Basic 容器；另以真 VB3
樣本（只靜態分析、絕不執行）測 CLI --vb-version/--dump/
--decompile 版本行與匯出清單。
對象：VB6_TOOL 環境變數指定者，預設
reports/round33_d_work/vb6_tool.py（整合後指 work/ 亦應全過）。
執行：python3 tests/test_round33_d.py
"""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "reports", "round33_d_work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool_r33d", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r33d"] = v
_spec.loader.exec_module(v)

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail and not cond else ""))


def synth(runtime, with_pseudo=True):
    form = v.VBForm(
        name="frmMain", caption="主表單",
        client_width=6000, client_height=4000,
        controls=[
            v.VBControl(name="cmdGo", class_name="CommandButton",
                        caption="開始", left=300, top=300,
                        width=1500, height=450),
            v.VBControl(name="grdData", class_name="Grid",
                        caption="", left=300, top=900,
                        width=4000, height=2000),
            v.VBControl(name="lblInfo", class_name="Label",
                        caption="說明", left=300, top=3100,
                        width=2000, height=300),
        ],
        event_handlers=["cmdGo_Click", "Form_Load"])
    if with_pseudo:
        form.extra["pseudo_basic"] = {
            "cmdGo_Click": ["MsgBox \"hi\"", "End"]}
    obj = v.VBObject(index=0, name="frmMain", method_count=2,
                     method_names=["cmdGo_Click", "Form_Load"],
                     object_info_va=0, object_type_hint="Form",
                     proc_code_vas=[0, 0], file_offset=0)
    mod = v.VBObject(index=1, name="Module1", method_count=1,
                     method_names=["Main"], object_info_va=0,
                     object_type_hint="Module",
                     proc_code_vas=[0], file_offset=0)
    a = v.VBAnalysis(path="/tmp/synth.exe", pe=None,
                     project_name="SynthProj",
                     forms=[form], objects=[obj, mod],
                     vb_runtime=runtime, filesize=12345,
                     md5="0" * 32)
    return a


def main():
    # 1. 版本正規化：七鍵 + 別名 + 未知不猜
    for raw, key in [("VB1", "VB1"), ("VB2", "VB2"),
                     ("VB3", "VB3"), ("VB4-16", "VB4-16"),
                     ("VB4", "VB4-32"), ("VB4-32", "VB4-32"),
                     ("VB5", "VB5"), ("VB6", "VB6"),
                     ("VBRUN300.DLL", "VB3"),
                     ("VB40016", "VB4-16"),
                     ("MSVBVM60", "VB6"), ("", ""), ("VB7", ""),
                     ("garbage", "")]:
        check(f"version_key_{raw or 'empty'}",
              v.vb_version_key(raw) == key,
              v.vb_version_key(raw))
    check("version_key_analysis",
          v.vb_version_key(synth("VB2")) == "VB2")
    check("legacy_flags",
          v.vb_is_legacy("VB1") and v.vb_is_legacy("VB3")
          and not v.vb_is_legacy("VB4-16")
          and not v.vb_is_legacy("VB6"))

    # 2. 標籤/版本行/標題/狀態/摘要/樹根：七版一致明示
    for rt, key in [("VB1", "VB1"), ("VB2", "VB2"),
                    ("VB3", "VB3"), ("VB4-16", "VB4-16"),
                    ("VB4", "VB4-32"), ("VB5", "VB5"),
                    ("VB6", "VB6")]:
        a = synth(rt)
        check(f"label_{key}", key.split("-")[0] in
              v.vb_version_label(a)
              and "位元" in v.vb_version_label(a),
              v.vb_version_label(a))
        check(f"line_{key}",
              v.vb_version_line(a).startswith(f"VB 版本: {key}"))
        check(f"title_{key}", f"[{key}]" in v.gui_window_title(a)
              and "SynthProj" in v.gui_window_title(a))
        check(f"status_{key}",
              v.vb_version_label(a) in v.gui_status_text(a),
              v.gui_status_text(a))
        summ = v.gui_summary_text(a)
        check(f"summary_{key}",
              f"VB 版本: {key}" in summ and "表單: 1" in summ
              and "控件: 3" in summ, summ)
        check(f"tree_root_{key}",
              v.gui_tree_root_label(a).startswith(f"[{key}]"))
    check("title_none", "VB1–VB6" in v.gui_window_title())
    check("status_none", "VB1–VB6" in v.gui_status_text(None))
    check("line_unknown", "未判定" in v.vb_version_line(""))
    # 既有 VB4 字串不變（舊測試子字串相容）
    check("vb4_label_compat",
          "VB4 32 位元（VB40032.DLL）" in
          v.compile_mode_label(synth("VB4")))
    check("vb416_label_compat",
          "VB40016" in v.compile_mode_label(synth("VB4-16")))
    check("legacy_compile_label",
          "VBRUN300" in v.compile_mode_label(synth("VB3"))
          and "偽 Basic" in v.compile_mode_label(synth("VB3")))

    # 3. Code 檢視可用性：VB1–3 偽 Basic、P-Code/Native 明標
    avail = v.gui_code_view_availability(synth("VB3"))
    check("avail_legacy_vb", avail["vb"][0])
    check("avail_legacy_pcode",
          not avail["pcode"][0] and "偽 Basic" in avail["pcode"][1])
    check("avail_legacy_native", not avail["native"][0])

    # 4. designer fallback：已知逐類、未知框+名稱明標近似
    a = synth("VB3")
    plan = {c.name: v.gui_control_draw_plan(c, a)
            for c in a.forms[0].controls}
    check("designer_known_btn", plan["cmdGo"]["kind"] == "known")
    check("designer_known_label",
          plan["lblInfo"]["kind"] == "known")
    check("designer_fallback_grid",
          plan["grdData"]["kind"] == "fallback"
          and "grdData" in plan["grdData"]["label"]
          and "Grid 近似" in plan["grdData"]["label"]
          and "非原版外觀" in plan["grdData"]["note"],
          str(plan["grdData"]))
    for cls in ("Gauge", "Graph", "Outline", "SpinButton",
                "ThreeD", "UnknownVBX", ""):
        c = v.VBControl(name="x1", class_name=cls)
        check(f"designer_fallback_{cls or 'empty'}",
              v.gui_control_draw_plan(c, a)["kind"] == "fallback")
    c = v.VBControl(name="tb1", class_name="MSComctlLib.Toolbar")
    check("designer_known_progid",
          v.gui_control_draw_plan(c, a)["kind"] == "known")
    check("tree_ctrl_known",
          v.gui_tree_control_label(a.forms[0].controls[0])
          == "cmdGo  (CommandButton)")
    check("tree_ctrl_fallback",
          "Grid 近似" in
          v.gui_tree_control_label(a.forms[0].controls[1]))
    # 已知類別鏡像表須涵蓋 _ctrl_style 全部鍵（防漂移）
    src = open(_TOOL, encoding="utf-8").read()
    m = re.search(r"def _ctrl_style.*?return table\.get",
                  src, re.S)
    keys = set(re.findall(r'"([A-Za-z0-9]+)": \("#', m.group(0)))
    check("known_classes_mirror_ctrl_style",
          keys <= set(v.GUI_KNOWN_CONTROL_CLASSES),
          str(sorted(keys - set(v.GUI_KNOWN_CONTROL_CLASSES))))

    # 5. 偽 Basic：容器彙集 + 文字 + 未還原明標
    bodies = v.gui_pseudo_bodies(a, "frmMain")
    check("pseudo_dict_container",
          bodies.get("cmdGo_Click") == ["MsgBox \"hi\"", "End"],
          str(bodies))
    a2 = synth("VB2", with_pseudo=False)
    a2.forms[0].extra["events"] = [
        {"name": "Form_Load", "object": "frmMain",
         "lines": ["Caption = \"x\""]},
        {"name": "Other_Click", "object": "frmOther",
         "lines": ["End"]}]
    b2 = v.gui_pseudo_bodies(a2, "frmMain")
    check("pseudo_list_container",
          b2.get("Form_Load") == ["Caption = \"x\""]
          and "Other_Click" not in b2, str(b2))
    a3 = synth("VB1", with_pseudo=False)
    a3.pseudo_basic = {"frmMain": {"Form_Load": "Beep"}}
    check("pseudo_nested_container",
          v.gui_pseudo_bodies(a3, "frmMain").get("Form_Load")
          == ["Beep"])
    text = v.gui_pseudo_basic_text(a, "frmMain")
    check("pseudo_text_header",
          "[VB3]" in text and "偽 Basic" in text
          and "VBRUN300" in text)
    check("pseudo_text_body", 'MsgBox "hi"' in text)
    check("pseudo_text_unfilled_marked",
          "本體未提供" in text and "Form_Load" in text)
    one = v.gui_pseudo_basic_text(a, "frmMain", "cmdGo_Click")
    check("pseudo_text_method_filter",
          "cmdGo_Click" in one and "Form_Load" not in one)

    # 6. 報告版本行 + legacy 匯出 + manifest
    rep = v.format_report(a)
    check("report_version_line", "VB 版本: VB3" in rep)
    with tempfile.TemporaryDirectory() as td:
        written = v.decompile_to_source(a, td)
        names = sorted(os.path.basename(w) for w in written)
        check("legacy_export_files",
              names == ["Module1.bas", "README_還原說明.txt",
                        "decompile_report.txt", "frmMain.frm"],
              str(names))
        frm = open(os.path.join(td, "frmMain.frm"),
                   encoding="cp1252", errors="replace").read()
        check("legacy_export_frm_pseudo", 'MsgBox "hi"' in frm)
        readme = open(os.path.join(td, "README_還原說明.txt"),
                      encoding="utf-8").read()
        check("legacy_export_readme",
              "VB 版本: VB3" in readme and "不假造" in readme
              and "近似" in readme)
        man = v.format_export_manifest(a, written, td)
        check("manifest", "VB 版本: VB3" in man
              and f"共 {len(written)} 檔" in man
              and "frmMain.frm" in man)
    with tempfile.TemporaryDirectory() as td:
        exp = v.export_analysis(a, td)
        check("export_analysis_returns_list",
              isinstance(exp, list) and len(exp) >= 6
              and any(w.endswith("report.txt") for w in exp)
              and any(w.endswith("frmMain.frm") for w in exp),
              str(exp))

    # 7. CLI：--help / --vb-version / --dump / --decompile
    def cli(*args):
        return subprocess.run(
            [sys.executable, _TOOL, *args],
            capture_output=True, text=True, timeout=180)
    r = cli("--help")
    check("cli_help_vb1_vb6",
          "VB1" in r.stdout and "VB6" in r.stdout
          and "--vb-version" in r.stdout, r.stdout[:300])
    sample = os.path.join(ROOT, "samples", "r32_boomjam_vb3.exe")
    if os.path.isfile(sample):
        r = cli(sample, "--vb-version")
        check("cli_vb_version_vb3",
              r.returncode == 0 and "VB 版本: VB3" in r.stdout
              and "VBRUN300" in r.stdout,
              f"rc={r.returncode} {r.stdout[:300]} {r.stderr[:200]}")
        r = cli(sample, "--dump")
        check("cli_dump_version_line",
              "VB 版本: VB3" in r.stdout, r.stdout[:400])
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "dec")
            r = cli(sample, "--decompile", out)
            check("cli_decompile_manifest",
                  "VB 版本: VB3" in r.stdout
                  and "匯出檔案清單" in r.stdout
                  and "decompile_report.txt" in r.stdout,
                  f"rc={r.returncode} {r.stdout[:500]}")
            check("cli_decompile_files_exist",
                  os.path.isfile(os.path.join(
                      out, "decompile_report.txt"))
                  and os.path.isfile(os.path.join(
                      out, "README_還原說明.txt")))
    else:
        check("cli_vb3_sample_present", False, sample)

    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

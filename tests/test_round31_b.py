#!/usr/bin/env python3
"""第三十一輪 B：VB4 .bas 模組產出 + OCX ProgID/屬性還原。

GT 對照：Atomic/3DMaze/EzFTP/DSWIN 原始碼（samples/*_source）。
樣本只靜態分析、絕不執行。
執行：VB6_TOOL=reports/round31_b_work/vb6_tool.py \
      python3 tests/test_round31_b.py
整合後預設 work/vb6_tool.py。
"""
import importlib.util
import os
import struct
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool_r31b", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r31b"] = v
_spec.loader.exec_module(v)

SAMPLES = os.path.join(ROOT, "samples")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def analyze(name):
    return v.analyze_vb6(os.path.join(SAMPLES, name))


def ocx(a, ctrl_name):
    for f in a.forms:
        for c in f.controls:
            if c.name == ctrl_name and (c.extra or {}).get("progid"):
                return c
    return None


def main():
    # ── OCX GT 8 實例：ProgID/幾何/TabIndex/Visible/座標 ──
    a3 = analyze("r30a_3dmaze.exe")
    c = ocx(a3, "dlgColor")
    check("ocx_dlgcolor", c is not None
          and c.class_name == "MSComDlg.CommonDialog"
          and (c.left, c.top) == (300, -60)
          and (c.extra.get("extent_x"), c.extra.get("extent_y"))
          == (677, 677)
          and c.extra.get("ocx_version") is None
          and c.extra.get("no_tab_index") is True,
          str(c and (c.class_name, c.left, c.top)))

    aa = analyze("r30a_atomic.exe")
    for nm, geo, tab, ext, props in (
            ("QuitSlider", (120, 2760, 1575, 375), 13, (2778, 661),
             [("LargeChange", 10), ("Max", 100), ("Min", 1),
              ("SelStart", 1), ("TickFrequency", 10), ("Value", 1)]),
            ("LocalTimeSlider", (120, 1680, 1575, 375), 10,
             (2778, 661),
             [("SmallChange", 5), ("Max", 125), ("Min", -125),
              ("TickFrequency", 5)]),
            ("CommPortSlider", (120, 720, 1215, 375), 4, (2143, 661),
             [("LargeChange", 1), ("Max", 4), ("Min", 1),
              ("SelStart", 1), ("Value", 1)])):
        c = ocx(aa, nm)
        check(f"ocx_{nm}", c is not None
              and c.class_name == "ComctlLib.Slider"
              and (c.left, c.top, c.width, c.height) == geo
              and c.extra.get("tab_index") == tab
              and (c.extra.get("extent_x"), c.extra.get("extent_y"))
              == ext
              and c.extra.get("ocx_version") == 65536
              and c.extra.get("stock_props") == 64
              and c.extra.get("vb4_props") == props,
              str(c and c.extra.get("vb4_props")))
    c = ocx(aa, "Comm")
    check("ocx_Comm", c is not None
          and c.class_name == "MSCommLib.MSComm"
          and (c.left, c.top) == (4800, 120)
          and (c.extra.get("extent_x"), c.extra.get("extent_y"))
          == (847, 847)
          and c.extra.get("ocx_version") == 65536
          and c.extra.get("stock_props") == 0
          and c.extra.get("vb4_props")
          == [("Settings", "9600,n,8,1")],
          str(c and c.extra.get("vb4_props")))

    ae = analyze("r30a_ezftp.exe")
    c = ocx(ae, "ProgressBar")
    check("ocx_ProgressBar", c is not None
          and c.class_name == "ComctlLib.ProgressBar"
          and (c.left, c.top, c.width, c.height)
          == (1380, 4560, 4395, 195)
          and c.extra.get("tab_index") == 22
          and c.extra.get("visible") is False
          and (c.extra.get("extent_x"), c.extra.get("extent_y"))
          == (7752, 344)
          and c.extra.get("stock_props") is None,
          str(c and (c.left, c.top, c.extra.get("visible"))))
    c = ocx(ae, "FTP")
    check("ocx_FTP", c is not None
          and c.class_name == "EZFTPLib.EZFTP"
          and (c.left, c.top) == (3300, 2520)
          and (c.extra.get("extent_x"), c.extra.get("extent_y"))
          == (800, 800)
          and c.extra.get("ocx_version") == 65536
          and c.extra.get("stock_props") == 0
          and c.extra.get("no_tab_index") is True,
          str(c and (c.class_name, c.left, c.top)))

    ad = analyze("r30c_dswin.exe")
    c = ocx(ad, "Grid1")
    check("ocx_Grid1", c is not None
          and c.class_name == "MSGrid.Grid"
          and (c.left, c.top, c.width, c.height)
          == (120, 360, 7455, 4815)
          and c.extra.get("tab_index") == 0
          and (c.extra.get("extent_x"), c.extra.get("extent_y"))
          == (13150, 8493)
          and c.extra.get("ocx_version") == 65536
          and c.extra.get("stock_props") == 77
          and c.extra.get("vb4_props") == [
              ("ForeColor", 0), ("BackColor", 16777215),
              ("Rows", 1), ("Cols", 1), ("FixedRows", 0),
              ("FixedCols", 0), ("ScrollBars", 2)],
          str(c and c.extra.get("vb4_props")))

    # 外部元件表 CLSID（記錄+0x00，與 blob CLSID 對上）
    check("ext_clsid_atomic",
          [e.get("clsid") for e in aa.vb4_external] == [
              "{373FF7F0-EB8B-11CD-8820-08002B2F4F5A}",
              "{648A5600-2C6E-101B-82B6-000000000014}"],
          str(aa.vb4_external))

    # ── 模組定位 + 一般程序池 ──
    check("mod_atomic", len(aa.vb4_modules) == 1
          and aa.vb4_modules[0]["descriptor_va"] == 0x402A54
          and aa.vb4_modules[0]["thunk_entry_va"] == 0x402A48
          and len(aa.vb4_general_procs) == 9,
          str(aa.vb4_modules))
    check("mod_dswin", len(ad.vb4_modules) == 2
          and len(ad.vb4_general_procs) == 2,
          f"{len(ad.vb4_modules)}/{len(ad.vb4_general_procs)}")
    check("mod_none_3dmaze", a3.vb4_modules == []
          and len(a3.vb4_general_procs) == 24)

    # ── decompile：.bas/.vbp/.frm ──
    with tempfile.TemporaryDirectory() as td:
        w = v.decompile_to_source(aa, td)
        names = [os.path.basename(x) for x in w]
        check("decompile_atomic_files",
              "Module1.bas" in names and "MainForm.frm" in names
              and "Project1.vbp" in names, str(names))
        bas = open(os.path.join(td, "Module1.bas"),
                   encoding="cp1252").read()
        check("bas_atomic", 'Attribute VB_Name = "Module1"' in bas
              and bas.count("Sub Proc_") == 9
              and "Unassigned general-procedure pool" in bas
              and "?" not in bas.split("Sub Proc_")[0])
        vbp = open(os.path.join(td, "Project1.vbp"),
                   encoding="cp1252").read()
        check("vbp_atomic",
              "Module=Module1; Module1.bas" in vbp
              and "Object={6B7E6392-850A-101B-AFC0-4210102A8DA7}"
                  "#1.0#0; COMCTL32.OCX" in vbp
              and "Object={648A5603-2C6E-101B-82B6-000000000014}"
                  "#1.0#0; MSCOMM32.OCX" in vbp, vbp)
        frm = open(os.path.join(td, "MainForm.frm"),
                   encoding="cp1252").read()
        check("frm_atomic_ocx",
              "Begin ComctlLib.Slider QuitSlider" in frm
              and "_Version        =   65536" in frm
              and "393216" not in frm
              and 'Settings        =   "9600,n,8,1"' in frm)
        check("frm_atomic_event_body",
              "VB4 event stub VA" in frm and "P-Code" in frm
              and "body not recovered" not in frm)
    with tempfile.TemporaryDirectory() as td:
        w = v.decompile_to_source(ad, td)
        names = [os.path.basename(x) for x in w]
        check("decompile_dswin_bas",
              "Module1.bas" in names and "Module2.bas" in names,
              str(names))
        bas2 = open(os.path.join(td, "Module2.bas"),
                    encoding="cp1252").read()
        check("bas_dswin_second_skeleton",
              'Attribute VB_Name = "Module2"' in bas2
              and "Sub Proc_" not in bas2)

    # YahtC 無 GT：不崩潰、OCX ProgID 全還原、3 模組
    ay = analyze("r30a_yahtc.exe")
    n_ocx = sum(1 for f in ay.forms for c in f.controls
                if (c.extra or {}).get("progid"))
    check("yahtc_ocx_modules", n_ocx == 211
          and len(ay.vb4_modules) == 3
          and len(ay.vb4_general_procs) == 29,
          f"ocx={n_ocx} mod={len(ay.vb4_modules)} "
          f"pool={len(ay.vb4_general_procs)}")
    check("yahtc_no_partial_ocx",
          all(not (c.extra or {}).get("tlv_partial")
              for f in ay.forms for c in f.controls
              if (c.extra or {}).get("progid")))

    # 合成 VB4 OCX body：ProgID+Geometry+TabIndex+Ole+Left/Top
    pid = b"TestLib.Widget"
    blob = bytes(16) + struct.pack("<4i", 65536, 100, 200, 0)
    body = (b"\xff" + struct.pack("<H", len(pid)) + pid + b"\x00"
            + b"\x03" + struct.pack("<4h", 10, 20, 300, 400)
            + b"\xff\x0f" + struct.pack("<H", 7)
            + b"\x2d\x06\x00" + struct.pack("<I", len(blob)) + blob
            + b"\x39" + struct.pack("<i", -5)
            + b"\x3a" + struct.pack("<i", 60) + b"\xff")
    cls, entries, status = v._vb4_parse_body(body, 0, len(body))
    by = {e["name"]: e["value"] for e in entries}
    check("synthetic_ocx_body", cls == 255 and status == "ok"
          and by.get("ProgID") == "TestLib.Widget"
          and by.get("Geometry") == (10, 20, 300, 400)
          and by.get("TabIndex") == 7
          and by.get("OleObjectBlob") == blob
          and by.get("Left") == -5 and by.get("Top") == 60,
          f"{status} {by}")
    # 截斷 Ole blob 必須 partial，不可 overrun 假造
    cls, entries, status = v._vb4_parse_body(
        body[:-10], 0, len(body) - 10)
    check("synthetic_ocx_truncated", status != "ok", status)

    # VB6 回歸抽驗（既有樣本，確保 OCX/frm 路徑未退步）
    vb6 = os.path.join(SAMPLES, "b_Othello.exe")
    if os.path.exists(vb6):
        a6 = v.analyze_vb6(vb6)
        check("vb6_regression", a6.vb_runtime in ("VB6", "VB5")
              and len(a6.forms) >= 1,
              f"{a6.vb_runtime} forms={len(a6.forms)}")

    print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} PASS")
    if FAIL:
        print("FAIL:", FAIL)
        sys.exit(1)


if __name__ == "__main__":
    main()

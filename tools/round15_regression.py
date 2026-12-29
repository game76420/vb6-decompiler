#!/usr/bin/env python3
# 第十五輪回歸：69 支完整 decompile（沿用第十四輪清單），記錄 exit/秒數/檔數。
# checkpoint 在 reports/round15_regression.log，已完成且 exit 0 者跳過；
# --force 全重跑；可傳樣本名分段並行（PhotoDemon 節流、獨立一段）。
# 樣本只靜態分析（工具本身不執行樣本）。
import subprocess, sys, time
from pathlib import Path

root = Path.home() / "workspace/vb6_decompiler"
old = [
    "b_SSubTmr6.dll", "badcodes_HardcodeVB_BitBlast.exe",
    "badcodes_HardcodeVB_AddressOMatic.exe", "badcodes_BookManager.exe",
    "b_vbWidgets.dll", "b_wbloggar.exe", "Sovereign_Sovereign.exe",
    "buger404_Builder.exe", "b_Othello.exe", "vbAccelerator_vbalSGrid6.ocx",
    "wqweto_HttpRequest.dll", "liuzikai_iCode_AutoComplete.dll",
    "badcodes_HardcodeVB_Hardcore.exe", "badcodes_TemplateType.dll",
    "Kr00l_VBCCR18.OCX", "b_vbRichClient5.dll", "vbRichClient_RC6.dll",
    "b_VBFLXGRD18.OCX", "tw_ExtraCPU.exe", "tw_ExtraFLV.exe",
    "tw_EasyCal.exe", "tw_ExtraSpeaker.exe", "tw_AnyLook_al101.exe",
    "tw_SetFile_sf100.exe",
    "vb5_pcode_SFTHVR32.ocx", "vb5_native_Mapedit.exe",
    "vb5_native_aimwas.exe", "vb5_native_bw5z397s.ocx",
]
r9 = [
    "r9_vbacc_vbalTbar5.ocx", "r9_vbacc_vbalSbar6.ocx",
    "r9_vbacc_vbaListView5.ocx", "r9_vbacc_vbalTreeView6.ocx",
    "r9_vbacc_vbalMDITabs6.dll", "r9_vbacc_TestMDITabs6.exe",
    "r9_vbacc_vbalAVI5.ocx", "r9_vbacc_vbalCbEx6.ocx",
    "r9_hardcode_AllAbout.exe", "r9_hardcode_Edwina.exe",
    "r9_hardcode_TPalette.exe", "r9_hardcode_WinWatch.exe",
    "r9_hardcode_Editor.ocx", "r9_eduardo_TabExC01.ocx",
    "r9_eduardo_NewTab01.ocx", "r9_eduardo_CompDoc.exe",
    "r9_eduardo_ScllCnt1.ocx", "r9_icode_iCode_Windows.dll",
    "r9_icode_iCode.dll", "r9_photodemon_PhotoDemon.exe",
]
r10 = [
    "r10_febritecno_LibApps.exe", "r10_rizky_HotelMgmt.exe",
    "r10_zeroslasher_Pharmacy.exe", "r10_novri3h_Penjualan.exe",
    "r10_himanshu_MobileShop.exe", "r10_abhoym_Library.exe",
]
samples = old + r9 + r10 + ["r11_anjanesh_ProficiencyTest.exe","r11_rizky_DataList.exe","r11_rizky_HFlexGrid.exe","r11_ardianto_Coba.exe","r12_rizky_DBList.exe","r13_rizky_CoolBar.exe","r13_rizky_CoolBar2.exe","r13_rizky_DataRepeater.exe","r13_rizky_DRCtrl.ocx","r13_rizky_MMControl.exe","r13_rizky_MMControlMulti.exe","r13_rizky_MaskEdBoxMask.exe","r13_rizky_MaskEdBoxFormat.exe","r13_rizky_Winsock.exe","r14_jucko13_SerialConsole.exe"]
assert len(samples) == 69, len(samples)
out_root = root / "reports/round15_out"
log = root / "reports/round15_regression.log"
force = "--force" in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith("--")] or samples
done = {}
if log.exists() and not force:
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[1] == "0":
            done[parts[0]] = line
fails = 0
mode = "w" if force else "a"
with open(log, mode) as lf:
    for name in only:
        if name in done:
            print(done[name], "(checkpoint)", flush=True)
            continue
        src = root / "samples" / name
        if not src.exists():
            print(name, "MISSING", flush=True)
            lf.write(f"{name} MISSING\n"); lf.flush()
            fails += 1
            continue
        out = out_root / name
        t = time.time()
        try:
            p = subprocess.run(
                [sys.executable, str(root / "work/vb6_tool.py"),
                 str(src), "--dump", "--decompile", str(out),
                 "--evidence"],
                capture_output=True, text=True, timeout=7200)
            rc = p.returncode
            err = (p.stderr or "")[-500:]
        except subprocess.TimeoutExpired:
            rc, err = -99, "TIMEOUT"
        dt = time.time() - t
        nfiles = sum(1 for _ in out.rglob("*") if _.is_file()) \
            if out.exists() else 0
        line = f"{name} {rc} {dt:.1f} {nfiles}"
        print(line, flush=True)
        lf.write(line + "\n"); lf.flush()
        if rc != 0:
            fails += 1
            lf.write("STDERR " + err + "\n"); lf.flush()
    lf.write(f"DONE fails={fails} total={len(only)}\n")
print("DONE fails=", fails, "total=", len(only))

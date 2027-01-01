#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三十三輪 A 線：VB1/VB2/VB3/VB4-16 核心整合測試。

真樣本只靜態分析、絕不執行。VB1/2/3 樣本與 runtime 在
解碼器專案（rodents_revenge_html/tools/vb1_decoder）；
不存在時 SKIP 明示，不冒充驗證。VB3/VB4-16/VB4-32/VB6
樣本在 vb6_decompiler/samples。
對象：VB6_TOOL 環境變數指定者，預設同目錄 vb6_tool.py
（整合後移入 tests/ 時預設 ../work/vb6_tool.py 亦可）。
執行：python3 test_round33_a.py
"""
import importlib.util
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_tool():
    env = os.environ.get("VB6_TOOL")
    if env:
        return env
    for cand in (
            os.path.join(HERE, "vb6_tool.py"),
            os.path.join(HERE, "..", "round33_a_work",
                         "vb6_tool.py"),
            os.path.join(HERE, "..", "work", "vb6_tool.py")):
        if os.path.isfile(cand):
            return os.path.abspath(cand)
    return os.path.join(HERE, "vb6_tool.py")


_TOOL = _find_tool()
_spec = importlib.util.spec_from_file_location("vb6_tool_r33a",
                                               _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r33a"] = v
_spec.loader.exec_module(v)

# vb6_decompiler 根目錄（samples 所在）
ROOT = HERE
for _ in range(4):
    if os.path.isdir(os.path.join(ROOT, "samples")) and \
            os.path.isfile(os.path.join(
                ROOT, "samples", "r32_boomjam_vb3.exe")):
        break
    ROOT = os.path.dirname(ROOT)
SAMPLES = os.path.join(ROOT, "samples")
DECODER = os.path.expanduser(
    "~/workspace/rodents_revenge_html/tools/vb1_decoder")

PASS, FAIL, SKIP = [], [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name
          + (f"  {detail}" if detail and not cond else ""))


def skip(name, why):
    SKIP.append(name)
    print(f"SKIP {name}  {why}")


def counts(a):
    return (len(a.forms),
            sum(len(f.controls) for f in a.forms),
            len(a.objects),
            sum(len(o.method_names) for o in a.objects),
            sum(len(f.event_handlers) for f in a.forms))


def synthetic_ne(module_name):
    """最小 NE + 1 module reference（偵測/降級測試）。"""
    data = bytearray(0x800)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x400)
    e = 0x400
    data[e:e + 2] = b"NE"
    struct.pack_into("<H", data, e + 0x1C, 1)
    struct.pack_into("<H", data, e + 0x1E, 1)
    struct.pack_into("<H", data, e + 0x22, 0x40)
    struct.pack_into("<H", data, e + 0x24, 0x48)
    struct.pack_into("<H", data, e + 0x26, 0x4C)
    struct.pack_into("<H", data, e + 0x28, 0x50)
    struct.pack_into("<H", data, e + 0x2A, 0x60)
    struct.pack_into("<H", data, e + 0x32, 4)
    struct.pack_into("<4H", data, e + 0x40, 0x60, 0x10, 0x1C10, 0)
    struct.pack_into("<H", data, e + 0x50, 0)
    name = module_name.encode()
    data[e + 0x60] = len(name)
    data[e + 0x61:e + 0x61 + len(name)] = name
    return bytes(data)


def main():
    # 1. 模組載入
    decoder, err = v._load_vb16_decoder()
    check("decoder_loads", decoder is not None, err)
    check("decoder_has_analyze",
          decoder is not None
          and callable(getattr(decoder, "analyze", None))
          and callable(getattr(decoder, "export_project", None)))

    vb1_exe = os.path.join(DECODER, "work_v3/orig/rodent.exe")
    vb1_rt = os.path.join(DECODER, "work_v3/orig/vbrun100.dll")
    vb2_exe = os.path.join(
        DECODER, "work_v6/samples/vb2/hangem/HANGEM.EXE")
    vb2_rt = os.path.join(DECODER, "work_v6/runtime/VBRUN200.DLL")
    vb3_exe = os.path.join(
        DECODER, "work_v6/samples/vb3/bogle/BOGLE.EXE")
    vb3_rt = os.path.join(DECODER, "work_v6/runtime/VBRUN300.DLL")

    # 2. VB1 真樣本（rodent + vbrun100）
    if os.path.isfile(vb1_exe) and os.path.isfile(vb1_rt):
        a = v.analyze_vb6(vb1_exe, vb16_runtime=vb1_rt)
        check("vb1_runtime", a.vb_runtime == "VB1", a.vb_runtime)
        check("vb1_counts", counts(a)[:4] == (3, 38, 4, 58),
              str(counts(a)))
        check("vb1_pseudo", sum(len(x) for x in
                                a.pseudo_basic.values()) == 58)
        check("vb1_no_degraded", not a.vb16_degraded,
              a.vb16_degraded)
        check("vb1_form_geom",
              a.forms[0].client_width == 3765
              and a.forms[0].client_height == 2640)
        check("vb1_control",
              any(c.name == "pixTime"
                  and c.class_name == "PictureBox"
                  for c in a.forms[0].controls))
        check("vb1_label", "VB1" in v.compile_mode_label(a)
              and "VBRUN100" in v.compile_mode_label(a))
        check("vb1_status", "VB1 16 位元" in v.gui_status_text(a))
        avail = v.gui_code_view_availability(a)
        check("vb1_avail", avail["vb"][0]
              and not avail["pcode"][0]
              and not avail["native"][0])
        code = v.get_procedure_code(a, "Form1", "AppSize")
        check("vb1_proc_code", bool(code)
              and "AppSize" in code, str(code)[:120])
        check("vb1_report", "VB1 16 位元（NE / VBRUN100.DLL）"
              in v.format_report(a))
        check("vb1_procedures",
              len(v.gui_all_procedures(a)) == 58)
        with tempfile.TemporaryDirectory() as td:
            written = v.decompile_to_source(a, td)
            names = {os.path.basename(w).lower()
                     for w in written}
            check("vb1_decompile_files",
                  any(n.endswith(".vbp") for n in names)
                  and any(n.endswith(".frm") for n in names)
                  and any(n.endswith(".bas") for n in names)
                  and "pseudo_basic.txt" in names, str(names))
    else:
        skip("vb1_sample", "解碼器專案樣本/runtime 不存在")

    # 3. VB2 真樣本（HANGEM + VBRUN200）與缺 runtime 降級
    if os.path.isfile(vb2_exe) and os.path.isfile(vb2_rt):
        a = v.analyze_vb6(vb2_exe, vb16_runtime=vb2_rt)
        check("vb2_runtime", a.vb_runtime == "VB2")
        check("vb2_counts", counts(a) == (4, 47, 4, 28, 27),
              str(counts(a)))
        check("vb2_caption",
              a.forms[0].caption == "Hangem 1.0")
        with tempfile.TemporaryDirectory() as td:
            written = v.decompile_to_source(a, td)
            names = {os.path.basename(w).lower()
                     for w in written}
            check("vb2_decompile_mak_vbp_frm",
                  any(n.endswith(".mak") for n in names)
                  and any(n.endswith(".vbp") for n in names)
                  and any(n.endswith(".frm") for n in names),
                  str(names))
            readme = open(os.path.join(
                td, "README_還原說明.txt"),
                encoding="utf-8").read()
            check("vb2_bas_missing_marked",
                  "無 .bas" in readme and ".MAK" in readme)
        # R35 A 更新：缺 runtime 改內建 operand 長度表解碼
        # （524 支缺/有 runtime 逐支全等，round35_a_diag），
        # 明標 embedded、不冒充找到 runtime；舊「未支援/
        # 方法數 0」斷言過時。
        a2 = v.analyze_vb6(
            vb2_exe, vb16_runtime="/nonexistent/vbrun200.dll")
        check("vb2_nort_forms", len(a2.forms) == 4
              and sum(len(f.controls)
                      for f in a2.forms) == 47)
        check("vb2_nort_degraded",
              "內建 operand 長度表" in a2.vb16_degraded
              and "vbrun200.dll" in a2.vb16_degraded
              and "不冒充" in a2.vb16_degraded,
              a2.vb16_degraded)
        check("vb2_nort_methods_embedded",
              sum(len(o.method_names)
                  for o in a2.objects) == 28)  # R35 A：與有 runtime 相同
    else:
        skip("vb2_sample", "解碼器專案樣本/runtime 不存在")

    # 4. VB3 真樣本（BOGLE + VBRUN300）
    if os.path.isfile(vb3_exe) and os.path.isfile(vb3_rt):
        a = v.analyze_vb6(vb3_exe, vb16_runtime=vb3_rt)
        check("vb3_runtime", a.vb_runtime == "VB3")
        check("vb3_counts", counts(a) == (13, 132, 14, 62, 50),
              str(counts(a)))
        check("vb3_project_name", a.project_name == "BOGLE",
              a.project_name)
        with tempfile.TemporaryDirectory() as td:
            written = v.decompile_to_source(a, td)
            names = {os.path.basename(w).lower()
                     for w in written}
            check("vb3_decompile_files",
                  any(n.endswith(".mak") for n in names)
                  and any(n.endswith(".vbp") for n in names)
                  and any(n.endswith(".frm") for n in names)
                  and any(n.endswith(".bas") for n in names),
                  str(names))
    else:
        skip("vb3_sample", "解碼器專案樣本/runtime 不存在")

    # 5. VB3 samples/ 樣本缺 runtime（boomjam）：表單切分+降級
    boom = os.path.join(SAMPLES, "r32_boomjam_vb3.exe")
    if os.path.isfile(boom):
        a = v.analyze_vb6(boom)
        check("vb3_boomjam_runtime", a.vb_runtime == "VB3")
        check("vb3_boomjam_form", len(a.forms) == 1
              and a.forms[0].name == "Form1", str(counts(a)))
        # R35 A：缺 runtime embedded 解碼明標（舊「未支援」過時）
        check("vb3_boomjam_degraded",
              any("VB3" in e and "內建 operand 長度表" in e
                  for e in a.errors), str(a.errors))
        check("vb3_boomjam_no_pe_fail",
              not any("PE 解析失敗" in e for e in a.errors))
        hex_core = v.HexEditorCore.from_analysis(a)
        check("vb3_hex_no_crash", len(hex_core) == a.filesize)
    else:
        skip("vb3_boomjam", "samples/r32_boomjam_vb3.exe 不存在")

    # 6. VB4-16 真樣本（pa16）：既有計數不退步 + 偽 Basic 補強
    pa16 = os.path.join(SAMPLES, "r31d_pa16.exe")
    if os.path.isfile(pa16):
        a = v.analyze_vb6(pa16)
        check("vb416_runtime", a.vb_runtime == "VB4-16")
        # R35 B：pa16 事件推定命名 +42（196 GT+42 推定=238，
        # round35_b_diag），舊 196 過時
        check("vb416_counts", counts(a) == (21, 399, 21, 238, 238),
              str(counts(a)))
        check("vb416_pseudo",
              sum(len(x) for x in a.pseudo_basic.values()) > 200,
              str(sum(len(x)
                      for x in a.pseudo_basic.values())))
        check("vb416_label",
              "VB40016" in v.compile_mode_label(a)
              and "opcode 命名" in v.compile_mode_label(a)  # R33 B 證據：命名已補齊（97.59%），未知明標；取代 A 線舊字串
              and "命名未解" not in v.compile_mode_label(a))
        with tempfile.TemporaryDirectory() as td:
            written = v.decompile_to_source(a, td)
            rel = [os.path.relpath(w, td) for w in written]
            check("vb416_decompile",
                  any(r.endswith(".vbp") for r in rel)
                  and any(r.endswith(".frm") for r in rel)
                  and "pseudo_basic.txt" in rel
                  and any(r.startswith("vb16_decoder_export")
                          and r.endswith(".vbp") for r in rel),
                  str(rel[:8]))
    else:
        skip("vb416_pa16", "samples/r31d_pa16.exe 不存在")

    # 7. VB4-32 / VB6 路徑不退步
    atomic = os.path.join(SAMPLES, "r30a_atomic.exe")
    if os.path.isfile(atomic):
        a = v.analyze_vb6(atomic)
        check("vb432_regress", a.vb_runtime == "VB4"
              and len(a.forms) == 1
              and sum(len(f.controls)
                      for f in a.forms) == 21)
    sov = os.path.join(SAMPLES, "Sovereign_Sovereign.exe")
    if os.path.isfile(sov):
        a = v.analyze_vb6(sov)
        check("vb6_regress", a.vb_runtime == "VB6"
              and len(a.forms) == 5
              and not a.pseudo_basic)

    # 8. 合成 NE：VB40016 / VBRUN300 不崩潰、版本明示
    for mod_name, label in (("VB40016", "VB4-16"),
                            ("VBRUN300", "VB3"),
                            ("VBRUN100", "VB1")):
        with tempfile.NamedTemporaryFile(
                suffix=".exe", delete=False) as f:
            f.write(synthetic_ne(mod_name))
            path = f.name
        try:
            a = v.analyze_vb6(path)
        finally:
            os.unlink(path)
        check(f"synthetic_{label}", a.vb_runtime == label
              and a.forms == [], f"{a.vb_runtime} {a.errors}")
        check(f"synthetic_{label}_marked",
              any(label.split("-")[0] in e for e in a.errors),
              str(a.errors))

    # 9. 模組缺失降級（monkeypatch loader，不動真檔案）
    orig_loader = v._load_vb16_decoder
    v._load_vb16_decoder = lambda: (None, "找不到 vb16_decoder.py（測試）")
    try:
        with tempfile.NamedTemporaryFile(
                suffix=".exe", delete=False) as f:
            f.write(synthetic_ne("VBRUN200"))
            path = f.name
        try:
            a = v.analyze_vb6(path)
        finally:
            os.unlink(path)
    finally:
        v._load_vb16_decoder = orig_loader
    check("decoder_missing_degraded",
          a.vb_runtime == "VB2"
          and "未支援" in a.vb16_degraded
          and "vb16_decoder.py" in a.vb16_degraded,
          a.vb16_degraded)

    # 10. CLI --help / --dump / --decompile（VB3 boomjam）
    def cli(*args):
        return subprocess.run(
            [sys.executable, _TOOL, *args],
            capture_output=True, text=True, timeout=300)
    r = cli("--help")
    check("cli_help", "--vb16-runtime" in r.stdout
          and "VB1" in r.stdout, r.stdout[:200])
    if os.path.isfile(boom):
        r = cli(boom, "--dump")
        check("cli_dump_vb3",
              "VB3 16 位元（VBRUN300.DLL）" in r.stdout,
              r.stdout[:300])
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "dec")
            r = cli(boom, "--decompile", out)
            check("cli_decompile_vb3", r.returncode == 0
                  and os.path.isfile(os.path.join(
                      out, "pseudo_basic.txt"))
                  and os.path.isfile(os.path.join(
                      out, "README_還原說明.txt")),
                  f"rc={r.returncode} {r.stdout[:300]} "
                  f"{r.stderr[:200]}")

    print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} PASS"
          f"（SKIP {len(SKIP)}）")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

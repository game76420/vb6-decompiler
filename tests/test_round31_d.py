#!/usr/bin/env python3
"""第三十一輪 D：VB4 16 位元（NE/VB40016）解析測試。

對象：VB6_TOOL 環境變數指定者，預設 work/vb6_tool.py（整合後）。
樣本只靜態分析、絕不執行（samples/SAMPLES_R31D.md，無 GT）。
執行：python3 tests/test_round31_d.py
"""
import importlib.util
import os
import struct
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

# 樣本: (表單, 控件展開, 記錄數, external_count)
EXPECT = {
    "r31d_nettimer.exe": (2, 45, 45, 1),
    "r31d_dblock.exe": (3, 58, 48, 1),
    "r31d_45s.exe": (13, 396, 160, 4),
    "r31d_rolodial.exe": (9, 288, 288, 2),
    "r31d_codead16.exe": (24, 297, 291, 6),
    "r31d_pa16.exe": (21, 399, 377, 2),
}


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def analyze(name):
    return v.analyze_vb6(os.path.join(SAMPLES, name))


def synthetic_ne(module_name):
    """建最小 NE：1 segment + 1 module reference（供偵測測試，
    取代第 30 輪只放 VB40016 字串的合成檔）。"""
    data = bytearray(0x800)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x400)
    e = 0x400
    data[e:e + 2] = b"NE"
    struct.pack_into("<H", data, e + 0x1C, 1)      # segment count
    struct.pack_into("<H", data, e + 0x1E, 1)      # modref count
    struct.pack_into("<H", data, e + 0x22, 0x40)   # segment table
    struct.pack_into("<H", data, e + 0x24, 0x48)   # resource table
    struct.pack_into("<H", data, e + 0x26, 0x4C)   # resident names
    struct.pack_into("<H", data, e + 0x28, 0x50)   # module refs
    struct.pack_into("<H", data, e + 0x2A, 0x60)   # imported names
    struct.pack_into("<H", data, e + 0x32, 4)      # alignment shift
    # segment 1: sector 0x60 (file 0x600), length 0x10, data
    struct.pack_into("<4H", data, e + 0x40, 0x60, 0x10, 0x1C10, 0)
    struct.pack_into("<H", data, e + 0x50, 0)      # modref -> name@+0
    name = module_name.encode()
    data[e + 0x60] = len(name)
    data[e + 0x61:e + 0x61 + len(name)] = name
    return bytes(data)


def main():
    results = {}
    for name, (nf, nc, nr, ne_) in EXPECT.items():
        path = os.path.join(SAMPLES, name)
        if not os.path.exists(path):
            check(f"{name} 樣本存在", False, "缺樣本，跳過")
            continue
        data = open(path, "rb").read()
        ne = v.parse_ne(data)
        check(f"{name} NE 解析", ne is not None
              and ne.module_refs == ["VB40016"]
              and len(ne.segments) >= 2
              and len(ne.reloc_chain) > 0
              and len(ne.ordinal_imports) > 0)
        check(f"{name} 偵測 VB4-16", v.detect_vb4_16bit(data))
        a = analyze(name)
        results[name] = a
        ctrls = sum(len(f.controls) for f in a.forms)
        recs = sum(len({c.extra.get("vb4_cidx")
                        for c in f.controls}) for f in a.forms)
        hdr_recs = sum(f.extra.get("vb4_rec_count_hdr", 0)
                       for f in a.forms)
        check(f"{name} runtime/表單/控件/記錄",
              a.vb_runtime == "VB4-16" and len(a.forms) == nf
              and ctrls == nc and recs == nr and hdr_recs == nr,
              f"forms={len(a.forms)} ctrls={ctrls} recs={recs}")
        h = a.vb4_16_header or {}
        check(f"{name} header",
              h.get("compiler_version") == 0x0976
              and h.get("language_id") == 0x0409
              and h.get("form_count") == nf
              and h.get("external_count") == ne_
              and bool(h.get("project_name")))
        check(f"{name} 外部元件數",
              len(a.vb4_external) == ne_,
              str(a.vb4_external))

    # 抽查：表單名/Caption、外部元件、外部控件 ProgID、SubMain
    a = results.get("r31d_nettimer.exe")
    if a:
        check("nettimer 表單/Caption",
              [f.name for f in a.forms] == ["FrmNetTimer", "FrmAbout"]
              and a.forms[0].caption == "Net Timer Plus")
        check("nettimer 外部元件 COMDLG16",
              a.vb4_external == [{"file": "COMDLG16.OCX",
                                  "progid": "MSComDlg.CommonDialog"}])
        check("nettimer SubMain 由表單啟動",
              (a.vb4_16_header["sub_main_far"][0] is None))
    a = results.get("r31d_codead16.exe")
    if a:
        check("codead16 SubMain 非零",
              a.vb4_16_header["sub_main_far"][0] is not None)
        tab2 = [f for f in a.forms if f.name == "frmTAB2"]
        check("frmTAB2 空 Caption 18 筆全解",
              len(tab2) == 1 and tab2[0].caption == ""
              and len(tab2[0].controls) == 18)
        progids = {c.extra.get("progid") for f in a.forms
                   for c in f.controls}
        check("codead16 外部控件 ProgID",
              "Threed.SSCommand" in progids
              and "MSComDlg.CommonDialog" in progids)
    a = results.get("r31d_45s.exe")
    if a:
        progids = {c.extra.get("progid") for f in a.forms
                   for c in f.controls}
        check("45s VBX 控件 ProgID",
              any(p and p.startswith("VBX.") for p in progids),
              str(sorted(p for p in progids if p)[:6]))
        check("45s IID 類別物件",
              any(o.name.upper() == "RGBCOLOR" for o in a.objects))
    a = results.get("r31d_rolodial.exe")
    if a:
        check("rolodial 外部元件 MSCOMM16",
              any(e["file"] == "MSCOMM16.OCX"
                  for e in a.vb4_external))

    # 偵測強化：NE 無 VB40016 modref（含字串）不誤判
    check("合成 NE VB40016 modref 偵測",
          v.detect_vb4_16bit(synthetic_ne("VB40016")))
    fake = bytearray(synthetic_ne("KERNEL"))
    fake[0x700:0x707] = b"VB40016"
    check("NE 含字串但無 modref 不誤判",
          not v.detect_vb4_16bit(bytes(fake)))
    check("截斷/損壞 NE 不崩潰",
          v.parse_ne(b"MZ") is None
          and v.parse_ne(b"") is None
          and not v.detect_vb4_16bit(b"MZ" + b"\x00" * 10))
    pe_path = os.path.join(SAMPLES, "r30a_atomic.exe")
    if os.path.exists(pe_path):
        check("VB4-32 PE 不誤判 VB4-16",
              not v.detect_vb4_16bit(open(pe_path, "rb").read()))
        a32 = analyze("r30a_atomic.exe")
        check("VB4-32 路徑未退步",
              a32.vb_runtime == "VB4" and len(a32.forms) == 1
              and sum(len(f.controls) for f in a32.forms) == 21)

    # 標籤/報告/匯出
    a = results.get("r31d_nettimer.exe")
    if a:
        check("compile_mode_label VB4-16",
              "VB40016" in v.compile_mode_label(a)
              and "未支援（排後續）" not in v.compile_mode_label(a))
        check("gui_status_text VB4-16",
              "VB4 16 位元" in v.gui_status_text(a))
        avail = v.gui_code_view_availability(a)
        # R33 B 證據更新：VB4-16 opcode 命名/反組譯已補齊
        # （6 支 97.59%），pcode 檢視改可用，native 不適用。
        check("code view 可用性明標",
              avail["vb"][0] and avail["pcode"][0]
              and not avail["native"][0])
        rep = v.format_report(a)
        check("format_report VB4-16 區段",
              "VB4 Header（16 位元 / NE）" in rep
              and "COMDLG16.OCX" in rep)
        with tempfile.TemporaryDirectory() as td:
            written = v.decompile_to_source(a, td)
            names = sorted(os.path.basename(w) for w in written)
            check("decompile 產出 .vbp/.frm",
                  "NETTIMER.vbp" in names
                  and "FrmNetTimer.frm" in names
                  and "FrmAbout.frm" in names, str(names))
            vbp = open(os.path.join(td, "NETTIMER.vbp"),
                       encoding="utf-8").read()
            check(".vbp ExeName16（推定）",
                  'ExeName16="NETTIMER.exe"' in vbp)
        # 整合修正回歸：VB4-16 a.pe=None，HexEditorCore
        # from_analysis 不得崩潰（GUI load_file 曾中斷）
        _hex = v.HexEditorCore.from_analysis(a)
        check("HexEditorCore VB4-16 不崩潰",
              len(_hex) == a.filesize)

    print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

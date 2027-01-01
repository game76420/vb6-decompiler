#!/usr/bin/env python3
"""第三十二輪 D：新真樣本 24 支（OCX/簡中/VB4/VB3/P-Code）與
VB1/2/3 NE 偵測修復測試。

對象：VB6_TOOL 環境變數指定者，預設 reports/round32_d_work/vb6_tool.py
（D 線副本；整合後改指 work/vb6_tool.py 亦應全過）。
樣本只靜態分析、絕不執行。執行：python3 tests/test_round32_d.py
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "reports", "round32_d_work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool_r32d", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r32d"] = v
_spec.loader.exec_module(v)

SAMPLES = os.path.join(ROOT, "samples")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def header(name):
    data = open(os.path.join(SAMPLES, name), "rb").read()
    pe = v.parse_pe(data)
    h = v.parse_vb_header(pe, v.find_vb_header_offset(pe))
    pi = v.parse_project_info(pe, h.project_info_va)
    return h, pi


def main():
    # 1. VB3 NE 真樣本（VBRUN300）：偵測明標，不再只報 PE 失敗
    data = open(os.path.join(SAMPLES, "r32_boomjam_vb3.exe"),
                "rb").read()
    check("vb3_detect", v.detect_vb_ne_runtime(data) == "VB3")
    a = v.analyze_vb6(os.path.join(SAMPLES, "r32_boomjam_vb3.exe"))
    check("vb3_runtime", a.vb_runtime == "VB3", str(a.vb_runtime))
    check("vb3_message", any("VB3" in e and "內建 operand" in e  # R35 A embedded 明標
                             for e in a.errors), str(a.errors))
    check("vb3_no_pe_fail", not any("PE 解析失敗" in e
                                    for e in a.errors))
    # 合成負例：PE 檔與空資料不誤報 NE runtime
    pe_data = open(os.path.join(SAMPLES, "r32_cw_init.exe"),
                   "rb").read()
    check("ne_negative_pe", v.detect_vb_ne_runtime(pe_data) == "")
    check("ne_negative_empty", v.detect_vb_ne_runtime(b"") == "")
    check("ne_negative_garbage",
          v.detect_vb_ne_runtime(b"MZ" + b"\x00" * 200) == "")

    # 2. VB4-32 真樣本（boomjam97，VB40032，無 GT 靜態）
    a = v.analyze_vb6(os.path.join(SAMPLES, "r32_boomjam97.exe"))
    check("vb4_boomjam97", len(a.forms) == 1
          and a.forms[0].name == "Form1",
          str([f.name for f in a.forms]))

    # 3. 簡中 Native 範例（LangID 2052/vb6chs，非繁中明標）
    h, pi = header("r32_cw_init.exe")
    check("cw_chs_lang", h.language_id == 2052
          and h.language_dll == "vb6chs.dll",
          f"{h.language_id} {h.language_dll}")
    check("cw_native", pi.is_native is True)

    # 4. P-Code 真樣本（hablog server，英文、>3MB 只靜態 header）
    h, pi = header("r32_hablog_server.exe")
    check("hablog_pcode", pi.is_native is False)
    check("hablog_lang_en", h.language_id == 1033
          and h.form_count == 20,
          f"{h.language_id} forms={h.form_count}")

    # 5. OCX 新樣本 header（ActivePack/aUfo，Native、LangID 1033）
    for name, forms in [("r32_activecbo.ocx", 2),
                        ("r32_activedate102.ocx", 3),
                        ("r32_aufobuttonex.ocx", 4)]:
        h, pi = header(name)
        check(f"ocx_{name}", h.form_count == forms
              and pi.is_native is True and h.language_id == 1033,
              f"forms={h.form_count} native={pi.is_native}")

    print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

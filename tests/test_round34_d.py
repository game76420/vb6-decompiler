#!/usr/bin/env python3
"""第三十四輪 D：新真樣本 16 支與 CRLF 損壞/.engine 未知殼偵測測試。

對象：VB6_TOOL 環境變數指定者，預設整合版 work/vb6_tool.py
（第三十四輪整合收尾改預設，原 D 線副本在 reports/round34_d_work/）。
樣本只靜態分析、絕不執行。執行：python3 tests/test_round34_d.py
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool_r34d", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool_r34d"] = v
_spec.loader.exec_module(v)

SAMPLES = os.path.join(ROOT, "samples")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def main():
    # 1. CRLF 損壞真樣本 3 支（MirageSource-5）：診斷明標非解析缺陷
    for name, crlf in (("r34_mirage_dataeditor.exe", 21),
                       ("r34_mirage_autoindent.dll", 33),
                       ("r34_mirage_fmodwrap.ocx", 62)):
        data = open(os.path.join(SAMPLES, name), "rb").read()
        d = v.detect_crlf_corruption(data)
        check(f"crlf_detect_{name}", d["corrupted"] and
              d["crlf"] == crlf and d["lone_lf"] == 0, str(d))
        a = v.analyze_vb6(os.path.join(SAMPLES, name))
        check(f"crlf_message_{name}",
              any("換行轉換" in e and "損壞" in e for e in a.errors)
              and not a.forms, str(a.errors))
    # 負例：正常 VB6 檔（有 lone LF）不誤報；合成門檻
    good = open(os.path.join(SAMPLES, "r32_calculadora.exe"),
                "rb").read()
    check("crlf_negative_good",
          not v.detect_crlf_corruption(good)["corrupted"])
    check("crlf_negative_small",
          not v.detect_crlf_corruption(b"a\r\n" * 7)["corrupted"])
    check("crlf_synthetic",
          v.detect_crlf_corruption(b"a\r\n" * 8)["corrupted"])
    check("crlf_negative_lone",
          not v.detect_crlf_corruption(
              b"a\r\n" * 8 + b"\n")["corrupted"])

    # 2. .engine+.adata 未知殼真樣本（繁中 GT 但加殼）
    a = v.analyze_vb6(os.path.join(SAMPLES, "r34_ad_netadmin.exe"))
    check("engine_message",
          any(".engine+.adata" in e and "未知殼" in e
              for e in a.errors) and not a.forms, str(a.errors))
    pk = v.detect_packers(
        open(os.path.join(SAMPLES, "r34_ad_netadmin.exe"),
             "rb").read())
    check("engine_packer_sig",
          any(".engine" in s["packer"] for s in pk["signatures"]),
          str(pk["signatures"]))

    # 3. 繁中 Native OCX（LangID 1028/vb6cht）與 P-Code OCX
    a = v.analyze_vb6(os.path.join(SAMPLES, "r34_vbalsgrid6.ocx"))
    check("cht_ocx", a.vb_header is not None and
          a.vb_header.language_id == 1028 and
          a.vb_header.language_dll.lower() == "vb6cht.dll" and
          a.project_info.is_native, str(a.vb_header))
    a = v.analyze_vb6(os.path.join(SAMPLES, "r34_cpopmenu6.ocx"))
    check("pcode_ocx", a.project_info is not None and
          not a.project_info.is_native and len(a.forms) == 1)

    # 4. 附 GT 新樣本表單靜態（量化見 quantify_r34.py）
    for name, forms in (("r34_bintovb_v1.exe", 1),
                        ("r34_tini.exe", 1),
                        ("r34_vb6tk_setup.exe", 1),
                        ("r34_diesel.exe", 4),
                        ("r34_gszau.exe", 2),
                        ("r34_aosetup.exe", 10)):
        a = v.analyze_vb6(os.path.join(SAMPLES, name))
        check(f"forms_{name}", len(a.forms) == forms,
              str([(f.name, len(f.controls)) for f in a.forms]))
    # 簡中 Setup LangID 2052/vb6chs（明標非繁中）
    a = v.analyze_vb6(os.path.join(SAMPLES, "r34_vb6tk_setup.exe"))
    check("chs_setup", a.vb_header.language_id == 2052)

    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""第三十二輪 B：VB4-16 程序體/事件支援測試。

對象：VB6_TOOL 環境變數指定者，預設 work/vb6_tool.py（整合後）。
樣本只靜態分析、絕不執行（samples/SAMPLES_R31D.md，無 GT，
只驗結構數字，不宣稱正確率）。
執行：python3 tests/test_round32_b.py
"""
import importlib.util
import os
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

# 樣本: (表單, 控件展開, stub, 記錄, 表單鏈, 類別鏈,
#        事件槽位, 推導命名, 推定命名, 未知槽位, 一般程序,
#        P-Code bytes)
EXPECT = {
    # R35 B 更新（round35_b_diag）：Function wrapper 新列舉
    # 495 支（程序 1,135->1,630）、事件推定命名 +246
    # （未知 312->66，GT 命名 482 不變）；舊分母斷言過時。
    # 欄位在推導命名後新增推定命名數。
    "r31d_nettimer.exe": (2, 45, 33, 46, 2, 0, 26, 21, 4, 1, 7,
                          26118),
    "r31d_dblock.exe": (3, 58, 125, 49, 3, 0, 26, 23, 3, 0, 99,
                        34540),
    "r31d_rolodial.exe": (9, 288, 197, 293, 9, 0, 178, 113, 59, 6,
                          19, 128376),
    "r31d_45s.exe": (13, 396, 184, 171, 13, 1, 86, 51, 26, 9, 98,
                     91088),
    "r31d_pa16.exe": (21, 399, 662, 391, 21, 0, 264, 196, 42, 26,
                      398, 222518),
    "r31d_codead16.exe": (24, 297, 429, 369, 24, 30, 214, 78, 112,
                          24, 215, 200870),
}


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def analyze(name):
    return v.analyze_vb6(os.path.join(SAMPLES, name))


def main():
    tot_named = tot_inferred = tot_unknown = tot_stubs = 0
    for name, exp in EXPECT.items():
        (nf, nc, nstub, nrec, nfc, ncc, nslot, nnamed, ninf,
         nunk, ngen, npcode) = exp
        a = analyze(name)
        st = a.vb4_16_stats or {}
        check(f"{name} 表單/控件不退步",
              len(a.forms) == nf
              and sum(len(f.controls) for f in a.forms) == nc,
              f"{len(a.forms)}/{sum(len(f.controls) for f in a.forms)}")
        check(f"{name} stub/記錄/鏈",
              st.get("stubs") == nstub
              and st.get("records") == nrec
              and st.get("form_chains") == nfc
              and st.get("class_chains") == ncc, str(st))
        check(f"{name} 事件槽位命名/未知",
              st.get("event_slots") == nslot
              and st.get("events_named") == nnamed
              and st.get("events_named_inferred") == ninf
              and st.get("events_unknown_slot") == nunk
              and nnamed + ninf + nunk == nslot)
        check(f"{name} 一般程序/P-Code bytes",
              st.get("general_procs") == ngen
              and st.get("pcode_bytes") == npcode
              and len(a.vb4_general_procs) == ngen
              and len(a.vb4_16_procs) == nstub)
        check(f"{name} event_handlers 總數",
              sum(len(f.event_handlers) for f in a.forms)
              == nnamed + ninf)  # R35 B：推定命名亦產生 handler
        # R35 B：Function wrapper 末 word 為 exit 家族
        # 0x104A/0x1032/0x1012+0x0010（Variant 運算元），
        # Sub 為 0x1069；舊「全 0x1069」過時。ProcSize 偶數。
        data = a.ne_info.data
        check(f"{name} 程序末 word exit 家族",
              all(p["proc_size"] % 2 == 0 and
                  v.u16(data, p["desc_offset"] - 2)
                  in (0x1069, 0x104A, 0x1032, 0x0010)
                  for p in a.vb4_16_procs))
        # 被事件引用者 cx 非 0x4000；一般程序不被表單事件引用
        check(f"{name} cx 一般標記分離",
              all(p["cx"] != 0x4000 for p in a.vb4_16_procs
                  if any(not r.startswith("class:")
                         for r in p["referenced_by"])))
        tot_named += nnamed
        tot_inferred += ninf
        tot_unknown += nunk
        tot_stubs += nstub
    check("合計 stub/命名/推定/未知",
          (tot_stubs, tot_named, tot_inferred, tot_unknown)
          == (1630, 482, 246, 66),  # R35 B 合併分母
          f"{tot_stubs}/{tot_named}/{tot_inferred}/{tot_unknown}")

    # 具體事件（槽位表推導，名稱屬推定）
    a = analyze("r31d_nettimer.exe")
    handlers = {h for f in a.forms for h in f.event_handlers}
    check("nettimer Timer1_Timer/Form_Load",
          "Timer1_Timer" in handlers
          and "Form_Load" in handlers, str(sorted(handlers)[:5]))
    check("nettimer 未知槽位不猜名",
          any(e["name"] is None
              for f in a.forms
              for e in f.extra.get("vb4_events") or []))
    # R33 B：opcode 命名已補齊，未知明標（取代舊未解斷言）
    check("compile_mode_label 更新",
          "opcode 命名" in v.compile_mode_label(a)
          and "命名未解" not in v.compile_mode_label(a))
    check("format_report 程序列舉區段",
          "程序列舉" in v.format_report(a)
          and "事件槽位" in v.format_report(a))
    avail = v.gui_code_view_availability(a)
    check("gui pcode 檢視可用（R33 B 反組譯補齊）",
          avail["pcode"][0] is True)

    # 類別鏈對名（IID GUID+1）
    a45 = analyze("r31d_45s.exe")
    check("45s 類別鏈 RGBCOLOR",
          a45.vb4_16_stats["class_chain_names"] == ["RGBCOLOR"]
          and a45.vb4_16_stats["class_stub_slots"] == 24)
    acd = analyze("r31d_codead16.exe")
    check("codead 類別鏈 30 對名/屬性 thunk 82",
          len(acd.vb4_16_stats["class_chain_names"]) == 30
          and acd.vb4_16_stats["prop_thunk_slots"] == 82
          and acd.vb4_16_stats["class_stub_slots"] == 40)

    # decompile 產出
    with tempfile.TemporaryDirectory() as d:
        out = v.decompile_to_source(a, d)
        names = {os.path.basename(x) for x in out}
        check("decompile 產出清單",
              {"VB4_16_GeneralProcs.bas", "pcode_listing.txt",
               "FrmNetTimer.frm"} <= names, str(sorted(names)))
        frm = open(os.path.join(d, "FrmNetTimer.frm"),
                   errors="replace").read()
        # R33 B：frm 事件本體為偽 Basic（取代結構註解斷言）
        check("frm 事件程序體偽 Basic",
              "Timer1_Timer" in frm
              and "opcode names unresolved" not in frm)
        lst = open(os.path.join(d, "pcode_listing.txt")).read()
        # R33 B：listing 逐 token 反組譯（token+operands 即
        # 原 word 串流，取代無損 word 清單斷言）
        check("pcode_listing 逐 token 反組譯",
              "1069" in lst and "not disassembly" not in lst)
        bas = open(os.path.join(d, "VB4_16_GeneralProcs.bas"),
                   errors="replace").read()
        check("一般程序池骨架明標未歸屬",
              "unassigned general-procedure pool" in bas
              and bas.count("Sub Proc_") == 7)  # R35 B 一般程序 4->7
        readme = open(os.path.join(
            d, "README_還原說明.txt"), encoding="utf-8").read()
        check("README 明標推定/未知（R33 B）",
              "UNKNOWN" in readme
              and "opcode 命名未解" not in readme)

    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

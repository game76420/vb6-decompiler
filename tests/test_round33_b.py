#!/usr/bin/env python3
"""第三十三輪 B：VB4-16 opcode 命名/反組譯/偽 Basic 測試。

對象：VB6_TOOL 環境變數指定者，預設 work/vb6_tool.py（整合後）。
樣本只靜態分析、絕不執行（samples/SAMPLES_R31D.md 6 支真
VB4-16，無原始碼 GT，只驗結構/命名數字，不宣稱正確率）。
量化口徑：token=DP tiling 切出的指令；命名=語意表有名稱
（證實/推定分計）；未知=語意表無名稱明標 UNKNOWN 不猜；
proven-oplen=operand 長度來自 embedded oplen/ret 表；
敘述嚴口徑=BOS 切分、段內全 proven-oplen 且語意證實才計
restored。第三十二輪基線：程序 1,135、opcode 命名 0、
敘述未還原；本輪程序/表單/控件/事件數字不得退步。
執行：python3 tests/test_round33_b.py

第三十四輪 B 更新（整合收尾註明證據）：未知 token
176 種/1,998 次→3 種/3 次（VB40016 seg4 handler 靜態
反組譯＋解碼器 v41 語意表同步，見 reports/
round34_b_diag.md），下列 EXPECT/表大小/合計斷言已更新
為第三十四輪整合版實測值；3A00 已證實 runtime_push，
未知合成案例改用仍未解的 0004。source-safe 註解無 CJK
斷言維持原樣（整合修復長片語順序後全過，非放寬）。

第三十五輪 B 更新（整合收尾註明證據）：Function wrapper
新列舉 495 支（程序 1,135->1,630）、事件推定命名 +246
（未知 312->66）、簽名舊 28 支全解（剩 pa16 wrapper
4 支）、語意表 409->410/oplen 422->423（0x1012 Variant
exit 推定），見 reports/round35_b_diag.md。下列 EXPECT/
合計斷言更新為合併分母實測值；舊語料子集逐程序不變
（diag18 對照），未知 token 3->154 為新語料分母擴大。
"""
import importlib.util
import os
import re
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

# 樣本: (表單, 控件, stub, 事件槽位/命名/未知, 一般程序,
#        token, 命名, 語意證實, 語意推定, 未知, proven-oplen,
#        distinct, distinct未知, 敘述, restored, 子敘述, 子restored)
EXPECT = {
    # 第三十五輪 B 合併分母實測（wrapper 新列舉，見上註）
    "r31d_nettimer.exe": (2, 45, 33, 26, 21, 1, 7,
                          4584, 4582, 4559, 23, 2, 4582,
                          144, 2, 127, 112, 708, 680),
    "r31d_dblock.exe": (3, 58, 125, 26, 23, 0, 99,
                        6955, 6927, 6908, 19, 28, 6927,
                        204, 3, 258, 223, 1046, 963),
    "r31d_rolodial.exe": (9, 288, 197, 178, 113, 6, 19,
                          19695, 19695, 19655, 40, 0, 19695,
                          176, 0, 739, 692, 2582, 2526),
    "r31d_45s.exe": (13, 396, 184, 86, 51, 9, 98,
                     16930, 16929, 16907, 22, 1, 16929,
                     210, 1, 245, 229, 1691, 1670),
    "r31d_pa16.exe": (21, 399, 662, 264, 196, 26, 398,
                      46113, 46000, 45801, 199, 113, 46017,
                      323, 24, 1945, 1764, 8323, 7862),
    "r31d_codead16.exe": (24, 297, 429, 214, 78, 24, 215,
                          36943, 36933, 36810, 123, 10, 36939,
                          249, 6, 2250, 2128, 7131, 6923),
}
CJK = re.compile(r"[\u4e00-\u9fff]")


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def analyze(name):
    return v.analyze_vb6(os.path.join(SAMPLES, name))


def main():
    # ── opcode 表本體 ──
    check("embedded oplen 表 423 token（R35 B +0x1012 推定）",
          len(v._VB4_16_OPLEN_EMBEDDED) == 423)
    sem = v._VB4_16_SEMANTICS
    check("語意表 410（證實 365/推定 45，R35 B +0x1012）",
          len(sem) == 410
          and sum(1 for x in sem.values() if x[2] == "證實") == 365
          and sum(1 for x in sem.values() if x[2] != "證實") == 45)
    check("VB40016 export 名表 185",
          len(v._VB4_16_RUNTIME_EXPORTS) == 185
          and v._VB4_16_RUNTIME_EXPORTS[595] == "RTCMSGBOX")
    check("opcode_name ExitProc/GoTo 證實",
          v.vb4_16_opcode_name(0x1069)["label"] == "ExitProc"
          and v.vb4_16_opcode_name(0x1069)["confidence"] == "證實"
          and v.vb4_16_opcode_name(0x1474)["label"] == "GoTo")
    check("opcode_name small-int 家族",
          v.vb4_16_opcode_name(0x321B)["label"] == "0"
          and v.vb4_16_opcode_name(0x321B + 8 * 16)["label"] == "16")
    # R34 B：3A00 已證實 runtime_push；未知改驗仍未解 0004
    check("opcode_name 未知不猜名",
          v.vb4_16_opcode_name(0x0004) is None
          and v._vb4_16_token_info(0x0004)["source"] == "unknown"
          and v.vb4_16_opcode_name(0x3A00)["label"]
          == "runtime_3a00")
    check("branch token 線性 oplen=2",
          v._vb4_16_token_info(0x1474)["oplens"] == [(2, 0)])

    # ── 解碼器合成案例 ──
    import struct as _st
    blob = _st.pack("<3H", 0x321B, 0x321B + 8, 0x1069)
    toks = v._vb4_16_decode_proc(blob, 0, len(blob))
    check("合成解碼 small-int+ExitProc 全 proven",
          toks is not None and len(toks) == 3
          and all(t["proven"] for t in toks))
    blob2 = _st.pack("<3H", 0x0004, 0x001E, 0x1069)  # R34 B 後仍未知
    toks2 = v._vb4_16_decode_proc(blob2, 0, len(blob2))
    check("合成未知 token 推定 oplen 明標",
          toks2 is not None and toks2[0]["token"] == 0x0004
          and toks2[0]["proven"] is False
          and v.vb4_16_opcode_name(toks2[0]["token"]) is None)
    check("解碼邊界 desync 回 None",
          v._vb4_16_decode_proc(b"\x69\x10", 0, 0) is None
          and v._vb4_16_decode_proc(b"\x69\x10\x00", 0, 3) is None)

    # ── vb16_decoder 延遲載入合約 ──
    _saved_file = v.__file__
    _saved_cache = v._VB4_16_TABLES_CACHE
    try:
        with tempfile.TemporaryDirectory() as td:
            v.__file__ = os.path.join(td, "vb6_tool.py")
            # 無明載屬性：不得執行該模組
            with open(os.path.join(td, "vb16_decoder.py"), "w") as fh:
                fh.write("raise RuntimeError('must not execute')\n")
            v._VB4_16_TABLES_CACHE = None
            _o, _s, _src = v._vb4_16_effective_tables()
            check("vb16_decoder 無明載屬性不執行",
                  _src == "embedded" and len(_o) == 423)  # R35 B 表擴充
            # 明載 VB4_16_TOKEN_TABLES：覆蓋/擴充
            with open(os.path.join(td, "vb16_decoder.py"), "w") as fh:
                fh.write(
                    "VB4_16_TOKEN_TABLES = "
                    "({0x3A00: ((2, 0),)}, "
                    "{0x3A00: ('test_kind', 'TestOp', '推定')})\n")
            v._VB4_16_TABLES_CACHE = None
            _o, _s, _src = v._vb4_16_effective_tables()
            check("vb16_decoder 明載表延遲載入擴充",
                  _src == "vb16_decoder+embedded"
                  and v.vb4_16_opcode_name(0x3A00)["label"]
                  == "TestOp")
    finally:
        v.__file__ = _saved_file
        v._VB4_16_TABLES_CACHE = _saved_cache

    # ── 6 支真樣本量化 ──
    tot = dict.fromkeys(
        ("stubs", "tokens", "named", "proven", "inferred",
         "unknown", "proven_oplen", "statements", "restored",
         "sub", "sub_restored", "call_far", "call_import",
         "call_native", "call_unresolved", "method_calls",
         "vtable_iid", "sig_unresolved"), 0)
    global_distinct, global_unknown = set(), set()
    analyses = {}
    for name, exp in EXPECT.items():
        (nf, nc, nstub, nslot, nnamed_ev, nunk_ev, ngen,
         ntok, nnamed, nsem_p, nsem_i, nunk, nprov,
         ndist, ndist_unk, nstmt, nrest, nsub, nsub_rest) = exp
        a = analyze(name)
        analyses[name] = a
        st = a.vb4_16_stats or {}
        check(f"{name} 表單/控件/事件不退步（R32 基線）",
              len(a.forms) == nf
              and sum(len(f.controls) for f in a.forms) == nc
              and st.get("stubs") == nstub
              and st.get("event_slots") == nslot
              and st.get("events_named") == nnamed_ev
              and st.get("events_unknown_slot") == nunk_ev
              and st.get("general_procs") == ngen)
        check(f"{name} token 命名/未知量化",
              st.get("opcode_tokens") == ntok
              and st.get("opcode_named") == nnamed
              and st.get("opcode_semantic_proven") == nsem_p
              and st.get("opcode_semantic_inferred") == nsem_i
              and st.get("opcode_unknown") == nunk
              and nnamed + nunk == ntok
              and nsem_p + nsem_i == nnamed,
              f"{st.get('opcode_named')}/{st.get('opcode_tokens')}")
        check(f"{name} proven-oplen/distinct/desync",
              st.get("opcode_proven_oplen") == nprov
              and st.get("opcode_inferred_oplen") == ntok - nprov
              and st.get("opcode_distinct") == ndist
              and st.get("opcode_distinct_unknown") == ndist_unk
              and st.get("opcode_decoded_procs") == nstub
              and st.get("opcode_desync_procs") == 0)
        check(f"{name} 敘述嚴口徑/子口徑",
              st.get("statements") == nstmt
              and st.get("restored_statements") == nrest
              and st.get("sub_statements") == nsub
              and st.get("sub_restored") == nsub_rest)
        check(f"{name} call_far 身分分級合計",
              st.get("call_far_import", 0)
              + st.get("call_far_stub", 0)
              + st.get("call_far_native", 0)
              + st.get("call_far_unresolved", 0)
              == st.get("call_far"))
        # 每支程序：本體/反組譯齊、未知行明標、簽名 endtok
        ok_body = ok_dis = ok_unk = ok_sig = True
        for p in a.vb4_16_procs:
            ok_body &= p.get("basic_lines") is not None \
                and p.get("desync") is False
            dis = p.get("disasm_lines") or []
            ok_dis &= len(dis) == p["token_count"] + 1
            ok_unk &= sum("UNKNOWN_" in ln for ln in dis) \
                == p["semantic_unknown"] \
                and all("語意未解" in ln for ln in dis
                        if "UNKNOWN_" in ln)
            ok_sig &= p["signature"]["endtok"] in (0x1069, 0x104A, 0x1032, 0x1012)  # R35 B exit 家族
            for ln in dis[1:]:
                tok = int(ln.split()[1], 16)
                global_distinct.add(tok)
                if "UNKNOWN_" in ln:
                    global_unknown.add(tok)
        check(f"{name} 全程序本體/反組譯/未知明標/簽名",
              ok_body and ok_dis and ok_unk and ok_sig)
        # 產出註解 ASCII 化：註解部分無 CJK
        safe_ok = True
        for p in a.vb4_16_procs:
            for ln in v._vb4_16_source_safe_lines(p["basic_lines"]):
                if ln.lstrip().startswith("'"):
                    safe_ok &= not CJK.search(ln)
                elif "  '" in ln:
                    safe_ok &= not CJK.search(ln.split("  '", 1)[1])
        check(f"{name} source-safe 註解無 CJK", safe_ok)
        tot["stubs"] += nstub
        tot["tokens"] += ntok
        tot["named"] += nnamed
        tot["proven"] += nsem_p
        tot["inferred"] += nsem_i
        tot["unknown"] += nunk
        tot["proven_oplen"] += nprov
        tot["statements"] += nstmt
        tot["restored"] += nrest
        tot["sub"] += nsub
        tot["sub_restored"] += nsub_rest
        tot["call_far"] += st.get("call_far", 0)
        tot["call_import"] += st.get("call_far_import", 0)
        tot["call_native"] += st.get("call_far_native", 0)
        tot["call_unresolved"] += st.get("call_far_unresolved", 0)
        tot["method_calls"] += st.get("method_calls", 0)
        tot["vtable_iid"] += st.get("vtable_iid", 0)
        tot["sig_unresolved"] += sum(
            1 for p in a.vb4_16_procs
            if "未解" in p["signature"]["grade"])

    check("合計程序覆蓋 1630/1630 desync 0",
          tot["stubs"] == 1630)  # R35 B wrapper 新列舉
    check("合計 token 命名率",
          (tot["tokens"], tot["named"], tot["proven"],
           tot["inferred"], tot["unknown"], tot["proven_oplen"])
          == (131220, 131066, 130640, 426, 154, 131089),  # R35 B 合併分母
          f"named {tot['named'] / tot['tokens']:.2%} "
          f"unknown {tot['unknown'] / tot['tokens']:.2%}")
    check("合計敘述嚴口徑/子口徑",
          (tot["statements"], tot["restored"],
           tot["sub"], tot["sub_restored"])
          == (5564, 5148, 21481, 20624))  # R35 B 合併嚴口徑 92.52%
    check("全域 distinct token/未知 distinct",
          len(global_distinct) == 371
          and len(global_unknown) == 30,  # R35 B 新語料
          f"{len(global_distinct)}/{len(global_unknown)}")
    check("合計 call_far/method/IID",
          (tot["call_far"], tot["call_import"], tot["call_native"],
           tot["call_unresolved"], tot["method_calls"],
           tot["vtable_iid"])
          == (5712, 3519, 177, 0, 3160, 5592))  # R35 B wrapper 歸屬
    check("簽名未解 4 支明標（R35 B 舊 28 全解，剩 pa16 wrapper）",
          tot["sig_unresolved"] == 4)

    # ── 出口接線 ──
    a = analyses["r31d_nettimer.exe"]
    check("compile_mode_label 更新",
          "opcode 命名" in v.compile_mode_label(a)
          and "偽 Basic" in v.compile_mode_label(a)
          and "命名未解" not in v.compile_mode_label(a))
    avail = v.gui_code_view_availability(a)
    check("gui vb/pcode 檢視可用、native 不適用",
          avail["vb"][0] is True and avail["pcode"][0] is True
          and avail["native"][0] is False)
    report = v.format_report(a)
    check("format_report opcode 量化區段",
          "Opcode token" in report and "Proven-oplen" in report
          and "敘述嚴口徑" in report and "明標不猜" in report)
    form = next(f for f in a.forms if f.name == "FrmAbout")
    bodies = v.vb4_16_form_bodies(a, form)
    listings = v.vb4_16_form_pcode_listings(a, form)
    check("表單事件偽 Basic 本體",
          "CmdOk_Click" in bodies
          and any("Exit Sub" in ln for ln in bodies["CmdOk_Click"]))
    check("表單事件反組譯清單 opcode 名稱",
          "CmdOk_Click" in listings
          and "load global object" in listings["CmdOk_Click"]
          and "[load_obj_global/證實]" in listings["CmdOk_Click"])
    check("未知槽位事件不產生假本體",
          all(e["name"] in bodies or e["name"] is None
              for e in form.extra.get("vb4_events") or [])
          and any(e["name"] is None
                  for f in a.forms
                  for e in f.extra.get("vb4_events") or []))

    # ── decompile 產出 ──
    with tempfile.TemporaryDirectory() as d:
        out = v.decompile_to_source(a, d)
        names = {os.path.basename(x) for x in out}
        check("decompile 產出清單",
              {"VB4_16_GeneralProcs.bas", "pcode_listing.txt",
               "FrmNetTimer.frm"} <= names, str(sorted(names)))
        frm = open(os.path.join(d, "FrmNetTimer.frm"),
                   errors="replace").read()
        check("frm 事件偽 Basic 本體",
              "Private Sub Timer1_Timer()" in frm
              and "Exit Sub" in frm
              and "opcode names unresolved" not in frm)
        lst = open(os.path.join(d, "pcode_listing.txt"),
                   encoding="utf-8").read()
        check("pcode_listing 逐 token 反組譯",
              "round33 B" in lst
              and "proc stub seg5:0x0070" in lst
              and "load global object" in lst
              and "UNKNOWN_" in lst and "語意未解" in lst
              and "not disassembly" not in lst)
        bas = open(os.path.join(d, "VB4_16_GeneralProcs.bas"),
                   errors="replace").read()
        check("一般程序池偽 Basic＋參數數",
              "unassigned general-procedure pool" in bas
              and bas.count("Sub Proc_") == 7  # R35 B 一般程序 4->7
              and "Sub Proc_5_1230(arg1, arg2)" in bas  # R35 B argc tiling 更正
              and "RTCLOWERCASEVAR" in bas)
        readme = open(os.path.join(
            d, "README_還原說明.txt"), encoding="utf-8").read()
        check("README 明標推定/未知/偽 Basic",
              "偽 Basic" in readme and "UNKNOWN" in readme
              and "opcode 命名未解" not in readme)

    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
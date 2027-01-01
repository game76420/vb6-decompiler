#!/usr/bin/env python3
"""第三十五輪 B：VB4-16 真名/歸屬補深測試。

對象：VB6_TOOL 環境變數指定者，預設 work/vb6_tool.py。
樣本只靜態分析、絕不執行（6 支真 VB4-16，無原始碼 GT，
只驗結構/命名數字）。本輪分母擴大：新列舉 495 支
Function wrapper 程序，舊 1,135 支 Sub 語料數字不變
（diag18 對照），合併口徑與舊口徑分開斷言。
執行：VB6_TOOL=reports/round35_b_work/vb6_tool.py \\
      python3 tests/test_round35_b.py
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    ROOT, "work", "vb6_tool.py")
_spec = importlib.util.spec_from_file_location("vb6_tool", _TOOL)
v = importlib.util.module_from_spec(_spec)
sys.modules["vb6_tool"] = v
_spec.loader.exec_module(v)
SAMPLES = os.path.join(ROOT, "samples")
PASS, FAIL = [], []

# 樣本: (stubs, wrapper, general, token, 命名, 證實, 推定,
#        未知, 敘述, restored, 事件GT, 事件推定, 事件未知,
#        call_stub, call_native, 簽名未解, stack殘留, 丟棄結果)
EXPECT = {
    "r31d_nettimer.exe": (33, 3, 7, 4584, 4582, 4559, 23, 2,
                          127, 112, 21, 4, 1, 29, 4, 0, 9, 26),
    "r31d_dblock.exe": (125, 83, 99, 6955, 6927, 6908, 19, 28,
                        258, 223, 23, 3, 0, 86, 18, 0, 12, 25),
    "r31d_rolodial.exe": (197, 0, 19, 19695, 19695, 19655, 40, 0,
                          739, 692, 113, 59, 6, 0, 0, 0, 85, 78),
    "r31d_45s.exe": (184, 16, 98, 16930, 16929, 16907, 22, 1,
                     245, 229, 51, 26, 9, 42, 60, 0, 6, 14),
    "r31d_pa16.exe": (662, 309, 398, 46113, 46000, 45801, 199,
                      113, 1945, 1764, 196, 42, 26, 1422, 32, 4,
                      33, 162),
    "r31d_codead16.exe": (429, 84, 215, 36943, 36933, 36810, 123,
                          10, 2250, 2128, 78, 112, 24, 437, 63,
                          0, 198, 225),
}


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def main():
    sem = v._VB4_16_SEMANTICS
    check("語意表 410（1012 推定新增）",
          len(sem) == 410 and sem[0x1012][2] == "推定"
          and sem[0x1012][0] == "exit")
    check("oplen 表 423，1012 oplen ((2,0),)",
          len(v._VB4_16_OPLEN_EMBEDDED) == 423
          and v._VB4_16_OPLEN_EMBEDDED[0x1012] == ((2, 0),))
    check("EXIT_KIND 1012=Function Variant（推定）",
          v._VB4_16_EXIT_KIND[0x1012] == ("Function", "Variant"))
    check("推定事件表與 GT 表分開",
          ("Form", 0x50) in v._VB4_16_EVENT_SLOTS_INFERRED
          and ("Form", 0x50) not in v.VB4_EVENT_SLOTS
          and v._VB4_16_EVENT_SLOTS_INFERRED[
              ("Threed.SSCommand", 0x4C)] == "Click")

    tot = [0] * 18
    variant_fn = 0
    sscommand_click = 0
    for name, exp in EXPECT.items():
        a = v.analyze_vb6(os.path.join(SAMPLES, name))
        s = a.vb4_16_stats
        got = (s["stubs"], s["wrapper_procs"], s["general_procs"],
               s["opcode_tokens"], s["opcode_named"],
               s["opcode_semantic_proven"],
               s["opcode_semantic_inferred"], s["opcode_unknown"],
               s["statements"], s["restored_statements"],
               s["events_named"], s["events_named_inferred"],
               s["events_unknown_slot"], s["call_far_stub"],
               s["call_far_native"], s["signature_unresolved"],
               s["stack_residuals"], s["stack_discarded_results"])
        check(f"{name} 量化", got == exp, f"got={got}")
        check(f"{name} desync 0", s["opcode_desync_procs"] == 0)
        check(f"{name} function=wrapper",
              s["function_procs"] == s["wrapper_procs"])
        # 舊 Sub 語料零退步：非 wrapper 程序 token/敘述不變
        old = [p for p in a.vb4_16_procs if not p.get("wrapper")]
        check(f"{name} 舊語料程序數", len(old) ==
              exp[0] - exp[1])
        for i, x in enumerate(got):
            tot[i] += x
        variant_fn += sum(
            1 for p in a.vb4_16_procs
            if p["signature"]["endtok"] == 0x1012
            and p["signature"]["kind"] == "Function"
            and p["signature"]["param_base"] == 12)
        for f in a.forms:
            for h in f.event_handlers:
                if "SSCommand" in h and "Click" in h:
                    sscommand_click += 1
    check("合併 stubs 1630=1135+495", tot[0] == 1630
          and tot[1] == 495)
    check("合併 token 131220 未知 154（分母擴大）",
          tot[3] == 131220 and tot[7] == 154)
    check("事件 GT482+推定246+未知66=794",
          tot[10] == 482 and tot[11] == 246 and tot[12] == 66)
    check("call_far stub 2016 native 177",
          tot[13] == 2016 and tot[14] == 177)
    check("簽名未解 4（舊 28 全解，新 wrapper 4）", tot[15] == 4)
    check("stack 殘留 343 丟棄結果 530",
          tot[16] == 343 and tot[17] == 530)
    check("Variant Function 48 支 param_base=12",
          variant_fn == 48, f"got={variant_fn}")
    check("SSCommand Click 處理器 >0（類別更正）",
          sscommand_click > 0, f"got={sscommand_click}")

    # 簽名 tiling 單元：arg_bytes=2、offset[10] 鋪滿 -> argc1
    toks = [{"token": 0x2047, "operands": [10]}]  # load_local
    offs, tile = v._vb4_16_param_offsets(toks, 2)
    check("param tiling 單元", offs == [10] and tile)
    offs2, tile2 = v._vb4_16_param_offsets(toks, 6)
    check("param 未鋪滿不推", not tile2)

    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""第三十四輪 B：VB4-16 未知 token 攻堅測試。

對象：VB6_TOOL 環境變數指定者，預設 work/vb6_tool.py。
樣本只靜態分析、絕不執行（6 支真 VB4-16，無原始碼 GT，
只驗結構/命名數字）。口徑同 round33_b：token=DP tiling
指令；命名=語意表有名稱（證實/推定分計）；敘述嚴口徑
=BOS 切分、段內全 proven-oplen 且語意證實才計 restored。
執行：VB6_TOOL=reports/round34_b_work/vb6_tool.py \
      python3 tests/test_round34_b.py

第三十五輪 B 更新（整合收尾註明證據）：Function wrapper
新列舉 495 支，EXPECT/合計改合併分母實測（程序
1,135->1,630、token 82,463->131,220、未知 3->154 為
新語料、敘述 3,290/3,465->5,148/5,564），語意表
409->410/oplen 422->423（0x1012 推定），見
reports/round35_b_diag.md；舊語料子集逐項不變。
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

# 樣本: (token, 命名, 證實, 推定, 未知, proven-oplen,
#        distinct, distinct未知, 敘述, restored)
EXPECT = {
    # 第三十五輪 B 合併分母實測（wrapper 新列舉，見上註）
    "r31d_nettimer.exe": (4584, 4582, 4559, 23, 2, 4582,
                          144, 2, 127, 112),
    "r31d_dblock.exe": (6955, 6927, 6908, 19, 28, 6927,
                        204, 3, 258, 223),
    "r31d_rolodial.exe": (19695, 19695, 19655, 40, 0, 19695,
                          176, 0, 739, 692),
    "r31d_45s.exe": (16930, 16929, 16907, 22, 1, 16929,
                     210, 1, 245, 229),
    "r31d_pa16.exe": (46113, 46000, 45801, 199, 113, 46017,
                      323, 24, 1945, 1764),
    "r31d_codead16.exe": (36943, 36933, 36810, 123, 10, 36939,
                          249, 6, 2250, 2128),
}


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          (f"  {detail}" if detail else ""))


def main():
    sem = v._VB4_16_SEMANTICS
    check("語意表 410（證實 365/推定 45，R35 B +0x1012）",
          len(sem) == 410
          and sum(1 for x in sem.values() if x[2] == "證實") == 365
          and sum(1 for x in sem.values() if x[2] != "證實") == 45)
    check("oplen 表 423", len(v._VB4_16_OPLEN_EMBEDDED) == 423)
    check("3A00 runtime_push 證實 oplen2",
          v.vb4_16_opcode_name(0x3A00)["kind"] == "runtime_push"
          and v._vb4_16_token_info(0x3A00)["oplens"] == [(2, 0)])
    check("2D15 dispatch_call oplen6",
          v.vb4_16_opcode_name(0x2D15)["kind"] == "dispatch_call"
          and v._vb4_16_token_info(0x2D15)["oplens"] == [(6, 0)])
    check("17C3 CByte 證實（本線 handler 反組譯）",
          v.vb4_16_opcode_name(0x17C3)["label"] == "CByte"
          and v.vb4_16_opcode_name(0x17C3)["confidence"] == "證實")
    check("4163 param_prep_array 推定 oplen0",
          v.vb4_16_opcode_name(0x4163)["confidence"] == "推定"
          and v._vb4_16_token_info(0x4163)["oplens"] == [(0, 0)])
    check("25EA Next Variant 推定 oplen4",
          v.vb4_16_opcode_name(0x25EA)["kind"] == "for_next_variant"
          and v._vb4_16_token_info(0x25EA)["oplens"] == [(4, 0)])
    check("13B4/460D/45D4 誠實降級推定",
          all(v.vb4_16_opcode_name(t)["confidence"] == "推定"
              for t in (0x13B4, 0x460D, 0x45D4)))
    check("ASCII 碎片不命名（2065/646E）",
          v.vb4_16_opcode_name(0x2065) is None
          and v.vb4_16_opcode_name(0x646E) is None)
    check("dispatch 表 12 形狀",
          len(v._VB4_16_DISPATCH) == 12
          and v._VB4_16_DISPATCH[0x2D15] == ("call", "direct", 2))
    tot = [0] * 10
    for name, exp in EXPECT.items():
        a = v.analyze_vb6(os.path.join(SAMPLES, name))
        s = a.vb4_16_stats
        got = (s["opcode_tokens"], s["opcode_named"],
               s["opcode_semantic_proven"],
               s["opcode_semantic_inferred"], s["opcode_unknown"],
               s["opcode_proven_oplen"], s["opcode_distinct"],
               s["opcode_distinct_unknown"], s["statements"],
               s["restored_statements"])
        check(f"{name} 量化", got == exp, f"got={got}")
        check(f"{name} desync 0", s["opcode_desync_procs"] == 0)
        for i in range(10):
            tot[i] += got[i]
    check("合計 token 131220 命名 131066 未知 154",
          tot[0] == 131220 and tot[1] == 131066 and tot[4] == 154,
          f"tot={tot}")
    check("合計敘述 restored 5148/5564",
          tot[8] == 5564 and tot[9] == 5148)
    print(f"\n{len(PASS)} PASS / {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

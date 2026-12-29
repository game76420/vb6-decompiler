# -*- coding: utf-8 -*-
"""第十五輪整合量化：全 65 支四模式（防灌水對照）。

基線 = round14_baseline/vb6_tool.py（第十四輪整合版）；
整合 = work/vb6_tool.py（A/B/C 三線 patch 已套用，張書維批准）。
量測基線 = R14 量測（round14_final_quantify，含 R14-M1..M4）；
R15 量測新增（A 線，整合採用，明講）：
R15-M1 UC Text 語意：空 Caption 但 uc_props/extra 有 Text
  屬性且繪製文字 == 該 Text 時，非名稱佔位（GT SerialConsole
  .frm Text 明文；同 R13-M2 先例）。measureonly 亦轉正（揭露）。
R15-M2 捲動多行 TextBox：MultiLine 且 ScrollBars!=0 時，
  caption_state 已驗前綴逐行精確＋達容納行數，其餘捲動可見
  為 VB 語意 -> correct。measureonly 亦轉正（揭露）。
R15-M3 ListBox 框高容納行數：移除舊量測寫死 10 行上限，
  行高依字體度量；全項目畫出才 correct。只改量測或只改
  繪製皆不轉正（防灌水設計）。
四模式：before=基線+R14量測；measureonly=基線+R15量測；
drawonly=整合+R14量測；full=整合+R15量測。皆含 SSTab/TabOne
多狀態。樣本/dll 只靜態分析不執行不載入。
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
REPORTS = os.path.join(BASE, "reports")
sys.path.insert(0, REPORTS)
os.environ.setdefault("R13A_CACHE",
                      os.path.join(BASE, "reports", "round14_cache"))

import round14_final_quantify as r14q  # noqa: E402
import round13_final_quantify as r13q  # noqa: E402
import round11_reconcile as r11  # noqa: E402

BASELINE = os.path.join(BASE, "round14_baseline", "vb6_tool.py")
COPY = os.path.join(BASE, "work", "vb6_tool.py")


def apply_r15_measure(src):
    # R15-M1 UC Text 非佔位
    old = '''                    placeholder = [t for t in texts
                                   if t == c.name or t == f"[{cls}]"]'''
    new = '''                    _uct15 = str((ex.get("uc_props") or {}).get(
                        "text") or ex.get("text") or "")
                    placeholder = [t for t in texts
                                   if (t == c.name
                                       or t == f"[{cls}]")
                                   and t != _uct15]'''
    assert src.count(old) == 1, "r15 m1 anchor"
    src = src.replace(old, new)
    # R15-M2 捲動多行前綴
    old2 = '''                elif ns["caption_state"](label, texts, c, form) is not None:
                    _st, _dt = ns["caption_state"](label, texts, c, form)
                    record(cls, "caption_text", _st, form.name, c, _dt)'''
    new2 = '''                elif ns["caption_state"](label, texts, c, form) is not None:
                    _st, _dt = ns["caption_state"](label, texts, c, form)
                    if (_st == "approx" and "捲動裁切" in _dt
                            and cls in ("TextBox", "RichTextBox")
                            and ex.get("multiline")
                            and int(ex.get("scroll_bars") or 0)
                            in (1, 2, 3)):
                        _st = "correct"
                        _dt = ("捲動多行前綴精確+達容納行數、"
                               "其餘捲動可見（R15-M2）：" + _dt)
                    record(cls, "caption_text", _st, form.name, c, _dt)'''
    assert src.count(old2) == 1, "r15 m2 anchor"
    src = src.replace(old2, new2)
    # R15-M3 ListBox 容納行數去 10 上限、行高依度量
    old3 = '''                    _hpx = int((c.height or 0) / TWIP)
                    _rows, _ty = 0, 2
                    while _ty <= _hpx - 6 and _rows < 10:
                        _rows += 1
                        _ty += 13'''
    new3 = '''                    _hpx = int((c.height or 0) / TWIP)
                    _lrow15 = 13
                    _lm15 = ns.get("vb_font_metrics")
                    if _lm15 is not None:
                        _lfam15 = ex.get("font_name") or getattr(
                            form, "font_name", None) or (
                            ns.get("preview_zoom", {}).get(
                                "default_font") or
                            ("MS Sans Serif", 8.25))[0]
                        _lfsz15 = ex.get("font_size") or getattr(
                            form, "font_size", None) or 8.25
                        _lrow15 = max(10, int(round(_lm15(
                            _lfam15, _lfsz15)["line_height_px"])))
                    _rows, _ty = 0, 2
                    while _ty <= _hpx - 6:
                        _rows += 1
                        _ty += _lrow15'''
    assert src.count(old3) == 1, "r15 m3 anchor"
    src = src.replace(old3, new3)
    return src



def install_measure(r15=False):
    r14q.install_measure(r14=True)
    if not r15:
        return
    prev = r11._measure_source

    def patched():
        return apply_r15_measure(prev())
    r11._measure_source = patched
    r11._MEASURE_FN = None


def run_mode(mode, only=None):
    if mode in ("before", "measureonly"):
        path, tag = BASELINE, "r14base15"
    else:
        path, tag = COPY, "r15work"
    vt = r13q.load_module(tag, path)
    install_measure(r15=mode in ("measureonly", "full"))
    _draw, _canvas, ns = r13q.setup_draw(vt, path)
    for name in ("tabone_panels", "tabone_effective_left",
                 "tabone_state_index", "vb_text_width_px",
                 "vb_wrap_text", "vb_font_metrics"):
        if hasattr(vt, name):
            ns[name] = getattr(vt, name)
    sets = r11.load_sets()
    sets["r11new4"] = r13q.R11_SPECS
    sets["r12new1"] = r13q.R12_SPECS
    sets["r13new9"] = [
        {"label": "r13_" + n, "binary": "samples/r13_rizky_" + n + ext}
        for n, ext in [("CoolBar", ".exe"), ("CoolBar2", ".exe"),
                       ("DataRepeater", ".exe"), ("DRCtrl", ".ocx"),
                       ("MMControl", ".exe"), ("MMControlMulti", ".exe"),
                       ("MaskEdBoxMask", ".exe"),
                       ("MaskEdBoxFormat", ".exe"), ("Winsock", ".exe")]]
    sets["r14new1"] = [{"label": "r14_SerialConsole",
                        "binary": "samples/r14_jucko13_SerialConsole.exe"}]
    out_sets = {}
    for setname, specs in sets.items():
        rows = []
        for spec in specs:
            if only and spec["label"] not in only:
                continue
            t0 = time.time()
            _a, pv, cons, ceil, c_extra, by_cls = r14q.run_sample(
                vt, ns, spec, True, tag, path)
            rows.append({
                "label": spec["label"], "binary": spec["binary"],
                "overall": pv["overall"], "items": pv["items"],
                "classifier_cons": cons, "classifier_ceil": ceil,
                "classifier_c_extra": c_extra,
                "classifier_by_cls": dict(by_cls),
                "failures": pv["failures"][:30],
                "approx_records": pv["approx_records"],
                "elapsed": round(time.time() - t0, 2)})
            o = pv["overall"]
            print(f"[{mode}] {setname} {spec['label']}: "
                  f"{o['correct'] + cons}/{o['approx'] - cons}/"
                  f"{o['fail']} ({rows[-1]['elapsed']}s)", flush=True)
        out_sets[setname] = rows
    combos = {
        "existing24": out_sets["existing24"],
        "r9new19_nonpd": [r for r in out_sets["r9new20"]
                          if "PhotoDemon" not in r["label"]],
        "r9new20": out_sets["r9new20"],
        "old44": out_sets["existing24"] + out_sets["r9new20"],
        "r10new6": out_sets["r10new6"],
        "all50": out_sets["existing24"] + out_sets["r9new20"] + out_sets["r10new6"],
        "r11new4": out_sets["r11new4"],
        "all55": out_sets["existing24"] + out_sets["r9new20"]
        + out_sets["r10new6"] + out_sets["r11new4"] + out_sets["r12new1"],
        "r12new1": out_sets["r12new1"],
        "r13new9": out_sets["r13new9"],
        "all64": out_sets["existing24"] + out_sets["r9new20"]
        + out_sets["r10new6"] + out_sets["r11new4"]
        + out_sets["r12new1"] + out_sets["r13new9"],
        "r14new1": out_sets["r14new1"],
        "all65": out_sets["existing24"] + out_sets["r9new20"]
        + out_sets["r10new6"] + out_sets["r11new4"]
        + out_sets["r12new1"] + out_sets["r13new9"] + out_sets["r14new1"],
    }
    return {name: r13q.aggregate(rows) for name, rows in combos.items()}, out_sets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modes", nargs="+",
                    choices=["before", "measureonly", "drawonly", "full"])
    ap.add_argument("--only")
    ap.add_argument("--out", default=os.path.join(HERE, "round15_final.json"))
    args = ap.parse_args()
    only = set(args.only.split(",")) if args.only else None
    result, approx_keep = {}, {}
    if os.path.isfile(args.out):
        try:
            old = json.load(open(args.out, encoding="utf-8"))
            result = {k: v for k, v in old.items() if k != "approx_records"}
            approx_keep = old.get("approx_records") or {}
        except Exception:
            pass
    for mode in args.modes:
        agg, out_sets = run_mode(mode, only=only)
        result[mode] = agg
        approx_keep[mode] = [
            dict(rec, label=r["label"], set=setname)
            for setname, rows in out_sets.items() for r in rows
            for rec in r["approx_records"]]
        for name in ("all50", "all55", "all64", "all65"):
            print(mode, name, agg[name]["conservative"], flush=True)
        result["approx_records"] = approx_keep
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1, default=str)
    print("寫入", args.out)


if __name__ == "__main__":
    main()

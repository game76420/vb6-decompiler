# -*- coding: utf-8 -*-
"""第十五輪整合驗證 B/C 量化（整合後 work vs round14 基線）。

改法（相對三線副本量化）：
- B：原 reports/round15_b/quantify.py 以 sys.path 插入副本目錄
  `import vb6_tool` 取修後、importlib 載基線取修前，且依賴
  collect.py/collect_after.py 產生的 instances*.pkl（整合目錄
  無此快取）。本腳本改為 importlib 分別載入
  round14_baseline/vb6_tool.py（before）與 work/vb6_tool.py
  （after，整合版），自行 analyze 同 10 支樣本收集實例列
  （欄位與檢查/分母條件與 B 線 quantify.py 完全相同），
  快取至 round15_integrate_cache.pkl 可分批續跑。
- C：原 reports/round15_c/quantify.py after 指向副本
  reports/round15_c/vb6_tool.py；本腳本 after 改指向
  work/vb6_tool.py，before 不變，字體 GT 語料仍取
  round14_c/quantify.py 的 font_gt_rows()，座標子集
  Builder/Coba/MobileShop 判定與 C 線相同；MobileShop
  分析結果與 B 線共用同一份快取（同模組同樣本只跑一次）。
樣本/dll 只靜態分析不執行不載入；approx 不算 correct。
用法：
  --collect before|after <sample相對路徑>...  分批收集快取
  --quantify   由快取＋字體語料產出 round15_integrate_bc.json
"""
import collections
import importlib.util
import json
import os
import pickle
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
CACHE = os.path.join(HERE, "round15_integrate_cache.pkl")
OUT = os.path.join(HERE, "round15_integrate_bc.json")
TOOLS = {"before": os.path.join(BASE, "round14_baseline", "vb6_tool.py"),
         "after": os.path.join(BASE, "work", "vb6_tool.py")}

B_SAMPLES = [
    "samples/r9_hardcode_Edwina.exe",
    "samples/b_Othello.exe",
    "samples/r10_zeroslasher_Pharmacy.exe",
    "samples/r10_himanshu_MobileShop.exe",
    "samples/r10_rizky_HotelMgmt.exe",
    "samples/Sovereign_Sovereign.exe",
    "samples/r12_rizky_DBList.exe",
    "samples/r11_rizky_HFlexGrid.exe",
    "samples/r9_hardcode_AllAbout.exe",
    "samples/r9_hardcode_WinWatch.exe",
]
C_EXTRA = ["samples/buger404_Builder.exe",
           "samples/r11_ardianto_Coba.exe"]


def load_tool(tag):
    spec = importlib.util.spec_from_file_location(
        "vt_integrate_" + tag, TOOLS[tag])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------ 收集
def summarize(vt, rel):
    """analyze 一支樣本，回傳 B 實例列＋C 座標摘要。"""
    t0 = time.time()
    a = vt.analyze_vb6(os.path.join(BASE, rel))
    rows = []
    forms = {}
    for form in a.forms:
        sib = None
        for oc in form.controls:
            if (oc.class_name or "").split(".")[-1] == "ImageList":
                pics = (oc.extra or {}).get("ocx_pictures") or []
                if pics:
                    sib = [(b, None) for b in pics]
        geom = {}
        for c in form.controls:
            cls = (c.class_name or "").split(".")[-1]
            ex = dict(c.extra or {})
            geom[c.name] = [c.parent, c.left, c.top, c.width, c.height]
            rows.append({
                "sample": rel, "form": form.name, "name": c.name,
                "cls": cls, "progid": c.class_name,
                "w": (c.width or 0) / 15.0, "h": (c.height or 0) / 15.0,
                "extra": ex, "caption": str(c.caption or ""),
                "font": (ex.get("font_name")
                         or getattr(form, "font_name", None)
                         or "MS Sans Serif",
                         ex.get("font_size")
                         or getattr(form, "font_size", None) or 8.25,
                         bool(ex.get("font_bold"))),
                "sibling_images": sib})
        sv = vt.frm_scale_values(form)
        forms[form.name] = {
            "client": [form.client_width, form.client_height],
            "dpi": vt.design_dpi_estimate(form),
            "scale": [sv.get("ScaleWidth"), sv.get("ScaleHeight")],
            "geom": geom}
    proj = (vt.project_dpi_estimate(a.forms)
            if hasattr(vt, "project_dpi_estimate") else None)
    return {"rows": rows, "forms": forms, "project_dpi": proj,
            "n_forms": len(a.forms), "elapsed": round(time.time() - t0, 1)}


def load_cache():
    if os.path.exists(CACHE):
        with open(CACHE, "rb") as f:
            return pickle.load(f)
    return {}


def collect(tag, samples):
    cache = load_cache()
    vt = None
    for rel in samples:
        key = (tag, rel)
        if key in cache:
            print("skip", tag, rel, flush=True)
            continue
        if vt is None:
            vt = load_tool(tag)
        print("analyze", tag, rel, flush=True)
        cache[key] = summarize(vt, rel)
        with open(CACHE, "wb") as f:
            pickle.dump(cache, f)
        print(" done", cache[key]["elapsed"], "s rows",
              len(cache[key]["rows"]), flush=True)


# ------------------------------------------------------------ B 量化
OCX_CLASSES = ("ListView", "TreeView", "Toolbar", "ActiveBar2",
               "StatusBar", "SSTab", "TabStrip", "TabOne",
               "ExtraTab", "MSFlexGrid", "MSHFlexGrid", "DataGrid",
               "DBGrid", "RichTextBox", "Slider", "ProgressBar",
               "UpDown", "ImageList", "CommonDialog", "DTPicker",
               "DateTimePick", "ImageCombo", "DataCombo", "DBCombo",
               "ActiveCombo", "Adodc", "Data")
CHECKS = {
    "ListView": ["client", "border_sunken", "header", "header_cell",
                 "header_text", "scrollbar_track"],
    "TreeView": ["client", "border_sunken"],
    "Toolbar": ["client", "button", "separator_or_button_text"],
    "StatusBar": ["client", "panel", "panel_border", "size_grip"],
    "SSTab": ["tab_page", "tab_or_selected", "tab_text"],
    "TabStrip": ["tab_page", "tab_or_selected", "tab_text"],
    "TabOne": ["tab_page", "tab_or_selected"],
    "ExtraTab": ["tab_page", "tab_or_selected"],
    "MSFlexGrid": ["client", "border_sunken", "fixed_cell",
                   "gridline_v", "gridline_h", "scrollbar_track"],
    "MSHFlexGrid": ["client", "border_sunken", "fixed_cell",
                    "gridline_v", "gridline_h", "scrollbar_track"],
    "DataGrid": ["client", "border_sunken", "fixed_cell",
                 "header_text", "gridline_v", "gridline_h",
                 "record_selector", "scrollbar_track"],
    "DBGrid": ["client", "border_sunken", "fixed_cell",
               "gridline_v", "gridline_h", "record_selector",
               "scrollbar_track"],
    "RichTextBox": ["client", "border_sunken"],
    "Slider": ["client", "track", "thumb"],
    "ProgressBar": ["client", "border_sunken"],
    "UpDown": ["client", "spin_up", "spin_down", "spin_glyph"],
    "ImageList": ["iconbox"],
    "CommonDialog": ["iconbox", "dialog_preview"],
    "DTPicker": ["client", "dropdown_button", "calendar_glyph"],
    "DateTimePick": ["client", "dropdown_button", "calendar_glyph"],
    "ImageCombo": ["client", "dropdown_button", "dropdown_glyph"],
    "DataCombo": ["client", "dropdown_button", "dropdown_glyph"],
    "DBCombo": ["client", "dropdown_button", "dropdown_glyph"],
    "ActiveCombo": ["client", "dropdown_button", "dropdown_glyph"],
    "Adodc": ["client", "nav_button", "caption"],
    "Data": ["client", "nav_button"],
}


def role_state(prims, check):
    aliases = {"tab_or_selected": ("tab", "tab_selected"),
               "separator_or_button_text": ("separator", "button_text",
                                            "button_icon")}
    roles = aliases.get(check, (check,))
    hits = [p for p in prims if p["role"] in roles]
    if not hits:
        return "fail"
    if all(p["evidence"] == "approx" for p in hits):
        return "approx"
    return "correct"


def checks_for(row):
    cls, extra = row["cls"], row["extra"]
    checks = list(CHECKS.get(cls, ["client"]))
    if cls == "ListView" and extra.get(
            "hide_column_headers",
            extra.get("hide_column_headers_candidate")):
        checks = [k for k in checks if k not in
                  ("header", "header_cell", "header_text")]
    if cls == "ListView" and not any(
            (c.get("text") or c.get("key"))
            for c in extra.get("lv_columns") or []):
        checks = [k for k in checks if k != "header_text"]
    if cls in ("Toolbar", "ActiveBar2") and not extra.get("buttons"):
        checks = ["client"]
    if cls == "DataGrid" and not any(
            c.get("caption") for c in extra.get("grid_columns") or []):
        checks = [k for k in checks if k != "header_text"]
    if cls == "StatusBar" and not extra.get("panels"):
        checks = ["client", "size_grip"]
    if cls == "Adodc" and not (extra.get("caption") or row["caption"]):
        checks = [k for k in checks if k != "caption"]
    if cls in ("MSFlexGrid", "MSHFlexGrid"):
        fr = extra.get("fixed_rows",
                       extra.get("fixed_rows_candidate", 1))
        if not fr:
            checks = [k for k in checks if k != "fixed_cell"]
        if extra.get("grid_lines") == 0:
            checks = [k for k in checks
                      if k not in ("gridline_v", "gridline_h")]
        if extra.get("scroll_bars") == 0:
            checks = [k for k in checks if k != "scrollbar_track"]
    if cls == "DBGrid" and extra.get("scroll_bars") == 0:
        checks = [k for k in checks if k != "scrollbar_track"]
    return checks


def ocx_rows(cache, tag):
    out = []
    for rel in B_SAMPLES:
        for r in cache[(tag, rel)]["rows"]:
            if r["cls"] not in OCX_CLASSES:
                continue
            w, h = r["w"], r["h"]
            if r["cls"] in ("ImageList", "CommonDialog") and w < 4:
                w = h = 32.0
            if w < 4 or h < 4:
                continue
            extra = dict(r["extra"])
            extra.pop("ole_blob", None)
            out.append(dict(r, w=w, h=h, extra=extra))
    return out


def quantify_b(cache, mods):
    before = ocx_rows(cache, "before")
    after = ocx_rows(cache, "after")
    key = lambda r: (r["sample"], r["form"], r["name"], r["cls"])
    after_map = {key(r): r for r in after}
    assert len(before) == len(after), (len(before), len(after))
    per_cls, instances = {}, []
    for row in before:
        arow = after_map[key(row)]
        cls = row["cls"]
        checks = checks_for(arow)
        rec = {"sample": row["sample"], "form": row["form"],
               "name": row["name"], "cls": cls, "checks": len(checks)}
        for tag, r in (("before", row), ("after", arow)):
            plan = mods[tag].ocx_internal_draw_plan(
                cls, r["extra"], 0, 0, r["w"], r["h"],
                caption=r["caption"], font=r["font"],
                sibling_images=r["sibling_images"])
            states = {k: role_state(plan, k) for k in checks}
            rec[tag] = {
                "correct": sum(v == "correct" for v in states.values()),
                "approx": sum(v == "approx" for v in states.values()),
                "fail": sum(v == "fail" for v in states.values()),
                "states": states, "prims": len(plan)}
        instances.append(rec)
        agg = per_cls.setdefault(cls, collections.Counter())
        agg["instances"] += 1
        agg["checks"] += len(checks)
        for tag in ("before", "after"):
            for k in ("correct", "approx", "fail", "prims"):
                agg[f"{tag}_{k}"] += rec[tag][k]
    total = collections.Counter()
    for agg in per_cls.values():
        total.update(agg)
    return {"per_class": {k: dict(v) for k, v in sorted(per_cls.items())},
            "total": dict(total), "instances": instances}


# ------------------------------------------------------------ C 量化
def stats(errs):
    if not errs:
        return {"n": 0}
    ae = [abs(e) for e in errs]
    return {"n": len(errs), "mae_px": round(statistics.mean(ae), 3),
            "bias_px": round(statistics.mean(errs), 3),
            "within_2px_pct": round(
                100 * sum(e <= 2 for e in ae) / len(ae), 1)}


def quantify_font(mods):
    spec = importlib.util.spec_from_file_location(
        "q14_integrate", os.path.join(HERE, "round14_c", "quantify.py"))
    q14 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = q14
    spec.loader.exec_module(q14)
    rows = q14.font_gt_rows()
    for r in rows:
        r["gt_px"] = r["w_twips"] / 15.0
        for label, vt in mods.items():
            r[label] = vt.vb_text_width_twips(
                r["cap"], r["font"], r["size"], r["bold"], r["italic"],
                strip_mnemonic=True) / 15.0
            r[label + "_err"] = r[label] - r["gt_px"]
            chk = vt.vb_autosize_stale_check(
                r["cap"], r["w_twips"], r["h_twips"], r["font"],
                r["size"], r["bold"], r["italic"])
            r[label + "_stale"] = chk["suspect"]

    def pair(sub):
        return {"before": stats([r["before_err"] for r in sub]),
                "after": stats([r["after_err"] for r in sub])}

    after = mods["after"]
    font = {
        "all409": pair(rows),
        "r13_corpus399": pair([r for r in rows
                               if "/r14_" not in r["file"]]),
        "ms_sans": pair([r for r in rows
                         if r["font"] == "MS Sans Serif"]),
        "ms_sans_825": pair([r for r in rows
                             if r["font"] == "MS Sans Serif"
                             and r["size"] == 8.25]),
        "ms_sans_big": pair([r for r in rows
                             if r["font"] == "MS Sans Serif"
                             and r["size"] >= 12]),
        "inherited": pair([r for r in rows if not r["own_font"]]),
        "inherited_unstale_after": pair(
            [r for r in rows
             if not r["own_font"] and not r["after_stale"]]),
        "own_font": pair([r for r in rows if r["own_font"]]),
        "cjk_family": pair([r for r in rows
                            if after.vb_font_class(r["font"]) == "cjk"]),
        "tahoma": pair([r for r in rows if r["font"] == "Tahoma"]),
        "stale_flagged_before": sum(r["before_stale"] for r in rows),
        "stale_flagged_after": sum(r["after_stale"] for r in rows),
        "unstale_after": pair([r for r in rows
                               if not r["after_stale"]]),
    }
    for label, vt in mods.items():
        errs = [vt.vb_font_metrics(r["font"], r["size"])["line_height_px"]
                - r["h_twips"] / 15.0 for r in rows if r["h_twips"]]
        font["line_height_" + label] = {
            **stats(errs),
            "within_1px": f"{sum(abs(e) <= 1 for e in errs)}/{len(errs)}"}
    return font


BUILDER_GT = {"MainWindow": (805, 556), "DebugWindow": (410, 55),
              "Debuginfo": (1020, 633), "EmeraldWindow": (660, 339)}


def quantify_coord(cache):
    coord = {}
    for tag in ("before", "after"):
        s = cache[(tag, "samples/buger404_Builder.exe")]
        entry = {"project_dpi": s["project_dpi"], "forms": {}}
        ew = eh = 0
        for name, f in s["forms"].items():
            gt = BUILDER_GT.get(name)
            entry["forms"][name] = {
                "client": f["client"], "dpi": f["dpi"],
                "scale": f["scale"],
                "gt_scale": list(gt) if gt else None}
            if gt:
                ew += abs(f["scale"][0] - gt[0]) < 0.01
                eh += abs(f["scale"][1] - gt[1]) < 0.01
        entry["scale_exact"] = f"W {ew}/4 H {eh}/4"
        coord["builder_" + tag] = entry
    cb = cache[("before", "samples/r11_ardianto_Coba.exe")]
    ca = cache[("after", "samples/r11_ardianto_Coba.exe")]
    geom = lambda s: {n: f["geom"] for n, f in s["forms"].items()}
    data = open(os.path.join(
        BASE, "samples/r11_ardianto_Coba.exe"), "rb").read()
    coord["coba"] = {
        "geometry_identical_before_after": geom(cb) == geom(ca),
        "form1_controls": len(ca["forms"].get("Form1", {})
                              .get("geom", {})),
        "command6": ca["forms"]["Form1"]["geom"]["Command6"],
        "frame2_string_in_binary": b"Frame2" in data,
        "output_caption_in_binary": b"Output" in data,
        "project_dpi": ca["project_dpi"]}
    ms = cache[("after", "samples/r10_himanshu_MobileShop.exe")]
    cust = ms["forms"]["custfrm"]
    g = cust["geom"]
    coord["mobileshop"] = {
        "analyze_sec": ms["elapsed"], "forms": ms["n_forms"],
        "project_dpi": ms["project_dpi"],
        "custfrm_client": cust["client"],
        "custfrm_picture1_w": g["Picture1"][3],
        "custfrm_frame1": g["Frame1"],
        "custfrm_text5": [g["Text5"][0], g["Text5"][1], g["Text5"][3]],
        "note": "第十四輪殘差 worst 對照值：custfrm Picture1 Width "
                "parsed 21405、Frame1 L0/T1680/W21375/H10815、"
                "Text5 parent Frame1 L2760 W5415"}
    return coord


def main():
    if "--collect" in sys.argv:
        i = sys.argv.index("--collect")
        collect(sys.argv[i + 1], sys.argv[i + 2:])
        return
    cache = load_cache()
    need = [(t, s) for t in ("before", "after")
            for s in B_SAMPLES + C_EXTRA]
    missing = [k for k in need if k not in cache]
    if missing:
        print("missing cache:", missing)
        sys.exit(2)
    mods = {t: load_tool(t) for t in ("before", "after")}
    out = {"tools": TOOLS,
           "b_ocx": quantify_b(cache, mods),
           "c_font": quantify_font(mods),
           "c_coord_subset": quantify_coord(cache),
           "collect_elapsed": {f"{t}:{s}": cache[(t, s)]["elapsed"]
                               for t, s in need}}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps({"b_total": out["b_ocx"]["total"],
                      "font_all409": out["c_font"]["all409"],
                      "line_height": {k: out["c_font"][k] for k in
                                      ("line_height_before",
                                       "line_height_after")},
                      "builder_after": out["c_coord_subset"]
                      ["builder_after"]["scale_exact"],
                      "coba_dpi": out["c_coord_subset"]["coba"]
                      ["project_dpi"],
                      "mobileshop_dpi": out["c_coord_subset"]
                      ["mobileshop"]["project_dpi"]},
                     ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()

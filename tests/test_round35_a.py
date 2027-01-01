#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三十五輪 A 線測試：VB1/VB2/VB3 缺 runtime 內建 operand
長度表 + SSList/SSCombo (TabSettings) tabblob 語意解碼。

真樣本/runtime 只靜態分析、絕不執行；不存在時 SKIP 明示。
對象預設整合版 ../work/vb16_decoder.py 與 ../work/vb6_tool.py；
VB16_DECODER / VB6_TOOL 環境變數可指定工作副本。
執行：python3 test_round35_a.py
"""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEC = os.environ.get("VB16_DECODER") or os.path.join(
    HERE, "..", "work", "vb16_decoder.py")
TOOL = os.environ.get("VB6_TOOL") or os.path.join(
    HERE, "..", "work", "vb6_tool.py")
DECODER_ROOT = os.path.expanduser(
    "~/workspace/rodents_revenge_html/tools/vb1_decoder")

PASS, FAIL, SKIP = [], [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name
          + (f"  {detail}" if detail and not cond else ""))


def skip(name, why):
    SKIP.append(name)
    print(f"SKIP {name}  {why}")


def load(path, tag):
    spec = importlib.util.spec_from_file_location(tag, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[tag] = mod
    spec.loader.exec_module(mod)
    return mod


m = load(os.path.abspath(DEC), "vb16_r35a")

# --- tabblob 真 blob（全語料 67 例/15 種中取代表例）---
BLOBS = {
    # 預設 52 例：scale=1 Avg. Char.、TabCharacter=9 Tab、無 entries
    "default": "3500010900000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000",
    # BONDS SSList：逗號分隔、TabPos 16/27、皆 Hard
    "comma": "3500012c00000010001b00000000000000000000000000000000000000000000000000000000000101000000000000000000000000",
    # T&C40：全 Soft
    "all_soft": "350001090000000c001700500000000000000000000000000000000000000000000000000000000000000000000000000000000000",
    # GD11：首項 Soft、其餘 Hard；TabCharacter=236
    "first_soft": "350001ec0000002a006400000000000000000000000000000000000000000000000000000000000001000000000000000000000000",
    # PA：scale=3 Twips、TabCharacter=':'、TabPos=2300
    "twips": "3500033a000000fc080000000000000000000000000000000000000000000000000000000000000100000000000000000000000000",
    # WINLABEL VB3：scale=2 Pixels、TabCharacter='~'、無 entries
    "pixels": "3500027e00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000",
    # BONDS：最多 7 項
    "seven": "3500012c0000000500160023002a00360040004b000000000000000000000000000000000000000101010101010100000000000000",
}
for name, hx in BLOBS.items():
    check(f"tabblob_{name}_len53", len(bytes.fromhex(hx)) == 53)

d = m._decode_tabblob(bytes.fromhex(BLOBS["default"]))
check("tabblob_default", d["size"] == 53 and d["tab_scale"] == 1
      and d["tab_scale_name"] == "Avg. Char."
      and d["tab_character"] == 9 and d["tab_character_char"] == "\t"
      and d["indent"] == 0 and d["entries"] == [], d)
check("tabblob_indent_inferred_marked",
      "推定" in d["indent_confidence"], d["indent_confidence"])
check("tabblob_capacity_unresolved", "未解" in d["capacity"],
      d["capacity"])
check("tabblob_slots", len(d["tab_pos_slots"]) == 16
      and len(d["tab_type_slots"]) == 14, d)

d = m._decode_tabblob(bytes.fromhex(BLOBS["comma"]))
check("tabblob_comma", d["tab_character"] == 44
      and d["tab_character_char"] == ","
      and [(e["tab_pos"], e["tab_type"], e["tab_type_name"])
           for e in d["entries"]]
      == [(16, 1, "Hard"), (27, 1, "Hard")], d)
d = m._decode_tabblob(bytes.fromhex(BLOBS["all_soft"]))
check("tabblob_all_soft",
      [(e["tab_pos"], e["tab_type_name"]) for e in d["entries"]]
      == [(12, "Soft"), (23, "Soft"), (80, "Soft")], d)
d = m._decode_tabblob(bytes.fromhex(BLOBS["first_soft"]))
check("tabblob_first_soft", d["tab_character"] == 236
      and [(e["tab_pos"], e["tab_type"]) for e in d["entries"]]
      == [(42, 0), (100, 1)], d)
d = m._decode_tabblob(bytes.fromhex(BLOBS["twips"]))
check("tabblob_twips", d["tab_scale"] == 3
      and d["tab_scale_name"] == "Twips"
      and d["tab_character_char"] == ":"
      and [(e["tab_pos"], e["tab_type"]) for e in d["entries"]]
      == [(2300, 1)], d)
d = m._decode_tabblob(bytes.fromhex(BLOBS["pixels"]))
check("tabblob_pixels", d["tab_scale"] == 2
      and d["tab_scale_name"] == "Pixels"
      and d["tab_character_char"] == "~" and d["entries"] == [], d)
d = m._decode_tabblob(bytes.fromhex(BLOBS["seven"]))
check("tabblob_seven_entries", len(d["entries"]) == 7
      and [e["tab_pos"] for e in d["entries"]]
      == [5, 22, 35, 42, 54, 64, 75], d)
check("tabblob_short_none",
      m._decode_tabblob(b"\x35\x00\x01") is None)

# BONDS 真串流：tabblob 三欄值（raw 保留 + 語意 dict），整鏈走完
SSList_STREAM = (
    "ff0653534c697374020000000005041900210122002300240026ff270028042c5101e4442d18003601ff070000c0036411d00e0f0448656c769a99194141170d001800200029ff2f3500012c00000010001b0000000000000000000000000000000000000000000000000000000000010100000000000000000000000000003e003f00")
props, ok, err = m._fp_parse_props(
    bytes.fromhex(SSList_STREAM), "VBX:SSList")
tb = props.get(47)
check("sslist_stream_ok", ok, err)
check("sslist_tabblob_triple", isinstance(tb, tuple) and len(tb) == 3
      and tb[0] == "tabblob" and tb[1] == BLOBS["comma"]
      and tb[2]["entries"][0]["tab_pos"] == 16, tb)
check("sslist_no_variant", "VARIANT" not in props, props.keys())

# 異常 size：不硬吃、不退回固定 53
for name, stream in (
        ("size_too_small", b"\xff\x06SSList\x2f\x06\x00" + b"\x00" * 60),
        ("size_overrun", b"\xff\x06SSList\x2f\x00\x10" + b"\x00" * 60),
        ("size_trunc", b"\xff\x06SSList\x2f\x35")):
    _p, ok, err = m._fp_parse_props(stream, "VBX:SSList")
    check(f"tabblob_{name}_fail", not ok and "tabblob" in (err or ""),
          (ok, err))

# SSList prop64 i32 variant（T&C40 舊版 SS3D2，6 例）：主表
# unknown、variant 整鏈走完才採並明標，真名未解不命名
stream = (b"\xff\x06SSList" + bytes([64]) + (3).to_bytes(4, "little")
          + b"\xff\x0d" + b"\x00" * 26)
props, ok, err = m._fp_parse_props(stream, "VBX:SSList")
check("sslist_prop64_variant", ok and props.get(64) == 3
      and props.get("VARIANT") == {"64": "i32"}, (ok, err, props))
props0, ok0, err0 = m._fp_parse_props_once(stream, "VBX:SSList")
check("sslist_prop64_main_unknown", not ok0
      and "prop 64" in (err0 or ""), (ok0, err0))

# tabblob 匯出行：TabScale/TabCharacter/TabPos(i)/TabType(i)/raw
stats = m._ExpStats()
ctl = {"appearance": {"props": {47: ("tabblob", BLOBS["comma"],
                                     m._decode_tabblob(
                                         bytes.fromhex(
                                             BLOBS["comma"])))}},
       "geometry": None, "caption": None, "pictures": [],
       "array_index": None, "menu": None}
lines = m._exp_prop_lines(1, "VBX:SSList", ctl, None, stats, False)
joined = "\n".join(lines)
check("export_tabscale", "TabScale = 1" in joined
      and "Avg. Char." in joined, joined)
check("export_tabcharacter", "TabCharacter = 44" in joined, joined)
check("export_tabpos_type", "TabPos(0) = 16" in joined
      and "TabPos(1) = 27" in joined
      and "TabType(0) = 1" in joined
      and "TabType(1) = 1" in joined and "Hard" in joined, joined)
check("export_tabblob_raw", "(TabSettings) raw" in joined
      and BLOBS["comma"] in joined, joined)
check("export_tabblob_stats",
      stats.resolved_by_kind.get("tabsettings_decoded") == 1
      and stats.exported_named >= 1 and stats.resolved_props >= 1,
      stats.as_dict())
check("export_indent_zero_omitted", "Indent =" not in joined, joined)

# --- embedded oplen 表 ---
check("embedded_counts",
      {v: len(m._EMBEDDED_OPLEN_MAP[v]) for v in (1, 2, 3)}
      == {1: 1263, 2: 946, 3: 993},
      {v: len(m._EMBEDDED_OPLEN_MAP[v]) for v in (1, 2, 3)})
check("embedded_seg_len", m._EMBEDDED_OPLEN_SEG_LEN
      == {1: 19339, 2: 31112, 3: 35428})
for ver in (1, 2, 3):
    h = m._EmbeddedOplenHandler(ver)
    check(f"embedded_handler_vb{ver}",
          h.embedded and h.seg is None and h.code == b""
          and h.seg_len == m._EMBEDDED_OPLEN_SEG_LEN[ver])
    # 表內 token：特殊形優先，其餘與表值一致
    bad = []
    for tok, ol in m._EMBEDDED_OPLEN_MAP[ver].items():
        got = h.operand_len(tok)
        if ver == 1 and tok in m.INLINE_TOKENS:
            exp = m.INLINE_TOKENS[tok]
        elif ver == 1 and tok in m.OPLEN_OVERRIDE:
            exp = m.OPLEN_OVERRIDE[tok]
        elif ver in (2, 3) and tok == h.string_token:
            exp = "string"
        elif (ver, tok) in ((2, 0x1F53), (3, 0x1F6D)):
            exp = "jumptable"
        elif ver == 2 and tok in m.VB2_OVERRIDE:
            exp = m.VB2_OVERRIDE[tok]
        elif ver == 3 and tok in m.VB3_OVERRIDE:
            exp = m.VB3_OVERRIDE[tok]
        else:
            exp = ol
        if got != exp:
            bad.append((tok, ol, got, exp))
    check(f"embedded_operand_len_vb{ver}", not bad, bad[:5])
    unknown = next(t for t in range(0x10000)
                   if t not in m._EMBEDDED_OPLEN_MAP[ver]
                   and t not in (getattr(m, "INLINE_TOKENS", {})
                                 if ver == 1 else {})
                   and t not in (getattr(m, "OPLEN_OVERRIDE", {})
                                 if ver == 1 else {})
                   and t != getattr(h, "string_token", None))
    got = h.operand_len(unknown)
    check(f"embedded_unknown_vb{ver}",
          got is None if ver == 1 else got == -1,
          (hex(unknown), got))

# 缺 runtime -> embedded；配錯/不可解析 -> 不使用、不退回內建表
for ver in (1, 2, 3):
    h, info, warn = m._load_runtime("/nonexistent/runtime.dll", ver)
    check(f"load_missing_vb{ver}", h is not None and h.embedded
          and info.get("embedded") and info.get("path") is None
          and info.get("embedded_tokens")
          == len(m._EMBEDDED_OPLEN_MAP[ver])
          and "內建 operand" in (warn or "")
          and "desync" in (warn or ""), (info, warn))
with tempfile.NamedTemporaryFile(suffix=".dll", delete=False) as f:
    f.write(b"not an NE file")
    bad_path = f.name
try:
    h, info, warn = m._load_runtime(bad_path, 2)
    check("load_unparseable_no_embedded", h is None
          and "無法解析" in (warn or ""), (info, warn))
finally:
    os.unlink(bad_path)

SAMPLES = {
    1: ("work_v3/orig/rodent.exe", "work_v3/orig/vbrun100.dll"),
    2: ("work_v6/samples/vb2/hangem/HANGEM.EXE",
        "work_v6/runtime/VBRUN200.DLL"),
    3: ("work_v6/samples/vb3/bogle/BOGLE.EXE",
        "work_v6/runtime/VBRUN300.DLL"),
}
KEYS = ("procs", "tokens", "known", "desyncs", "pseudo_statements",
        "pseudo_restored", "pseudo_partial", "forms",
        "control_records", "events_total")
for ver, (exe_rel, rt_rel) in SAMPLES.items():
    exe = os.path.join(DECODER_ROOT, exe_rel)
    rt = os.path.join(DECODER_ROOT, rt_rel)
    if not (os.path.isfile(exe) and os.path.isfile(rt)):
        skip(f"analyze_vb{ver}", "真樣本/runtime 不存在")
        continue
    with_rt = m.analyze(exe, rt)
    without = m.analyze(exe, "/nonexistent/runtime.dll")
    tw, to = with_rt.get("totals") or {}, without.get("totals") or {}
    check(f"analyze_vb{ver}_embedded_equal",
          all(tw.get(k) == to.get(k) for k in KEYS)
          and to.get("desyncs") == 0 and to.get("tokens", 0) > 0,
          ({k: tw.get(k) for k in KEYS},
           {k: to.get(k) for k in KEYS}))
    check(f"analyze_vb{ver}_embedded_marked",
          (without.get("runtime") or {}).get("embedded") is True
          and "內建 operand" in (without.get("runtime_warning") or ""),
          (without.get("runtime"), without.get("runtime_warning")))

# 配錯版 runtime：VB2 指定 vbrun100 -> 不使用、不退回 embedded
vb1_rt = os.path.join(DECODER_ROOT, SAMPLES[1][1])
if os.path.isfile(vb1_rt):
    h, info, warn = m._load_runtime(vb1_rt, 2)
    check("load_mismatch_no_embedded", h is None
          and info.get("matched") is False
          and not info.get("embedded")
          and "配對不符" in (warn or ""), (info, warn))
else:
    skip("load_mismatch", "vbrun100.dll 不存在")

# vb6_tool 降級訊息：缺 runtime 明標 embedded、方法可還原、
# runtime_found=False（不冒充找到 runtime）
if os.path.isfile(os.path.abspath(TOOL)):
    v = load(os.path.abspath(TOOL), "vb6_tool_r35a")
    exe = os.path.join(DECODER_ROOT, SAMPLES[2][0])
    if os.path.isfile(exe):
        a = v.analyze_vb6(exe, vb16_runtime="/nonexistent/vbrun200.dll")
        check("tool_vb2_nort_degraded_embedded",
              "內建 operand" in (a.vb16_degraded or "")
              and "vbrun200.dll" in (a.vb16_degraded or "")
              and "未支援" not in (a.vb16_degraded or ""),
              a.vb16_degraded)
        check("tool_vb2_nort_methods",
              sum(len(o.method_names) for o in a.objects) == 28,
              sum(len(o.method_names) for o in a.objects))
        check("tool_vb2_nort_runtime_found_false",
              (a.vb16_runtime or {}).get("runtime_found") is False,
              a.vb16_runtime)
    else:
        skip("tool_vb2_nort", "HANGEM.EXE 不存在")
else:
    skip("tool", "vb6_tool.py 不存在")

print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} PASS（SKIP {len(SKIP)}）")
if __name__ == "__main__":
    sys.exit(1 if FAIL else 0)

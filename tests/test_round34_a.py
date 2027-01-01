#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三十四輪 A 線測試：v41 同步 + VB1 parse_error 逐類修復。

真樣本屬性串流（靜態擷取，只讀不執行）整鏈走完驗證；
對象預設整合版 ../work/vb16_decoder.py（第三十四輪整合
收尾時由 A 線副本移入 tests/ 並改預設路徑；VB16_DECODER
環境變數可指定其他副本）。執行：python3 test_round34_a.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEC = os.environ.get("VB16_DECODER") or os.path.join(
    HERE, "..", "work", "vb16_decoder.py")
_spec = importlib.util.spec_from_file_location("vb16_r34a", DEC)
m = importlib.util.module_from_spec(_spec)
sys.modules["vb16_r34a"] = m
_spec.loader.exec_module(m)

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    if not cond:
        print("FAIL", name, detail)


# 修前 parse_error 的真串流（樣本/類別/hex），修後須整鏈走完
STREAMS = [
    ("BONDS", "VBX:SSList", "ff0653534c697374020000000005041900210122002300240026ff270028042c5101e4442d18003601ff070000c0036411d00e0f0448656c769a99194141170d001800200029ff2f3500012c00000010001b0000000000000000000000000000000000000000000000000000000000010100000000000000000000000000003e003f00"),
    ("BONDS", "VBX:SSCombo", "ff075353436f6d626f020000000018ff1d001eff1f00226203a040231c002c0132ff36003b1a00ff06600080018c0a98010e0448656c760000404111160d001c0025350001090000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000003808003a00"),
    ("ORBITAL", "VBX:SSPanel", "ff07535350616e656cff03c0c0c0000478007800df02df020a0b0d02000f00160000000017020018030019021a011bff1c001e001f0000ff00210022ff230024072503"),
    ("BONDS", "VBX:SSMenu", "ff0653534d656e75ff02fc12e01008042001040448656c76cdcc2c41910a000000000b010c000d010f00100111031200130214001701"),
    ("WORDS", "VBX:StatusBar", "ff09537461747573426172ff02c0c0c000032d00ad16b40f77010a0a537461747573426172311200"),
    ("DW8000", "VBX:InstHScroll", "ff0b496e7374485363726f6c6cff010000025406a401130bff000d01000f0500100000110700120100130100"),
    ("ARCHIVER", "VBX:InstHScroll", "ff0b496e7374485363726f6c6cff024803f0005712ff000c010d00000f140010000011ff00120100130000"),
    ("SANITY", "VBX:MhAlarm", "ff074d68416c61726dff02880e6009e001e0010906000a010bff0cd0070df4010e2d000f0210200012e8030000"),
    ("AREACODE", "VBX:sivbLB", "ff06736976624c42ff023a02220b80162c010b05000d0016001701180119001a00"),
    ("ARCHIVER", "Frame", "03ff000e46696c65732053656c6563746564030080800004ffff000005780060188f0767020b0c12ff00"),
    ("TIMEBILL", "Frame", "03ff000b506167652048656164657205000000008322ff001216001606686561646572"),
    ("CodeBreaker", "VBX:CommDlg", "ff07436f6d6d446c67ff0196007800e001e00103ff"),
    ("MissileMaster", "VBX:SpinButton", "ff0a5370696e427574746f6eff02890d3b01d2002c0109110010ffffff00146400"),
    ("ACCIS", "VBX:MultipleSel", "ff0b4d756c7469706c6553656cff0300ffff000578007800f708170713070019ff"),
    ("BARS3", "VBX:MhFormScroll", "ff0c4d68466f726d5363726f6c6cff01960f0609b004ee0207030800000900000a64000b05000c19000d00000e00000f6400100500110a0012983a0000131c3e00001401"),
    ("WFORMAT", "VBX:MhThreed", "ff084d685468726565642002250028ffff02f0001806df029f061200ff0000158080800016ffffff0017c0c0c0001800ff00001904001a05001b07001c05001e6400210023c0c0c0002440404000270000"),
    ("SSBATLS", "VBX:MDIChild", "ff084d44494368696c64ff0392042409d50c6306070a4e616d6520456e74727908000d000000000e010f0010001100"),
    ("BONDS", "VBX:SSDir", "ff05535344697204011d001eff1fff20002100235301a0442414002601ff06e8082805bc0798071601001c002aff2b002c02"),
    ("WINLOAN", "ComboBox", "071f02ff04e808b40f6f092c010a010b121c00"),
    ("WORDS", "TextBox", "0217ff1802ff04d8098f07ce13f10e1201001f1400"),
    ("ROUTE1", "FileListBox", "12ff04e100a60eeb0567020b0d000d06522a2e494e4912ff"),
]
for sample, cls, hx in STREAMS:
    props, ok, err = m._fp_parse_props(bytes.fromhex(hx), cls)
    check(f"stream_{sample}_{cls}", ok, err)

# 語意錨點：值須合理，不只是走完
props, ok, err = m._fp_parse_props(
    bytes.fromhex(STREAMS[4][2]), "VBX:StatusBar")
check("statusbar_caption_str", props.get(10) == "StatusBar1",
      props.get(10))
props, ok, err = m._fp_parse_props(
    bytes.fromhex(STREAMS[0][2]), "VBX:SSList")
check("sslist_tabblob", props.get(47, (None,))[0] == "tabblob"
      and props.get(62) == "" and props.get(63) == 0, props)
check("sslist_font", props.get(15, (None,))[0] == "Helv")
props, ok, err = m._fp_parse_props(
    bytes.fromhex(STREAMS[2][2]), "VBX:SSPanel")
check("sspanel_mouse_pointer", props.get(10) == 11, props.get(10))

# 型別表關鍵斷言（MODEL 證實）
T = m._FP_PROP_TYPES
for cls, pid, typ in [
        ("VBX:SSList", 2, "pic"), ("VBX:SSCombo", 2, "pic"),
        ("VBX:SSPanel", 10, "u8"), ("VBX:SSMenu", 4, "font"),
        ("VBX:StatusBar", 10, "str"), ("VBX:SSDir", 43, "str"),
        ("VBX:SSFile", 21, "pic"), ("VBX:SSFile", 58, "str"),
        ("VBX:SpinButton", 9, "u16"), ("VBX:CommDlg", 1, "geom8"),
        ("VBX:MhThreed", 40, "bool"), ("VBX:MDIChild", 17, "bool"),
        ("Frame", 11, "u8"), ("Frame", 22, "str"),
        ("ComboBox", 10, "u8"), ("TextBox", 31, "u16"),
        ("FileListBox", 18, "bool"), ("PictureBox", 44, "u16")]:
    check(f"type_{cls}_{pid}", T.get((cls, pid)) == typ,
          T.get((cls, pid)))

# PictureBox44 合成尾段（CodeBreaker 真串流尾：44 u16=0 後接
# 45 TabStop u8=0）
props, ok, err = m._fp_parse_props(
    bytes.fromhex("002c00002d00"), "PictureBox")
check("picturebox44_tail", ok and props.get(44) == 0
      and props.get(45) == 0, (ok, err, props))

# v41 同步標記：檔頭出處與核心 v41 註解存在
src = open(DEC, encoding="utf-8").read()
check("v41_header", "解碼器專案 v41" in src[:2000])
check("v41_core", "第四十一輪" in src)

print(f"{len(PASS)} PASS / {len(FAIL)} FAIL")
# 整合收尾：discover import 時不 exit（script-style 由
# 全量 runner 以腳本重跑計數，同 test_round34_b/d）
if __name__ == "__main__":
    sys.exit(1 if FAIL else 0)

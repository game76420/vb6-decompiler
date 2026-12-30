#!/usr/bin/env python3
# 第二十三輪 D 線：PhotoDemon OOM 效能修復測試。
# 全部合成物件/資料，不執行任何樣本；驗證修復與原邏輯等價
# （calibrate 計分、去重、bounded find）且快取有界/共享。
# 整合前以 VB6_TOOL=reports/round23_d_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py（複製到 tests/ 後 ROOT 推導成立，
# 在 round23_d_work 內執行時請設 VB6_TOOL）。
import importlib.util
import os
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location("vb6_tool_r23d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r23d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def make_obj(name, methods, hint="Class", base_va=0x401000):
    return M.VBObject(
        index=0, name=name, method_count=len(methods),
        method_names=list(methods), object_info_va=0,
        object_type_hint=hint,
        proc_code_vas=[base_va + 0x40 * i for i in range(len(methods))],
        file_offset=0)


def make_pe(data=b"\x55\x8b\xec\x5d\xc3" * 4096):
    sec = M.Section(name=".text", virtual_address=0x1000,
                    virtual_size=len(data), raw_ptr=0,
                    raw_size=len(data))
    return M.PEInfo(data=data, image_base=0x400000, entry_rva=0x1000,
                    sections=[sec], imports=[])


def calibrate_reference(obj, observed):
    """修前 calibrate 邏輯（建 8 張表逐表計分）作等價基準。"""
    from collections import Counter
    counts = Counter(observed)
    best_first, best_map, best_score = 0x1C, {}, -1
    for first in range(0x10, 0x30, 4):
        sm = M.build_vtable_slot_map(obj, first_slot=first)
        score = 0
        for s, cnt in counts.items():
            name = sm.get(s, "")
            if not name:
                continue
            if name.startswith(("Private_", "Helper_", "Class_")):
                score += 0
            elif name.startswith("Set "):
                score += 1 * cnt
            else:
                score += 3 * cnt
        if score > best_score:
            best_score, best_first, best_map = score, first, sm
    return best_first, best_map


class TestCalibrateEquivalence(unittest.TestCase):
    def test_random_equivalence(self):
        rng = random.Random(23)
        pool = ["Init", "Draw", "Private_3", "Helper_X", "Class_Initialize",
                "Caption_2", "Value_2", "Private_2", "Form_Load_2",
                "(hidden)", "", "mnuFile_Click_2", "Proc_9", "A_2",
                "AB_2", "Set_2", "x_2", "LongMethodName", "Count"]
        for trial in range(300):
            methods = [rng.choice(pool) for _ in range(rng.randrange(0, 40))]
            obj = make_obj(f"C{trial}", methods)
            obs = [rng.choice([0x10, 0x14, 0x1C, 0x20, 0x24, 0x40, 0x44,
                               0x80, 0x13, 0x00, 0x200])
                   for _ in range(rng.randrange(0, 30))]
            self.assertEqual(M.calibrate_vtable_first_slot(obj, obs),
                             calibrate_reference(obj, obs),
                             f"trial={trial} methods={methods} obs={obs}")

    def test_no_unbounded_cache_attr(self):
        obj = make_obj("CBig", [f"Method{i}" for i in range(50)])
        for i in range(2000):
            M.calibrate_vtable_first_slot(obj, [0x1C + 4 * (i % 40), 0x40])
        self.assertFalse(hasattr(obj, "_calibrate_r8_cache"))

    def test_slot_name_transform(self):
        self.assertEqual(M._vtable_slot_name("Caption_2"), "Set Caption")
        self.assertEqual(M._vtable_slot_name("Private_2"), "Private_2")
        self.assertEqual(M._vtable_slot_name("Form_Load_2"), "Form_Load_2")
        self.assertEqual(M._vtable_slot_name("Init"), "Init")
        self.assertEqual(M._vtable_slot_name("A_2"), "Set A")  # len>2 且大寫（原邏輯）


class TestBoundedCaches(unittest.TestCase):
    def test_xrefs_cache_bounded(self):
        pe = make_pe()
        for i in range(9000):
            M.collect_method_string_xrefs(pe, 0x401000 + i * 0x10, 0x40)
        self.assertLessEqual(len(pe._xrefs_cache), 8001)

    def test_resolve_string_cache_bounded(self):
        pe = make_pe(data=b"\x00" * 0x10000)
        for i in range(21000):
            M.resolve_string_va(pe, 0x401000 + i * 4)
        self.assertLessEqual(len(pe._resolve_string_va_cache), 20001)

    def test_capstone_cache_bounded(self):
        pe = make_pe()
        for i in range(2000):
            M.disassemble_native_capstone(pe, 0x401000 + i * 8, 0x20)
        self.assertLessEqual(len(pe._capstone_cache), 1501)


class TestAttachFontsBoundedFind(unittest.TestCase):
    def test_name_beyond_limit_not_matched(self):
        # 控制項名只出現在 0x80000 之後：原行為不配對（i>0x80000
        # 即 break），修後 bounded find 結果相同且不全檔掃描
        data = bytearray(b"\x00" * 0x90000)
        data[0x81000:0x81009] = b"cmdBeyond"
        pe = make_pe(data=bytes(data))
        form = M.VBForm(name="frmT", controls=[
            M.VBControl(name="cmdBeyond", class_name="CommandButton")])
        M.attach_fonts_from_stream(pe, form)  # 不應例外
        self.assertFalse(getattr(form.controls[0], "font_name", ""))


class TestBasSourceDedupe(unittest.TestCase):
    def test_duplicates_once_order_kept(self):
        obj = make_obj("modMath", ["Add"], hint="Module")
        src = M.generate_bas_source(
            obj, [], [], {"Add": ["    Add = 1"]},
            extra_declares=["Declare A", "Declare B", "Declare A"],
            extra_public_vars=["Public X As Long", "Public X As Long"],
            extra_consts=["Public Const C = 1", "Public Const C = 1"])
        self.assertEqual(src.count("Declare A"), 1)
        self.assertEqual(src.count("Public X As Long"), 1)
        self.assertEqual(src.count("Public Const C = 1"), 1)
        self.assertLess(src.index("Declare A"), src.index("Declare B"))


class TestSharedCaches(unittest.TestCase):
    def _project(self, n_obj=12, n_meth=8):
        pe = make_pe()
        objs = []
        for i in range(n_obj):
            hint = "Module" if i % 4 == 3 else "Class"
            objs.append(make_obj(
                f"Obj{i}", [f"M{i}_{j}" for j in range(n_meth)],
                hint=hint, base_va=0x401000 + i * 0x1000))
        return pe, objs

    def test_shared_va_and_arity_and_class_slots(self):
        pe, objs = self._project()
        for o in objs:
            M.native_method_bodies_from_object(
                pe, o, max_bytes=0x300, all_objects=objs)
        # 共享快取存在且僅少量鍵（非每物件一份）
        self.assertLessEqual(len(pe._r23_va_base_cache), 2)
        self.assertEqual(len(pe._r23_arity_names_cache), 1)
        # 物件上不再保留全類別 slot 表
        for o in objs:
            self.assertFalse(hasattr(o, "_class_slots_cache"))

    def test_rename_bumps_version_and_rebuilds(self):
        # 方法體 PUSH imm32 指向 "ComputeHash(" 字串（真 xref 路徑）
        import struct as _st
        data = bytearray(b"\x55\x8b\xec\x5d\xc3" * 8192)
        str_off = 0x6000
        data[str_off:str_off + 13] = b"ComputeHash(\x00"
        push_off = 0x4000
        data[push_off] = 0x68
        _st.pack_into("<I", data, push_off + 1,
                      0x400000 + 0x1000 + str_off)
        pe = make_pe(data=bytes(data))
        objs = []
        for i in range(4):
            hint = "Module" if i == 3 else "Class"
            objs.append(make_obj(f"Obj{i}", [f"M{i}_{j}" for j in range(4)],
                                 hint=hint, base_va=0x401000 + i * 0x1000))
        mod = objs[3]
        mod.method_names[0] = "Proc_0"
        mod.proc_code_vas[0] = 0x400000 + 0x1000 + push_off
        M.native_method_bodies_from_object(
            pe, objs[0], max_bytes=0x300, all_objects=objs)
        v0 = getattr(pe, "_r23_rename_version", 0)
        out = M.rename_procs_from_strings(pe, mod, {"Proc_0": ["    x = 1"]})
        self.assertIn("ComputeHash", out)
        self.assertEqual(getattr(pe, "_r23_rename_version", 0), v0 + 1)
        # 改名後再跑：va 基礎表應含新名（與逐物件重建一致）
        M.native_method_bodies_from_object(
            pe, objs[0], max_bytes=0x300, all_objects=objs)
        bases = list(pe._r23_va_base_cache.values())
        self.assertTrue(any("ComputeHash" in b.values() for b in bases))

    def test_arity_own_only_name_not_zero_filled(self):
        # 自身獨有方法名不得被跨物件填 0（原掃描跳過自身）：
        # 以共享表內容間接驗證——count 表中該名擁有者數為 1
        pe, objs = self._project(n_obj=4, n_meth=4)
        M.native_method_bodies_from_object(
            pe, objs[0], max_bytes=0x300, all_objects=objs)
        entry = next(iter(pe._r23_arity_names_cache.values()))
        self.assertEqual(entry[1]["M0_0"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)

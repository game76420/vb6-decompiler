#!/usr/bin/env python3
# 第二十一輪 D 線：競品功能差距子集。
# unpacker 第一期（殼偵測分級、UPX NRV2B 靜態解壓、overlay/
# section 重建）、obfuscator 偵測與還原輔助、.NET metadata
# 基礎解析。全部自產合成 PE/.NET 測試檔，不執行樣本；
# UPX 串流 fixture 為自產合成 PE 經 UPX 4.2.2 加殼後擷取
# （原文 HelloWorld 重複，逐位元組對照）。
# 整合前以 VB6_TOOL=reports/round21_d_work/vb6_tool.py 執行；
# 整合後預設測 work/vb6_tool.py。
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "work" / "vb6_tool.py"
    if (ROOT / "work" / "vb6_tool.py").exists()
    else ROOT / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r21d", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r21d"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


def make_pe(sections, entry_rva=0x1000, dirs=None, overlay=b"",
            is64=False, image_base=0x400000):
    """合成 PE：sections=[(name, vsize, va, content, chars)]。"""
    opt_size = 0xF0 if is64 else 0xE0
    hdr_size = 0x200
    dos = bytearray(hdr_size)
    dos[:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x80)
    pe = 0x80
    dos[pe:pe + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", dos, pe + 4,
                     0x8664 if is64 else 0x14C, len(sections),
                     0, 0, 0, opt_size, 0x0102)
    opt = pe + 24
    struct.pack_into("<H", dos, opt, 0x20B if is64 else 0x10B)
    struct.pack_into("<I", dos, opt + 16, entry_rva)
    if is64:
        struct.pack_into("<Q", dos, opt + 24, image_base)
        dd = opt + 112
        struct.pack_into("<I", dos, opt + 108, 16)
    else:
        struct.pack_into("<I", dos, opt + 28, image_base)
        dd = opt + 96
        struct.pack_into("<I", dos, opt + 92, 16)
    struct.pack_into("<II", dos, opt + 32, 0x1000, 0x200)
    struct.pack_into("<I", dos, opt + 60, hdr_size)
    for idx, (rva, size) in (dirs or {}).items():
        struct.pack_into("<II", dos, dd + idx * 8, rva, size)
    body = bytearray()
    sec = opt + opt_size
    max_va = 0
    for i, (name, vsize, va, content, chars) in enumerate(sections):
        raw_ptr = hdr_size + len(body) if content else 0
        o = sec + i * 40
        dos[o:o + 8] = name.encode()[:8].ljust(8, b"\0")
        struct.pack_into("<IIIIIIHHI", dos, o + 8, vsize, va,
                         len(content), raw_ptr, 0, 0, 0, 0, chars)
        body.extend(content)
        body.extend(b"\0" * ((-len(body)) % 0x200))
        max_va = max(max_va, va + ((vsize + 0xFFF) & ~0xFFF))
    struct.pack_into("<I", dos, opt + 56, max_va)
    return bytes(dos) + bytes(body) + overlay


def make_dotnet(obfuscated=False, with_us=True):
    """合成 .NET PE32：CLR header + metadata（#~/#Strings/#US/
    #GUID/#Blob），Module/TypeRef/TypeDef/Field/MethodDef/
    Assembly 表。名稱與計數已知，供逐項對照。"""
    strings = bytearray(b"\0")
    offsets = {}

    def sidx(s):
        if s not in offsets:
            offsets[s] = len(strings)
            strings.extend(s.encode() + b"\0")
        return offsets[s]

    if obfuscated:
        type_names = [("a", ""), ("b", ""), ("c", ""), ("d", "")]
        method_names = ["a", "b", "c", "d", "e", "f"] * 5
    else:
        type_names = [("<Module>", ""), ("Program", "MyApp"),
                      ("Calculator", "MyApp")]
        method_names = ["Main", "Add", "Subtract"]
    # 先登記所有字串
    for s in ["Synthetic.dll", "mscorlib", "System", "Object",
              "value", "Synthetic"]:
        sidx(s)
    for n, ns in type_names:
        sidx(n)
        if ns:
            sidx(ns)
    for n in method_names:
        sidx(n)
    # 表格列（索引皆 2 bytes：heap 小、列數少）
    rows = {}
    rows[0] = [struct.pack("<HHHHH", 0, sidx("Synthetic.dll"),
                           1, 0, 0)]                       # Module
    rows[1] = [struct.pack("<HHH", 6, sidx("Object"),
                           sidx("System"))]                # TypeRef
    rows[2] = []
    for i, (n, ns) in enumerate(type_names):
        rows[2].append(struct.pack(
            "<IHHHHH", 0, sidx(n), sidx(ns) if ns else 0,
            5 if i else 0, 1, 1))                          # TypeDef
    rows[4] = [struct.pack("<HHH", 6, sidx("value"), 1)]   # Field
    # MethodDef 本體放在 metadata 之後，RVA 後填
    method_rva_placeholder = 0x2000
    rows[6] = []
    for n in method_names:
        rows[6].append(struct.pack(
            "<IHHHHH", method_rva_placeholder, 0, 0x96,
            sidx(n), 1, 1))                                # MethodDef
    rows[32] = [struct.pack("<IHHHHIHHH", 0x8004, 1, 0, 0, 0, 0,
                            0, sidx("Synthetic"), 0)]      # Assembly
    valid = 0
    for tid in rows:
        valid |= 1 << tid
    tables = bytearray()
    tables.extend(struct.pack("<IBBBBQQ", 0, 2, 0, 0, 0, valid, 0))
    for tid in sorted(rows):
        tables.extend(struct.pack("<I", len(rows[tid])))
    for tid in sorted(rows):
        for r in rows[tid]:
            tables.extend(r)
    us = bytearray(b"\0")
    if with_us:
        for text in ["Hello .NET", "合成字串"]:
            raw = text.encode("utf-16-le") + b"\x01"
            us.append(len(raw))
            us.extend(raw)
    guid = b"\0" * 16
    blob = b"\0\x04\x20\x01\x08"
    streams_data = [("#~", bytes(tables)), ("#Strings", bytes(strings)),
                    ("#US", bytes(us)), ("#GUID", guid),
                    ("#Blob", blob)]
    version = b"v4.0.30319\0"
    meta = bytearray()
    meta.extend(b"BSJB")
    meta.extend(struct.pack("<HHI", 1, 1, 0))
    meta.extend(struct.pack("<I", len(version)))
    meta.extend(version)
    meta.extend(b"\0" * ((-len(meta)) % 4))
    meta.extend(struct.pack("<HH", 0, len(streams_data)))
    header_len = len(meta) + sum(
        8 + ((len(n) + 1 + 3) & ~3) for n, _ in streams_data)
    cur = header_len
    stream_headers = bytearray()
    body = bytearray()
    for name, blob_data in streams_data:
        stream_headers.extend(struct.pack("<II", cur, len(blob_data)))
        nb = name.encode() + b"\0"
        stream_headers.extend(nb + b"\0" * ((-len(nb)) % 4))
        body.extend(blob_data)
        body.extend(b"\0" * ((-len(body)) % 4))
        cur = header_len + len(body)
    meta.extend(stream_headers)
    meta.extend(body)
    # CLR header 72B + metadata + IL 本體（tiny: ret）
    il = bytes([0x02, 0x2A])  # tiny size1, ret
    section_content = bytearray()
    clr_rva = 0x1000
    meta_rva = clr_rva + 72
    il_rva = 0x2000
    # 修正 MethodDef RVA 已是 il_rva
    clr = bytearray(72)
    struct.pack_into("<IHH", clr, 0, 72, 2, 5)
    struct.pack_into("<II", clr, 8, meta_rva, len(meta))
    struct.pack_into("<II", clr, 16, 1, 0x06000001)  # ILOnly, entry
    section_content.extend(clr)
    section_content.extend(meta)
    section_content.extend(b"\0" * ((-len(section_content)) % 0x200))
    # .text 含 CLR+metadata（va 0x1000），IL 放第二區段 va 0x2000
    return make_pe(
        [(".text", 0x1000, 0x1000, bytes(section_content), 0x60000020),
         (".il", 0x1000, il_rva, il.ljust(0x200, b"\0"), 0x60000020)],
        dirs={14: (clr_rva, 72)})


# 自產合成 PE（31 c0 c3 + HelloWorld*3000）經 UPX 4.2.2
# --best 加殼擷取之 NRV2B 串流（c_len=154, u_len=33060）
UPX_STREAM_HEX = (
    "aa2afbff31c0c348656c6c6f576f726c64094655958c25a3aa4aaa9251"
    "555455c9a832aaaa642a19555555958caaa3aa4a469251552555c9a8aa"
    "802064548caa2abb0000de1e04855045034c010136647fc213e0000301"
    "0b012810036c3b1b0b00400b02020411f6cd1e16070090170003730f00"
    "d81010f72e74656cd960df787408769076b70000407b3b200260008004"
    "0100000000000020ff")


class TestPackerDetect(unittest.TestCase):
    def test_upx_sections_and_string_high_confidence(self):
        data = make_pe(
            [("UPX0", 0x5000, 0x1000, b"", 0xE0000080),
             ("UPX1", 0x1000, 0x6000, b"UPX!" + b"\0" * 0x1FC,
              0xE0000040)],
            entry_rva=0x6100)
        r = M.detect_packers(data)
        self.assertTrue(r["is_pe"])
        self.assertEqual(r["verdict"], "偵測到 UPX")
        self.assertEqual(r["confidence"], "高")
        kinds = [i["kind"] for i in r["indicators"]]
        self.assertIn("zero_raw", kinds)

    def test_nspack_themida_vmprotect_detection_only(self):
        for sec_name, packer in [(".nsp0", "NSPack"),
                                 (".themida", "Themida/WinLicense"),
                                 (".vmp0", "VMProtect")]:
            data = make_pe([(sec_name, 0x1000, 0x1000,
                             b"\x90" * 0x200, 0xE0000040)])
            r = M.detect_packers(data)
            self.assertEqual(r["signatures"][0]["packer"], packer)
            self.assertIn("detection-only", r["unpack_support"])

    def test_clean_pe_no_signature(self):
        data = make_pe([(".text", 0x1000, 0x1000,
                         b"\x31\xc0\xc3" + b"\0" * 0x1FD, 0x60000020)])
        r = M.detect_packers(data)
        self.assertEqual(r["signatures"], [])
        self.assertIn("未偵測到", r["verdict"])

    def test_high_entropy_unknown_packer_low_confidence(self):
        import random
        rng = random.Random(42)
        blob = bytes(rng.randrange(256) for _ in range(0x2000))
        data = make_pe([(".text", 0x2000, 0x1000, blob, 0xE0000040)])
        r = M.detect_packers(data)
        self.assertEqual(r["confidence"], "低")
        self.assertIn("疑似加殼", r["verdict"])

    def test_overlay_extract_and_indicator(self):
        data = make_pe([(".text", 0x1000, 0x1000,
                         b"\x90" * 0x200, 0x60000020)],
                       overlay=b"OVERLAY-DATA-123")
        self.assertEqual(M.extract_overlay(data), b"OVERLAY-DATA-123")
        r = M.detect_packers(data)
        self.assertEqual(r["overlay"]["size"], 16)

    def test_non_pe(self):
        r = M.detect_packers(b"not a pe file at all")
        self.assertFalse(r["is_pe"])


class TestUpxUnpack(unittest.TestCase):
    def test_nrv2b_stream_fixture_byte_exact(self):
        stream = bytes.fromhex(UPX_STREAM_HEX)
        out = M.upx_nrv2b_decompress(stream, 33060)
        self.assertEqual(len(out), 33060)
        text = b"\x31\xc0\xc3" + b"HelloWorld" * 3000
        self.assertEqual(out[:len(text)], text)

    def test_unfilter_e8e9(self):
        # 原文 disp=e9 ea eb ec（LE 0xecebeae9）@offset5，
        # filter 形式 disp=bswap(orig+5)
        orig = bytearray(b"\x90" * 4 + b"\xe8" +
                         struct.pack("<I", 0xECEBEAE9) + b"\x90" * 8)
        filtered = bytearray(orig)
        val = (0xECEBEAE9 + 5) & 0xFFFFFFFF
        struct.pack_into("<I", filtered, 5,
                         struct.unpack(">I", struct.pack("<I", val))[0])
        self.assertEqual(M.upx_unfilter_e8e9(bytes(filtered)),
                         bytes(orig))

    def test_parse_upx_header_and_unpack(self):
        stream = bytes.fromhex(UPX_STREAM_HEX)
        hdr = bytearray(32)
        hdr[:4] = b"UPX!"
        hdr[4:8] = bytes([13, 9, 2, 10])
        struct.pack_into("<III", hdr, 16, 33060, len(stream), 30720)
        content = bytes(hdr) + stream
        content = content.ljust(0x400, b"\0")
        data = make_pe(
            [("UPX0", 0x9000, 0x1000, b"", 0xE0000080),
             ("UPX1", 0x1000, 0xA000, content, 0xE0000040)],
            entry_rva=0xA100)
        parsed = M.parse_upx_header(data)
        self.assertEqual(parsed["method_name"], "NRV2B")
        self.assertEqual(parsed["u_len"], 33060)
        un = M.unpack_upx_static(data)
        self.assertTrue(un["ok"], un.get("error"))
        self.assertTrue(un["image"].startswith(
            b"\x31\xc0\xc3HelloWorld"))

    def test_upx_lzma_bad_stream_honest_error(self):
        hdr = bytearray(32)
        hdr[:4] = b"UPX!"
        hdr[4:8] = bytes([13, 9, 14, 8])
        struct.pack_into("<III", hdr, 16, 1000, 16, 2000)
        data = make_pe([("UPX1", 0x1000, 0x1000,
                         bytes(hdr) + b"\0" * 0x1E0, 0xE0000040)])
        un = M.unpack_upx_static(data)
        self.assertFalse(un["ok"])
        self.assertIn("LZMA", un["error"])

    def test_nrv2b_truncated_raises(self):
        with self.assertRaises(ValueError):
            M.upx_nrv2b_decompress(b"\xff\xff", 1000)


class TestRebuildPe(unittest.TestCase):
    def test_section_rebuild_preserves_content(self):
        data = make_pe(
            [(".text", 0x1800, 0x1000, b"A" * 0x200, 0x60000020),
             (".data", 0x1000, 0x3000, b"B" * 0x200, 0xC0000040)],
            overlay=b"TAIL")
        rb = M.rebuild_pe_sections(data)
        hdr = M.parse_pe_header_raw(rb["data"])
        secs = {s["name"]: s for s in hdr["sections"]}
        self.assertGreaterEqual(secs[".text"]["raw_size"], 0x1800)
        off = secs[".text"]["raw_ptr"]
        self.assertEqual(rb["data"][off:off + 0x200], b"A" * 0x200)
        self.assertEqual(rb["data"][off + 0x200:off + 0x1800],
                         b"\0" * 0x1600)
        self.assertTrue(rb["data"].endswith(b"TAIL"))
        self.assertEqual(M.extract_overlay(rb["data"]), b"TAIL")


class TestDotNet(unittest.TestCase):
    def test_metadata_parse_names_counts(self):
        dn = M.parse_dotnet_metadata(make_dotnet())
        self.assertTrue(dn["is_dotnet"], dn.get("error"))
        self.assertEqual(dn["metadata_version"], "v4.0.30319")
        self.assertEqual(dn["table_counts"]["TypeDef"], 3)
        self.assertEqual(dn["table_counts"]["MethodDef"], 3)
        self.assertEqual(dn["table_counts"]["Assembly"], 1)
        names = [t["name"] for t in dn["typedefs"]]
        self.assertEqual(names, ["<Module>", "Program", "Calculator"])
        self.assertEqual(dn["typedefs"][1]["namespace"], "MyApp")
        self.assertEqual([m["name"] for m in dn["methods"]],
                         ["Main", "Add", "Subtract"])
        self.assertEqual(dn["assembly"][0]["name"], "Synthetic")
        self.assertEqual(dn["user_strings"],
                         ["Hello .NET", "合成字串"])
        self.assertIn("#~", dn["streams"])
        self.assertIn("IL 反組譯見", dn["note"])  # 第二十三輪 IL 已實作

    def test_non_dotnet_pe(self):
        data = make_pe([(".text", 0x1000, 0x1000,
                         b"\x90" * 0x200, 0x60000020)])
        dn = M.parse_dotnet_metadata(data)
        self.assertFalse(dn["is_dotnet"])

    def test_pe32plus_header_parse(self):
        data = make_pe([(".text", 0x1000, 0x1000,
                         b"\x90" * 0x200, 0x60000020)], is64=True)
        hdr = M.parse_pe_header_raw(data)
        self.assertTrue(hdr["is64"])
        self.assertEqual(hdr["image_base"], 0x400000)


class TestObfuscation(unittest.TestCase):
    def test_obfuscated_dotnet_high_and_rename(self):
        data = make_dotnet(obfuscated=True, with_us=False)
        ob = M.detect_obfuscation(data)
        self.assertIn(ob["grade"], ("高", "中"))
        kinds = [i["kind"] for i in ob["indicators"]]
        self.assertIn("name_obfuscation", kinds)
        self.assertIn("string_encryption_suspect", kinds)
        self.assertTrue(ob["rename_suggestions"])
        self.assertIn("非原始名稱", ob["note"])

    def test_clean_dotnet_low(self):
        ob = M.detect_obfuscation(make_dotnet())
        self.assertEqual(ob["grade"], "未見明顯跡象")

    def test_known_obfuscator_signature(self):
        data = make_pe([(".text", 0x1000, 0x1000,
                         b"ConfuserEx" + b"\0" * 0x1F6, 0x60000020)])
        ob = M.detect_obfuscation(data)
        self.assertEqual(ob["grade"], "高")


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), *args],
            capture_output=True, text=True, timeout=120)

    def test_gap_scan_and_dotnet_json(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "synthetic.exe"
            sample.write_bytes(make_dotnet())
            r = self.run_cli(str(sample), "--gap-scan")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(".NET metadata", r.stdout)
            self.assertIn("Program", r.stdout)
            out_json = Path(td) / "dn.json"
            r = self.run_cli(str(sample), "--dotnet-json", str(out_json))
            self.assertEqual(r.returncode, 0, r.stderr)
            parsed = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertTrue(parsed["is_dotnet"])

    def test_unpack_out_lzma_honest_error(self):
        with tempfile.TemporaryDirectory() as td:
            hdr = bytearray(32)
            hdr[:4] = b"UPX!"
            hdr[4:8] = bytes([13, 9, 14, 8])
            struct.pack_into("<III", hdr, 16, 1000, 16, 2000)
            struct.pack_into("<II", hdr, 8, 0,
                             zlib.adler32(b"\0" * 16) & 0xFFFFFFFF)
            sample = Path(td) / "packed.exe"
            sample.write_bytes(make_pe(
                [("UPX1", 0x1000, 0x1000,
                  bytes(hdr) + b"\0" * 0x1E0, 0xE0000040)]))
            r = self.run_cli(str(sample), "--unpack-out",
                             str(Path(td) / "out.bin"))
            self.assertEqual(r.returncode, 1)
            self.assertIn("LZMA", r.stderr)


if __name__ == "__main__":
    unittest.main()

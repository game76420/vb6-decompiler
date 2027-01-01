#!/usr/bin/env python3
# 第二十九輪 C 線測試：API 結構標頭證據等級、泛型變體、對齊。
# 整合前：VB6_TOOL=reports/round29_c_work/vb6_tool.py 執行；
# 整合後預設對 work/vb6_tool.py。
import importlib.util
import os
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent if HERE.name == "round29_c_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round29_c_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round29_c_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r29c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r29c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class TestEvidenceLevels(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(M._API_STRUCTS), 123)
        self.assertEqual(
            sum(len(s["fields"]) for s in M._API_STRUCTS.values()),
            773)
        ev = Counter(s["evidence_level"]
                     for s in M._API_STRUCTS.values())
        self.assertEqual(ev, Counter({"A": 103, "B": 16, "C": 4}))

    def test_round28_unverified_24_now_graded(self):
        # 第28輪 24 個僅公開文件知識者：5 個本地標頭其實有
        # （WS 巨集/union 漏認）升 A、16 個 B、3 個 C
        for name in ["LARGE_INTEGER", "ULARGE_INTEGER", "FD_SET",
                     "TIMEVAL", "HOSTENT"]:
            self.assertEqual(
                M.api_struct(name)["evidence_level"], "A", name)
        for name in ["POINTAPI", "RECT", "SIZE", "SYSTEMTIME",
                     "GUID", "SECURITY_ATTRIBUTES",
                     "WIN32_FIND_DATAA", "VARIANT",
                     "SAFEARRAYBOUND", "SAFEARRAY",
                     "IP_ADDR_STRING", "IP_ADAPTER_INFO",
                     "MIB_IPADDRROW", "MIB_IPADDRTABLE",
                     "IP_OPTION_INFORMATION", "ICMP_ECHO_REPLY"]:
            self.assertEqual(
                M.api_struct(name)["evidence_level"], "B", name)
        for name in ["SOCKADDR", "IN_ADDR", "SOCKADDR_IN"]:
            self.assertEqual(
                M.api_struct(name)["evidence_level"], "C", name)
        for s in M._API_STRUCTS.values():
            self.assertTrue(s["evidence"], s["name"])

    def test_shqueryrbinfo_alignment_root_cause(self):
        s = M.api_struct("SHQUERYRBINFO")
        self.assertEqual(s["size"], 20)
        self.assertEqual(s["c_size"], 20)
        self.assertIn("pack 4", s["note"])
        # 全庫 VB/C 大小一致（無已知差異殘留）
        for name, st in M._API_STRUCTS.items():
            self.assertEqual(st["size"], st["c_size"], name)


class TestVariantStructs(unittest.TestCase):
    def test_new_struct_sizes(self):
        for name, size in [
                ("SID_AND_ATTRIBUTES", 8), ("TOKEN_USER", 8),
                ("TOKEN_GROUPS", 12), ("TOKEN_OWNER", 4),
                ("TOKEN_SOURCE", 16), ("TOKEN_STATISTICS", 56),
                ("TOKEN_GROUPS_AND_PRIVILEGES", 44),
                ("TOKEN_CONTROL", 40),
                ("SECURITY_DESCRIPTOR", 20),
                ("SECURITY_DESCRIPTOR_RELATIVE", 20),
                ("PRINTER_INFO_1A", 16), ("PRINTER_INFO_2A", 84),
                ("PRINTER_INFO_4A", 12), ("PRINTER_INFO_5A", 20),
                ("NONCLIENTMETRICSA", 344), ("LINGER", 4),
                ("VS_FIXEDFILEINFO", 52),
                ("TOKEN_AUDIT_POLICY", 27)]:
            self.assertEqual(M.api_struct(name)["size"], size, name)

    def test_type_block_deps(self):
        block = M.api_struct_type_block("TOKEN_USER")
        self.assertLess(
            block.index("Public Type SID_AND_ATTRIBUTES"),
            block.index("Public Type TOKEN_USER"))


class TestGenericVariants(unittest.TestCase):
    def test_any_classification(self):
        any_params = [(p["name"], prm["name"])
                      for p in M._API_PROTOTYPES.values()
                      for prm in p["params"]
                      if prm["type"] == "Any"]
        self.assertEqual(len(any_params), 443)  # R35 C 擴充+整合補分類
        mapped = sum(1 for a, p in any_params
                     if M.api_param_struct(a, p))
        generic = [f"{a}.{p}" for a, p in any_params
                   if M.api_param_generic_info(a, p)]
        self.assertEqual(mapped, 289)  # R35
        self.assertEqual(len(generic), 154)  # R35
        self.assertEqual(mapped + len(generic), 443)
        kinds = Counter(
            M.api_param_generic_info(a, p)["kind"]
            for a, p in any_params
            if M.api_param_generic_info(a, p))
        self.assertEqual(kinds, Counter(
            {"緩衝": 51, "陣列": 15, "泛型": 21, "不透明": 67}))  # R35

    def test_wnet_now_struct_array(self):
        hit = M.api_param_struct("WNetEnumResourceA", "lpBuffer")
        self.assertEqual(hit, {"struct": "NETRESOURCEA",
                               "array": True})
        self.assertIsNone(M.api_param_generic_info(
            "WNetEnumResourceA", "lpBuffer"))

    def test_variant_tables(self):
        v = M.api_param_variants("EnumPrintersA", "pPrinterEnum")
        self.assertEqual([x["type"] for x in v],
                         ["PRINTER_INFO_1A[]", "PRINTER_INFO_2A[]",
                          "PRINTER_INFO_4A[]", "PRINTER_INFO_5A[]"])
        v = M.api_param_variants("GetTokenInformation",
                                 "TokenInformation")
        self.assertEqual(len(v), 26)
        by_sel = {x["selector"]: x["type"] for x in v}
        self.assertEqual(by_sel["TokenUser=1"], "TOKEN_USER")
        self.assertEqual(by_sel["TokenStatistics=10"],
                         "TOKEN_STATISTICS")
        self.assertEqual(by_sel["TokenType=8"], "Long")
        info = M.api_param_generic_info("GetTokenInformation",
                                        "TokenInformation")
        self.assertEqual(info["kind"], "泛型")
        self.assertIn("未收錄", info["variant_note"])
        # 變體型別指向的結構都存在
        for key, vs in M._API_PARAM_VARIANTS.items():
            for _sel, typ in vs:
                base = typ.split("（")[0].rstrip("[]")
                if base.isupper() and "_" in base:
                    self.assertIn(base, M._API_STRUCTS,
                                  f"{key} {base}")
        # 本質泛型無變體表
        self.assertEqual(
            M.api_param_variants("ReadFile", "lpBuffer"), [])
        self.assertEqual(M.api_param_variants("NoSuchApi", "x"),
                         [])


class TestFormatAndCli(unittest.TestCase):
    def test_format_shows_evidence_and_variants(self):
        txt = M.format_api_struct("GUID")
        self.assertIn("證據等級: B", txt)
        txt = M.format_api_prototype("EnumPrintersA")
        self.assertIn("變體: pPrinterEnum", txt)
        self.assertIn("Level=2->PRINTER_INFO_2A[]", txt)
        txt = M.format_api_prototype("GetTokenInformation")
        self.assertIn("等共 26 項", txt)

    def test_cli(self):
        out = subprocess.run(
            [sys.executable, str(TOOL), "--api-struct", "RECT"],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("證據等級: B", out.stdout)
        out = subprocess.run(
            [sys.executable, str(TOOL), "--api-struct-list"],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("API 結構庫共 123 個", out.stdout)
        self.assertIn("證據 A", out.stdout)


if __name__ == "__main__":
    unittest.main()

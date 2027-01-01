#!/usr/bin/env python3
# 第二十八輪 C 線測試：API 結構欄位與回呼簽章補齊。
# 整合前：VB6_TOOL=reports/round28_c_work/vb6_tool.py 執行；
# 整合後放 tests/，預設對 work/vb6_tool.py（開發副本不存在時）
# 或以 VB6_TOOL=work/vb6_tool.py 指定。
import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent if HERE.name == "round28_c_work" \
    else HERE.parent
TOOL = Path(os.environ.get("VB6_TOOL") or (
    ROOT / "reports" / "round28_c_work" / "vb6_tool.py"
    if (ROOT / "reports" / "round28_c_work"
        / "vb6_tool.py").exists()
    else ROOT / "work" / "vb6_tool.py"))


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vb6_tool_r28c", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vb6_tool_r28c"] = mod
    spec.loader.exec_module(mod)
    return mod


M = load_tool()


class TestApiStructs(unittest.TestCase):
    def test_struct_library_counts(self):
        self.assertEqual(len(M._API_PROTOTYPES), 1224)  # R35 C 擴充
        self.assertEqual(len(M._API_STRUCTS), 123)
        self.assertEqual(
            sum(len(s["fields"]) for s in M._API_STRUCTS.values()),
            773)
        self.assertEqual(len(M.api_struct_names()), 123)

    def test_known_sizes(self):
        for name, size in [
                ("RECT", 16), ("POINTAPI", 8), ("MSG", 28),
                ("STARTUPINFOA", 68), ("OPENFILENAMEA", 88),
                ("WIN32_FIND_DATAA", 320), ("DEVMODEA", 156),
                ("NOTIFYICONDATAA", 508), ("WSADATA", 400),
                ("IP_ADAPTER_INFO", 640), ("JOYCAPSA", 404),
                ("TEXTMETRICA", 56), ("GUID", 16),
                ("MEMORYSTATUSEX", 64), ("TIME_ZONE_INFORMATION",
                                           172)]:
            self.assertEqual(M.api_struct(name)["size"], size, name)
        # 第29輪更正：C 端 pack 4 總長 20，與 VB UDT 一致（差異清零）
        self.assertEqual(M.api_struct("SHQUERYRBINFO")["size"], 20)
        self.assertIn("對齊", M.api_struct("SHQUERYRBINFO")["note"])

    def test_struct_lookup_case_insensitive_and_missing(self):
        self.assertEqual(M.api_struct("rect")["name"], "RECT")
        self.assertIsNone(M.api_struct("NO_SUCH_STRUCT"))
        self.assertIsNone(M.api_struct(""))

    def test_type_block_with_deps(self):
        block = M.api_struct_type_block("MSG")
        # 相依 POINTAPI 先行、去重
        self.assertLess(block.index("Public Type POINTAPI"),
                        block.index("Public Type MSG"))
        self.assertEqual(block.count("Public Type POINTAPI"), 1)
        self.assertIn("    pt As POINTAPI", block)
        self.assertIn("End Type", block)
        # 固定長度字串與陣列欄位
        block = M.api_struct_type_block("WIN32_FIND_DATAA")
        self.assertIn("cFileName As String * 260", block)
        self.assertIn("ftCreationTime As FILETIME", block)
        block = M.api_struct_type_block("GUID")
        self.assertIn("Data4(0 To 7) As Byte", block)
        # 回呼欄位註解
        block = M.api_struct_type_block("WNDCLASSA")
        self.assertIn("lpfnWndProc As Long  ' 回呼: WNDPROC", block)
        self.assertIsNone(M.api_struct_type_block("NOPE"))
        # 不含相依時只輸出本體
        block = M.api_struct_type_block("MSG", include_deps=False)
        self.assertNotIn("Public Type POINTAPI", block)

    def test_any_params_all_classified(self):
        any_params = [(p["name"], prm["name"])
                      for p in M._API_PROTOTYPES.values()
                      for prm in p["params"]
                      if prm["type"] == "Any"]
        self.assertEqual(len(any_params), 443)  # R35 C 擴充+整合補分類
        mapped = generic = 0
        for api, param in any_params:
            s = M.api_param_struct(api, param)
            g = M.api_param_generic(api, param)
            self.assertTrue(bool(s) != bool(g), f"{api}.{param}")
            mapped += bool(s)
            generic += bool(g)
        self.assertEqual((mapped, generic), (289, 154))  # R35 整合補分類 9/6

    def test_param_struct_mapping_samples(self):
        self.assertEqual(
            M.api_param_struct("CreateProcessA", "lpStartupInfo"),
            {"struct": "STARTUPINFOA", "array": False})
        self.assertEqual(
            M.api_param_struct("Polygon", "lpPoints"),
            {"struct": "POINTAPI", "array": True})
        # 非 As Any 型別的結構參數（打包/指標）
        self.assertEqual(
            M.api_param_struct("AlphaBlend", "blendFunction")
            ["struct"], "BLENDFUNCTION")
        self.assertEqual(
            M.api_param_struct("SafeArrayDestroy", "psa")["struct"],
            "SAFEARRAY")
        self.assertIsNone(
            M.api_param_struct("ReadFile", "lpBuffer"))
        self.assertIn("緩衝",
                      M.api_param_generic("ReadFile", "lpBuffer"))
        self.assertIsNone(M.api_param_struct("NoSuchApi", "x"))
        self.assertEqual(M.api_return_struct("gethostbyname"),
                         "HOSTENT")
        self.assertIsNone(M.api_return_struct("GetTickCount"))

    def test_mapping_tables_consistent(self):
        for key, val in M._API_PARAM_STRUCT.items():
            api, param = key.rsplit(".", 1)
            self.assertIn(api, M._API_PROTOTYPES, key)
            self.assertIn(param, [q["name"] for q in
                                  M._API_PROTOTYPES[api]["params"]],
                          key)
            self.assertIn(val.rstrip("[]"), M._API_STRUCTS, key)
        for key, val in M._API_FIELD_CALLBACK.items():
            sname, field = key.rsplit(".", 1)
            self.assertIn(field, [f["name"] for f in
                                  M._API_STRUCTS[sname]["fields"]],
                          key)
            self.assertIn(val, M._API_CALLBACKS, key)


class TestApiCallbacks(unittest.TestCase):
    def test_callback_library(self):
        self.assertEqual(len(M._API_CALLBACKS), 17)
        signed = [c for c in M._API_CALLBACKS.values()
                  if c["vb_signature"]]
        self.assertEqual(len(signed), 16)
        # COM 介面型無 VB 函式簽章，明標
        self.assertEqual(
            M.api_callback("IBindStatusCallback")["vb_signature"],
            "")
        self.assertIn("COM 介面",
                      M.api_callback("IBindStatusCallback")["note"])

    def test_callback_signatures(self):
        wnd = M.api_callback("wndproc")
        self.assertEqual(wnd["name"], "WNDPROC")
        self.assertTrue(wnd["vb_signature"].startswith("Function("))
        self.assertIn("ByVal lParam As Long) As Long",
                      wnd["vb_signature"])
        self.assertTrue(M.api_callback("TIMERPROC")
                        ["vb_signature"].startswith("Sub("))
        self.assertIsNone(M.api_callback("NOPE"))
        # 每支簽章參數皆 ByVal（stdcall 回呼慣例）
        for c in M._API_CALLBACKS.values():
            if c["vb_signature"]:
                params = c["vb_signature"].split("(", 1)[1] \
                    .rsplit(")", 1)[0]
                for part in params.split(", "):
                    self.assertTrue(part.startswith("ByVal "),
                                    c["name"])

    def test_param_callback_mapping(self):
        self.assertEqual(
            M.api_param_callback("EnumWindows", "lpEnumFunc"),
            "WNDENUMPROC")
        self.assertEqual(
            M.api_param_callback("SetWindowsHookExA", "lpfn"),
            "HOOKPROC")
        self.assertEqual(
            M.api_param_callback("CreateThread", "lpStartAddress"),
            "LPTHREAD_START_ROUTINE")
        self.assertEqual(
            M.api_param_callback("URLDownloadToFileA", "lpfnCB"),
            "IBindStatusCallback")
        # hwndCallback 是視窗代碼、不是回呼，不誤標
        self.assertIsNone(
            M.api_param_callback("mciSendStringA", "hwndCallback"))
        self.assertEqual(len(M._API_PARAM_CALLBACK), 11)
        self.assertEqual(len(M._API_FIELD_CALLBACK), 10)
        for key, val in M._API_PARAM_CALLBACK.items():
            api, param = key.rsplit(".", 1)
            self.assertIn(param, [q["name"] for q in
                                  M._API_PROTOTYPES[api]["params"]],
                          key)
            self.assertIn(val, M._API_CALLBACKS, key)


class TestFormatAndCli(unittest.TestCase):
    def test_format_api_prototype_appends_struct_lines(self):
        txt = M.format_api_prototype("CreateProcessA")
        self.assertIn("結構: lpStartupInfo -> STARTUPINFOA", txt)
        txt = M.format_api_prototype("EnumWindows")
        self.assertIn("回呼: lpEnumFunc -> WNDENUMPROC", txt)
        txt = M.format_api_prototype("ReadFile")
        self.assertIn("結構: lpOverlapped -> OVERLAPPED", txt)
        self.assertIn("泛型參數: lpBuffer", txt)
        txt = M.format_api_prototype("gethostbyname")
        self.assertIn("回傳結構: HOSTENT", txt)
        # 無結構/回呼的 API 不多加行
        txt = M.format_api_prototype("GetTickCount")
        self.assertNotIn("結構:", txt)

    def test_format_struct_and_callback(self):
        txt = M.format_api_struct("RECT")
        self.assertIn("RECT（windef.h，4 欄位，16 位元組）", txt)
        self.assertIn("使用參數:", txt)
        self.assertIn("Public Type RECT", txt)
        self.assertIsNone(M.format_api_struct("NOPE"))
        txt = M.format_api_callback("WNDPROC")
        self.assertIn("VB 簽章: Public Function(", txt)
        self.assertIn("WNDCLASSA.lpfnWndProc", txt)
        txt = M.format_api_callback("IBindStatusCallback")
        self.assertIn("COM 介面", txt)
        self.assertIsNone(M.format_api_callback("NOPE"))

    def test_cli(self):
        def run(*args):
            return subprocess.run(
                [sys.executable, str(TOOL), *args],
                capture_output=True, text=True, timeout=120)
        r = run("--api-struct", "RECT")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Public Type RECT", r.stdout)
        r = run("--api-struct", "NO_SUCH")
        self.assertEqual(r.returncode, 1)
        r = run("--api-struct-list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("API 結構庫共 123 個", r.stdout)
        r = run("--api-callback", "HOOKPROC")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("HOOKPROC", r.stdout)
        r = run("--api-callback-list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("回呼型別庫共 17 個", r.stdout)
        r = run("--help")
        self.assertIn("--api-struct", r.stdout)
        self.assertIn("--api-callback", r.stdout)


if __name__ == "__main__":
    unittest.main()

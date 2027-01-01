# VB6 反編譯器第三十四輪 C 線診斷：矩陣 10 項「部分」補深

日期：2027-01-01。基線 `work/vb6_tool.py` 100,210 行
（SHA-256 `ed770f01…347`，未改 work 本體）；副本
`reports/round34_c_work/vb6_tool.py` 101,220 行
（SHA-256 `7e0b1fd8…0f3`，淨 +1,010 行）。產出：
`reports/round34_c.patch`（1,280 行，已驗證可套用到
基線副本、套用後雜湊與副本一致，路徑
`a/vb6_tool.py`／`b/vb6_tool.py`）、本 diag、測試
`tests/test_round34_c.py`（10 項全過）、量化
`reports/round34_c_work/quantify_r34c.py`。
樣本只靜態分析、絕不執行（自有模擬器 stub 除外）；
競品欄為廠商公開宣稱、付費版未實測，不宣稱超越。

## 結論

10 項逐項補深，**無一項誠實升「已有」**：每項皆有
實質補深與量化，但原卡點（完整 ISA、真編譯、真樣本、
Style/Template serializer 等）未除，不以子集完成灌分
升格。若整合，矩陣維持**已有 12／部分 10／未做 0**
（22 項口徑不變）。本輪實質修正含三處舊版解碼錯誤
更正（ADCX/ADOX 前綴互換、WRSS/WRUSS 誤判
ADCX/ADOX、CLDEMOTE 編碼誤置 0F38 永不觸發，見 #3）。

## 逐項（補了什麼／量化／判定／卡點）

| # | 項目 | 補了什麼 | 量化證據 | 判定 |
|---|---|---|---|---|
| 3 | Native 反組譯 | CET（rdssp/incssp/clrssbsy/setssbsy/wrss/wruss，含 mod=00 暫存器編碼）、FSGSBASE 四支、ptwrite/umonitor、WAITPKG（tpause/umwait）、cldemote（0F1C /0）、SSE prefetch 群組四支、RAO-INT（aadd/aand/aor/axor）、hreset、0F01 系統群組（pconfig/wrmsrns/rdmsrlist/wrmsrlist/pbndkb/monitorx/mwaitx/rdpru）解碼；**更正舊版錯誤**：adcx=66／adox=F3（舊版互換且運算元誤縮 16 位元）、wruss/wrss 同編碼 mem 形（舊版誤判 adcx/adox）、cldemote 誤置 0F38（舊版永不觸發、正確為 0F1C /0） | 公開編碼 corpus 35 條：基線正確 0/35、sim_supported 0/35 → 本輪正確 35/35、sim_supported 35/35 | **部分**：完整 ISA（AVX-512 全集/AMX/APX/SHA512/SM3/SM4 VEX 形）仍子集 |
| 4 | Native 部分反編譯 | jump-table 新增兩形：x64 qword 表（jmp [reg*8+table]，8B 表項）、PIC 相對表（lea base + movsxd idx,[base+idx*4] + add idx,base + jmp idx，表項 int32 相對 table_va）；連同既有三形共五形，entry_size 欄位 | 合成 fixture 兩新形各 1/1 偵測、表項 3/3 在影像、目標還原正確；真樣本未掃到實例（未宣稱） | **部分**：非完整模擬引擎、型別/結構推論啟發式 |
| 5 | .NET 反組譯/反編譯 | `dotnet_gap_audit()` 新增 goto 殘餘分類 goto_kinds（backward/forward/forward_next/unresolved，逐方法標籤位置判定） | Newtonsoft 結構化方法 4,185、goto 殘餘 1,211 分類：backward 1,178（97.3%，迴圈未結構化為主）、forward 33、unresolved 0（同分類邏輯量測；audit 本體含 exprtree 較慢，分類數字以結構化輸出同邏輯計） | **部分**：結構化 C# 殘餘 goto、async 語意推定，非 ILSpy 等級 |
| 6 | Universal unpacker | 偵測簽名再擴充：區段簽名 53→79（ASProtect .aspr01/02、PKLite、nPack、Perplex、PC Guard、Shrinker 等；>8 字元區段名永不匹配者已剔除）、字串簽名 22→38（ASProtect/PEBundle/EXECryptor/ZProtect/MoleBox 等）；`packer_detection_audit()` 自動分類更正（aPLib (AP32) 與矩陣 aPLib/AP32 對不上而誤判僅偵測）＋evidence_count | 合成 PE 三殼（.aspr01/.pklstb/.npack）偵測 3/3 且 auto=False；真樣本 40 支最小檔掃描無崩潰、無簽名命中；自動解包仍 9 類 | **部分**：WinUpack/Petite 1.2/PECompact 非 LZMA/NSPack 多 block 無真樣本不假解包，「universal」不成立 |
| 10 | API 原型 | 原型擴充 229 支（kernel32 檔案/IOCP/同步/SRW/條件變數/FLS/TLS/heap/console、user32 視窗/矩形/剪貼簿/raw input/touch/gesture 等，公開 Win32 簽名自寫） | 原型 884→1,113 支（無重複覆寫）、DLL 29（不變）；常見抽查仍 66/67（wsprintfA varargs 不假造） | **部分**：全 Win32 未覆蓋、真機編譯未驗 |
| 12 | 混淆器 | `vb_source_lint()` VB6 原始碼靜態 lint（單行 >1023、識別字 >255、同檔程序重名、Sub/Function-End 配對、Declare 缺 Lib、續行符號後非空白），納入 `obfuscation_compile_readiness()`（lint error>0 則 ready=False） | 合成壞源碼四類錯誤（duplicate/end_mismatch/declare_missing_lib/line_too_long）全檢出、乾淨源碼 error 0；混淆產出 lint error 0 | **部分**：本機無 VB6 編譯器，真編譯待 Windows 真機一鍵診斷回報，未回報不宣稱可編譯 |
| 16 | Tracing | CET/FSGSBASE/RAO-INT 真模擬：wrss/wruss 儲存、aadd/aand/aor/axor 記憶體 RMW、wrfsbase/wrgsbase 段基底記錄+rdfsbase/rdgsbase 讀回、rdssp/incssp SSP 累加；ptwrite/umonitor/tpause/umwait/clrssbsy/setssbsy/pconfig/monitorx/mwaitx/rdpru/hreset 等 no-op 明標 | 模擬器 stub 測試：wrss 寫入、aadd 10+5=15、axor、fs_base 寫讀回、rdssp=0 全過 | **部分**：shadow-stack 權限檢查未模擬、外部 stub 推定、非完整引擎 |
| 19 | 搜尋/xref/改名 | xref 每邊 occurrences 引用次數、自我遞迴邊（kind=self，舊版 dst==src 直接丟棄） | fontlist：邊 1→3（self 2）、occurrences 總計 4；progressbar：邊 3（self 2）、occurrences 3（真樣本靜態分析） | **部分**：xref 仍還原敘述文字引用推定（非 P-Code 呼叫指令證實） |
| 20 | WinForms/WPF 還原 | `parse_resx_text()` 依 type 宣告還原純量型別值（Int32/Int64/Boolean/Double/Single/Decimal/DateTime/TimeSpan/Guid，解析失敗 typed_error 明標）＋resheader 中繼資料 headers＋typed_count | 合成 resx：Int32 42/Boolean True/Double 1.5 型別值 3/3、resheader 還原；MahApps BAML 基線數字不變（本輪未動 BAML 路徑） | **部分**：Style/Template serializer 巢狀記錄未解碼、DoubleCollection 無真實例 |
| 21 | .NET x64 Native 反組譯 | 同 #3 解碼/模擬補齊（mode64 同路徑，corpus 以 mode64 解碼） | corpus 35/35（mode64） | **部分**：其他編譯器（MinGW/Rust/Go）x64 真樣本未測 |

## 測試與回歸

- `tests/test_round34_c.py` 10 項全過（解碼 corpus 35、
  ADCX 運算元大小、CET/RAO/FSGSBASE 模擬、jump-table
  兩新形、API 擴充、packer 新簽名、lint、resx 型別值、
  混淆就緒度 lint、gap 稽核）。
- 已知整合更新點：`tests/test_round31_e.py` 第 36/37 行
  斷言 `660f38f6c8`=adox、`f30f38f6c8`=adcx（前綴互換，
  整合時須對調）、第 63 行 `660f381c08`=cldemote（正確
  編碼 0f1c00）、第 91 行註解 adcx 編碼 `f30f38f6c1`
  實為 adox（整合時須更正為 660f38f6c1 或改名 adox
  並改旗標預期）。證據：公開 opcode map，本輪更正。
- 回歸：`test_round32_c.py` 13 項、`test_round24_b.py`
  24 項（VB6_TOOL=副本）全過；`test_round27_a.py`
  100 秒逾時未完成（CLI 子程序逐次載入工具，未宣稱
  通過，整合線全量執行）；patch 套用到基線副本後
  雜湊與副本一致（`7e0b1fd8…0f3`）。
- Windows 真機 GUI 未測。

## 未解 / 卡點彙總

- 付費版未實測，所有判定以競品公開宣稱範圍為準，
  不宣稱超越或追平；本輪 10 項皆有實質補深與量化
  但卡點未除（見上表），矩陣維持已有 12／部分 10／
  未做 0。
- 缺真樣本/真機：WinUpack/Petite 1.2 等殼、其他編譯器
  x64、含 Style/Template serializer 的 BAML、混淆與
  API Declare 真編譯（路徑已備：lint+就緒度/一鍵診斷）。
- CET shadow-stack 權限、ENQCMD 裝置成功路徑仍明標
  推定；AMX/APX/SHA512 等 VEX/EVEX 新形未解碼。

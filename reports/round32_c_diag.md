# VB6 反編譯器第三十二輪 C 線診斷：矩陣 11 項「部分」補深

日期：2026-12-31。基線 `round32_baseline/vb6_tool.py`
94,985 行（SHA-256 `75b0046d…f1a8`，與 `work/` 一致、
未改 work 本體）；副本 `reports/round32_c_work/vb6_tool.py`
95,882 行（SHA-256 `6fdc347c…dada`，淨 +897 行）。
產出：`reports/round32_c.patch`（1,055 行，已驗證可套用到基線副本、套用後雜湊與副本一致，路徑
`a/vb6_tool.py`／`b/vb6_tool.py`）、本 diag、測試
`tests/test_round32_c.py`（13 項全過）、量化
`reports/round32_c_work/quantify_r32c.py`。
樣本只靜態分析、絕不執行（自有模擬器 stub 除外）；
競品欄為廠商公開宣稱、付費版未實測，不宣稱超越。

## 結論

11 項逐項補深，**誠實升「已有」1 項（#11 Fast
scheme，大樣本加速量測證實）**，其餘 10 項維持
「部分」並明標卡點（理由逐項見下；不以子集完成
灌分升格）。若整合，矩陣由已有 11／部分 11／
未做 0 變為**已有 12／部分 10／未做 0**。
本輪實質修正含一處舊版解碼錯誤更正（ENQCMD 前綴
互換、MOVDIR64B opcode 誤判，見 #3）。

## 逐項（補了什麼／量化／判定／卡點）

| # | 項目 | 補了什麼 | 量化證據 | 判定 |
|---|---|---|---|---|
| 3 | Native 反組譯 | SHA 七支解碼改 sim_supported；**更正舊版錯誤**：enqcmd=F2／enqcmds=F3（舊版互換）、movdir64b=66 0F38 F8（舊版誤作 F9 且運算元序反） | 正確公開編碼 corpus 16 條：基線正確 13/16、sim_supported 5/16（enqcmd/enqcmds 互換、movdir64b 誤判 sse_0f38）→ 本輪正確 16/16、sim_supported 16/16 | **部分**：完整 ISA（AVX-512 全集/AMX/APX）仍子集 |
| 4 | Native 部分反編譯 | jump-table 新增 mov+jmp reg、lea+mov+jmp reg 兩形（含 add reg,base 還原偏移表項、base 未知明標推定），form 欄位標形 | 合成 fixture 三形各 1/1 偵測、表項 3/3 在影像；真樣本未掃到實例（未宣稱） | **部分**：非完整模擬引擎、型別/結構推論啟發式 |
| 5 | .NET 反組譯/反編譯 | `dotnet_gap_audit()` 同口徑量化 exprtree 工廠還原＋結構化 C# goto 殘餘率/methods_with_goto | Newtonsoft：工廠 72、unhandled 0、lambda partial 7/7；結構化方法 4,185、完全結構化 3,835、goto 殘餘 1,211（319 方法含 goto，0.289/方法）。MahApps 方法 3,847、goto 182（100 方法）；KeePass 方法 9,851、goto 1,317（717 方法） | **部分**：結構化 C# 殘餘 goto、async 語意推定，非 ILSpy 等級 |
| 6 | Universal unpacker | 偵測簽名擴充（.svkp/.rlpack/PELOCKnt/.y0da/.aspack2/.packed 泛稱明標）、`packer_detection_audit()` 逐殼自動/僅偵測分類 | 合成 PE .svkp 偵測 1/1 且 auto=False；真樣本語料掃描 285 檔、4 檔有簽名（MPRESS 2、UPX 2，皆已知殼樣本）、無崩潰；自動解包仍 9 類 | **部分**：WinUpack/Petite 1.2/PECompact 非 LZMA/NSPack 多 block 無真樣本不假解包，「universal」不成立 |
| 10 | API 原型 | 原型擴充 131 支（kernel32 程序記憶體/管線/郵槽、user32 MDI/插入符/剪貼簿、gdi32 路徑/區域/調色盤、winmm/wintrust/setupapi/cfgmgr32/dnsapi/secur32 新 DLL），公開 Win32 簽名自寫 | 原型 753→884 支、DLL 24→29；439 支常見候選清單覆蓋 302→433（98.6%）（剩餘為 CopyMemory 等巨集名與非匯出名，明標）；常見抽查仍 66/67（wsprintfA varargs 不假造） | **部分**：全 Win32 未覆蓋、結構 B/C 證據 20 支、真機編譯未驗 |
| 11 | Fast scheme | 量測改交替順序（降負載漂移偏差）、輸出位元組/行數品質比對、min 時間 | 交替量測 repeats=3：wbloggar（839 程序）normal 20.67s→fast 13.36s，**加速 1.55x**（min 20.35→13.05s，1.56x），檔數 111/111、位元組 5,201,688→5,817,863（+12.3%）、行數 148,075→162,217（+9.6%，跳過結構化之品質取捨量化）；小樣本 fontlist 1.02x、progressbar 1.11x（噪聲大） | **已有（升格）**：競品宣稱 Fast scheme 存在性＋大樣本加速已量測證實；品質取捨（跳過 6 類分析、輸出膨脹）明標，小樣本加速不穩定明標 |
| 12 | 混淆器 | `obfuscation_compile_readiness()` 彙整 verify（改名/字串/事件/語法差分）＋強度＋Declare 保留計數 | 合成專案 Declare 1/1 保留、就緒度彙整測試過 | **部分**：本機無 VB6 編譯器，真編譯待 Windows 真機一鍵診斷回報，未回報不宣稱可編譯 |
| 16 | Tracing | SHA 七支模擬（SHA256RNDS2 隱含 xmm0 W+K）、MOVDIRI/MOVDIR64B 直接儲存模擬（64B 對齊檢查、WC 效應明標）、ENQCMD(S) 無裝置 enqueue register 時 store 丟棄 ZF=1 retry＋其餘旗標清零（公開語意，不假裝成功） | SHA1/SHA256 全 block 模擬 vs hashlib：abc 摘要全等；msg1/msg2/nexte 公式對照；movdir/enqcmd/未對齊 fault 測試全過 | **部分**：外部 stub 推定、ENQCMD 裝置成功路徑/PASID/CPL 未模擬、非完整引擎 |
| 19 | 搜尋/xref/改名 | xref 證據分級 qualified/bare×call/ref＋首次行號＋分級計數；`rename_identifier_in_sources()` 跨檔改名＋新名碰撞拒絕 | fontlist/progressbar 各程序 2、邊 1（bare_call 1）；wbloggar 程序 839 全掃、邊僅 1（bare_ref）、ambiguous 4——大樣本文字引用邊稀疏（還原敘述骨架限制），誠實明標；合成跨檔改名 2 處、字串/註解未動、碰撞拒絕 | **部分**：xref 仍還原敘述文字引用推定（call 形狀較強但非 P-Code 呼叫指令證實） |
| 20 | WinForms/WPF 還原 | `parse_resx_text()` .resx 解析（字串/binary 分計、binary 只記長度）、`baml_serializer_support()` 已解碼 11／僅偵測 2 明列 | 合成 resx 2 條（字串 1/binary 1）；MahApps 真樣本 BAML 149 文件、PropertyCustom 解碼 5,391/5,391（與基線一致，無退步）；KeePass WinForms 53 表單/控件 1,387/屬性 8,033/事件 757 | **部分**：Style/Template serializer 巢狀記錄未解碼、DoubleCollection 無真實例（形式推定） |
| 21 | .NET x64 Native 反組譯 | 同 #3 解碼/模擬補齊（mode64 同路徑，corpus 以 mode64 解碼） | corpus 16/16（mode64） | **部分**：其他編譯器（MinGW/Rust/Go）x64 真樣本未測 |

## 測試與回歸

- `tests/test_round32_c.py` 13 項全過（解碼 corpus、
  SHA 全 block vs hashlib、MOVDIR/ENQCMD、jump-table
  三形、API 擴充、跨檔改名、resx/BAML 表/packer 稽核/
  混淆就緒度、gap 稽核）。
- 已知整合更新點：`tests/test_round31_e.py` 斷言
  sha1rnds4/sha256rnds2/sha1nexte/movdiri sim_supported
  =False 且 `f30f38f808` 為 enqcmd，整合時須更新為
  True 且 enqcmds（證據：公開 opcode map，本輪更正）。
- 回歸：`test_round24_b.py` 24 項、`test_round27_a.py`
  12 項（VB6_TOOL=副本）全過；patch 套用到基線副本
  後雜湊與副本一致（`6fdc347c…dada`）。全量測試未跑
  （整合線執行）。
- Windows 真機 GUI 未測。

## 未解 / 卡點彙總

- 付費版未實測，所有判定以競品公開宣稱範圍為準，
  不宣稱超越或追平；本輪僅 #11 升格（量測證實），
  其餘每項皆有實質補深與量化但卡點未除（見上表）。
- 缺真樣本/真機：WinUpack/Petite 1.2 等殼、其他編譯器
  x64、含 Style/Template serializer 的 BAML、混淆與
  API Declare 真編譯（路徑已備：就緒度彙整/一鍵診斷）。
- ENQCMD 成功路徑需真裝置 enqueue register，模擬只
  還原無裝置 retry 語意，明標推定。

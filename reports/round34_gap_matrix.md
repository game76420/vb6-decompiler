# VB6 反編譯器第三十四輪差距矩陣：VB1–VB6 覆蓋＋22 項競品矩陣

日期：2027-01-01。競品欄為 VB Decompiler 廠商公開宣稱
（付費版未實測，不宣稱超越）；我們欄為實測。基底
`round33_gap_matrix.md`。本輪四線：A vb16_decoder v41
同步＋VB1 parse_error 67→0；B VB4-16 未知 token
176 種→3 種；C 矩陣 10 項「部分」補深（無升格）；
D 新真樣本 16 支（GT 7 支）＋CRLF/.engine 偵測。
三套量化口徑分列不混算：GUI GT 口徑（VB4-32/5/6）、
解碼器敘述口徑（VB1/2/3，無 GT，非與原版原始碼
一致率）、VB4-16 口徑（無 GT）。

## VB1–VB6 逐版覆蓋矩陣

| 版本 | 偵測 | 表單/控件 designer | 程序/事件 | 偽 Basic | 反組譯檢視 | decompile 匯出 | 量化（分口徑） | 程度 |
|---|---|---|---|---|---|---|---|---|
| VB1 (VBRUN100) | 已有（NE 正式匯入） | 已有（vb16_decoder v41 轉換） | 已有（事件推定明標） | 已有（partial 明標） | 未支援明標 | .vbp/.frm/.frx/.bas | 解碼器口徑主11支 restored 79.33%（Strict-A 72.67%/可執行 91.60% 雙口徑）；全524支中 VB1 169支 81.14%、parse_error 67→**0**、desync 0 | 部分（缺 runtime 覆蓋低明標；程序名推定） |
| VB2 (VBRUN200) | 已有 | 已有 | 已有（程序名推定明標） | 已有 | 未支援明標 | .MAK+.FRM/.FRX/.BAS+.vbp骨架明標 | 主9支 99.88%；全524支中 VB2 175支 99.87%，desync 0 | 已有（缺 runtime 只切分表單/控件降級明標） |
| VB3 (VBRUN300) | 已有 | 已有 | 已有（程序名推定明標） | 已有 | 未支援明標 | .MAK+.FRM/.FRX/.BAS+.vbp骨架明標 | 主11支 100.00%；全524支中 VB3 180支 99.72%，desync 0 | 已有（缺 runtime 降級明標） |
| VB4-16 (VB40016) | 已有 | 已有（GUITable/designer） | 已有（1,135 支列舉、事件槽位推導 482/794） | 已有（stack 偽 Basic，結構化 If 1,422/For 232） | 已有（逐 token opcode 反組譯） | .vbp/.frm/.bas+pcode_listing+pseudo_basic+解碼器子目錄 | B 線6支 token 命名 82,460/82,463=99.996%（證實 99.778/推定 0.218）、未知 3 次/3 種、敘述嚴口徑 3,290/3,465=94.95%、desync 0 | 部分（真名/簽名28支未解、wrapper 未列舉、推定語意 180 次） |
| VB4-32 (VB40032) | 已有 | 已有 | 已有 | 部分 | 已有（命名856/860） | .vbp/.frm/.bas | GUI GT 口徑 99.04% raw/99.19% conservative（11支，見整合報告 gui-split） | 部分（程序歸屬/簽名無證據不假造） |
| VB5 (MSVBVM50) | 已有 | 已有 | 已有 | 部分 | 已有 | .vbp/.frm/.bas/.cls | GUI GT 99.23%/99.33%（19支） | 已有（Native 部分反編譯為啟發式） |
| VB6 (MSVBVM60) | 已有 | 已有 | 已有 | 部分 | 已有 | .vbp/.frm/.bas/.cls | GUI GT 96.53%/96.95%（228支）；新 GT 7 支 99.44% 分開報不混算 | 已有（Native/.NET 部分，見22項矩陣） |

註：VB4-32/5/6 GUI GT 數字為既有 258 支集合 gui-split
（整合版實跑見 round34_report_final.md）；新 7 支
（r34_*，含簡中/西文 Native）與既有集合分開報。

## 22 項競品矩陣（維持已有 12／部分 10／未做 0）

C 線 10 項「部分」逐項補深、無一升格（原卡點未除，
不以子集完成灌分）。補深與量化：

| # | 項目 | 判定 | 本輪補深／卡點 |
|---|---|---|---|
| 3 | Native 反組譯 | 部分 | CET/FSGSBASE/RAO-INT/WAITPKG 等解碼，公開編碼 corpus 0/35→35/35；更正 ADCX/ADOX 前綴互換、WRSS/WRUSS 誤判、CLDEMOTE 誤置三處舊錯誤；完整 ISA（AVX-512 全集/AMX/APX）仍子集 |
| 4 | Native 部分反編譯 | 部分 | jump-table 新增 x64 qword 表＋PIC 相對表（共五形），合成 fixture 2/2；真樣本未掃到實例、型別推論啟發式 |
| 5 | .NET 反組譯/反編譯 | 部分 | goto 殘餘分類（Newtonsoft 1,211：backward 97.3%/forward 33/unresolved 0）；非 ILSpy 等級 |
| 6 | Universal unpacker | 部分 | 區段簽名 53→79（整合後含 D 線 .engine 共 80）、字串簽名 22→38、audit 分類更正；自動解包仍 9 類，無真樣本不假解包 |
| 10 | API 原型 | 部分 | 884→1,113 支/29 DLL（整合版實測 1,113）；全 Win32 未覆蓋、真機編譯未驗 |
| 12 | 混淆器 | 部分 | vb_source_lint（>1023 行/識別字>255/重名/Sub-End 配對/Declare 缺 Lib）納入就緒度；真編譯待 Windows 真機 |
| 16 | Tracing | 部分 | CET/FSGSBASE/RAO-INT 真模擬（wrss 儲存、aadd RMW、fs_base 寫讀回、rdssp）；shadow-stack 權限未模擬 |
| 19 | 搜尋/xref/改名 | 部分 | xref occurrences 引用次數＋自我遞迴邊（舊版丟棄）；仍文字引用推定 |
| 20 | WinForms/WPF 還原 | 部分 | resx 型別值還原（Int32/Boolean/Double 等 9 型）＋resheader；Style/Template serializer 未解碼 |
| 21 | .NET x64 Native 反組譯 | 部分 | 同 #3（mode64 corpus 35/35）；其他編譯器 x64 真樣本未測 |

其餘 12 項「已有」本輪未改判定（#11 Fast scheme 為
第32輪升格）。付費版未實測，不宣稱超越或追平。

## 本輪變化（相對第33輪）

- A：vb16_decoder v40→v41 同步（38,540 行）；VB1
  parse_error 全524支 67→0（24 類 unknown prop 依
  VBX MODEL 型別表補齊，sivbLB/MhAlarm 推定明標、
  tabblob 語意未解 raw 保留）；restored 數字不變、
  零退步逐支對照。
- B：VB4-16 未知 token 176 種/1,998 次→3 種/3 次
  （0004/FF4A/0006 明標不猜）；命名 97.59%→99.996%、
  敘述嚴口徑 71.05%→94.95%；語意表 287→409、
  oplen 表 277→422；stack_residuals 607→690 上升
  明標（size model 未定案）。
- C：上表 10 項補深無升格；三處舊解碼錯誤更正。
- D：新真樣本 16 支（GT 7 支 5,696/32/0、den 5,728
  =99.44%，與既有 258 支分開報）；CRLF 換行損壞
  偵測（Mirage 三支，只偵測不假修復）；.engine+.adata
  未知殼提示（殼種未證實不指名）；繁中 P-Code 仍
  未取得（繁中 Native OCX 1、英文 P-Code OCX 1 替代）。
- 整合修復：source-safe 註解長片語順序（方法/為
  CJK 殘留，6 支全清）；D 線 .engine 簽名與 C 線
  同表擴充衝突手動併入。

## 未解（誠實明標）

- VB1 缺 runtime 覆蓋低、程序名/控件類別推定；
  VB2/3 缺 runtime token 層未還原；匯出 IDE 實開
  未測，不宣稱可直接編譯。tabblob 內部語意未解。
- VB4-16 未知 3 次/3 種、推定語意 180 次、方法/
  成員/變數真名、一般程序歸屬、簽名未解 28 支、
  wrapper 未列舉、assembly_mismatches 773、
  stack_residuals 690。
- 繁中 P-Code 樣本未取得；AD_netadmin 殼種未證實
  未解包；Mirage CRLF 損壞不可修復（需原始二進位）。
- 22 項矩陣卡點：完整 ISA、真編譯（混淆/API）、
  無真樣本殼種、Style/Template serializer、其他
  編譯器 x64；付費版未實測。
- Windows 真機 GUI 未測（Xvfb 截圖驗證）。

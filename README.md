# VB6 反編譯器（vb6-decompiler）

繁體中文的 VB5 / VB6 反編譯與 GUI 還原工具。單檔 Python 程式 `vb6_tool.py`（54,804 行），
解析 VB5/VB6 的 P-Code 與 Native 編譯產物，還原 `.vbp` / `.frm` / `.bas` / `.cls`，
並提供表單設計器預覽、專案樹、P-Code Tracing、Analytic 分析與 AI Helper。

> 本 repo 上架版本：**第二十輪（round20）**。

## 定位

- 目標：老 VB5/VB6 程式保存、研究與原始碼遺失時的還原輔助。
- 原則：所有還原以二進位靜態證據為準；推定明標、未解列未解，不宣稱 100%。
- 樣本 exe/dll/ocx 只做靜態分析，工具不會執行或載入目標程式；
  Tracing 是自有模擬器模擬 P-Code 指令，外部呼叫全 stub。

## 功能

- **PE / VB 結構解析**：VBHeader、ObjectTable、物件/表單/模組/類別、事件名→位址對應。
- **P-Code 反編譯**：opcode 反組譯＋高階敘述還原；VB5（MSVBVM50）與 VB6（MSVBVM60）皆支援。
- **Native 分析**：x86 反組譯、vtable/事件對應、Native IR/CFG。
- **GUI 還原**：屬性袋 TLV 解析、控件類別/幾何/Caption/字體/選單還原、
  設計器預覽（UC 子控件遞迴、OCX 內部外觀依 OleObjectBlob 真值繪製）、
  DataReport/DataEnvironment designer（`.dsr`+`.dsx`）。
- **專案樹 icon**：節點依類型（專案/表單/MDI/模組/類別/UserControl/PropertyPage/
  DataReport/Designer/資料夾等）顯示 icon。公開版**不含 VB6 原版 icon**（Microsoft 資產），
  缺檔時退回程式內重繪近似並明標、不冒充原版；有自己的 VB6.EXE 可用
  `tools/extract_vb6_icons.py` 靜態提取原版 icon 到 `assets/`（見 `assets/README.md`）。
- **字串引用**：LitStr 解析與 xref、字串查詢。
- **HEX 編輯**：只動副本、undo/redo、拒覆寫原檔。
- **匯出**：MAP、IDA IDC、HIEW NAMET、單檔匯出。
- **Analytic**：九分類統計分析。
- **AI Helper**：Ollama / OpenAI / mock 後端，解釋、改名、清理建議（真模型需自備端點）。
- **Tracing**：P-Code 程序模擬軌跡、跨程序遞迴、斷點/監看/軌跡匯出。
- **繁中 GUI**：tkinter 介面，設計器縮放、屬性/事件面板、窗格最小寬度防截斷。

## 量化（第二十輪，嚴格口徑，approx 不算 correct）

以真 VB5/VB6 樣本（P-Code/Native、多支附原始碼 ground-truth 對帳）量測，
四模式（before/measureonly/drawonly/full）防灌水對照見
[reports/round20_report_final.md](reports/round20_report_final.md)：

| 指標 | 結果 |
|---|---|
| GUI 預覽 correct%（全 89 支） | **95.76%**（82,504/86,153），fail **0** |
| GUI 預覽 correct%（全 79 支） | **95.06%**（66,029/69,460），fail **0** |
| 第二十輪新 13 支 | **98.75%**，fail 8 → **0** |
| OCX 內部外觀 correct | **84.1%**（243/289，第十六輪口徑） |
| 座標繪製誤差 | 四邊平均 **0.0004px** |
| 字體 AutoSize 誤差 | MAE **3.336px** |
| 事件名→位址正確率 | 三支校準樣本全 **100%** |
| 回歸 | 106 支 decompile 全 exit 0；520 項測試全過（skipped 5） |

剩餘 approx 主因是 pd\* owner-drawn 控件（外觀由程式碼繪製，靜態原理上限，拒絕灌分）、
字體 locale 推定與系統色主題相依。不宣稱 100%，不宣稱超越付費版工具（未實測）。
ceiling 逐實例轉正屬口徑落實、已明標；分母口徑變更未拍板、本輪未變更。

## 安裝與使用

需求：Python 3（標準庫即可；GUI 需 tkinter）。

```bash
git clone https://github.com/game76420/vb6-decompiler.git
cd vb6-decompiler
python3 vb6_tool.py --help
```

### CLI

```bash
# 純文字報告
python3 vb6_tool.py 目標.exe --dump

# 反編譯還原原始碼到資料夾（.vbp/.frm/.bas/.cls）
python3 vb6_tool.py 目標.exe --decompile out/

# 匯出報告與清單
python3 vb6_tool.py 目標.exe --export out/

# 字串引用 / Analytic / Tracing
python3 vb6_tool.py 目標.exe --strings-xref
python3 vb6_tool.py 目標.exe --analytic
python3 vb6_tool.py 目標.exe --trace 物件.方法

# 符號匯出
python3 vb6_tool.py 目標.exe --export-map out.map
python3 vb6_tool.py 目標.exe --export-ida out.idc
```

### GUI

```bash
python3 vb6_tool.py 目標.exe --gui
```

### 關於 msvbvm50.dll / msvbvm60.dll 與原版 icon

本 repo **不附** Microsoft 的 `msvbvm50.dll` / `msvbvm60.dll`，也**不附 VB6 原版 icon**。
若要做 P-Code 分派表 / opcode 尺寸校正，請自備合法取得的 dll 放到 `vb6_tool.py` 同一資料夾；
工具只靜態讀取、不載入執行。缺檔時自動降級為內建 opcode 表，核心解析與反編譯仍可運作。
原版 icon 請用 `tools/extract_vb6_icons.py` 從你自己的 VB6.EXE 靜態提取（見 `assets/README.md`），
提取出的 png 已列入 `.gitignore`、請勿再散布。

## 給 AI 的使用說明

如果你是 AI agent，被使用者丟了一個 VB5/VB6 的 exe/dll/ocx 並附上本 repo 網址：

1. `git clone https://github.com/game76420/vb6-decompiler.git` 後在 repo 根目錄操作。
2. 先跑 `python3 vb6_tool.py <目標> --dump` 看結構摘要（物件、表單、P-Code/Native、字串）。
3. 要原始碼：`python3 vb6_tool.py <目標> --decompile out/`，輸出 `.vbp/.frm/.bas/.cls` 到 `out/`。
4. 要 GUI 版面資訊：看 `--dump` 的控件清單，或用 `--export out/` 取得完整清單；
   座標為 twips（15 twips = 1px @96dpi），Caption/字體/顏色皆為解析真值。
5. 要理解單一程序：`--trace 物件.方法` 取得 P-Code 模擬軌跡（外部呼叫 stub，不執行目標）。
6. 輸入格式：VB5/VB6 編譯的 PE（exe/dll/ocx），P-Code 與 Native 皆可；
   .NET 程式不支援。加殼程式目前只有偵測、無 unpacker。
7. 輸出為文字檔與資料夾，無需網路；不要執行目標 exe，只靜態分析。
8. 還原結果中標示推定/近似的部分不可當作原版事實引用。

## 限制與未解

- pd\* owner-drawn 控件真外觀為靜態上限（程式碼繪製）。
- 繁中 P-Code 真樣本仍未取得（繁中樣本實測全 Native）；FlatScrollBar/MonthView 變異樣本未取得。
- 部分 OCX 旗標未持久化於檔案（UpDown Enabled 等），維持未解不臆測。
- .NET/C# 反編譯、unpacker、obfuscator 處理尚未實作。
- Native 高階還原品質、Windows 真機 GUI 未完全驗證；付費版工具未實測。
- AI Helper 真模型（Ollama/OpenAI）需自備端點，未內建模型。

## 聲明

本工具僅供軟體保存、研究與自有程式還原使用。請勿用於侵害他人權利的用途；
分析他人程式前請確認你有合法權利。還原結果的正確性以量化數字為準，不保證與原原始碼完全相同。

## 授權

MIT License，見 [LICENSE](LICENSE)。

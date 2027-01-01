# VB6 反編譯器（繁體中文，Python 單檔）

把舊 VB 程式拆開看：表單長什麼樣、按鈕在哪、程式碼寫了什麼。
只靜態分析，**不執行**你給的 exe。

![主畫面](readme_shots/main.png)

## 能做什麼

- **VB1 / VB2 / VB3 / VB4-16**（16 位元 NE）：表單、控件、
  事件、偽 Basic 還原（同目錄 `vb16_decoder.py` 須隨包保留，
  MIT）；runtime dll 自備放 exe 同目錄；缺 runtime 時以內建
  operand 長度表解碼（全 524 支與有 runtime 逐支全等、
  restored 94.93%，表外 token 明標 partial）。
- **VB4-32 / VB5 / VB6**（P-Code 與 Native）：表單、控件、事件、
  程式碼還原，匯出 `.vbp` / `.frm` / `.bas` / `.cls` 骨架。
- **VB4 32 位元**：opcode 已命名 856/860（證實 661、推定 195、
  未命名 4 明標）；OCX ProgID 與屬性還原；事件還原 253/256。
- **VB4 16 位元（NE）**：表單/控件 designer、Function
  wrapper 已列舉（6 支真樣本程序 1,135→1,630）、opcode
  命名合併 99.883%（舊語料子集 99.996% 不變，未知
  154 次明標不猜）、偽 Basic 敘述嚴口徑合併 92.52%
  （舊子集 94.95% 不變，分母擴大明標）。
- **.NET**：WinForms / WPF 表單還原、IL 與 expression tree
  反編譯（部分，見限制）。
- **加殼**：UPX、ASPack、PECompact、NSPack 等 9 類自動解包，
  其餘只偵測明標，不假解。
- **工具**：HEX 編輯（複製/貼上/填入/取代/undo）、字串搜尋與
  xref、程序呼叫圖、API 原型查詢、Tracing、Analytic 分類。

![表單設計器](readme_shots/designer.png)
![VB4 16 位元](readme_shots/vb4_16.png)
![.NET](readme_shots/dotnet.png)

## 安裝與使用

需要 Python 3.10 以上，GUI 需要 tkinter（Windows 官方
Python 預設有）。不用 pip 裝任何套件。

```text
python vb6_tool.py 程式.exe            開 GUI 看
python vb6_tool.py 程式.exe --dump     純文字報告
python vb6_tool.py 程式.exe --export out   匯出原始碼骨架到 out
python vb6_tool.py 程式.exe --vb-version  只查 VB 版本
python vb6_tool.py --help              全部參數
```

同資料夾的 `msvbvm50.dll` / `msvbvm60.dll` 是 VB5/VB6
opcode 對照用的靜態資料（只讀不執行），請一起保留；
`vb16_decoder.py`（+LICENSE）是 VB1–VB4-16 解碼模組，
同樣請一起保留。原版 icon 只在本地包，不上 GitHub。

## 量化（一行）

主工具 102,953 行、1,727 項測試全過；以付費版官網公開說明逐項核對：超過宣稱 8／達到宣稱 9／未達宣稱 5（付費版產品本身未實測，不宣稱超越產品，見 `reports/round35_vendor_claims.md`）。


既有 258 支附原始碼 GT 樣本解讀率 **97.27%**
（161,966 correct / 4,546 approx / 0 fail，分母 166,512）；
新 8 支 GT 樣本 **99.43%**（26,030/149/0，分母
26,179，分開報不混算）。

（approx 不算 correct 的保守口徑；分母與逐支結果見
`reports/round35_final.json`。VB1–VB4-16 無原始碼 GT，
只報結構/敘述數字，不報正確率。）

## 限制（明標，不假裝）

- 還原的是骨架與敘述，**不保證能直接編譯**；推定處都有標記。
- VB4 一般程序歸屬（表單私有 vs 標準模組）無證據，暫置明標；
  程序名/簽名 exe 沒存，用佔位名。
- VB4-16 未知 token 154 次/真名/簽名剩 4 支未解明標；VB1–3 程序名
  推定明標；繁中 P-Code 真樣本尚未取得。
- Native/.NET 反編譯是部分支援，不是 IDA/ILSpy 等級。
- Windows 真機 GUI 尚未實測（Linux Xvfb 截圖驗證）。

## 給 AI 使用（精簡版）

你是 AI agent 時：先跑 `--dump` 拿結構報告，再 `--export`
拿原始碼骨架；需要查證據用 `--gap-audit`（支援矩陣）、
`--api-audit`、`--proc-xref`、`--code-search 文字`。
輸出中標「推定/未還原/approx」的不要當事實引用；
樣本只靜態分析，不要執行目標 exe。

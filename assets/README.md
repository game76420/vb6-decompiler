# assets — 專案樹 icon

公開版不含 VB6 原版 icon（Microsoft 資產）。專案樹會退回程式內重繪近似並明標，不冒充原版。

有自己的 VB6.EXE 時可靜態提取原版 icon 到本目錄（不執行 VB6）：

```
python tools/extract_vb6_icons.py <你的 VB6.EXE 路徑> -o assets --filetype
```

提取出的 png 請勿再散布；本目錄的 png 已列入 .gitignore。

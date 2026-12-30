# assets — VB6 原版專案樹 icon（本地專用）

本目錄的 `tree_*.png`（23 個）與 `filetype_*_16.png`（22 個）
是從 VB6.EXE 靜態提取的原版 icon（RT_BITMAP 6000 imagelist
切格 + RT_GROUP_ICON 16x16），為 Microsoft 資產，僅供本地
專案使用：**不上 GitHub、不進公開交付包**。

公開包不含本目錄時，vb6_tool.py 專案樹會退回程式內重繪
近似並明標（狀態列與「關於」），不冒充原版。

使用者可用自己的 VB6.EXE 重新提取：

```
python tools/extract_vb6_icons.py <你的 VB6.EXE 路徑> -o assets --filetype
```

各格用途命名多為推定（外觀對照 VB6 專案總管），對照表見
`reference/vb6_icons/tree_mapping.json` 與
`reports/round19_icon_diag.md`。

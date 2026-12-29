#!/usr/bin/env python3
# 第十五輪最終 GUI 截圖（Xvfb 下執行本腳本；可傳檔名只跑指定張，
# 多個 DISPLAY 並行時各自跑一張）。沿用第十四輪樣本/物件/等待秒數。
# sidebyside：我方 ExtraFLV frmMain 新截圖 + 既有 Lite 截圖
# lite_test/shots/40_extraflv_frmMain.png 合成（Lite 本輪未重跑，明標）。
import os, subprocess, sys, time
from pathlib import Path
root = Path.home() / "workspace/vb6_decompiler"
out_dir = Path.home() / "workspace/your_files"
S = root / "samples"
shots = [
 ("vb6_decompiler_gui_round15_main.png",
  [str(S/"b_wbloggar.exe"), "--gui", "--gui-tab", "summary"], 150),
 # PhotoDemon designer（dialog_ExportICO）第十五輪兩次卡在
 # 「建立字串引用索引」無 CPU 進展（360s/約600s 觀察），改拍 summary
 ("vb6_decompiler_gui_round15_photodemon_uc.png",
  [str(S/"r9_photodemon_PhotoDemon.exe"), "--gui",
   "--gui-tab", "summary"], 600),
 ("vb6_decompiler_gui_round15_datareport.png",
  [str(S/"r11_ardianto_Coba.exe"), "--gui", "--gui-object",
   "DataReport1", "--gui-tab", "designer"], 150),
 ("vb6_decompiler_gui_round15_serialconsole.png",
  [str(S/"r14_jucko13_SerialConsole.exe"), "--gui", "--gui-object",
   "frmMain", "--gui-tab", "designer"], 150),
 ("vb6_decompiler_gui_round15_coolbar.png",
  [str(S/"r13_rizky_CoolBar.exe"), "--gui", "--gui-object",
   "Form1", "--gui-tab", "designer"], 150),
 ("vb6_decompiler_gui_round15_sstab.png",
  [str(S/"r10_rizky_HotelMgmt.exe"), "--gui", "--gui-object", "Form2",
   "--gui-tab", "designer"], 150),
 ("vb6_decompiler_gui_round15_extraflv.png",
  [str(S/"tw_ExtraFLV.exe"), "--gui", "--gui-object", "frmList",
   "--gui-tab", "designer"], 150),
 ("vb6_decompiler_gui_round15_sidebyside_lite.png",
  [str(S/"tw_ExtraFLV.exe"), "--gui", "--gui-object", "frmMain",
   "--gui-tab", "designer"], 150),
]
only = sys.argv[1:]
for name, args, wait in shots:
    if only and name not in only:
        continue
    proc = subprocess.Popen(
        [sys.executable, str(root/"work/vb6_tool.py")] + args,
        env=dict(os.environ), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True)
    time.sleep(wait)
    try:
        if proc.poll() is not None:
            print(name, "GUI exited early:",
                  proc.communicate()[0][-1500:], flush=True)
            continue
        from PIL import ImageGrab
        img = ImageGrab.grab()
        if name.endswith("sidebyside_lite.png"):
            # 與 Lite 既有截圖並排合成（左 Lite、右我方），等高縮放
            from PIL import Image
            lite = Image.open(root/"lite_test/shots/40_extraflv_frmMain.png").convert("RGB")
            ours = img.convert("RGB")
            h = 920
            lw = int(lite.width * h / lite.height)
            ow = int(ours.width * h / ours.height)
            canvas = Image.new("RGB", (lw + ow, h), "white")
            canvas.paste(lite.resize((lw, h)), (0, 0))
            canvas.paste(ours.resize((ow, h)), (lw, 0))
            canvas.save(out_dir/name)
            print("saved", out_dir/name, canvas.size,
                  "(左=Lite既有截圖未重跑, 右=我方第十五輪)", flush=True)
        else:
            img.save(out_dir/name)
            print("saved", out_dir/name, img.size, flush=True)
    finally:
        proc.terminate()
        try:
            proc.communicate(timeout=5)
        except Exception:
            proc.kill()

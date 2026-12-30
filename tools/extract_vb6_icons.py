#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""從使用者自己的 VB6.EXE 靜態提取專案樹原版 icon（不執行 VB6.EXE）。

VB6 IDE 專案總管的圖示列是 VB6.EXE 內 RT_BITMAP 6000 的
368x16 imagelist（23 格 16x16，BI_RLE4 壓縮）。本工具只做
靜態 PE 資源解析：讀資源目錄、解 DIB（未壓縮 1/4/8/24bpp
與 BI_RLE4/BI_RLE8）、切格、白底轉透明，輸出
``tree_<key>.png`` 到 assets 目錄，供 vb6_tool.py 專案樹載入。

加 ``--filetype`` 時另提取 RT_GROUP_ICON 的 16x16 檔案類型
icon（.vbp/.frm/.bas 等，AND mask 透明），輸出
``filetype_*_16.png``。各格/各 group 的用途命名為依外觀
對照 VB6 專案總管的「推定」，未在真 VB6 IDE 逐一驗證；
若與實機不符，以實機為準修正命名（見 CELL_KEYS 註解）。

原版 icon 為 Microsoft 資產，僅供本地使用：不要上 GitHub、
不要進公開交付包。公開包缺 assets 時，vb6_tool.py 會退回
程式內重繪近似並明標，不冒充原版。

用法：
    python extract_vb6_icons.py <你的 VB6.EXE 路徑> [-o assets目錄]
    python extract_vb6_icons.py VB6.EXE -o assets --filetype
    python extract_vb6_icons.py VB6.EXE -o assets --verify 既有assets目錄

--verify：提取後與既有目錄同名 PNG 逐像素比對並回報，
不覆寫既有目錄（提取結果寫到 -o 目錄）。
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

RGBA = Tuple[int, int, int, int]

# RT_BITMAP 6000 imagelist 第 0..22 格的用途命名（推定，
# 外觀對照 VB6 專案總管；project/folder 較確定，其餘推定）。
CELL_KEYS: Tuple[str, ...] = (
    "unknown",            # 0  紅色問號
    "locked",             # 1  鎖
    "current",            # 2  目前位置箭頭
    "check",              # 3  紅勾
    "project",            # 4  專案
    "form",               # 5  表單
    "form_disabled",      # 6  表單（灰）
    "module",             # 7  模組
    "class",              # 8  類別模組
    "usercontrol",        # 9  UserControl
    "dataenvironment",    # 10 DataEnvironment
    "designer",           # 11 Designer
    "related_document",   # 12 相關文件
    "designer_grid",      # 13 Designer（格線+筆）
    "form_controls",      # 14 表單（含控件）
    "resource",           # 15 資源檔
    "folder_open",        # 16 資料夾（開）
    "folder",             # 17 資料夾（關）
    "mdi_form",           # 18 MDI 表單
    "document_stack",     # 19 文件組
    "property_page",      # 20 PropertyPage
    "data_report",        # 21 DataReport
    "removed",            # 22 移除/回收桶
)

# RT_GROUP_ICON id -> 檔案類型 icon 命名（推定）。
FILETYPE_GROUP_KEYS: Dict[int, str] = {
    1200: "filetype_project_vbp",
    1201: "filetype_form_frm",
    1202: "filetype_module_bas",
    1203: "filetype_class_cls",
    1204: "filetype_mdi_frm",
    1205: "filetype_unknown1205",
    1206: "filetype_form_window",
    1207: "filetype_resource_res",
    1209: "filetype_usercontrol_ctl",
    1210: "filetype_propertypage_pag",
    1212: "filetype_designer_dsr",
    1251: "filetype_module_doc",
    1252: "filetype_form_doc",
    1253: "filetype_text_doc",
    1254: "filetype_unknown1254",
    1255: "filetype_class_doc",
    1256: "filetype_tools",
    1257: "filetype_palette",
    1258: "filetype_unknown1258",
    1259: "filetype_unknown1259",
    1270: "filetype_unknown1270",
    1271: "filetype_unknown1271",
}

RT_ICON = 3
RT_BITMAP = 2
RT_GROUP_ICON = 14
TREE_STRIP_BITMAP_ID = 6000
CELL = 16


class ExtractError(Exception):
    """提取失敗（檔案非 PE、缺資源、格式不支援等）。"""


# ── PE 資源目錄（靜態解析，不執行） ──────────────────────────────

class PEResources:
    """唯讀解析 PE32/PE32+ 資源目錄：{(type, id, lang): bytes}。"""

    def __init__(self, data: bytes) -> None:
        self.data = data
        if len(data) < 0x40 or data[:2] != b"MZ":
            raise ExtractError("不是 PE 檔（缺 MZ 簽名）")
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        if pe + 24 > len(data) or data[pe:pe + 4] != b"PE\0\0":
            raise ExtractError("不是 PE 檔（缺 PE 簽名）")
        nsec = struct.unpack_from("<H", data, pe + 6)[0]
        optsz = struct.unpack_from("<H", data, pe + 20)[0]
        opt = pe + 24
        magic = struct.unpack_from("<H", data, opt)[0]
        if magic == 0x10B:      # PE32：data directory 起於 opt+96
            dd = opt + 96
        elif magic == 0x20B:    # PE32+：opt+112
            dd = opt + 112
        else:
            raise ExtractError(f"不支援的 optional header magic 0x{magic:X}")
        rsrc_rva, _rsrc_sz = struct.unpack_from("<II", data, dd + 2 * 8)
        if not rsrc_rva:
            raise ExtractError("PE 無資源區段")
        self._sections: List[Tuple[int, int, int, int]] = []
        for i in range(nsec):
            o = opt + optsz + i * 40
            vsize, va, rsize, rptr = struct.unpack_from("<IIII", data, o + 8)
            self._sections.append((va, max(vsize, rsize), rptr, rsize))
        self._base = self._rva2off(rsrc_rva)
        self.resources: Dict[Tuple[int, int, int], bytes] = {}
        self._walk(0, ())

    def _rva2off(self, rva: int) -> int:
        for va, span, rptr, _rsize in self._sections:
            if va <= rva < va + span:
                return rptr + (rva - va)
        raise ExtractError(f"RVA 0x{rva:X} 不在任何區段內")

    def _entries(self, off: int) -> List[Tuple[int, int]]:
        if self._base + off + 16 > len(self.data):
            raise ExtractError("資源目錄超出檔案範圍")
        named, ids = struct.unpack_from(
            "<HH", self.data, self._base + off + 12)
        out = []
        for i in range(named + ids):
            name, doff = struct.unpack_from(
                "<II", self.data, self._base + off + 16 + i * 8)
            out.append((name, doff))
        return out

    def _walk(self, off: int, path: Tuple[int, ...]) -> None:
        for name, doff in self._entries(off):
            if name & 0x80000000:
                continue  # 具名資源（字串名）與本工具無關，跳過
            if doff & 0x80000000:
                self._walk(doff & 0x7FFFFFFF, path + (name,))
            elif len(path) == 2:
                de = self._base + doff
                rva, size = struct.unpack_from("<II", self.data, de)
                start = self._rva2off(rva)
                self.resources[(path[0], path[1], name)] = \
                    self.data[start:start + size]

    def get(self, rtype: int, rid: int) -> Optional[bytes]:
        """取指定 type/id 的資源（多語言時取 lang 最小者，確定性）。"""
        cands = [(lang, blob) for (t, i, lang), blob
                 in self.resources.items() if t == rtype and i == rid]
        if not cands:
            return None
        return min(cands)[1]


# ── DIB 解碼 ────────────────────────────────────────────────────

def _palette(data: bytes, off: int, count: int) -> List[Tuple[int, int, int]]:
    pal = []
    for i in range(count):
        b, g, r, _a = struct.unpack_from("<BBBB", data, off + i * 4)
        pal.append((r, g, b))
    return pal


def _decode_rle(data: bytes, width: int, height: int,
                bitcount: int) -> List[List[int]]:
    """BI_RLE4 / BI_RLE8 解碼，回傳由上而下的索引列。"""
    rows: List[List[int]] = [[0] * width for _ in range(height)]
    x = 0
    y = height - 1  # RLE 由下而上
    i = 0
    while i + 1 < len(data):
        count, code = data[i], data[i + 1]
        i += 2
        if count:
            for k in range(count):
                idx = (code >> 4) if (bitcount == 4 and k % 2 == 0) \
                    else (code & 0xF) if bitcount == 4 else code
                if 0 <= y < height and 0 <= x < width:
                    rows[y][x] = idx
                x += 1
        elif code == 0:      # end of line
            x, y = 0, y - 1
        elif code == 1:      # end of bitmap
            break
        elif code == 2:      # delta
            if i + 1 >= len(data):
                break
            x += data[i]
            y -= data[i + 1]
            i += 2
        else:                # absolute mode，code = 像素數
            n = code
            if bitcount == 4:
                nbytes = (n + 1) // 2
                for k in range(n):
                    byte = data[i + k // 2] if i + k // 2 < len(data) else 0
                    idx = (byte >> 4) if k % 2 == 0 else (byte & 0xF)
                    if 0 <= y < height and 0 <= x < width:
                        rows[y][x] = idx
                    x += 1
            else:
                for k in range(n):
                    idx = data[i + k] if i + k < len(data) else 0
                    if 0 <= y < height and 0 <= x < width:
                        rows[y][x] = idx
                    x += 1
                nbytes = n
            i += nbytes + (nbytes & 1)  # 對齊 word
    return rows


def decode_dib(data: bytes, *, icon: bool = False) -> Tuple[int, int, List[RGBA]]:
    """解 DIB（BITMAPINFOHEADER）為 (w, h, RGBA 像素，由上而下)。

    icon=True 時高度含 XOR+AND 兩半，AND mask 為透明遮罩。
    一般 bitmap 全不透明（白底透明由呼叫端處理）。
    支援 1/4/8bpp 索引（含 BI_RLE4/BI_RLE8）、24/32bpp。
    """
    if len(data) < 40:
        raise ExtractError("DIB 太短")
    hdr, width, height, _planes, bitcount, compression = \
        struct.unpack_from("<IiiHHI", data, 0)
    if hdr < 40:
        raise ExtractError(f"不支援的 DIB header 大小 {hdr}")
    top_down = height < 0
    height = abs(height)
    if icon:
        height //= 2
    if width <= 0 or height <= 0 or width > 4096 or height > 4096:
        raise ExtractError(f"DIB 尺寸異常 {width}x{height}")
    colors_used = struct.unpack_from("<I", data, 32)[0]
    if bitcount <= 8:
        npal = colors_used or (1 << bitcount)
        pal = _palette(data, hdr, npal)
        bits_off = hdr + npal * 4
    else:
        pal = []
        bits_off = hdr
    bits = data[bits_off:]

    def rgb(idx: int) -> Tuple[int, int, int]:
        return pal[idx] if 0 <= idx < len(pal) else (0, 0, 0)

    pixels: List[RGBA] = [(0, 0, 0, 255)] * (width * height)
    if compression in (1, 2):  # BI_RLE8 / BI_RLE4
        if bitcount not in (4, 8):
            raise ExtractError(f"RLE 僅支援 4/8bpp，實際 {bitcount}bpp")
        rows = _decode_rle(bits, width, height, bitcount)
        for yy in range(height):
            for xx in range(width):
                r, g, b = rgb(rows[yy][xx])
                pixels[yy * width + xx] = (r, g, b, 255)
    elif compression == 0:     # BI_RGB
        row_bits = width * bitcount
        stride = ((row_bits + 31) // 32) * 4
        for row in range(height):
            yy = row if top_down else height - 1 - row
            base = row * stride
            for xx in range(width):
                if bitcount == 1:
                    byte = bits[base + xx // 8] if base + xx // 8 < len(bits) else 0
                    r, g, b = rgb((byte >> (7 - xx % 8)) & 1)
                    a = 255
                elif bitcount == 4:
                    byte = bits[base + xx // 2] if base + xx // 2 < len(bits) else 0
                    r, g, b = rgb((byte >> 4) if xx % 2 == 0 else (byte & 0xF))
                    a = 255
                elif bitcount == 8:
                    r, g, b = rgb(bits[base + xx] if base + xx < len(bits) else 0)
                    a = 255
                elif bitcount == 24:
                    o = base + xx * 3
                    b, g, r = (bits[o:o + 3] + b"\0\0\0")[:3]
                    a = 255
                elif bitcount == 32:
                    o = base + xx * 4
                    b, g, r, a = (bits[o:o + 4] + b"\0\0\0\xff")[:4]
                    a = a or 255
                else:
                    raise ExtractError(f"不支援 {bitcount}bpp DIB")
                pixels[yy * width + xx] = (r, g, b, a)
        if icon:
            # AND mask：XOR 之後，1bpp、列對齊 32bit，1 = 透明
            mask_off = stride * height
            mask_stride = ((width + 31) // 32) * 4
            for row in range(height):
                yy = height - 1 - row
                base = mask_off + row * mask_stride
                for xx in range(width):
                    byte = bits[base + xx // 8] if base + xx // 8 < len(bits) else 0
                    if (byte >> (7 - xx % 8)) & 1:
                        r, g, b, _a = pixels[yy * width + xx]
                        pixels[yy * width + xx] = (r, g, b, 0)
    else:
        raise ExtractError(f"不支援的 DIB 壓縮方式 {compression}")
    return width, height, pixels


# ── PNG 寫入 / 讀取（逐像素比對用） ─────────────────────────────

def encode_png(width: int, height: int, pixels: Sequence[RGBA]) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw += bytes(pixels[y * width + x])

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def decode_png(data: bytes) -> Tuple[int, int, List[RGBA]]:
    """最小 PNG 解碼（8bit、color type 0/2/6、無交錯），供比對。"""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ExtractError("不是 PNG 檔")
    pos, idat, plte, trns = 8, bytearray(), [], b""
    width = height = bitdepth = colortype = interlace = 0
    while pos + 8 <= len(data):
        length = struct.unpack_from(">I", data, pos)[0]
        tag, payload = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, bitdepth, colortype, _c, _f, interlace = \
                struct.unpack(">IIBBBBB", payload)
        elif tag == b"PLTE":
            plte = [tuple(payload[i:i + 3]) for i in range(0, len(payload), 3)]
        elif tag == b"tRNS":
            trns = payload
        elif tag == b"IDAT":
            idat += payload
        elif tag == b"IEND":
            break
    if bitdepth != 8 or interlace or colortype not in (0, 2, 3, 6):
        raise ExtractError(
            f"不支援的 PNG 格式 depth={bitdepth} type={colortype} "
            f"interlace={interlace}")
    channels = {0: 1, 2: 3, 3: 1, 6: 4}[colortype]
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    rows: List[bytes] = []
    prev = bytearray(stride)
    p = 0
    for _y in range(height):
        ftype = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            b = prev[i]
            c = prev[i - channels] if i >= channels else 0
            if ftype == 1:
                line[i] = (line[i] + a) & 0xFF
            elif ftype == 2:
                line[i] = (line[i] + b) & 0xFF
            elif ftype == 3:
                line[i] = (line[i] + (a + b) // 2) & 0xFF
            elif ftype == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pred = a if (pa <= pb and pa <= pc) else b if pb <= pc else c
                line[i] = (line[i] + pred) & 0xFF
            elif ftype != 0:
                raise ExtractError(f"不支援的 PNG filter {ftype}")
        rows.append(bytes(line))
        prev = line
    pixels: List[RGBA] = []
    for line in rows:
        for x in range(width):
            o = x * channels
            if colortype == 6:
                pixels.append(tuple(line[o:o + 4]))  # type: ignore[arg-type]
            elif colortype == 2:
                pixels.append((line[o], line[o + 1], line[o + 2], 255))
            elif colortype == 0:
                v = line[o]
                pixels.append((v, v, v, 255))
            else:
                idx = line[o]
                r, g, b = plte[idx] if idx < len(plte) else (0, 0, 0)
                a = trns[idx] if idx < len(trns) else 255
                pixels.append((r, g, b, a))
    return width, height, pixels


# ── 提取 ────────────────────────────────────────────────────────

def extract_tree_icons(pe: PEResources) -> Dict[str, bytes]:
    """RT_BITMAP 6000 切 23 格，白底轉透明，回傳 {檔名: PNG bytes}。"""
    blob = pe.get(RT_BITMAP, TREE_STRIP_BITMAP_ID)
    if blob is None:
        raise ExtractError(
            f"找不到 RT_BITMAP {TREE_STRIP_BITMAP_ID}"
            "（這支 VB6.EXE 版本可能不同）")
    width, height, pixels = decode_dib(blob)
    if height != CELL or width < CELL * len(CELL_KEYS):
        raise ExtractError(
            f"RT_BITMAP {TREE_STRIP_BITMAP_ID} 尺寸 {width}x{height}，"
            f"預期 {CELL * len(CELL_KEYS)}x{CELL} imagelist")
    out: Dict[str, bytes] = {}
    for cell, key in enumerate(CELL_KEYS):
        tile: List[RGBA] = []
        for y in range(CELL):
            for x in range(CELL):
                r, g, b, _a = pixels[y * width + cell * CELL + x]
                # imagelist 以白為透明色（VB6 專案總管行為，推定）
                tile.append((r, g, b, 0 if (r, g, b) == (255, 255, 255) else 255))
        out[f"tree_{key}.png"] = encode_png(CELL, CELL, tile)
    return out


def extract_filetype_icons(pe: PEResources) -> Dict[str, bytes]:
    """RT_GROUP_ICON 16x16 檔案類型 icon，回傳 {檔名: PNG bytes}。

    缺 group 的項目跳過（不假裝齊全），呼叫端回報缺項。
    """
    out: Dict[str, bytes] = {}
    for gid, key in sorted(FILETYPE_GROUP_KEYS.items()):
        grp = pe.get(RT_GROUP_ICON, gid)
        if grp is None or len(grp) < 6:
            continue
        count = struct.unpack_from("<H", grp, 4)[0]
        chosen: Optional[int] = None
        for i in range(count):
            o = 6 + i * 14
            if o + 14 > len(grp):
                break
            w, h = grp[o] or 256, grp[o + 1] or 256
            icon_id = struct.unpack_from("<H", grp, o + 12)[0]
            if (w, h) == (CELL, CELL):
                chosen = icon_id
                break
        if chosen is None:
            continue
        blob = pe.get(RT_ICON, chosen)
        if blob is None:
            continue
        w, h, pixels = decode_dib(blob, icon=True)
        if (w, h) != (CELL, CELL):
            continue
        out[f"{key}_16.png"] = encode_png(w, h, pixels)
    return out


def verify_against(extracted: Dict[str, bytes],
                   ref_dir: Path) -> List[Tuple[str, str]]:
    """逐像素比對提取結果與既有目錄同名 PNG，回傳 [(檔名, 結果)]。"""
    results = []
    for name in sorted(extracted):
        ref = ref_dir / name
        if not ref.is_file():
            results.append((name, "既有目錄缺檔"))
            continue
        try:
            ew, eh, epix = decode_png(extracted[name])
            rw, rh, rpix = decode_png(ref.read_bytes())
        except ExtractError as exc:
            results.append((name, f"比對失敗：{exc}"))
            continue
        if (ew, eh) != (rw, rh):
            results.append((name, f"尺寸不同 {ew}x{eh} vs {rw}x{rh}"))
        elif epix == rpix:
            results.append((name, "逐像素相同"))
        else:
            diff = sum(1 for a, b in zip(epix, rpix) if a != b)
            results.append((name, f"像素不同 {diff}/{len(epix)}"))
    return results


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="從你自己的 VB6.EXE 靜態提取專案樹原版 icon 到 "
                    "assets 目錄（不執行 VB6.EXE；原版 icon 僅供本地"
                    "使用，不要上 GitHub 或進公開包）",
        epilog="例：python extract_vb6_icons.py "
               "\"C:\\Program Files\\Microsoft Visual Studio\\VB98\\VB6.EXE\" "
               "-o assets --filetype")
    parser.add_argument("vb6_exe", help="你自己的 VB6.EXE 路徑")
    parser.add_argument("-o", "--output", default="assets",
                        help="輸出 assets 目錄（預設 ./assets）")
    parser.add_argument("--filetype", action="store_true",
                        help="另提取 16x16 檔案類型 icon"
                             "（filetype_*_16.png）")
    parser.add_argument("--verify", metavar="目錄",
                        help="提取後與此目錄同名 PNG 逐像素比對")
    args = parser.parse_args(argv)

    exe = Path(args.vb6_exe)
    if not exe.is_file():
        print(f"錯誤：找不到檔案 {exe}", file=sys.stderr)
        return 2
    try:
        pe = PEResources(exe.read_bytes())
        extracted = extract_tree_icons(pe)
        if args.filetype:
            ftypes = extract_filetype_icons(pe)
            missing = [f"{k}_16.png" for k in FILETYPE_GROUP_KEYS.values()
                       if f"{k}_16.png" not in ftypes]
            extracted.update(ftypes)
            if missing:
                print(f"注意：{len(missing)} 個檔案類型 icon 未提取到"
                      f"（group 缺失或無 16x16）：{', '.join(missing)}")
    except ExtractError as exc:
        print(f"提取失敗：{exc}", file=sys.stderr)
        return 1

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in sorted(extracted):
        blob = extracted[name]
        (out_dir / name).write_bytes(blob)
        print(f"{name}  {len(blob)} B  "
              f"sha256={hashlib.sha256(blob).hexdigest()[:16]}…")
    print(f"完成：{len(extracted)} 個 icon → {out_dir}")
    print("提醒：原版 icon 為 Microsoft 資產，僅供本地使用，"
          "不要上 GitHub / 公開包。")

    if args.verify:
        results = verify_against(extracted, Path(args.verify))
        same = sum(1 for _n, r in results if r == "逐像素相同")
        for name, result in results:
            if result != "逐像素相同":
                print(f"比對 {name}：{result}")
        print(f"比對結果：{same}/{len(results)} 逐像素相同"
              f"（對照 {args.verify}）")
        return 0 if same == len(results) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

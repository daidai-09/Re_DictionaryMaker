# -*- coding: utf-8 -*-
"""フォントファイル (.ttf / .otf / .ttc) の読み込み: ファミリー名の取得・アプリ内への登録・fonts フォルダへのコピー。"""
import os
import shutil
import struct
import sys

from .paths import app_dir

FONT_EXTS = (".ttf", ".otf", ".ttc", ".otc")
MAX_FONT_BYTES = 60 * 1024 * 1024


class FontFileError(Exception):
    pass


def fonts_dir():
    return os.path.join(app_dir(), "fonts")


def _family_from_sfnt(data, base):
    """sfnt (TrueType / OpenType) の name テーブルから、ファミリー名 (nameID 1) を読む。"""
    num_tables = struct.unpack(">H", data[base + 4:base + 6])[0]
    table = None
    for i in range(num_tables):
        rec = base + 12 + 16 * i
        tag, _checksum, offset, _length = struct.unpack(">4sIII", data[rec:rec + 16])
        if tag == b"name":
            table = offset
            break
    if table is None:
        return None
    _fmt, count, string_offset = struct.unpack(">HHH", data[table:table + 6])
    candidates = []
    for i in range(count):
        p = table + 6 + 12 * i
        platform, _enc, lang, name_id, length, offset = struct.unpack(">6H", data[p:p + 12])
        if name_id != 1:
            continue
        raw = data[table + string_offset + offset:table + string_offset + offset + length]
        try:
            text = raw.decode("utf-16-be") if platform in (0, 3) else raw.decode("mac_roman")
        except UnicodeDecodeError:
            continue
        text = text.strip()
        if text:
            rank = (0 if platform == 3 and lang == 0x409 else 1 if platform == 3 else 2)
            candidates.append((rank, text))
    return min(candidates)[1] if candidates else None


def read_family_name(path):
    """フォントファイルのファミリー名。読めなければ FontFileError。"""
    try:
        with open(path, "rb") as f:
            data = f.read(MAX_FONT_BYTES + 1)
    except OSError as e:
        raise FontFileError(str(e)) from e
    if len(data) > MAX_FONT_BYTES:
        raise FontFileError("ファイルが大きすぎます。")
    try:
        base = 0
        if data[:4] == b"ttcf":                       # TrueType Collection: 先頭のフォントを使う
            base = struct.unpack(">I", data[12:16])[0]
        elif data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
            raise FontFileError("フォントファイルではありません。")
        name = _family_from_sfnt(data, base)
    except (struct.error, IndexError) as e:
        raise FontFileError("フォントファイルが壊れています。") from e
    if not name:
        raise FontFileError("フォント名を読み取れませんでした。")
    return name


def register_font_file(path):
    """このアプリの間だけ使えるように、フォントを登録する (Windows。PC へのインストールは不要)。"""
    if not sys.platform.startswith("win"):
        return False
    import ctypes
    FR_PRIVATE = 0x10
    return ctypes.windll.gdi32.AddFontResourceExW(ctypes.c_wchar_p(path), FR_PRIVATE, 0) > 0


def import_font_file(src):
    """
    フォントを fonts フォルダへコピーして登録する。(コピー先のファイル名, ファミリー名)。
    アプリを別の場所へ移すときも、fonts フォルダごと移せば、そのまま使える。
    """
    if os.path.splitext(src)[1].lower() not in FONT_EXTS:
        raise FontFileError("対応していない形式です。(.ttf / .otf / .ttc / .otc)")
    family = read_family_name(src)
    folder = fonts_dir()
    try:
        os.makedirs(folder, exist_ok=True)
        name = os.path.basename(src)
        dest = os.path.join(folder, name)
        if os.path.exists(dest) and os.path.getsize(dest) != os.path.getsize(src):
            stem, ext = os.path.splitext(name)
            n = 2
            while os.path.exists(os.path.join(folder, f"{stem}_{n}{ext}")):
                n += 1
            name = f"{stem}_{n}{ext}"
            dest = os.path.join(folder, name)
        if not os.path.exists(dest):
            shutil.copy2(src, dest)
    except OSError as e:
        raise FontFileError(str(e)) from e
    if not register_font_file(dest):
        raise FontFileError("このOSでは、フォントファイルを読み込めません。(Windows のみ対応)")
    return name, family


def installed_families(root):
    import tkinter.font as tkfont
    return sorted({f for f in tkfont.families(root) if f and not f.startswith("@")}, key=str.casefold)

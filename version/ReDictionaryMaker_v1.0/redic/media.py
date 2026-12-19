# -*- coding: utf-8 -*-
"""画像・音声の添付: 読み込み・縮小・サムネイル・再生。"""
import base64
import hashlib
import io
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile

from .constants import AUDIO_EXTS, IMAGE_EXTS, MAX_IMAGE_SIDE, MAX_MEDIA_BYTES, logger
from .i18n import tr, trf

try:                                   # Pillow があれば、JPEG/WEBP の表示と画像の縮小ができる
    from PIL import Image
except ImportError:                    # 無くても動く (PNG/GIF だけ表示。縮小はしない)
    Image = None

_TEMP_DIR = os.path.join(tempfile.gettempdir(), "redic_audio")


class MediaError(Exception):
    pass


def kind_of_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in AUDIO_EXTS:
        return "audio"
    return None


def guess_mime(filename, kind):
    mime = mimetypes.guess_type(filename)[0]
    return mime or ("image/png" if kind == "image" else "audio/wav")


def _shrink_image(data, filename):
    """大きすぎる画像を縮小する (Pillow があるときだけ)。(データ, ファイル名, 縮小したか)。"""
    if Image is None:
        return data, filename, False
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception as e:             # 壊れた画像など
        raise MediaError(trf("画像として読み込めませんでした: {error}", error=e)) from e
    if max(img.size) <= MAX_IMAGE_SIDE:
        return data, filename, False
    img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
    out, stem = io.BytesIO(), os.path.splitext(filename)[0]
    if (img.format or "").upper() == "PNG" or filename.lower().endswith((".png", ".gif")):
        img.save(out, "PNG")
        return out.getvalue(), stem + ".png", True
    img.convert("RGB").save(out, "JPEG", quality=90)
    return out.getvalue(), stem + ".jpg", True


def load_media_file(path):
    """ファイルを添付用のデータにする。形式・サイズが不正なら MediaError。(添付データ, 縮小したか)。"""
    kind = kind_of_file(path)
    if kind is None:
        raise MediaError(tr("対応していない形式です。(画像: png/jpg/gif/bmp/webp, 音声: wav/mp3/ogg/m4a/flac/aac)"))
    try:
        with open(path, "rb") as f:
            data = f.read(MAX_MEDIA_BYTES + 1)
    except OSError as e:
        raise MediaError(str(e)) from e
    if not data:
        raise MediaError(tr("空のファイルです。"))
    if len(data) > MAX_MEDIA_BYTES:
        raise MediaError(trf("ファイルが大きすぎます。(上限 {mb} MB)", mb=MAX_MEDIA_BYTES // (1024 * 1024)))
    filename, shrunk = os.path.basename(path), False
    if kind == "image":
        data, filename, shrunk = _shrink_image(data, filename)
    return {"id": None, "kind": kind, "filename": filename, "mime": guess_mime(filename, kind),
            "caption": "", "data": data}, shrunk


def make_photo(data, max_px=240):
    """表示用の PhotoImage (最大辺 max_px)。作れないときは None。"""
    import tkinter as tk
    try:
        if Image is not None:
            from PIL import ImageTk
            img = Image.open(io.BytesIO(data))
            img.load()
            img.thumbnail((max_px, max_px))
            return ImageTk.PhotoImage(img)
        photo = tk.PhotoImage(data=base64.b64encode(data))          # PNG / GIF のみ
        factor = max(1, -(-max(photo.width(), photo.height()) // max_px))
        return photo.subsample(factor) if factor > 1 else photo
    except Exception as e:             # noqa: BLE001 - 画像が表示できなくても、アプリは止めない
        logger.warning("Image preview failed: %s", e)
        return None


def human_size(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n / 1024 / 1024:.1f} MB"


# ---------- 音声の再生 ----------
def play_audio(data, filename):
    """WAV は Windows の標準機能でメモリから再生。それ以外は、一時ファイルにして既定のプレーヤーで開く。"""
    ext = os.path.splitext(filename)[1].lower() or ".wav"
    if sys.platform.startswith("win") and ext == ".wav":
        import winsound
        winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_ASYNC)
        return
    os.makedirs(_TEMP_DIR, exist_ok=True)
    path = os.path.join(_TEMP_DIR, hashlib.sha1(data).hexdigest()[:16] + ext)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(data)
    if sys.platform.startswith("win"):
        os.startfile(path)             # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def stop_audio():
    if sys.platform.startswith("win"):
        import winsound
        winsound.PlaySound(None, winsound.SND_PURGE)


def cleanup_temp():
    shutil.rmtree(_TEMP_DIR, ignore_errors=True)

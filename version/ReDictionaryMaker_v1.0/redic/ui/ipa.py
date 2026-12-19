# -*- coding: utf-8 -*-
"""IPA 入力パレット: ボタンを押すと、直前に入力していた欄のカーソル位置に記号を挿入する。"""
import tkinter as tk

from ..constants import IPA_FONT
from ..i18n import tr

# (見出し, 記号の文字列。空白区切り。結合記号は \u25cc を付けて表示する)
IPA_SECTIONS = [
    ("子音 (肺気流)",
     "p b t d \u0288 \u0256 c \u025f k \u0261 q \u0262 \u0294 m \u0271 n \u0273 \u0272 \u014b \u0274 "
     "\u0299 r \u0280 \u2c71 \u027e \u027d \u0278 \u03b2 f v \u03b8 \u00f0 s z \u0283 \u0292 \u0282 \u0290 "
     "\u00e7 \u029d x \u0263 \u03c7 \u0281 \u0127 \u0295 h \u0266 \u026c \u026e \u028b \u0279 \u027b j \u0270 "
     "l \u026d \u028e \u029f"),
    ("子音 (その他)",
     "\u0298 \u01c0 \u01c3 \u01c2 \u01c1 \u0253 \u0257 \u0284 \u0260 \u029b \u028d w \u0265 \u029c \u02a2 \u02a1 "
     "\u0255 \u0291 \u027a \u0267 \u02bc"),
    ("母音",
     "i y \u0268 \u0289 \u026f u \u026a \u028f \u028a e \u00f8 \u0258 \u0275 \u0264 o \u0259 \u025b \u0153 "
     "\u025c \u025e \u028c \u0254 \u00e6 \u0250 a \u0276 \u0251 \u0252 \u025a \u025d"),
    ("超分節・声調",
     "\u02c8 \u02cc \u02d0 \u02d1 . | \u2016 \u203f \u2197 \u2198 \u02e5 \u02e6 \u02e7 \u02e8 \u02e9"),
    ("補助記号 (結合)",
     "\u0325 \u032c \u02b0 \u0339 \u031c \u031f \u0320 \u0308 \u033d \u0329 \u032f \u02de \u0324 \u0330 \u033c "
     "\u02b7 \u02b2 \u02e0 \u02e4 \u0334 \u031d \u031e \u0303 \u207f \u02e1 \u031a \u032a \u033a \u033b \u0361 \u0306"),
]
COMBINING = {chr(c) for c in range(0x0300, 0x0370)}
PAIRS = [("/ /", "/", "/"), ("[ ]", "[", "]"), ("( )", "(", ")")]


def open_ipa_palette(app):
    """非モーダルのパレット。すでに開いていれば前面に出すだけ。"""
    existing = getattr(app, "_ipa_win", None)
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.lift()
                return
        except tk.TclError:
            pass
    c = app.colors
    win = tk.Toplevel(app.root)
    win.title(tr("IPA 入力パレット"))
    win.transient(app.root)
    win.configure(bg=c["bg"])
    app.themer.register(win, "frame")
    app._ipa_win = win
    app.mk(tk.Label, win, "dim", text=tr("押すと、直前に入力していた欄のカーソル位置に挿入します"),
           font=app.F(9)).pack(anchor="w", padx=10, pady=(8, 0))
    font = (IPA_FONT, 14)
    for title, chars in IPA_SECTIONS:
        lf = app.mk(tk.LabelFrame, win, "labelframe", text=tr(title), font=app.F(9), relief="solid", bd=1)
        lf.pack(fill=tk.X, padx=10, pady=4)
        row = None
        for i, ch in enumerate(chars.split()):
            if i % 16 == 0:
                row = app.mk(tk.Frame, lf, "frame")
                row.pack(anchor="w")
            shown = "\u25cc" + ch if ch in COMBINING else ch
            app.mk(tk.Button, row, "button", text=shown, width=3, relief="flat", font=font,
                   command=lambda s=ch: app.insert_ipa(s)).pack(side=tk.LEFT, padx=1, pady=1)
    pair_row = app.mk(tk.Frame, win, "frame")
    pair_row.pack(anchor="w", padx=10, pady=(2, 4))
    for label, left, right in PAIRS:
        app.mk(tk.Button, pair_row, "neutral", text=label, relief="flat", padx=8,
               command=lambda a=left, b=right: app.insert_ipa(a + b, back=len(b))).pack(side=tk.LEFT, padx=2)
    app.mk(tk.Button, pair_row, "neutral", text=tr("閉じる"), relief="flat", padx=10,
           command=win.destroy).pack(side=tk.RIGHT, padx=2)

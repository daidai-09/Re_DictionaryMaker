# -*- coding: utf-8 -*-
"""
フォント管理。名前付きフォントを共有しているので、サイズや書体を変えると画面全体にすぐ反映される。

tkinter は、1つの部品に2種類の書体を同時には指定できない。そのため:
  ・複数行のテキスト欄 (詳細表示・意味・例文・メモなど) は、文字ごとに
    「英数字フォント」と「日本語フォント」を使い分ける (retag)。
  ・1行の入力欄・一覧・ボタンなどは、single で選んだ方のフォントだけを使う。
"""
import re
import tkinter.font as tkfont

from ..constants import BASE_FONT_SIZE, FONT, MAX_FONT_SIZE, MIN_FONT_SIZE

# かな・漢字・CJK記号・全角/半角形など (日本語フォントで表示したい文字)
CJK_RUN = re.compile("[\u2e80-\u30ff\u3190-\u9fff\uf900-\ufaff\uff00-\uffef]+")


class FontManager:
    def __init__(self, root, size=BASE_FONT_SIZE, latin=FONT, cjk="", single="latin"):
        self.root = root
        self.size = size
        self.latin, self.cjk, self.single = latin or FONT, cjk or "", single
        self._fonts = {}            # (kind, size, bold) -> Font。kind: primary / latin / cjk

    # ---------- 取得 ----------
    def _family(self, kind):
        if kind == "latin":
            return self.latin
        if kind == "cjk":
            return self.cjk or self.latin
        return self.cjk if (self.single == "cjk" and self.cjk) else self.latin     # primary

    def _scaled(self, size):
        return max(6, size + self.size - BASE_FONT_SIZE)

    def _get(self, kind, size, bold):
        key = (kind, size, bold)
        if key not in self._fonts:
            self._fonts[key] = tkfont.Font(root=self.root, family=self._family(kind), size=self._scaled(size),
                                           weight="bold" if bold else "normal")
        return self._fonts[key]

    def get(self, size, bold=False):
        """1行の入力欄・一覧・ボタンなど、ふだんの部品用のフォント。"""
        return self._get("primary", size, bold)

    # ---------- 変更 (すぐ画面に反映される) ----------
    def _refresh(self):
        for (kind, base, _bold), font in self._fonts.items():
            font.configure(family=self._family(kind), size=self._scaled(base))

    def set_size(self, size):
        self.size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(size)))
        self._refresh()

    def set_families(self, latin, cjk, single):
        self.latin, self.cjk, self.single = latin or FONT, cjk or "", single
        self._refresh()

    # ---------- 複数行テキストの文字ごとの書体 ----------
    def retag(self, widget, size, bold=False):
        """Text の中身を見て、日本語の部分に日本語フォント、それ以外に英数字フォントのタグを付ける。"""
        widget.tag_remove("font_latin", "1.0", "end")
        widget.tag_remove("font_cjk", "1.0", "end")
        text = widget.get("1.0", "end-1c")
        if not text:
            return
        widget.tag_configure("font_latin", font=self._get("latin", size, bold))
        if self.cjk:
            widget.tag_configure("font_cjk", font=self._get("cjk", size, bold))
        pos = 0
        for m in CJK_RUN.finditer(text):
            if m.start() > pos:
                widget.tag_add("font_latin", f"1.0+{pos}c", f"1.0+{m.start()}c")
            if self.cjk:
                widget.tag_add("font_cjk", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
            pos = m.end()
        if pos < len(text):
            widget.tag_add("font_latin", f"1.0+{pos}c", f"1.0+{len(text)}c")

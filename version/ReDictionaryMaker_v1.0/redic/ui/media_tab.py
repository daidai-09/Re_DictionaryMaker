# -*- coding: utf-8 -*-
"""編集画面の「メディア」タブ: 画像・音声の添付、プレビュー、再生。"""
import tkinter as tk
from tkinter import filedialog, messagebox

from .. import media
from ..constants import AUDIO_EXTS, IMAGE_EXTS, MAX_MEDIA_BYTES
from ..i18n import tr, trf


class MediaMixin:
    def _build_tab_media(self, p):
        self.mk(tk.Label, p, "dim", font=self.F(10, "bold"), anchor="w",
                text="■ " + trf("画像・音声の添付 (辞書ファイルの中に保存されます / 1件 {mb} MB まで)",
                                mb=MAX_MEDIA_BYTES // (1024 * 1024))).pack(anchor="w")
        area = self.mk(tk.Frame, p, "frame")
        area.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        left = self.mk(tk.Frame, area, "frame")
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        self.media_list = self.mk(tk.Listbox, left, "list", font=self.F(10), width=34, height=12,
                                  relief="solid", borderwidth=1, exportselection=False)
        self.media_list.pack(fill=tk.BOTH, expand=True)
        self.media_list.bind("<<ListboxSelect>>", self.on_media_select)
        btns = self.mk(tk.Frame, left, "frame")
        btns.pack(fill=tk.X, pady=(4, 0))
        for text, command in ((tr("＋ 画像"), lambda: self.add_media("image")),
                              (tr("＋ 音声"), lambda: self.add_media("audio")),
                              ("▲", lambda: self.move_media(-1)), ("▼", lambda: self.move_media(1)),
                              ("✕", self.delete_media)):
            self.mk(tk.Button, btns, "button", text=text, command=command, relief="flat",
                    padx=6).pack(side=tk.LEFT, padx=(0, 3))
        right = self.mk(tk.Frame, area, "frame")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.mk(tk.Label, right, "dim", text=tr("キャプション(任意)"), font=self.F(9, "bold"),
                anchor="w").pack(anchor="w")
        self.media_caption = self.mk(tk.Entry, right, "entry", font=self.F(11), relief="flat")
        self.media_caption.pack(fill=tk.X, pady=(0, 8), ipady=4)
        self.media_caption.bind("<KeyRelease>", self.on_media_caption)
        self.media_info = self.mk(tk.Label, right, "dim", text="", font=self.F(9), anchor="w")
        self.media_info.pack(anchor="w")
        self.media_preview = self.mk(tk.Label, right, "label", text="", font=self.F(10))
        self.media_preview.pack(pady=8)
        self.media_audio_row = self.mk(tk.Frame, right, "frame")
        for text, command in (("▶ " + tr("再生"), self.play_selected_media), ("■ " + tr("停止"), media.stop_audio)):
            self.mk(tk.Button, self.media_audio_row, "button", text=text, command=command, relief="flat",
                    padx=10).pack(side=tk.LEFT, padx=(0, 4))
        self._media_photo = None

    # ---------- 一覧 ----------
    def media_label(self, m):
        icon = "🖼" if m["kind"] == "image" else "🔊"
        size = m.get("size") or (len(m["data"]) if m.get("data") else 0)
        caption = f" 「{m['caption']}」" if m.get("caption") else ""
        return f"{icon} {m['filename']} ({media.human_size(size)}){caption}"

    def refresh_media_list(self):
        self.media_list.delete(0, tk.END)
        for m in self.form_media:
            self.media_list.insert(tk.END, self.media_label(m))
        self.media_sel = min(self.media_sel, len(self.form_media) - 1) if self.form_media else 0
        if self.form_media:
            self.media_list.selection_set(self.media_sel)
            self.media_list.activate(self.media_sel)
        self.show_media_detail()

    def cur_media(self):
        return self.form_media[self.media_sel] if 0 <= self.media_sel < len(self.form_media) else None

    def on_media_select(self, _event=None):
        sel = self.media_list.curselection()
        if sel and sel[0] < len(self.form_media):
            self.media_sel = sel[0]
            self.show_media_detail()

    def show_media_detail(self):
        m = self.cur_media()
        self.media_caption.delete(0, tk.END)
        self._media_photo = None
        self.media_preview.config(image="", text="")
        self.media_audio_row.pack_forget()
        if m is None:
            self.media_info.config(text=tr("(添付はありません)"))
            return
        self.media_caption.insert(0, m.get("caption", ""))
        self.media_info.config(text=f"{m['filename']}  /  {m['mime']}")
        if m["kind"] == "image":
            photo = media.make_photo(self.media_bytes(m), 320)
            if photo is not None:
                self._media_photo = photo
                self.media_preview.config(image=photo)
            else:
                self.media_preview.config(text=tr("(プレビューできません。Pillow を入れると JPEG/WEBP も表示できます)"))
        else:
            self.media_audio_row.pack(anchor="w", pady=6)

    def media_bytes(self, m):
        """添付の中身 (保存済みなら DB から読む)。"""
        if m.get("data"):
            return m["data"]
        return self.db_manager.get_media_data(m["id"]) if m.get("id") else b""

    # ---------- 操作 ----------
    def add_media(self, kind):
        exts = IMAGE_EXTS if kind == "image" else AUDIO_EXTS
        patterns = " ".join("*" + e for e in exts)
        paths = filedialog.askopenfilenames(
            parent=self.root, title=tr("画像を選ぶ") if kind == "image" else tr("音声を選ぶ"),
            filetypes=[(tr("対応ファイル"), patterns), ("All", "*.*")])
        added = 0
        for path in paths:
            try:
                item, shrunk = media.load_media_file(path)
            except media.MediaError as e:
                messagebox.showwarning(tr("添付できません"), f"{path}\n\n{e}")
                continue
            if item["kind"] != kind:
                messagebox.showwarning(tr("添付できません"), trf("{name} は {kind} ではありません。", name=item["filename"], kind=kind))
                continue
            self.form_media.append(item)
            self.media_sel = len(self.form_media) - 1
            added += 1
            if shrunk:
                self.log(f"Image resized to fit the cartridge: {item['filename']}", "info")
        if added:
            self.refresh_media_list()
            self.checkpoint()

    def delete_media(self):
        if self.cur_media() is None:
            return
        self.form_media.pop(self.media_sel)
        self.refresh_media_list()
        self.checkpoint()

    def move_media(self, delta):
        j = self.media_sel + delta
        if self.cur_media() is None or not 0 <= j < len(self.form_media):
            return
        self.form_media[self.media_sel], self.form_media[j] = self.form_media[j], self.form_media[self.media_sel]
        self.media_sel = j
        self.refresh_media_list()
        self.checkpoint()

    def on_media_caption(self, _event=None):
        m = self.cur_media()
        if m is None:
            return
        m["caption"] = self.media_caption.get()
        self.media_list.delete(self.media_sel)
        self.media_list.insert(self.media_sel, self.media_label(m))
        self.media_list.selection_set(self.media_sel)
        self.schedule_checkpoint()

    def play_selected_media(self):
        m = self.cur_media()
        if m is not None and m["kind"] == "audio":
            self.play_media_data(self.media_bytes(m), m["filename"])

    def play_media_data(self, data, filename):
        try:
            media.play_audio(data, filename)
        except (OSError, RuntimeError) as e:
            self.log(f"Audio Error: {e}", "error")

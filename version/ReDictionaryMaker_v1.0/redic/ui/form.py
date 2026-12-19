# -*- coding: utf-8 -*-
"""編集画面 (WRITE モード): 基本・語義と例文・関連語の入力フォーム、保存・削除、未保存警告、Undo/Redo。"""
import copy
import sqlite3
import tkinter as tk
from tkinter import messagebox

from ..constants import RELATION_KINDS
from ..database import DuplicateWordError
from ..i18n import tr, trf
from ..logic import (blank_example, clean_relations, clean_senses, clean_tags, format_list_entry, label_of,
                     normalize_labels, sense_marker, split_labels, value_of)

UNDO_LIMIT = 200


class FormMixin:
    def _build_tab_basic(self, p):
        self._field_row(p, "term", tr("単語 (Term)"), on_key=self.on_identity_edit)
        self.lbl_dup = self.mk(tk.Label, p, "dim", text="", font=self.F(9), anchor="w", justify="left",
                               wraplength=860)
        self.lbl_dup.pack(fill=tk.X, pady=(0, 6))
        self._field_row(p, "reading", tr("読み・ふりがな (Reading) ※ 五十音順の並べ替えに使います"))
        row = self.mk(tk.Frame, p, "frame")
        row.pack(fill=tk.X)
        self.mk(tk.Label, row, "dim", text="■ " + tr("発音 (Pronunciation)"), font=self.F(10, "bold"),
                anchor="w").pack(side=tk.LEFT)
        self.mk(tk.Button, row, "neutral", text=tr("IPA パレット (Ctrl+I)"), relief="flat", padx=8,
                command=self.open_ipa).pack(side=tk.LEFT, padx=10)
        pron = self.mk(tk.Entry, p, "entry", font=self.F(11), relief="flat")
        pron.pack(fill=tk.X, pady=(0, 10), ipady=5)
        self._register_field("pronunciation", pron)
        self.mk(tk.Label, p, "dim", text="■ " + tr("品詞 (Part of Speech)"), font=self.F(10, "bold"),
                anchor="w").pack(anchor="w")
        self.pos_menu = tk.OptionMenu(p, self.pos_var, "")
        self.themer.register(self.pos_menu, "optionmenu")
        self.pos_menu.config(relief="flat", highlightthickness=0, font=self.F(11))
        self.pos_menu.pack(fill=tk.X, pady=(0, 10), ipady=3)
        self.refresh_pos_menu()
        fav_row = self.mk(tk.Frame, p, "frame")
        fav_row.pack(fill=tk.X, pady=(0, 10))
        self.mk(tk.Checkbutton, fav_row, "radio", text="\u2605 " + tr("お気に入り"), variable=self.fav_var,
                font=self.F(10, "bold"), command=self.checkpoint).pack(side=tk.LEFT)
        self.mk(tk.Label, fav_row, "dim", text=tr("タグ(「、」区切り):"), font=self.F(9, "bold")).pack(
            side=tk.LEFT, padx=(20, 4))
        tags = self.mk(tk.Entry, fav_row, "entry", font=self.F(10), relief="flat")
        tags.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)
        self._register_field("tags", tags)
        self.tag_menubutton = self.mk(tk.Menubutton, fav_row, "menubutton", text=tr("＋ 既存のタグ ▼"),
                                      relief="flat", padx=8)
        self.tag_menu = self.mk(tk.Menu, self.tag_menubutton, "menu", tearoff=0)
        self.tag_menubutton.config(menu=self.tag_menu)
        self.tag_menubutton.pack(side=tk.LEFT, padx=(6, 0))
        self._text_box(p, "note", tr("■ 語源・用法メモ (Etymology / Notes)  ※ [単語] でリンクできます"), 6)

    def _build_tab_senses(self, p):
        self.mk(tk.Label, p, "dim", text=tr("■ 語義 (Senses)  ※ 意味・例文の中で [単語] と書くとリンクになります"),
                font=self.F(10, "bold"), anchor="w").pack(anchor="w")
        area = self.mk(tk.Frame, p, "frame")
        area.pack(fill=tk.BOTH, expand=True)
        left = self.mk(tk.Frame, area, "frame")
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.sense_list = self.mk(tk.Listbox, left, "list", font=self.F(10), width=26, height=12,
                                  relief="solid", borderwidth=1, exportselection=False)
        self.sense_list.pack(fill=tk.BOTH, expand=True)
        self.sense_list.bind("<<ListboxSelect>>", self.on_sense_select)
        sense_btns = self.mk(tk.Frame, left, "frame")
        sense_btns.pack(fill=tk.X, pady=(4, 0))
        for text, command in (("＋ ADD", self.add_sense), ("▲", lambda: self.move_sense(-1)),
                              ("▼", lambda: self.move_sense(1)), ("✕ DEL", self.delete_sense)):
            self.mk(tk.Button, sense_btns, "button", text=text, command=command, relief="flat",
                    padx=6).pack(side=tk.LEFT, padx=(0, 3))

        right = self.mk(tk.Frame, area, "frame")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._text_box(right, "meaning", tr("意味 (Meaning)"), 3, self.on_sense_text_change)
        label_row = self.mk(tk.Frame, right, "frame")
        label_row.pack(fill=tk.X, pady=(0, 8))
        self.mk(tk.Label, label_row, "dim", text=tr("ラベル(「、」区切りで複数):"), font=self.F(9, "bold")).pack(side=tk.LEFT)
        labels_entry = self.mk(tk.Entry, label_row, "entry", font=self.F(10), relief="flat")
        labels_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6, ipady=3)
        self._register_field("labels", labels_entry, self.on_sense_text_change)
        preset = self.mk(tk.Menubutton, label_row, "menubutton", text=tr("＋ プリセット ▼"), relief="flat", padx=8)
        self.preset_menu = self.mk(tk.Menu, preset, "menu", tearoff=0)
        preset.config(menu=self.preset_menu)
        self.refresh_preset_menu()
        preset.pack(side=tk.LEFT)

        self.mk(tk.Label, right, "dim", text=tr("例文 (Examples) ― 1つの語義に複数登録できます"),
                font=self.F(9, "bold"), anchor="w").pack(anchor="w")
        ex_area = self.mk(tk.Frame, right, "frame")
        ex_area.pack(fill=tk.BOTH, expand=True)
        ex_left = self.mk(tk.Frame, ex_area, "frame")
        ex_left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.example_list = self.mk(tk.Listbox, ex_left, "list", font=self.F(10), width=22, height=5,
                                    relief="solid", borderwidth=1, exportselection=False)
        self.example_list.pack(fill=tk.BOTH, expand=True)
        self.example_list.bind("<<ListboxSelect>>", self.on_example_select)
        ex_btns = self.mk(tk.Frame, ex_left, "frame")
        ex_btns.pack(fill=tk.X, pady=(4, 0))
        for text, command in (("＋", self.add_example), ("▲", lambda: self.move_example(-1)),
                              ("▼", lambda: self.move_example(1)), ("✕", self.delete_example)):
            self.mk(tk.Button, ex_btns, "button", text=text, command=command, relief="flat",
                    padx=6).pack(side=tk.LEFT, padx=(0, 3))
        ex_right = self.mk(tk.Frame, ex_area, "frame")
        ex_right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._text_box(ex_right, "example", tr("例文"), 3, self.on_example_text_change)
        self._text_box(ex_right, "translation", tr("訳 (任意)"), 2, self.on_example_text_change)

    def _build_tab_relations(self, p):
        self.mk(tk.Label, p, "dim", text=tr("■ 関連語  ※ 相手の単語名を入力します。まだ辞書にない単語名も登録できます"),
                font=self.F(10, "bold"), anchor="w").pack(anchor="w")
        self.rel_list = self.mk(tk.Listbox, p, "list", font=self.F(11), height=9, relief="solid",
                                borderwidth=1, exportselection=False)
        self.rel_list.pack(fill=tk.X, pady=(4, 6))
        row = self.mk(tk.Frame, p, "frame")
        row.pack(fill=tk.X)
        kind_menu = tk.OptionMenu(row, self.rel_kind_var, *[tr(label) for label, _ in RELATION_KINDS])
        self.themer.register(kind_menu, "optionmenu")
        kind_menu.config(relief="flat", highlightthickness=0, font=self.F(10))
        kind_menu.pack(side=tk.LEFT)
        entry = self.mk(tk.Entry, row, "entry", font=self.F(11), relief="flat")
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6, ipady=4)
        entry.bind("<Return>", lambda e: self.add_relation())
        self._register_field("relation", entry)
        self.mk(tk.Button, row, "accent", text="＋ ADD", command=self.add_relation, relief="flat",
                padx=10).pack(side=tk.LEFT, padx=(0, 4))
        self.mk(tk.Button, row, "button", text="✕ REMOVE", command=self.remove_relation, relief="flat",
                padx=10).pack(side=tk.LEFT)
        self.lbl_rel_incoming = self.mk(tk.Label, p, "dim", text="", font=self.F(9), anchor="w",
                                        justify="left", wraplength=860)
        self.lbl_rel_incoming.pack(fill=tk.X, pady=(10, 0))

    def show_write_tab(self, key):
        for name, frame in self.tab_frames.items():
            frame.pack_forget()
            self.tab_buttons[name].config(relief="sunken" if name == key else "flat")
        self.tab_frames[key].pack(fill=tk.BOTH, expand=True)
        self.write_tab = key

    def _register_field(self, key, widget, on_key=None):
        """入力欄を登録: 直前にいた欄の記録 (IPA 用)、キー入力でのUndo用スナップショット予約。"""
        self.fields[key] = widget
        widget.bind("<FocusIn>", lambda e, k=key: setattr(self, "last_field_key", k), add="+")
        widget.bind("<KeyRelease>", lambda e: self.on_field_edited(on_key, e), add="+")
        if isinstance(widget, tk.Text):       # 複数行の欄は、文字ごとに英数字/日本語フォントを使い分ける
            widget.bind("<KeyRelease>", lambda e: self.fonts.retag(widget, 11), add="+")
            widget.bind("<FocusOut>", lambda e: self.fonts.retag(widget, 11), add="+")

    def _text_box(self, parent, key, label, height, on_key=None):
        self.mk(tk.Label, parent, "dim", text=label, font=self.F(9, "bold"), anchor="w").pack(anchor="w")
        w = self.mk(tk.Text, parent, "text", height=height, font=self.F(11), relief="flat",
                    wrap="word", undo=False)
        w.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        w.bind("<Tab>", self._focus_next)
        self._register_field(key, w, on_key)

    def _field_row(self, parent, key, label, on_key=None):
        self.mk(tk.Label, parent, "dim", text=f"■ {label}", font=self.F(10, "bold"),
                anchor="w").pack(anchor="w")
        w = self.mk(tk.Entry, parent, "entry", font=self.F(11), relief="flat")
        w.pack(fill=tk.X, pady=(0, 10 if key != "term" else 2), ipady=5)
        self._register_field(key, w, on_key)

    @staticmethod
    def _focus_next(event):
        event.widget.tk_focusNext().focus_set()
        return "break"


    # ---------- 設定に連動するメニュー ----------
    def default_pos(self):
        return self.settings.pos_list[0] if self.settings.pos_list else ""

    def set_pos(self, value):
        self.pos_var.set(value)
        self.checkpoint()
        self.schedule_dup_check()

    def refresh_pos_menu(self):
        values = list(self.settings.pos_list)
        current = self.pos_var.get()
        if current and current not in values:
            values.append(current)          # 一覧から消えた品詞でも、今の値は選べるまま残す
        menu = self.pos_menu["menu"]
        menu.delete(0, "end")
        menu.add_command(label=tr("(未設定)"), command=lambda: self.set_pos(""))
        for value in values:
            menu.add_command(label=value, command=lambda v=value: self.set_pos(v))

    def refresh_preset_menu(self):
        self.preset_menu.delete(0, "end")
        for name in self.settings.preset_labels:
            self.preset_menu.add_command(label=name, command=lambda n=name: self.add_preset_label(n))

    def refresh_tag_menu(self):
        self.tag_menu.delete(0, "end")
        tags = self.db_manager.all_tags()
        for name in tags:
            self.tag_menu.add_command(label=name, command=lambda n=name: self.add_tag(n))
        if not tags:
            self.tag_menu.add_command(label=tr("(まだタグがありません)"), state="disabled")

    def add_tag(self, name):
        self.set_field("tags", "、".join(clean_tags(self.get_field("tags")) + [name]))
        self.checkpoint()

    # ---------- IPA ----------
    def open_ipa(self):
        if self.current_mode != "write":
            self.log("IPA palette works in WRITE mode.", "warn")
            return
        from .ipa import open_ipa_palette
        open_ipa_palette(self)

    def insert_ipa(self, text, back=0):
        key = self.last_field_key if self.last_field_key in self.fields else "pronunciation"
        widget = self.fields[key]
        widget.insert(tk.INSERT, text)
        if back:
            if isinstance(widget, tk.Text):
                widget.mark_set("insert", f"insert-{back}c")
            else:
                widget.icursor(widget.index(tk.INSERT) - back)
        widget.focus_set()
        self.after_text_edit(key)

    def after_text_edit(self, key):
        if key in ("meaning", "labels"):
            self.on_sense_text_change()
        elif key in ("example", "translation"):
            self.on_example_text_change()
        self.schedule_checkpoint()
        if key == "term":
            self.schedule_dup_check()

    # ---------- 入力中の重複・類似警告 ----------
    def on_identity_edit(self, _event=None):
        self.schedule_dup_check()

    def schedule_dup_check(self):
        self._cancel_job("_dup_job")
        self._dup_job = self.root.after(250, self.update_dup_warning)

    def update_dup_warning(self):
        self._dup_job = None
        term = self.get_field("term").strip()
        text, warn = "", False
        if term and self.search_index is not None:
            found = self.search_index.find_similar(term, self.pos_var.get(), exclude_id=self.editing_id)

            def names(words):
                return "、".join(format_list_entry(w) for w in words[:5])
            if found["exact"]:
                tail = (tr("(このままでは保存できません。単語か品詞を変えてください)") if self.editing_id is not None
                        else tr("(保存すると上書きの確認が出ます)"))
                text = trf("⚠ 同じ単語・同じ品詞がすでにあります: {names}", names=names(found["exact"])) + " " + tr(tail)
                warn = True
            elif found["same_term"]:
                text = trf("ℹ 同じ単語の別の品詞があります: {names}", names=names(found["same_term"]))
            elif found["variant"]:
                text = trf("ℹ 表記違いの単語があります: {names}", names=names(found["variant"]))
            elif found["similar"]:
                text = trf("ℹ 綴りの近い単語があります: {names}", names=names(found["similar"]))
        c = self.colors
        self.lbl_dup.config(text=text, fg=c["warn_fg"] if warn else c["fg_dim"])

    # ---------- 未保存の変更・Undo / Redo ----------
    def form_signature(self):
        """フォームの中身の指紋 (前後の空白など、意味のない違いは無視)。添付はファイルの中身ではなく長さで比べる。"""
        d = self.read_form()
        d["media"] = [(m.get("id"), m.get("filename"), m.get("caption"), len(m["data"]) if m.get("data") else 0)
                      for m in d["media"]]
        return repr(sorted(d.items()))

    def history_signature(self):
        """Undo 履歴用の指紋: 空の語義や前後の空白も区別する (形そのものの変化を戻せるように)。"""
        self.commit_sense_pane()
        media_sig = [(m.get("id"), m.get("filename"), m.get("caption"), len(m["data"]) if m.get("data") else 0)
                     for m in self.form_media]
        return repr((tuple(self.get_field(k) for k in ("term", "reading", "pronunciation", "note", "tags")),
                     self.pos_var.get(), bool(self.fav_var.get()), self.form_senses, self.form_relations, media_sig))

    def is_dirty(self):
        return (self.current_mode == "write" and self.clean_sig is not None
                and self.form_signature() != self.clean_sig)

    def mark_clean(self):
        self.clean_sig = self.form_signature()
        self.update_dirty_indicator()

    def update_dirty_indicator(self):
        self.update_editing_label()
        self.update_title()

    def confirm_discard(self, action):
        """未保存の変更があれば確認する。True=続行してよい。(action は日本語のキー: 「…の前に保存しますか?」に入る)"""
        if not self.is_dirty():
            return True
        answer = messagebox.askyesnocancel(
            tr("未保存の変更"),
            trf("未保存の変更があります。\n\n{action}の前に保存しますか?\n\n"
                "はい　　　: 保存してから続ける\nいいえ　　: 変更を破棄して続ける\nキャンセル: 戻る", action=tr(action)))
        if answer is None:
            return False
        if answer:
            self.save_entry()
            return not self.is_dirty()
        self.discard_changes()
        return True

    def discard_changes(self):
        item = self.cache_by_id.get(self.editing_id) if self.editing_id is not None else None
        if item:
            self.fill_form(item)
        else:
            self.clear_form()

    def capture_state(self):
        self.commit_sense_pane()
        state = {k: self.get_field(k) for k in ("term", "reading", "pronunciation", "note", "tags")}
        state.update(pos=self.pos_var.get(), favorite=bool(self.fav_var.get()),
                     senses=copy.deepcopy(self.form_senses), relations=copy.deepcopy(self.form_relations),
                     media=[dict(m) for m in self.form_media],
                     sense_sel=self.sense_sel, example_sel=self.example_sel, media_sel=self.media_sel)
        return state

    def apply_state(self, st):
        self._restoring = True
        try:
            for key in ("term", "reading", "pronunciation", "note", "tags"):
                self.set_field(key, st[key])
            self.pos_var.set(st["pos"])
            self.fav_var.set(st["favorite"])
            self.form_senses = copy.deepcopy(st["senses"])
            self.form_relations = copy.deepcopy(st["relations"])
            self.form_media = [dict(m) for m in st["media"]]
            self.sense_sel = min(st["sense_sel"], len(self.form_senses) - 1)
            self.media_sel = st["media_sel"]
            self.refresh_pos_menu()
            self.refresh_sense_list()
            self.load_sense_pane()
            sense = self.cur_sense()
            self.example_sel = min(st["example_sel"], max(len(sense["examples"]) - 1, 0)) if sense else 0
            self.refresh_example_list()
            self.load_example_pane()
            self.refresh_relation_list()
            self.refresh_media_list()
        finally:
            self._restoring = False
        self.update_dup_warning()
        self.update_dirty_indicator()

    def reset_history(self):
        self._undo, self._undo_i = [], -1
        self._cancel_job("_cp_job")
        self.record_state()
        self.mark_clean()

    def record_state(self):
        if self._restoring:
            return
        sig = self.history_signature()
        if self._undo and self._undo[self._undo_i][1] == sig:
            return
        del self._undo[self._undo_i + 1:]
        self._undo.append((self.capture_state(), sig))
        if len(self._undo) > UNDO_LIMIT:
            del self._undo[0]
        self._undo_i = len(self._undo) - 1

    def _cancel_job(self, attr):
        job = getattr(self, attr, None)
        if job is not None:
            try:
                self.root.after_cancel(job)
            except tk.TclError:
                pass
            setattr(self, attr, None)

    def checkpoint(self):
        """構造の変更 (語義の追加・削除など) の直後に呼ぶ: 今の状態を Undo 履歴に積み、未保存表示を更新する。"""
        if self._restoring or self.current_mode != "write":
            return
        self._cancel_job("_cp_job")
        self.record_state()
        self.update_dirty_indicator()

    def schedule_checkpoint(self):
        """文字入力用: 入力が止まってから (0.5秒後) に履歴へ積む。"""
        if self._restoring:
            return
        self._cancel_job("_cp_job")
        self._cp_job = self.root.after(500, self._run_checkpoint)

    def _run_checkpoint(self):
        self._cp_job = None
        self.checkpoint()

    def on_field_edited(self, on_key, event):
        if on_key:
            on_key(event)
        self.schedule_checkpoint()

    def undo(self):
        if self.current_mode != "write":
            return
        self.checkpoint()                     # 入力途中の変更も、先に履歴へ入れてから戻る
        if self._undo_i > 0:
            self._undo_i -= 1
            self.apply_state(self._undo[self._undo_i][0])
        else:
            self.log("Nothing to undo.", "info")

    def redo(self):
        if self.current_mode != "write":
            return
        if self._undo_i < len(self._undo) - 1:
            self._undo_i += 1
            self.apply_state(self._undo[self._undo_i][0])
        else:
            self.log("Nothing to redo.", "info")

    # ---------- フォーム操作 ----------
    def get_field(self, key):
        w = self.fields[key]
        return w.get("1.0", "end-1c") if isinstance(w, tk.Text) else w.get()

    def set_field(self, key, value):
        w = self.fields[key]
        if isinstance(w, tk.Text):
            w.delete("1.0", tk.END)
            w.insert("1.0", value)
            w.edit_reset()
            self.fonts.retag(w, 11)
        else:
            w.delete(0, tk.END)
            w.insert(0, value)

    def read_form(self):
        self.commit_sense_pane()
        data = {k: self.get_field(k).strip() for k in ("term", "reading", "pronunciation", "note")}
        data["pos"] = self.pos_var.get()
        data["favorite"] = bool(self.fav_var.get())
        data["tags"] = clean_tags(self.get_field("tags"))
        data["senses"] = clean_senses(self.form_senses)
        data["relations"] = clean_relations(self.form_relations)
        data["media"] = [dict(m) for m in self.form_media]
        return data

    def fill_form(self, item):
        self.set_field("term", item["term"])
        self.set_field("reading", item["reading"])
        self.set_field("pronunciation", item["pronunciation"])
        self.set_field("note", item["note"])
        self.set_field("tags", "、".join(item["tags"]))
        self.pos_var.set(item["pos"])
        self.fav_var.set(bool(item["favorite"]))
        self.form_senses = [{"meaning": s["meaning"], "labels": s["labels"],
                             "examples": [{"text": e["text"], "translation": e["translation"]} for e in s["examples"]]
                             or [blank_example()]} for s in item["senses"]] or [self.new_form_sense()]
        self.form_relations = [{"kind": r["kind"], "target": r["target"]} for r in item["relations"]]
        self.form_media = [dict(m, data=None) for m in item["media"]]
        self.sense_sel = 0
        self.media_sel = 0
        self.refresh_pos_menu()
        self.refresh_sense_list()
        self.load_sense_pane()
        self.refresh_relation_list()
        self.refresh_media_list()
        self.refresh_tag_menu()
        self.editing_id = item["id"]
        self.reset_history()
        self.update_dup_warning()

    def clear_form(self):
        for key in ("term", "reading", "pronunciation", "note", "tags", "relation"):
            self.set_field(key, "")
        self.pos_var.set(self.default_pos())
        self.fav_var.set(False)
        self.form_senses = [self.new_form_sense()]
        self.form_relations = []
        self.form_media = []
        self.sense_sel = 0
        self.media_sel = 0
        self.refresh_pos_menu()
        self.refresh_sense_list()
        self.load_sense_pane()
        self.refresh_relation_list()
        self.refresh_media_list()
        self.refresh_tag_menu()
        self.editing_id = None
        self.pending_return_id = None
        self.reset_history()
        self.update_dup_warning()
        self.update_return_button()

    def action_new(self):
        """Ctrl+N / CLEAR ボタン: 未保存の変更を確認してから、空のフォームにする。"""
        if self.current_mode == "write" and not self.confirm_discard(tr("フォームを空にする")):
            return
        self.clear_form()

    def update_editing_label(self):
        if self.editing_id is None:
            text = "● NEW ENTRY"
        else:
            item = self.cache_by_id.get(self.editing_id) or self.db_manager.get_word(self.editing_id)
            text = f"● EDITING: {format_list_entry(item)}" if item else "● NEW ENTRY"
        if self.is_dirty():
            text += "    ✎ " + tr("未保存の変更があります")
        self.lbl_editing.config(text=text)
        self.update_incoming_label()

    # ---------- 語義・例文・関連語のエディタ ----------
    @staticmethod
    def new_form_sense():
        return {"meaning": "", "labels": "", "examples": [blank_example()]}

    @staticmethod
    def sense_label(n, sense):
        text = sense["meaning"].strip()
        first = text.split("\n")[0] if text else tr("(空)")
        if len(first) > 14:
            first = first[:14] + "…"
        tag = "〔" + "・".join(split_labels(sense["labels"])) + "〕" if sense["labels"].strip() else ""
        return f"{sense_marker(n)} {tag}{first}"

    @staticmethod
    def example_label(n, example):
        text = example["text"].strip()
        first = text.split("\n")[0] if text else tr("(空)")
        return f"{n}. {first[:16] + '…' if len(first) > 16 else first}"

    def cur_sense(self):
        return self.form_senses[self.sense_sel] if 0 <= self.sense_sel < len(self.form_senses) else None

    def refresh_sense_list(self):
        self.sense_list.delete(0, tk.END)
        for n, sense in enumerate(self.form_senses, 1):
            self.sense_list.insert(tk.END, self.sense_label(n, sense))
        self.sense_list.selection_set(self.sense_sel)
        self.sense_list.activate(self.sense_sel)
        self.sense_list.see(self.sense_sel)

    def refresh_example_list(self):
        sense = self.cur_sense()
        self.example_list.delete(0, tk.END)
        for n, ex in enumerate(sense["examples"] if sense else [], 1):
            self.example_list.insert(tk.END, self.example_label(n, ex))
        if sense and sense["examples"]:
            self.example_list.selection_set(self.example_sel)
            self.example_list.activate(self.example_sel)
            self.example_list.see(self.example_sel)

    def commit_example_pane(self):
        sense = self.cur_sense()
        if sense and 0 <= self.example_sel < len(sense["examples"]):
            sense["examples"][self.example_sel] = {
                "text": self.get_field("example"), "translation": self.get_field("translation")}

    def commit_sense_pane(self):
        """右側の入力欄の内容を、選択中の語義・例文へ書き戻す。"""
        sense = self.cur_sense()
        if sense is None:
            return
        self.commit_example_pane()
        sense["meaning"] = self.get_field("meaning")
        sense["labels"] = self.get_field("labels")

    def load_example_pane(self):
        sense = self.cur_sense()
        ex = sense["examples"][self.example_sel] if sense and 0 <= self.example_sel < len(sense["examples"]) \
            else blank_example()
        self.set_field("example", ex["text"])
        self.set_field("translation", ex["translation"])

    def load_sense_pane(self):
        sense = self.cur_sense() or self.new_form_sense()
        self.set_field("meaning", sense["meaning"])
        self.set_field("labels", sense["labels"])
        self.example_sel = 0
        self.refresh_example_list()
        self.load_example_pane()

    def on_sense_select(self, _event=None):
        sel = self.sense_list.curselection()
        if not sel or sel[0] == self.sense_sel or sel[0] >= len(self.form_senses):
            return
        self.commit_sense_pane()
        self.sense_sel = sel[0]
        self.load_sense_pane()

    def on_sense_text_change(self, _event=None):
        self.commit_sense_pane()
        self.refresh_sense_list()

    def add_sense(self):
        self.commit_sense_pane()
        self.form_senses.append(self.new_form_sense())
        self.sense_sel = len(self.form_senses) - 1
        self.refresh_sense_list()
        self.load_sense_pane()
        self.fields["meaning"].focus_set()

    def delete_sense(self):
        self.commit_sense_pane()
        if len(self.form_senses) > 1:
            self.form_senses.pop(self.sense_sel)
            self.sense_sel = min(self.sense_sel, len(self.form_senses) - 1)
        else:
            self.form_senses = [self.new_form_sense()]
            self.sense_sel = 0
        self.refresh_sense_list()
        self.load_sense_pane()

    def move_sense(self, delta):
        self.commit_sense_pane()
        j = self.sense_sel + delta
        if not 0 <= j < len(self.form_senses):
            return
        self.form_senses[self.sense_sel], self.form_senses[j] = self.form_senses[j], self.form_senses[self.sense_sel]
        self.sense_sel = j
        self.refresh_sense_list()

    def add_preset_label(self, name):
        labels = split_labels(self.get_field("labels")) + [name]
        self.set_field("labels", normalize_labels("、".join(labels)))
        self.on_sense_text_change()

    def on_example_select(self, _event=None):
        sel = self.example_list.curselection()
        sense = self.cur_sense()
        if not sel or sense is None or sel[0] == self.example_sel or sel[0] >= len(sense["examples"]):
            return
        self.commit_example_pane()
        self.example_sel = sel[0]
        self.load_example_pane()

    def on_example_text_change(self, _event=None):
        self.commit_example_pane()
        self.refresh_example_list()

    def add_example(self):
        self.commit_sense_pane()
        sense = self.cur_sense()
        if sense is None:
            return
        sense["examples"].append(blank_example())
        self.example_sel = len(sense["examples"]) - 1
        self.refresh_example_list()
        self.load_example_pane()
        self.fields["example"].focus_set()

    def delete_example(self):
        self.commit_sense_pane()
        sense = self.cur_sense()
        if sense is None:
            return
        if len(sense["examples"]) > 1:
            sense["examples"].pop(self.example_sel)
            self.example_sel = min(self.example_sel, len(sense["examples"]) - 1)
        else:
            sense["examples"] = [blank_example()]
            self.example_sel = 0
        self.refresh_example_list()
        self.load_example_pane()

    def move_example(self, delta):
        self.commit_sense_pane()
        sense = self.cur_sense()
        if sense is None:
            return
        j = self.example_sel + delta
        if not 0 <= j < len(sense["examples"]):
            return
        exs = sense["examples"]
        exs[self.example_sel], exs[j] = exs[j], exs[self.example_sel]
        self.example_sel = j
        self.refresh_example_list()

    def refresh_relation_list(self):
        self.rel_list.delete(0, tk.END)
        known = {w["term"].casefold() for w in self.data_cache}
        for r in self.form_relations:
            warn = "" if r["target"].strip().casefold() in known else tr("   ⚠ 未登録")
            self.rel_list.insert(tk.END, f"{label_of(RELATION_KINDS, r['kind'])}: {r['target']}{warn}")

    def add_relation(self):
        target = self.get_field("relation").strip()
        if not target:
            return
        kind = value_of(RELATION_KINDS, self.rel_kind_var.get())
        if any(r["kind"] == kind and r["target"].casefold() == target.casefold() for r in self.form_relations):
            self.log(f"Already added: {target}", "warn")
            return
        self.form_relations.append({"kind": kind, "target": target})
        self.set_field("relation", "")
        self.refresh_relation_list()

    def remove_relation(self):
        sel = self.rel_list.curselection()
        if sel and sel[0] < len(self.form_relations):
            self.form_relations.pop(sel[0])
            self.refresh_relation_list()

    def update_incoming_label(self):
        """他の項目から自分に向けて登録された関連語 (読み取り専用) を表示する。"""
        entries = [e for e in self.relation_index.get(self.editing_id, []) if e["incoming"]] \
            if self.editing_id is not None else []
        if not entries:
            self.lbl_rel_incoming.config(text="")
            return
        parts = [f"{label_of(RELATION_KINDS, e['kind'])} {format_list_entry(self.cache_by_id[e['word_id']])}"
                 for e in entries if e["word_id"] in self.cache_by_id]
        self.lbl_rel_incoming.config(
            text=tr("他の項目から登録されている関連語 (その項目側で編集できます): ") + "、".join(parts))

    def plan_link_rewrite(self, word_id, new_term):
        """単語名の変更で壊れるリンクがあれば、書き換えるか確認する。(続行するか, 書き換え元の旧単語名)。"""
        item = self.cache_by_id.get(word_id)
        if item is None:
            return True, None
        old = item["term"]
        if old.strip().casefold() == new_term.strip().casefold():
            return True, None
        if any(w["id"] != word_id and w["term"].casefold() == old.casefold() for w in self.data_cache):
            return True, None        # 同じ単語名の別の項目 (別の品詞) が残るので、リンクは切れない
        links, owners = self.db_manager.count_link_refs(old)
        if links == 0:
            return True, None
        answer = messagebox.askyesnocancel(
            tr("リンクの書き換え"),
            trf("単語名を「{old}」から「{new_term}」に変更します。\n\n"
                "辞書の中に [{old}] というリンク(関連語を含む)が {links} 件({owners} 項目)あります。\n\n"
                "はい　　　: すべて [{new_term}] に書き換える\n"
                "いいえ　　: 書き換えない(それらのリンクは赤字になります)\n"
                "キャンセル: 保存を中止", old=old, new_term=new_term, links=links, owners=owners))
        if answer is None:
            return False, None
        return True, (old if answer else None)

    def save_entry(self):
        if self.current_mode != "write":
            return
        data = self.read_form()
        if not data["term"]:
            self.log("Term required.", "warn")
            return
        label = f"{data['term']} ({data['pos']})"
        rewritten = 0
        try:
            if self.editing_id is not None:
                proceed, rewrite_from = self.plan_link_rewrite(self.editing_id, data["term"])
                if not proceed:
                    return
                rewritten = self.db_manager.update_word(self.editing_id, data, rewrite_from=rewrite_from)
                word_id, action = self.editing_id, "Updated"
            else:
                existing = self.db_manager.find_id(data["term"], data["pos"])
                if existing is not None:
                    if not messagebox.askyesno(tr("上書き確認"), trf("'{label}' はすでに登録されています。\n上書きしますか?", label=label)):
                        return
                    self.db_manager.update_word(existing, data)
                    word_id, action = existing, "Updated"
                else:
                    word_id, action = self.db_manager.add_word(data), "Registered"
        except DuplicateWordError:
            messagebox.showwarning(tr("重複"), trf("'{label}' はすでに別のエントリとして登録されています。\n単語または品詞を変更してください。", label=label))
            self.log(f"Duplicate entry: {label}", "warn")
            return
        except sqlite3.Error as e:
            self.log(f"Save Error: {e}", "error")
            messagebox.showerror(tr("保存エラー"), str(e))
            return
        self.editing_id = word_id
        self.current_id = word_id
        self.data_changed = True
        self.after_data_changed(select_id=word_id)
        self.refresh_relation_list()
        self.refresh_tag_menu()
        self.mark_clean()
        self.update_dup_warning()
        extra = f" (links rewritten: {rewritten})" if rewritten else ""
        self.log(f"{action}: {data['term']}{extra}", "success")

    def delete_entry(self):
        word_id = self.editing_id
        if word_id is None:
            self.log("Nothing to delete. Open an entry first.", "warn")
            return
        item = self.cache_by_id.get(word_id)
        label = format_list_entry(item) if item else str(word_id)
        refs = len(self.backlinks.get(word_id, []))
        message = f"Delete '{label}'?"
        if refs:
            message += trf("\n\nこの語は {refs} 件の項目から [ ] で参照されています。削除すると、それらのリンクは赤字になります。", refs=refs)
        if not messagebox.askyesno("Delete", message):
            return
        try:
            self.db_manager.delete_word(word_id)
        except sqlite3.Error as e:
            self.log(f"Delete Error: {e}", "error")
            return
        if self.current_id == word_id:
            self.current_id = None
        self.back_stack = [i for i in self.back_stack if i != word_id]
        self.fwd_stack = [i for i in self.fwd_stack if i != word_id]
        self.data_changed = True
        self.clear_form()
        self.after_data_changed()
        self.log(f"Deleted: {label}", "warn")


def _with_checkpoint(func):
    def wrapper(self, *args, **kwargs):
        result = func(self, *args, **kwargs)
        self.checkpoint()
        return result
    wrapper.__name__ = func.__name__
    return wrapper


for _name in ("add_sense", "delete_sense", "move_sense", "add_example", "delete_example", "move_example",
              "add_relation", "remove_relation", "add_preset_label"):
    setattr(FormMixin, _name, _with_checkpoint(getattr(FormMixin, _name)))

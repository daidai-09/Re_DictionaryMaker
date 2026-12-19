# -*- coding: utf-8 -*-
"""詳細設定: 並び順 (カスタム) / 品詞 / ラベルのプリセット。設定はカセット (辞書DB) ごとに保存される。"""
import copy
import os
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox

from .. import fontfiles
from ..constants import CUSTOM_SORT_PREFIX, DEFAULT_POS_LIST, DEFAULT_PRESET_LABELS
from ..i18n import tr, trf
from ..logic import split_labels
from ..settings import CartridgeSettings
from ..sorting import preview_custom_sort

HIRAGANA = ("あ い う え お か き く け こ さ し す せ そ た ち つ て と な に ぬ ね の は ひ ふ へ ほ "
            "ま み む め も や ゆ よ ら り る れ ろ わ を ん")
ALPHABET = " ".join("abcdefghijklmnopqrstuvwxyz")


class AdvancedMixin:
    def open_advanced_dialog(self, tab="sort"):
        if self.current_mode == "write" and not self.confirm_discard(tr("詳細設定を開く")):
            return
        s = self.settings
        work = {"pos": [{"orig": p, "name": p} for p in s.pos_list],
                "labels": [{"orig": p, "name": p} for p in s.preset_labels],
                "sorts": [dict(copy.deepcopy(x), _orig=x["name"]) for x in s.custom_sorts],
                "font": {"latin": self.fonts.latin, "cjk": self.fonts.cjk, "single": self.fonts.single,
                         "files": list(self.sys_config.get("font_files"))}}
        old_fonts = (self.fonts.latin, self.fonts.cjk, self.fonts.single)
        saved = {"ok": False}
        dlg = self.make_dialog("Advanced Settings")
        dlg.resizable(True, True)
        self.mk(tk.Label, dlg, "label", text="ADVANCED SETTINGS  (" + tr("詳細設定") + ")",
                font=self.F(14, "bold")).pack(pady=(12, 2))
        self.mk(tk.Label, dlg, "dim", text=tr("※ この設定は、いま開いている辞書ファイル(カセット)ごとに保存されます"),
                font=self.F(9)).pack()
        tabbar = self.mk(tk.Frame, dlg, "frame")
        tabbar.pack(fill=tk.X, padx=15, pady=(10, 4))
        area = self.mk(tk.Frame, dlg, "frame")
        area.pack(fill=tk.BOTH, expand=True, padx=15)
        frames, buttons = {}, {}

        def show(key):
            for name, frame in frames.items():
                frame.pack_forget()
                buttons[name].config(relief="sunken" if name == key else "flat")
            frames[key].pack(fill=tk.BOTH, expand=True)

        for key, text in (("sort", tr("並び順")), ("pos", tr("品詞")), ("labels", tr("ラベル")),
                          ("font", tr("フォント"))):
            frames[key] = self.mk(tk.Frame, area, "frame")
            buttons[key] = self.mk(tk.Button, tabbar, "button", text=text, relief="flat", padx=16,
                                   command=lambda k=key: show(k))
            buttons[key].pack(side=tk.LEFT, padx=(0, 3))
        self._adv_sort_tab(frames["sort"], work)
        self._adv_list_tab(frames["pos"], work["pos"], DEFAULT_POS_LIST, self._pos_usage,
                           tr("品詞の一覧です。名前を変えると、保存時にその品詞の単語もまとめて更新されます。\n"
                              "一覧から消しても、すでに登録した単語の品詞は変わりません。"))
        self._adv_list_tab(frames["labels"], work["labels"], DEFAULT_PRESET_LABELS, self._label_usage,
                           tr("語義ラベルの「＋プリセット」に出る候補です。名前を変えると、保存時に全語義のラベルもまとめて更新されます。"))
        self._adv_font_tab(frames["font"], work)
        show(tab)

        def save():
            if self._save_advanced(work):
                saved["ok"] = True
                dlg.destroy()

        def cancel():
            if not saved["ok"]:                      # フォントのプレビューを元に戻す
                self.fonts.set_families(*old_fonts)
                self.retag_all()
            dlg.destroy()

        btns = self.mk(tk.Frame, dlg, "frame")
        btns.pack(pady=14)
        self.mk(tk.Button, btns, "accent", text="SAVE & CLOSE", command=save, relief="flat", padx=15,
                font=self.F(10, "bold")).pack(side=tk.LEFT, padx=5)
        self.mk(tk.Button, btns, "neutral", text="CANCEL", command=cancel, relief="flat",
                padx=15).pack(side=tk.LEFT, padx=5)
        dlg.protocol("WM_DELETE_WINDOW", cancel)
        self.show_dialog(dlg)


    # ---------- フォントタブ ----------
    SAMPLE_TEXT = ("Re Dictionary Maker — abc ABC 0123  [ʃ] /rʌn/\n"
                   "りんご・リンゴ・林檎 / 辞書づくり、はじめましょう。\n"
                   "Mixed: apple（りんご）, run（走る）, café（喫茶店）")

    def retag_all(self):
        """フォントの設定が変わったときに、複数行の欄と詳細表示の文字別フォントを付け直す。"""
        for widget in self.fields.values():
            if isinstance(widget, tk.Text):
                self.fonts.retag(widget, 11)
        self.redraw_detail()

    def _adv_font_tab(self, p, work):
        st = work["font"]
        self.mk(tk.Label, p, "dim", font=self.F(9), anchor="w", justify="left", wraplength=760,
                text=tr("英数字と日本語で、別々のフォントを選べます。選ぶとすぐ画面に反映され、[SAVE & CLOSE] で確定します。\n"
                        "※ 画面の部品の仕様上、詳細表示と、意味・例文・メモなどの複数行の欄では2つのフォントを同時に使えますが、"
                        "1行の入力欄・一覧・ボタンでは、下で選んだ方のフォントだけを使います。\n"
                        "※ この設定は、辞書ファイル(カセット)ではなく、アプリ全体に保存されます。")
                ).pack(anchor="w", pady=(0, 6))
        body = self.mk(tk.Frame, p, "frame")
        body.pack(fill=tk.BOTH, expand=True)
        lists = {}

        def build_list(key, title):
            lf = self.mk(tk.LabelFrame, body, "labelframe", text=title, font=self.F(10), relief="solid", bd=1)
            lf.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
            box = self.mk(tk.Frame, lf, "frame")
            box.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
            lb = self.mk(tk.Listbox, box, "list", font=self.F(10), height=9, width=26, relief="solid",
                         borderwidth=1, exportselection=False)
            sb = tk.Scrollbar(box, orient=tk.VERTICAL, command=lb.yview)
            lb.config(yscrollcommand=sb.set)
            lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            sb.pack(side=tk.LEFT, fill=tk.Y)
            lists[key] = lb
            lb.bind("<<ListboxSelect>>", lambda e, k=key: choose(k))

        build_list("latin", tr("英数字のフォント"))
        build_list("cjk", tr("日本語のフォント"))
        auto = tr("(システムにおまかせ)")

        def families():
            return fontfiles.installed_families(self.root)

        def fill():
            fams = families()
            for key, lb in lists.items():
                items = ([auto] if key == "cjk" else []) + fams
                lb.delete(0, tk.END)
                if items:
                    lb.insert(tk.END, *items)
                current = st[key] or (auto if key == "cjk" else "")
                if current in items:
                    i = items.index(current)
                    lb.selection_set(i)
                    lb.see(i)

        def choose(key):
            sel = lists[key].curselection()
            if not sel:
                return
            value = lists[key].get(sel[0])
            st[key] = "" if value == auto else value
            apply_live()

        def apply_live():
            self.fonts.set_families(st["latin"], st["cjk"], st["single"])
            self.retag_all()
            self.fonts.retag(preview, 12)

        opts = self.mk(tk.Frame, p, "frame")
        opts.pack(fill=tk.X, pady=(8, 0))
        var_single = tk.StringVar(value=st["single"])
        self.mk(tk.Label, opts, "dim", text=tr("1行の入力欄・一覧・ボタンの基本フォント:"), font=self.F(9, "bold")
                ).pack(side=tk.LEFT)
        for text, value in ((tr("英数字のフォント"), "latin"), (tr("日本語のフォント"), "cjk")):
            self.mk(tk.Radiobutton, opts, "radio", text=text, variable=var_single, value=value, font=self.F(9),
                    command=lambda: (st.__setitem__("single", var_single.get()), apply_live())
                    ).pack(side=tk.LEFT, padx=8)

        def load_file():
            path = filedialog.askopenfilename(
                parent=p, title=tr("フォントファイルを選ぶ"),
                filetypes=[(tr("フォントファイル"), "*.ttf *.otf *.ttc *.otc"), ("All", "*.*")])
            if not path:
                return
            try:
                name, family = fontfiles.import_font_file(path)
            except fontfiles.FontFileError as e:
                messagebox.showwarning(tr("フォントを読み込めません"), tr(str(e)))
                return
            if name not in st["files"]:
                st["files"].append(name)
            fill()
            answer = messagebox.askyesnocancel(
                tr("フォントを読み込みました"),
                trf("「{family}」を読み込みました。\n\nはい　　　: 英数字のフォントにする\nいいえ　　: 日本語のフォントにする\n"
                    "キャンセル: 一覧に追加するだけ", family=family))
            if answer is not None:
                st["latin" if answer else "cjk"] = family
                fill()
                apply_live()
            self.log(f"Font loaded: {family} (fonts/{name})", "success")

        self.mk(tk.Button, opts, "neutral", text="📂 " + tr("フォントファイル (.ttf / .otf) を読み込む…"), relief="flat",
                padx=10, command=load_file).pack(side=tk.RIGHT)
        self.mk(tk.Label, p, "dim", text=tr("プレビュー"), font=self.F(9, "bold"), anchor="w").pack(anchor="w", pady=(8, 0))
        preview = self.mk(tk.Text, p, "text", font=self.F(12), height=4, wrap="word", relief="flat")
        preview.pack(fill=tk.X)
        preview.insert("1.0", self.SAMPLE_TEXT)
        fill()
        self.fonts.retag(preview, 12)

    # ---------- 並び順タブ ----------
    def _adv_sort_tab(self, p, work):
        sorts = work["sorts"]
        state = {"cur": 0, "loading": False}
        self.mk(tk.Label, p, "dim", font=self.F(9), anchor="w", justify="left", wraplength=760,
                text=tr("自分で並び順を作れます。文字(「ch」「ng」のような複数文字もOK)を、並べたい順に空白区切りで書いてください。"
                        "リストにない文字は、最後に文字コード順で並びます。作った並び順は、設定の「並び順」から選べます。")
                ).pack(anchor="w", pady=(0, 6))
        body = self.mk(tk.Frame, p, "frame")
        body.pack(fill=tk.BOTH, expand=True)
        left = self.mk(tk.Frame, body, "frame")
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        lst = self.mk(tk.Listbox, left, "list", font=self.F(10), width=20, height=14, relief="solid",
                      borderwidth=1, exportselection=False)
        lst.pack(fill=tk.Y, expand=True)
        right = self.mk(tk.Frame, body, "frame")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.mk(tk.Label, right, "dim", text=tr("名前"), font=self.F(9, "bold"), anchor="w").pack(anchor="w")
        name_entry = self.mk(tk.Entry, right, "entry", font=self.F(11), relief="flat")
        name_entry.pack(fill=tk.X, ipady=3, pady=(0, 6))
        self.mk(tk.Label, right, "dim", text=tr("並び順 (空白・改行・「、」区切り)"), font=self.F(9, "bold"),
                anchor="w").pack(anchor="w")
        tokens_text = self.mk(tk.Text, right, "text", font=self.F(11), height=5, wrap="word", relief="flat")
        tokens_text.pack(fill=tk.X, pady=(0, 4))
        var_case = tk.BooleanVar(value=True)
        var_read = tk.BooleanVar(value=False)
        opts = self.mk(tk.Frame, right, "frame")
        opts.pack(fill=tk.X)
        self.mk(tk.Checkbutton, opts, "radio", text=tr("大文字小文字を区別しない"), variable=var_case,
                font=self.F(9), command=lambda: commit()).pack(side=tk.LEFT)
        self.mk(tk.Checkbutton, opts, "radio", text=tr("読み(ふりがな)があれば読みで並べる"), variable=var_read,
                font=self.F(9), command=lambda: commit()).pack(side=tk.LEFT, padx=10)
        helpers = self.mk(tk.Frame, right, "frame")
        helpers.pack(fill=tk.X, pady=4)

        def put_tokens(text):
            tokens_text.delete("1.0", tk.END)
            tokens_text.insert("1.0", text)
            commit()

        def extract():
            chars = sorted({ch for w in self.data_cache for ch in w["term"].casefold() if not ch.isspace()})
            put_tokens(" ".join(chars[:300]))

        for text, command in ((tr("ひらがな50音を入れる"), lambda: put_tokens(HIRAGANA)),
                               (tr("a〜z を入れる"), lambda: put_tokens(ALPHABET)),
                               (tr("辞書の文字から作る"), extract)):
            self.mk(tk.Button, helpers, "button", text=text, relief="flat", padx=8, font=self.F(9),
                    command=command).pack(side=tk.LEFT, padx=(0, 4))
        self.mk(tk.Label, right, "dim", text=tr("プレビュー (この辞書の単語を、この並び順で先頭から20語)"),
                font=self.F(9, "bold"), anchor="w").pack(anchor="w", pady=(6, 0))
        preview = self.mk(tk.Listbox, right, "list", font=self.F(10), height=8, relief="solid", borderwidth=1,
                          exportselection=False)
        preview.pack(fill=tk.BOTH, expand=True)

        def refresh_list():
            lst.delete(0, tk.END)
            for x in sorts:
                lst.insert(tk.END, x["name"] or tr("(名前なし)"))
            if sorts:
                lst.selection_set(state["cur"])

        def refresh_preview():
            preview.delete(0, tk.END)
            if not sorts:
                return
            spec = CartridgeSettings.clean_custom_sort(sorts[state["cur"]])
            if spec is None:
                preview.insert(tk.END, tr("(名前と並び順を入力すると表示されます)"))
                return
            for term in preview_custom_sort(spec, self.data_cache, self.settings):
                preview.insert(tk.END, term)

        def commit(_event=None):
            if state["loading"] or not sorts:
                return
            x = sorts[state["cur"]]
            x["name"] = name_entry.get().strip()
            x["tokens"] = CartridgeSettings.parse_tokens(tokens_text.get("1.0", "end-1c"))
            x["ignore_case"], x["use_reading"] = bool(var_case.get()), bool(var_read.get())
            lst.delete(state["cur"])
            lst.insert(state["cur"], x["name"] or tr("(名前なし)"))
            lst.selection_set(state["cur"])
            refresh_preview()

        def load():
            state["loading"] = True
            name_entry.delete(0, tk.END)
            tokens_text.delete("1.0", tk.END)
            if sorts:
                x = sorts[state["cur"]]
                name_entry.insert(0, x["name"])
                tokens_text.insert("1.0", " ".join(x["tokens"]))
                var_case.set(x["ignore_case"])
                var_read.set(x["use_reading"])
            state["loading"] = False
            refresh_preview()

        def on_select(_e=None):
            sel = lst.curselection()
            if sel and sel[0] != state["cur"]:
                state["cur"] = sel[0]
                load()

        def new_sort(copy_current=False):
            base = (dict(copy.deepcopy(sorts[state["cur"]]), _orig=None, name=sorts[state["cur"]]["name"] + " 2")
                    if copy_current and sorts else
                    {"name": trf("新しい並び順 {n}", n=len(sorts) + 1), "tokens": [], "ignore_case": True,
                     "use_reading": False, "_orig": None})
            sorts.append(base)
            state["cur"] = len(sorts) - 1
            refresh_list()
            load()

        def delete_sort():
            if sorts:
                sorts.pop(state["cur"])
                state["cur"] = max(0, min(state["cur"], len(sorts) - 1))
                refresh_list()
                load()

        btns = self.mk(tk.Frame, left, "frame")
        btns.pack(fill=tk.X, pady=(4, 0))
        for text, command in (("＋", new_sort), (tr("複製"), lambda: new_sort(True)), ("✕", delete_sort)):
            self.mk(tk.Button, btns, "button", text=text, relief="flat", padx=6, command=command).pack(
                side=tk.LEFT, padx=(0, 3))
        lst.bind("<<ListboxSelect>>", on_select)
        name_entry.bind("<KeyRelease>", commit)
        tokens_text.bind("<KeyRelease>", commit)
        refresh_list()
        load()

    # ---------- 品詞・ラベルタブ (共通の一覧エディタ) ----------
    def _pos_usage(self, entry):
        key = entry["orig"] if entry["orig"] is not None else entry["name"]
        return sum(1 for w in self.data_cache if w["pos"] == key)

    def _label_usage(self, entry):
        key = (entry["orig"] if entry["orig"] is not None else entry["name"]).casefold()
        return sum(1 for w in self.data_cache for s in w["senses"]
                   if key in {n.casefold() for n in split_labels(s["labels"])})

    def _adv_list_tab(self, p, entries, defaults, usage, hint):
        sel = {"i": 0}
        self.mk(tk.Label, p, "dim", text=hint, font=self.F(9), anchor="w", justify="left",
                wraplength=760).pack(anchor="w", pady=(0, 6))
        body = self.mk(tk.Frame, p, "frame")
        body.pack(fill=tk.BOTH, expand=True)
        lst = self.mk(tk.Listbox, body, "list", font=self.F(11), width=44, height=14, relief="solid",
                      borderwidth=1, exportselection=False)
        lst.pack(side=tk.LEFT, fill=tk.Y)
        side = self.mk(tk.Frame, body, "frame")
        side.pack(side=tk.LEFT, fill=tk.Y, padx=12)
        entry = self.mk(tk.Entry, side, "entry", font=self.F(11), relief="flat", width=24)
        entry.pack(fill=tk.X, ipady=4, pady=(0, 6))

        def refresh():
            lst.delete(0, tk.END)
            for e in entries:
                renamed = f"   ← {e['orig']}" if e["orig"] is not None and e["orig"] != e["name"] else ""
                lst.insert(tk.END, f"{e['name']}{renamed}    ({trf('使用中 {n}', n=usage(e))})")
            if entries:
                sel["i"] = max(0, min(sel["i"], len(entries) - 1))
                lst.selection_set(sel["i"])

        def on_select(_e=None):
            s = lst.curselection()
            if s:
                sel["i"] = s[0]
                entry.delete(0, tk.END)
                entry.insert(0, entries[s[0]]["name"])

        def add():
            name = entry.get().strip()
            if not name:
                return
            if any(e["name"].casefold() == name.casefold() for e in entries):
                messagebox.showwarning(tr("重複"), trf("「{name}」はすでにあります。", name=name))
                return
            entries.append({"orig": None, "name": name})
            sel["i"] = len(entries) - 1
            entry.delete(0, tk.END)
            refresh()

        def rename():
            name = entry.get().strip()
            if not name or not entries:
                return
            if any(i != sel["i"] and e["name"].casefold() == name.casefold() for i, e in enumerate(entries)):
                messagebox.showwarning(tr("重複"), trf("「{name}」はすでにあります。", name=name))
                return
            entries[sel["i"]]["name"] = name
            refresh()

        def delete():
            if entries:
                entries.pop(sel["i"])
                refresh()

        def move(delta):
            j = sel["i"] + delta
            if entries and 0 <= j < len(entries):
                entries[sel["i"]], entries[j] = entries[j], entries[sel["i"]]
                sel["i"] = j
                refresh()

        def reset():
            if messagebox.askyesno(tr("初期値に戻す"), tr("一覧を初期値に戻しますか?\n(名前の変更の予定は取り消されます。保存するまで確定しません)")):
                entries[:] = [{"orig": d, "name": d} for d in defaults]
                sel["i"] = 0
                refresh()

        for text, command, role in (("＋ " + tr("追加"), add, "accent"), ("✎ " + tr("名前を変更"), rename, "button"),
                                    ("▲", lambda: move(-1), "button"), ("▼", lambda: move(1), "button"),
                                    ("✕ " + tr("一覧から削除"), delete, "button"),
                                    (tr("初期値に戻す"), reset, "neutral")):
            self.mk(tk.Button, side, role, text=text, command=command, relief="flat", padx=8).pack(
                fill=tk.X, pady=2)
        lst.bind("<<ListboxSelect>>", on_select)
        entry.bind("<Return>", lambda e: add())
        refresh()
        on_select()

    # ---------- 保存 ----------
    def _save_advanced(self, work):
        sorts = work["sorts"]
        names = [x["name"].strip() for x in sorts]
        if any(not n for n in names):
            messagebox.showwarning(tr("並び順"), tr("名前が空の並び順があります。"))
            return False
        if len({n.casefold() for n in names}) != len(names):
            messagebox.showwarning(tr("並び順"), tr("同じ名前の並び順があります。"))
            return False
        if any(not x["tokens"] for x in sorts):
            messagebox.showwarning(tr("並び順"), tr("並び順の文字が1つもない並び順があります。"))
            return False
        s = self.settings
        pos_map = {e["orig"]: e["name"] for e in work["pos"] if e["orig"] is not None and e["orig"] != e["name"]}
        label_map = {e["orig"]: e["name"] for e in work["labels"] if e["orig"] is not None and e["orig"] != e["name"]}
        try:
            skipped = self.db_manager.rename_pos(pos_map) if pos_map else []
            for old, new in label_map.items():
                self.db_manager.rename_label(old, new)
            s.pos_list = [e["name"] for e in work["pos"]]
            s.preset_labels = [e["name"] for e in work["labels"]]
            s.custom_sorts = [CartridgeSettings.clean_custom_sort(x) for x in sorts]
            self.db_manager.save_settings()
        except sqlite3.Error as e:
            self.log(f"Settings Error: {e}", "error")
            messagebox.showerror(tr("保存エラー"), str(e))
            return False
        for x in sorts:                                    # 使用中のカスタム並び順の改名に追従
            if x["_orig"] and x["_orig"] != x["name"] and self.sort_mode == CUSTOM_SORT_PREFIX + x["_orig"]:
                self.sort_mode = CUSTOM_SORT_PREFIX + x["name"]
                self.cfg_set("sort_mode", self.sort_mode)
        font = work["font"]
        font["files"] = [n for n in font["files"] if os.path.isfile(os.path.join(fontfiles.fonts_dir(), n))]
        self.fonts.set_families(font["latin"], font["cjk"], font["single"])
        for key, value in (("font_latin", font["latin"]), ("font_cjk", font["cjk"]),
                           ("font_single", font["single"]), ("font_files", font["files"])):
            self.cfg_set(key, value)
        self.retag_all()
        self.data_changed = True
        self.refresh_pos_menu()
        self.refresh_preset_menu()
        self.after_data_changed()
        if self.current_mode == "write":
            self.discard_changes()                         # 品詞名などの変更を、編集中のフォームにも反映
        self.log("Advanced settings saved.", "success")
        if skipped:
            messagebox.showwarning(
                tr("一部の品詞を変更できませんでした"),
                tr("同じ単語・同じ品詞がすでにあるため、次の単語の品詞は変更していません:") + "\n\n"
                + "\n".join(skipped[:15]))
        return True

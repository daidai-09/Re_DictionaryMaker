# -*- coding: utf-8 -*-
"""閲覧画面 (READ モード): 一覧・検索・絞り込み・詳細表示・リンク・履歴・ホバープレビュー。"""
import re
import sqlite3
import tkinter as tk

from .. import media
from ..constants import LINK_PATTERN, MAX_BACKLINKS_SHOWN, RELATION_KINDS
from ..i18n import tr, trf
from ..logic import (blank_sense, build_backlinks, build_relation_index, format_list_entry, label_of, list_label,
                     resolve_link, sense_marker, split_labels, suggest_terms)
from ..search import SearchIndex, highlight_spans, parse_query
from ..sorting import sort_words


class BrowseMixin:
    def effective_sort(self):
        """設定中の並び順。この辞書にないカスタム並び順なら、登録順にする。"""
        return self.sort_mode if self.settings.is_valid_sort(self.sort_mode) else "registered"

    def sort_label(self):
        mode = self.effective_sort()
        for text, value in self.settings.sort_choices():
            if value == mode:
                return text if text.startswith("\u2605") else tr(text)
        return mode

    def reload_data(self):
        self.data_cache = sort_words(self.db_manager.get_all_words(), self.effective_sort(), self.settings)
        self.cache_by_id = {w["id"]: w for w in self.data_cache}
        self.backlinks = build_backlinks(self.data_cache, self.link_match)
        self.relation_index = build_relation_index(self.data_cache)
        self.search_index = SearchIndex(self.data_cache, loose=self.loose_var.get())
        self.refresh_filter_options()

    def after_data_changed(self, select_id=None):
        """DB 変更後: キャッシュ再読込 → 一覧更新 → 詳細の再描画。"""
        self.reload_data()
        self.refresh_list(select_id)
        item = self.cache_by_id.get(self.current_id) if self.current_id is not None else None
        if item:
            self.render_detail(item)
        else:
            self.clear_detail()

    def refresh_list(self, select_id=None):
        if select_id is None:
            select_id = self.current_id
        if self.search_index.loose != self.loose_var.get():
            self.search_index = SearchIndex(self.data_cache, loose=self.loose_var.get())
        self.current_query = parse_query(self.search_var.get(), self.regex_var.get(), self.loose_var.get())
        ids = self.link_filter[1] if self.link_filter else None
        items = self.search_index.filter(
            self.current_query, self.search_field.get(), self.search_mode.get(),
            pos=self._filter_value(self.pos_filter), label=self._filter_value(self.label_filter),
            tag=self._filter_value(self.tag_filter), favorite_only=self.fav_only.get(), ids=ids)
        self.display_items = items
        self.listbox.delete(0, tk.END)
        if items:
            self.listbox.insert(tk.END, *[list_label(w) for w in items])
        for i, w in enumerate(items):
            if w["id"] == select_id:
                self.listbox.selection_set(i)
                self.listbox.activate(i)
                self.listbox.see(i)
                break
        self.update_count_label()
        self.update_order_buttons()
        self.update_suggestions()

    def filters_active(self):
        return (bool(self.link_filter) or bool(self.search_var.get().strip()) or self.fav_only.get()
                or bool(self._filter_value(self.pos_filter)) or bool(self._filter_value(self.label_filter))
                or bool(self._filter_value(self.tag_filter)))

    def update_count_label(self):
        total, shown = len(self.data_cache), len(self.display_items)
        text = f"{shown} / {total} words" if self.filters_active() else f"{total} words"
        if self.link_filter:
            text = f"🔗 {self.link_filter[0]}   {text}"
        if self.current_query.error:
            text += "   ⚠ " + tr("正規表現が正しくありません")
        self.lbl_count.config(text=f"{text}    [Sort: {self.sort_label()}]")

    def order_enabled(self):
        return self.effective_sort() == "registered" and not self.filters_active()

    def update_order_buttons(self):
        state = "normal" if self.order_enabled() else "disabled"
        self.btn_up.config(state=state)
        self.btn_down.config(state=state)

    def _move(self, delta):
        if not self.order_enabled():
            self.log("Manual ordering works only in 登録順 with no search/filter.", "warn")
            return
        sel = self.listbox.curselection()
        if not sel:
            return
        item = self.display_items[sel[0]]
        try:
            moved = self.db_manager.move_word(item["id"], delta)
        except sqlite3.Error as e:
            self.log(f"Move Error: {e}", "error")
            return
        if moved:
            self.after_data_changed(select_id=item["id"])

    # ---------- 検索 ----------
    # ---------- 絞り込み (品詞・ラベル)・もしかして ----------
    def _filter_value(self, var):
        value = var.get()
        return "" if value == self.ALL else value

    def reset_filters(self):
        self.pos_filter.set(self.ALL)
        self.label_filter.set(self.ALL)
        self.tag_filter.set(self.ALL)
        self.fav_only.set(False)

    def _set_filter(self, var, value):
        var.set(value)
        self.refresh_list()

    def _fill_option_menu(self, option_menu, var, values):
        if var.get() not in values:
            var.set(self.ALL)
        menu = option_menu["menu"]
        menu.delete(0, "end")
        for value in values:
            menu.add_command(label=value, command=lambda v=value: self._set_filter(var, v))

    def refresh_filter_options(self):
        """辞書に実際にある品詞・ラベル・タグだけを、絞り込みメニューの選択肢にする。"""
        present = {w["pos"] for w in self.data_cache if w["pos"]}
        pos_list = self.settings.pos_list
        pos_values = [self.ALL] + [p for p in pos_list if p in present] + sorted(present - set(pos_list))
        labels, tags = {}, {}
        for w in self.data_cache:
            for s in w["senses"]:
                for name in split_labels(s["labels"]):
                    labels.setdefault(name.casefold(), name)
            for name in w["tags"]:
                tags.setdefault(name.casefold(), name)
        label_values = [self.ALL] + sorted(labels.values(), key=str.casefold)
        tag_values = [self.ALL] + sorted(tags.values(), key=str.casefold)
        self._fill_option_menu(self.pos_filter_menu, self.pos_filter, pos_values)
        self._fill_option_menu(self.label_filter_menu, self.label_filter, label_values)
        self._fill_option_menu(self.tag_filter_menu, self.tag_filter, tag_values)

    def update_suggestions(self):
        """検索結果が0件のとき、綴りの近い単語を「もしかして」として並べる。"""
        query = self.search_var.get().strip()
        names = []
        if (not self.display_items and len(query) >= 2 and not self.link_filter
                and self.search_field.get() in ("term", "all")):
            names = suggest_terms(self.data_cache, query)
        if names == self._suggest_current:
            return
        self._suggest_current = names
        for widget in self.suggest_widgets:
            widget.destroy()
        self.suggest_widgets = []
        if not names:
            self.suggest_frame.pack_forget()
            return
        label = self.mk(tk.Label, self.suggest_frame, "dim", text=tr("もしかして:"), font=self.F(9))
        label.pack(side=tk.LEFT, padx=(0, 6))
        self.suggest_widgets.append(label)
        for name in names:
            btn = self.mk(tk.Button, self.suggest_frame, "button", text=name, relief="flat", padx=8,
                          font=self.F(9), command=lambda n=name: self.apply_suggestion(n))
            btn.pack(side=tk.LEFT, padx=(0, 4))
            self.suggest_widgets.append(btn)
        self.suggest_frame.pack(fill=tk.X, after=self.search_frame, pady=(2, 0))

    def apply_suggestion(self, name):
        self.search_var.set(name)

    SEARCH_DELAY_MS = 120

    def on_search_changed(self, *_):
        """キー入力ごとに検索し直すと重いので、入力が一瞬止まってから検索する。"""
        self.link_filter = None
        self._cancel_job("_search_job")
        self._search_job = self.root.after(self.SEARCH_DELAY_MS, self.run_search)

    def run_search(self):
        self._search_job = None
        self.refresh_list()
        self.redraw_detail()      # ヒット箇所の強調を更新

    def on_search_options_changed(self):
        self.update_search_option_state()
        self.link_filter = None
        self.refresh_list()
        self.redraw_detail()

    def update_search_option_state(self):
        # In/Start/End は単語を対象にするときだけ有効
        state = "normal" if self.search_field.get() in ("term", "all") else "disabled"
        for rb in self.mode_radios:
            rb.config(state=state)

    def clear_search(self):
        if self.current_mode != "read":
            return
        self.link_filter = None
        self._cancel_job("_search_job")
        self.reset_filters()
        self.search_var.set("")
        self.refresh_list()
        self.entry_search.focus_set()

    def select_index(self, idx):
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(idx)
        self.listbox.activate(idx)
        self.listbox.see(idx)
        self.show_detail()

    def on_search_down(self, _event):
        if self.listbox.size() > 0:
            sel = self.listbox.curselection()
            self.select_index(sel[0] if sel else 0)
            self.listbox.focus_set()
        return "break"

    def on_search_enter(self, _event):
        if self.listbox.size() > 0:
            sel = self.listbox.curselection()
            self.select_index(sel[0] if sel else 0)
        return "break"

    def on_list_up(self, _event):
        sel = self.listbox.curselection()
        if sel and sel[0] == 0:
            self.entry_search.focus_set()
            return "break"
        return None

    # ---------- 詳細表示・リンク ----------
    def show_detail(self, _event=None):
        sel = self.listbox.curselection()
        if not sel or sel[0] >= len(self.display_items):
            return
        self.render_detail(self.display_items[sel[0]])









    def apply_highlight(self):
        """検索語のヒット箇所を色付けする (【…】の見出し部分は除く)。"""
        query = self.current_query
        if (query.empty and not query.error) or self.search_field.get() == "term":
            return
        dt = self.detail_text
        content = dt.get("1.0", "end-1c")
        titles = [m.span() for m in re.finditer(r"【[^】\n]*】", content)]
        for start, end in highlight_spans(content, query):
            if any(start < t_end and end > t_start for t_start, t_end in titles):
                continue
            dt.tag_add("hit", f"1.0+{start}c", f"1.0+{end}c")



    def render_detail(self, item):
        c = self.colors
        self.hover.cancel()
        self.current_id = item["id"]
        self.lbl_detail_term.config(text=("\u2605 " if item["favorite"] else "") + item["term"])
        self.btn_fav.config(text="\u2605" if item["favorite"] else "\u2606")
        dt = self.detail_text
        dt.config(state="normal", cursor="")
        dt.delete("1.0", tk.END)
        for widget in self._detail_widgets:
            widget.destroy()
        self._detail_widgets = []
        for tag in dt.tag_names():
            if tag.startswith("link_"):
                dt.tag_delete(tag)
        self._link_counter = 0
        dt.tag_config("hyperlink", foreground=c["link_fg"], underline=True)
        dt.tag_config("hyperlink_missing", foreground=c["link_missing_fg"], underline=True)
        dt.tag_config("hit", background=c["hit_bg"])
        # [ ] はユーザーが書いた意味・例文・メモの中だけをリンクとして扱う (発音の [ˈrʌn] などは対象外)
        if item["reading"]:
            dt.insert(tk.END, f"【{tr('読み')}】 {item['reading']}\n")
        dt.insert(tk.END, f"【{tr('発音')}】 {item['pronunciation']}\n【{tr('品詞')}】 {item['pos']}\n")
        if item["tags"]:
            dt.insert(tk.END, f"【{tr('タグ')}】 " + "  ".join("#" + t for t in item["tags"]) + "\n")
        dt.insert(tk.END, "\n")
        senses = item["senses"]
        if len(senses) <= 1:
            sense = senses[0] if senses else blank_sense()
            dt.insert(tk.END, f"【{tr('意味')}】\n")
            self.insert_labels(sense)
            self.insert_with_links(sense["meaning"])
            dt.insert(tk.END, f"\n\n【{tr('例文')}】\n")
            for j, ex in enumerate(sense["examples"]):
                if j:
                    dt.insert(tk.END, "\n")
                dt.insert(tk.END, "・")
                self.insert_with_links(ex["text"])
                if ex["translation"].strip():
                    dt.insert(tk.END, "\n　→ ")
                    self.insert_with_links(ex["translation"])
        else:
            dt.insert(tk.END, f"【{tr('語義')}】\n")
            for n, sense in enumerate(senses, 1):
                dt.insert(tk.END, f"{sense_marker(n)} ")
                self.insert_labels(sense)
                self.insert_with_links(sense["meaning"])
                for ex in sense["examples"]:
                    dt.insert(tk.END, f"\n　{tr('例')}) ")
                    self.insert_with_links(ex["text"])
                    if ex["translation"].strip():
                        dt.insert(tk.END, "\n　　→ ")
                        self.insert_with_links(ex["translation"])
                if n < len(senses):
                    dt.insert(tk.END, "\n\n")
        self.insert_relations(item)
        if item["note"].strip():
            dt.insert(tk.END, f"\n\n【{tr('語源・メモ')}】\n")
            self.insert_with_links(item["note"])
        self.insert_media(item)
        self.insert_backlinks(item)
        self.fonts.retag(dt, 11)           # 英数字・日本語を、それぞれ設定のフォントで表示
        self.apply_highlight()
        dt.config(state="disabled")
        self.update_history_buttons()

    def _bind_link(self, tag, on_click, preview):
        """リンクのクリック・手のカーソル・ホバープレビューをまとめて設定する。"""
        dt = self.detail_text
        dt.tag_bind(tag, "<Button-1>", lambda e: (self.hover.cancel(), on_click()))
        dt.tag_bind(tag, "<Enter>", lambda e: (dt.config(cursor="hand2"),
                                               self.hover.schedule(e.x_root, e.y_root, preview)))
        dt.tag_bind(tag, "<Leave>", lambda e: (dt.config(cursor=""), self.hover.cancel()))

    def _next_link_tag(self):
        tag = f"link_{self._link_counter}"
        self._link_counter += 1
        return tag

    def insert_with_links(self, text):
        dt = self.detail_text
        last = 0
        for m in LINK_PATTERN.finditer(text):
            dt.insert(tk.END, text[last:m.start()])
            last = m.end()
            word = m.group(1).strip()
            if not word:
                dt.insert(tk.END, m.group(0))
                continue
            found = bool(resolve_link(self.data_cache, word, self.link_match))
            tag = self._next_link_tag()
            dt.insert(tk.END, word, ("hyperlink" if found else "hyperlink_missing", tag))
            self._bind_link(tag, lambda w=word: self.follow_link(w), lambda w=word: self.preview_for_link(w))
        dt.insert(tk.END, text[last:])

    # ---------- ホバープレビュー ----------
    @staticmethod
    def _short(text, limit):
        text = " ".join(text.split())
        return text if len(text) <= limit else text[:limit] + "…"

    def preview_text(self, w, limit=3):
        title = format_list_entry(w) + (f"   {w['reading']}" if w["reading"] else "")
        senses = [s for s in w["senses"] if s["meaning"].strip()][:limit]
        lines = [(f"{sense_marker(n)} " if len(w["senses"]) > 1 else "") + self._short(s["meaning"], 90)
                 for n, s in enumerate(senses, 1)]
        if len(w["senses"]) > limit:
            lines.append("…")
        return title, "\n".join(lines)

    def preview_for_ids(self, ids):
        words = [self.cache_by_id[i] for i in ids if i in self.cache_by_id]
        if not words:
            return None
        if len(words) == 1:
            return self.preview_text(words[0])
        body = "\n".join(f"・{format_list_entry(w)}: " + self._short(
            next((s["meaning"] for s in w["senses"] if s["meaning"].strip()), ""), 50) for w in words[:5])
        return trf("{n} 件の候補", n=len(words)), body

    def preview_for_link(self, word):
        candidates = resolve_link(self.data_cache, word, self.link_match)
        if candidates:
            return self.preview_for_ids([w["id"] for w in candidates])
        return word, tr("未登録です。クリックすると、この名前で新規登録できます。")

    def insert_labels(self, sense):
        names = split_labels(sense["labels"])
        if names:
            self.detail_text.insert(tk.END, "〔" + "・".join(names) + "〕")

    def insert_relations(self, item):
        """同義語・対義語・関連語。他の項目から登録されたものも含めて表示する (クリックで移動)。"""
        entries = self.relation_index.get(item["id"], [])
        dt = self.detail_text
        for kind_label, kind in RELATION_KINDS:
            group = [e for e in entries if e["kind"] == kind]
            if not group:
                continue
            dt.insert(tk.END, f"\n\n【{tr(kind_label)}】 ")
            for i, e in enumerate(group):
                if i:
                    dt.insert(tk.END, "、")
                tag = self._next_link_tag()
                other = self.cache_by_id.get(e["word_id"]) if e["word_id"] is not None else None
                if other is not None:
                    dt.insert(tk.END, format_list_entry(other), ("hyperlink", tag))
                    self._bind_link(tag, lambda i=other["id"]: self.navigate_to(i),
                                    lambda i=other["id"]: self.preview_for_ids([i]))
                else:
                    dt.insert(tk.END, e["name"], ("hyperlink_missing", tag))
                    self._bind_link(tag, lambda n=e["name"]: self.register_from_link(n),
                                    lambda n=e["name"]: self.preview_for_link(n))

    def insert_backlinks(self, item):
        """この単語を [ ] で参照している項目の一覧 (クリックで移動)。"""
        refs = self.backlinks.get(item["id"], [])
        if not refs:
            return
        dt = self.detail_text
        dt.insert(tk.END, f"\n\n【{tr('この語を参照している項目')}】({len(refs)})\n")
        for sid in refs[:MAX_BACKLINKS_SHOWN]:
            source = self.cache_by_id.get(sid)
            if source is None:
                continue
            tag = self._next_link_tag()
            dt.insert(tk.END, "・")
            dt.insert(tk.END, format_list_entry(source), ("hyperlink", tag))
            dt.insert(tk.END, "\n")
            self._bind_link(tag, lambda i=sid: self.navigate_to(i), lambda i=sid: self.preview_for_ids([i]))
        if len(refs) > MAX_BACKLINKS_SHOWN:
            dt.insert(tk.END, trf("…ほか {n} 件", n=len(refs) - MAX_BACKLINKS_SHOWN) + "\n")

    # ---------- 添付 (画像・音声) の表示 ----------
    def insert_media(self, item):
        if not item["media"]:
            return
        dt, c = self.detail_text, self.colors
        dt.insert(tk.END, f"\n\n【{tr('メディア')}】\n")
        for m in item["media"]:
            caption = m["caption"] or m["filename"]
            data = self.db_manager.get_media_data(m["id"])
            if m["kind"] == "image":
                photo = media.make_photo(data, 220) if data else None
                if photo is None:
                    dt.insert(tk.END, f"🖼 {caption}\n")
                    continue
                label = tk.Label(dt, image=photo, bg=c["bg"], bd=0, cursor="hand2")
                label.image = photo
                label.bind("<Button-1>", lambda e, d=data, n=m["filename"]: self.show_image_viewer(d, n))
                dt.window_create(tk.END, window=label, padx=4, pady=4)
                self._detail_widgets.append(label)
                dt.insert(tk.END, f" {caption}\n")
            else:
                tag = self._next_link_tag()
                dt.insert(tk.END, f"🔊 {caption}  ▶", ("hyperlink", tag))
                dt.insert(tk.END, "\n")
                self._bind_link(tag, lambda d=data, n=m["filename"]: self.play_media_data(d, n), lambda: None)

    def show_image_viewer(self, data, name):
        photo = media.make_photo(data, 900)
        if photo is None:
            return
        win = tk.Toplevel(self.root)
        win.title(name)
        win.transient(self.root)
        label = tk.Label(win, image=photo, cursor="hand2")
        label.image = photo
        label.pack()
        for widget in (win, label):
            widget.bind("<Button-1>", lambda e: win.destroy())
        win.bind("<Escape>", lambda e: win.destroy())

    def toggle_favorite(self):
        item = self.cache_by_id.get(self.current_id) if self.current_id is not None else None
        if item is None:
            return
        try:
            self.db_manager.set_favorite(item["id"], not item["favorite"])
        except sqlite3.Error as e:
            self.log(f"Favorite Error: {e}", "error")
            return
        self.data_changed = True
        self.after_data_changed(select_id=item["id"])

    def clear_detail(self):
        self.current_id = None
        self.lbl_detail_term.config(text="")
        self.detail_text.config(state="normal")
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.config(state="disabled")
        self.update_history_buttons()

    def redraw_detail(self):
        item = self.cache_by_id.get(self.current_id) if self.current_id is not None else None
        if item:
            self.render_detail(item)

    def follow_link(self, word):
        candidates = resolve_link(self.data_cache, word, self.link_match)
        if not candidates:
            self.register_from_link(word)
            return
        if len(candidates) == 1:
            self.navigate_to(candidates[0]["id"])
            self.log(f"Jumped to: {candidates[0]['term']}", "info")
            return
        if self.current_id is not None:
            self.back_stack.append(self.current_id)
            self.fwd_stack.clear()
        self.reset_filters()
        self.search_var.set("")
        self.link_filter = (word, {w["id"] for w in candidates})
        self.refresh_list(select_id=candidates[0]["id"])
        self.render_detail(candidates[0])
        self.log(f"Link '{word}': {len(candidates)} candidates", "info")

    def show_word(self, word_id):
        """検索・絞り込みを解除して、指定の単語を選択・表示する。"""
        item = self.cache_by_id.get(word_id)
        if item is None:
            return False
        self.link_filter = None
        self.reset_filters()
        self.search_var.set("")
        self.refresh_list(select_id=word_id)
        self.render_detail(item)
        return True

    def navigate_to(self, word_id):
        """履歴に積みながら指定の単語へ移動する。"""
        if word_id not in self.cache_by_id:
            return
        if self.current_id is not None and self.current_id != word_id:
            self.back_stack.append(self.current_id)
            self.fwd_stack.clear()
        self.show_word(word_id)

    def begin_new_entry(self, name, return_id, tab="senses"):
        """指定の単語名で、新規登録フォームを開く。登録後は return_id の単語へ戻れる。"""
        self.enter_write_mode(None, tab=tab)
        self.clear_form()
        self.set_field("term", name)
        self.pending_return_id = return_id
        self.update_return_button()
        self.fields["meaning"].focus_set()
        self.log(f"New entry: {name}", "info")

    def register_from_link(self, word):
        """辞書にない単語 (赤字リンク) をクリック → その単語名で新規登録フォームを開く。"""
        source_id = self.current_id
        if source_id is not None:
            self.back_stack.append(source_id)
            self.fwd_stack.clear()
        self.begin_new_entry(word.strip(), source_id)

    def update_return_button(self):
        source = self.cache_by_id.get(self.pending_return_id) if self.pending_return_id is not None else None
        if source:
            self.btn_return.config(text=f"↩ Back to 「{source['term']}」")
            self.btn_return.pack(side=tk.RIGHT)
        else:
            self.btn_return.pack_forget()

    def return_from_new(self):
        """赤字リンクから登録した後、元の単語の閲覧画面へ戻る。"""
        if self.current_mode == "write" and not self.confirm_discard(tr("閲覧画面へ戻る")):
            return
        target = self.pending_return_id
        self.pending_return_id = None
        self.update_return_button()
        if target is not None and target in self.cache_by_id:
            if self.back_stack and self.back_stack[-1] == target:
                self.back_stack.pop()
            if self.current_id is not None and self.current_id != target:
                self.fwd_stack.append(self.current_id)
            self.enter_read_mode()
            self.show_word(target)
        else:
            self.enter_read_mode()

    def history_back(self):
        if self.current_mode != "read":
            return
        while self.back_stack:
            target = self.back_stack.pop()
            if target in self.cache_by_id:
                if self.current_id is not None:
                    self.fwd_stack.append(self.current_id)
                self.show_word(target)
                return
        self.update_history_buttons()

    def history_forward(self):
        if self.current_mode != "read":
            return
        while self.fwd_stack:
            target = self.fwd_stack.pop()
            if target in self.cache_by_id:
                if self.current_id is not None:
                    self.back_stack.append(self.current_id)
                self.show_word(target)
                return
        self.update_history_buttons()

    def update_history_buttons(self):
        self.btn_back.config(state="normal" if self.back_stack else "disabled")
        self.btn_fwd.config(state="normal" if self.fwd_stack else "disabled")


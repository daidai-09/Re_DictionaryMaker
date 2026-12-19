# -*- coding: utf-8 -*-
"""ダイアログ: カセット(辞書DB)メニュー、書き出し・取り込み、健康診断、設定。"""
import csv
import io
import json
import os
import sqlite3
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

from ..backup import auto_backup, backup_dir
from ..constants import (BACKUP_CHOICES, HEALTH_CATEGORIES, LANGUAGES, LINK_MODES, MAX_FONT_SIZE,
                         MAX_RECENT_DBS, MIN_FONT_SIZE, SHOWN_RECENT_DBS, SPLASH_STYLES)
from ..database import DatabaseManager
from ..formats import (CsvFormatError, ImportFormatError, build_export_payload, decode_csv_bytes,
                       parse_csv_rows, parse_export_payload, words_to_csv_rows)
from ..htmlexport import build_html
from ..i18n import tr, trf
from ..logic import run_health_check
from ..paths import resolve_db_path, same_path, to_config_path


class DialogsMixin:
    def make_dialog(self, title):
        dlg = tk.Toplevel(self.root)
        dlg.title(title)
        dlg.transient(self.root)
        dlg.resizable(False, False)
        self.themer.register(dlg, "frame")
        return dlg

    def show_dialog(self, dlg):
        dlg.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dlg.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        try:
            dlg.wait_visibility()
            dlg.grab_set()
        except tk.TclError:
            pass

    # ---------- カセット (DB) メニュー ----------
    def open_db_menu(self):
        dlg = self.make_dialog("Cartridge Menu")
        pad = {"pady": 2}
        btn = {"relief": "flat", "width": 28, "font": self.F(10)}

        self.mk(tk.Label, dlg, "label", text="CARTRIDGE SYSTEM", font=self.F(14, "bold")).pack(pady=(15, 5))
        self.mk(tk.Label, dlg, "accent_label", text=f"MOUNTED: {os.path.basename(self.db_manager.db_path)}",
                font=self.F(10)).pack()

        def section(title):
            self.mk(tk.Label, dlg, "dim", text="-------------------", font=self.F(10)).pack(pady=(8, 0))
            self.mk(tk.Label, dlg, "label", text=title, font=self.F(10, "bold")).pack(pady=3)

        def action(func):
            return lambda: func(dlg)

        section("[SWITCH / NEW]")
        self.mk(tk.Button, dlg, "button", text="🆕 CREATE NEW DB", command=action(self.menu_new_db), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="📂 LOAD EXISTING DB", command=action(self.menu_load_db), **btn).pack(**pad)

        recent = self.recent_candidates()
        if recent:
            section("[RECENT]")
            for path in recent:
                self.mk(tk.Button, dlg, "button", text=os.path.basename(path),
                        command=lambda p=path: self.menu_open_recent(dlg, p), **btn).pack(**pad)

        section("[BACKUP]")
        self.mk(tk.Button, dlg, "button", text=tr("🛟 BACKUP NOW (今すぐバックアップ)"),
                command=action(self.menu_backup_now), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="📁 OPEN BACKUP FOLDER",
                command=action(self.menu_open_backup_folder), **btn).pack(**pad)

        section("[EXPORT / IMPORT]")
        self.mk(tk.Button, dlg, "button", text="📤 EXPORT TO JSON", command=action(self.menu_export_json), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="💾 EXPORT TO DB (COPY)", command=action(self.menu_export_db), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="🖨 EXPORT TO HTML (PRINT)", command=action(self.menu_export_html), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="📄 EXPORT TO CSV (EXCEL)", command=action(self.menu_export_csv), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="📥 IMPORT (Re Dictionary Maker JSON)", command=action(self.menu_import_json), **btn).pack(**pad)
        self.mk(tk.Button, dlg, "button", text="📥 IMPORT FROM CSV", command=action(self.menu_import_csv), **btn).pack(**pad)

        self.mk(tk.Button, dlg, "accent", text="CLOSE", command=dlg.destroy, relief="flat",
                padx=10).pack(pady=15)
        self.show_dialog(dlg)

    def menu_new_db(self, dlg):
        path = filedialog.asksaveasfilename(
            parent=dlg, title="Create New Cartridge", defaultextension=".db",
            filetypes=[("DB Files", "*.db")], confirmoverwrite=False)
        if path:
            dlg.destroy()
            self.switch_db(path)

    def menu_load_db(self, dlg):
        path = filedialog.askopenfilename(
            parent=dlg, title="Load Cartridge", filetypes=[("DB Files", "*.db"), ("All", "*.*")])
        if path:
            dlg.destroy()
            self.switch_db(path)

    def menu_open_recent(self, dlg, path):
        dlg.destroy()
        self.switch_db(path)

    def menu_backup_now(self, dlg):
        dlg.destroy()
        stem = os.path.splitext(os.path.basename(self.db_manager.db_path))[0]
        path = os.path.join(backup_dir(self.db_manager.db_path), f"{stem}_{datetime.now():%Y%m%d_%H%M%S}.db")
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            self.db_manager.backup_to(path)
            self.log(f"Backup created: {os.path.basename(path)}", "success")
        except (OSError, sqlite3.Error) as e:
            self.log(f"Backup Error: {e}", "error")
            messagebox.showerror(tr("バックアップエラー"), str(e))

    def menu_open_backup_folder(self, dlg):
        dlg.destroy()
        folder = backup_dir(self.db_manager.db_path)
        os.makedirs(folder, exist_ok=True)
        try:
            webbrowser.open(Path(folder).resolve().as_uri())
        except (webbrowser.Error, OSError) as e:
            self.log(f"Could not open folder: {e}", "warn")

    def run_auto_backup(self, db, reason):
        """設定が Y のときだけ。失敗してもアプリは止めない。"""
        if self.sys_config.get("auto_backup") != "Y":
            return
        path, why = auto_backup(db, self.sys_config.get("backup_keep"))
        if path:
            self.log(f"Auto backup ({reason}): {os.path.basename(path)}", "info")
        elif why.startswith("error"):
            self.log(f"Auto backup failed: {why}", "warn")

    def default_export_name(self, ext):
        stem = os.path.splitext(os.path.basename(self.db_manager.db_path))[0]
        return f"{stem}_{datetime.now():%Y%m%d}{ext}"

    def menu_export_json(self, dlg):
        path = filedialog.asksaveasfilename(
            parent=dlg, title="Export to JSON", defaultextension=".json",
            initialfile=self.default_export_name(".json"), filetypes=[("JSON Files", "*.json")])
        if not path:
            return
        dlg.destroy()
        try:
            payload = build_export_payload(self.db_manager.export_words(),
                                           os.path.basename(self.db_manager.db_path))
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            self.log(f"Exported {payload['count']} words to JSON: {os.path.basename(path)}", "success")
        except (OSError, sqlite3.Error) as e:
            self.log(f"Export Error: {e}", "error")
            messagebox.showerror(tr("書き出しエラー"), str(e))

    def menu_export_db(self, dlg):
        path = filedialog.asksaveasfilename(
            parent=dlg, title="Export to New DB (Backup)", defaultextension=".db",
            initialfile=self.default_export_name(".db"), filetypes=[("DB Files", "*.db")])
        if not path:
            return
        dlg.destroy()
        try:
            self.db_manager.backup_to(path)
            self.log(f"Exported DB Copy: {os.path.basename(path)}", "success")
        except (OSError, ValueError, sqlite3.Error) as e:
            self.log(f"Export Error: {e}", "error")
            messagebox.showerror(tr("書き出しエラー"), str(e))

    # ---------- 健康診断 ----------
    def open_health_dialog(self):
        result = run_health_check(self.data_cache, self.link_match)
        dlg = self.make_dialog("Health Check")
        self.mk(tk.Label, dlg, "label", text=tr("HEALTH CHECK  (辞書の健康診断)"),
                font=self.F(14, "bold")).pack(pady=(15, 3))
        issues = sum(len(v) for k, v in result.items() if k != "isolated")
        self.mk(tk.Label, dlg, "dim", text=trf("{n} words / 要確認 {issues} 件 (孤立語は参考情報)", n=len(self.data_cache), issues=issues),
                font=self.F(9)).pack()
        body = self.mk(tk.Frame, dlg, "frame")
        body.pack(padx=15, pady=10)
        cat_list = self.mk(tk.Listbox, body, "list", font=self.F(10), width=34, height=10,
                           exportselection=False, relief="solid", borderwidth=1)
        cat_list.pack(side=tk.LEFT, fill=tk.Y)
        item_list = self.mk(tk.Listbox, body, "list", font=self.F(10), width=58, height=10,
                            exportselection=False, relief="solid", borderwidth=1)
        item_list.pack(side=tk.LEFT, padx=(10, 0))
        info = self.mk(tk.Label, dlg, "dim", text="", font=self.F(9), wraplength=700, justify="left", anchor="w")
        info.pack(fill=tk.X, padx=15)
        for key, title in HEALTH_CATEGORIES:
            cat_list.insert(tk.END, f"{tr(title)} ({len(result[key])})")
        state = {"key": None, "items": []}

        def show_category(_e=None):
            sel = cat_list.curselection()
            if not sel:
                return
            state["key"] = HEALTH_CATEGORIES[sel[0]][0]
            state["items"] = result[state["key"]]
            item_list.delete(0, tk.END)
            for entry in state["items"]:
                item_list.insert(tk.END, entry["label"])
            info.config(text="")

        def show_item(_e=None):
            sel = item_list.curselection()
            if not sel or state["key"] != "missing_links":
                return
            entry = state["items"][sel[0]]
            names = [self.cache_by_id[i]["term"] for i in entry["sources"] if i in self.cache_by_id]
            info.config(text=tr("参照元: ") + "、".join(names[:10]) + ("…" if len(names) > 10 else ""))

        def open_selected(_e=None):
            sel = item_list.curselection()
            if not sel:
                return
            entry, key = state["items"][sel[0]], state["key"]
            dlg.destroy()
            self.open_health_item(key, entry)

        cat_list.bind("<<ListboxSelect>>", show_category)
        item_list.bind("<<ListboxSelect>>", show_item)
        item_list.bind("<Double-Button-1>", open_selected)
        btns = self.mk(tk.Frame, dlg, "frame")
        btns.pack(pady=12)
        self.mk(tk.Button, btns, "accent", text=tr("OPEN / 登録"), command=open_selected, relief="flat", padx=15,
                font=self.F(10, "bold")).pack(side=tk.LEFT, padx=5)
        self.mk(tk.Button, btns, "neutral", text="CLOSE", command=dlg.destroy, relief="flat",
                padx=15).pack(side=tk.LEFT, padx=5)
        cat_list.selection_set(0)
        show_category()
        self.show_dialog(dlg)

    def open_health_item(self, key, entry):
        """未登録リンクなら、その単語名で新規登録へ。それ以外は、その単語を開く。"""
        if self.current_mode == "write" and not self.confirm_discard(tr("別の項目を開く")):
            return
        if key == "missing_links":
            sources = [i for i in entry["sources"] if i in self.cache_by_id]
            self.begin_new_entry(entry["term"], sources[0] if sources else None)
            return
        word_id = entry.get("word_id")
        if word_id in self.cache_by_id:
            if self.current_mode != "read":
                self.enter_read_mode()
            self.show_word(word_id)

    # ---------- CSV ----------
    def menu_export_csv(self, dlg):
        path = filedialog.asksaveasfilename(
            parent=dlg, title="Export to CSV", defaultextension=".csv",
            initialfile=self.default_export_name(".csv"), filetypes=[("CSV Files", "*.csv")])
        if not path:
            return
        dlg.destroy()
        try:
            words = self.db_manager.get_all_words()
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerows(words_to_csv_rows(words))
        except (OSError, sqlite3.Error, csv.Error) as e:
            self.log(f"CSV Export Error: {e}", "error")
            messagebox.showerror(tr("書き出しエラー"), str(e))
            return
        self.log(f"Exported {len(words)} words to CSV: {os.path.basename(path)}", "success")

    def menu_import_csv(self, dlg):
        path = filedialog.askopenfilename(
            parent=dlg, title="Import CSV", filetypes=[("CSV Files", "*.csv"), ("All", "*.*")])
        if path:
            dlg.destroy()
            self.import_csv(path)

    def import_csv(self, path):
        name = os.path.basename(path)
        try:
            with open(path, "rb") as f:
                text = decode_csv_bytes(f.read())
            words, warnings = parse_csv_rows(list(csv.reader(io.StringIO(text, newline=""))), self.settings.pos_list)
        except CsvFormatError as e:
            shown = e.errors[:10] + ([trf("…ほか {n} 件", n=len(e.errors) - 10)] if len(e.errors) > 10 else [])
            self.log(f"CSV rejected ({name}): {len(e.errors)} problem(s)", "error")
            messagebox.showerror(tr("CSVを取り込めません"), tr("次の問題を直してから、もう一度お試しください。\n\n") + "\n".join(shown))
            return False
        except (OSError, csv.Error) as e:
            self.log(f"CSV Import Error ({name}): {e}", "error")
            messagebox.showerror(tr("読み込めません"), trf("CSVファイルを読み込めませんでした。\n\n{e}", e=e))
            return False
        return self.run_import(words, name, warnings)

    def menu_export_html(self, dlg):
        dlg.destroy()
        self.open_html_export_dialog()

    def open_html_export_dialog(self):
        dlg = self.make_dialog("Export to HTML")
        self.mk(tk.Label, dlg, "label", text=tr("HTML / 印刷用の書き出し"), font=self.F(14, "bold")).pack(pady=15)
        var_sort = tk.StringVar(value=self.sys_config.get("html_sort"))
        var_cols = tk.StringVar(value=self.sys_config.get("html_columns"))
        var_back = tk.StringVar(value="1" if self.sys_config.get("html_backlinks") else "0")
        var_media = tk.StringVar(value="1")
        if not self.settings.is_valid_sort(var_sort.get()):
            var_sort.set("alpha")

        def group(title, options, var):
            lf = self.mk(tk.LabelFrame, dlg, "labelframe", text=title, font=self.F(10),
                         relief="solid", bd=1)
            lf.pack(fill=tk.X, padx=20, pady=5)
            for i, (text, value) in enumerate(options):
                self.mk(tk.Radiobutton, lf, "radio", text=self.tr_option(text), variable=var, value=value,
                        font=self.F(10)).grid(row=i // 4, column=i % 4, sticky="w", padx=15, pady=3)

        group(tr("並び順 (見出しも並び順に合わせて付きます)"), self.settings.sort_choices(), var_sort)
        group(tr("段組 (印刷時)"), [(tr("1段"), "1"), (tr("2段"), "2")], var_cols)
        group(tr("「参照元」(被リンク)"), [(tr("含める"), "1"), (tr("含めない"), "0")], var_back)
        group(tr("画像"), [(tr("埋め込む"), "1"), (tr("含めない"), "0")], var_media)

        def go():
            path = filedialog.asksaveasfilename(
                parent=dlg, title="Export to HTML", defaultextension=".html",
                initialfile=self.default_export_name(".html"), filetypes=[("HTML Files", "*.html")])
            if not path:
                return
            sort_mode, columns, backs = var_sort.get(), var_cols.get(), var_back.get() == "1"
            self.cfg_set("html_sort", sort_mode)
            self.cfg_set("html_columns", columns)
            self.cfg_set("html_backlinks", backs)
            dlg.destroy()
            self.write_html_export(path, sort_mode, int(columns), backs, var_media.get() == "1")

        btns = self.mk(tk.Frame, dlg, "frame")
        btns.pack(pady=20)
        self.mk(tk.Button, btns, "accent", text="EXPORT...", command=go, relief="flat", padx=15,
                font=self.F(10, "bold")).pack(side=tk.LEFT, padx=5)
        self.mk(tk.Button, btns, "neutral", text="CANCEL", command=dlg.destroy, relief="flat",
                padx=15).pack(side=tk.LEFT, padx=5)
        self.show_dialog(dlg)

    def write_html_export(self, path, sort_mode, columns, include_backlinks, include_media=True):
        title = os.path.splitext(os.path.basename(self.db_manager.db_path))[0]
        try:
            words = self.db_manager.export_words() if include_media else self.db_manager.get_all_words()
            blobs = {m["id"]: m["data"] for w in words for m in w["media"]} if include_media else None
            doc = build_html(words, title, sort_mode, columns, include_backlinks, self.link_match,
                             self.settings, blobs)
            with open(path, "w", encoding="utf-8") as f:
                f.write(doc)
        except (OSError, sqlite3.Error) as e:
            self.log(f"HTML Export Error: {e}", "error")
            messagebox.showerror(tr("書き出しエラー"), str(e))
            return False
        self.log(f"Exported HTML ({len(words)} words): {os.path.basename(path)}", "success")
        if messagebox.askyesno(tr("書き出し完了"),
                               tr("HTML を書き出しました。ブラウザで開きますか?\n(印刷は、ブラウザで Ctrl+P)")):
            try:
                webbrowser.open(Path(path).resolve().as_uri())
            except (webbrowser.Error, OSError) as e:
                self.log(f"Could not open browser: {e}", "warn")
        return True

    def menu_import_json(self, dlg):
        path = filedialog.askopenfilename(
            parent=dlg, title="Import JSON (Re Dictionary Maker export)",
            filetypes=[("JSON", "*.json"), ("All", "*.*")])
        if path:
            dlg.destroy()
            self.import_exported_json(path)

    def import_exported_json(self, path):
        name = os.path.basename(path)
        try:
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            words = parse_export_payload(payload)
        except ImportFormatError as e:
            self.log(f"Import rejected ({name}): {e}", "error")
            messagebox.showerror(tr("読み込めません"), str(e))
            return False
        except (OSError, ValueError) as e:
            self.log(f"Import Error ({name}): {e}", "error")
            messagebox.showerror(tr("読み込めません"), trf("JSONファイルとして読み込めませんでした。\n\n{e}", e=e))
            return False
        return self.run_import(words, name)

    def run_import(self, words, name, warnings=()):
        """JSON・CSV 共通: 件数と重複を確認してから、1トランザクションで取り込む。"""
        new, dup = self.db_manager.preview_import(words)
        extra = (tr("\n\n注意:\n") + "\n".join(f"・{w}" for w in list(warnings)[:5])) if warnings else ""
        overwrite = False
        if dup:
            answer = messagebox.askyesnocancel(
                tr("重複の確認"),
                trf("{total} 件中、{dup} 件は同じ単語・品詞がすでに登録されています。(新規 {new} 件)\n\n"
                    "はい　　　: 重複を上書きして取り込む\n"
                    "いいえ　　: 重複はスキップ (既存を残す)\n"
                    "キャンセル: 取り込みを中止", total=len(words), dup=dup, new=new) + extra)
            if answer is None:
                return False
            overwrite = answer
        elif not messagebox.askyesno(tr("取り込み確認"), trf("{new} 件を取り込みます。よろしいですか?", new=new) + extra):
            return False
        try:
            added, updated, skipped = self.db_manager.import_words(words, overwrite)
        except sqlite3.Error as e:
            self.log(f"Import Error: {e}", "error")
            messagebox.showerror(tr("取り込みエラー"), trf("取り込みに失敗しました (変更はありません)。\n\n{e}", e=e))
            return False
        self.after_data_changed()
        self.log(f"Imported ({name}): {added} added, {updated} updated, {skipped} skipped.", "success")
        return True

    # ---------- カセット切り替え ----------

    def recent_candidates(self):
        current = self.db_manager.db_path
        found = []
        for p in self.sys_config.get("recent_dbs"):
            abs_path = resolve_db_path(p)
            if os.path.exists(abs_path) and not same_path(abs_path, current):
                found.append(abs_path)
        return found[:SHOWN_RECENT_DBS]

    def add_recent(self, *paths):
        recent = list(self.sys_config.get("recent_dbs"))
        for path in reversed(paths):
            recent = [p for p in recent if not same_path(resolve_db_path(p), path)]
            recent.insert(0, to_config_path(path))
        self.cfg_set("recent_dbs", recent[:MAX_RECENT_DBS])

    def switch_db(self, path):
        path = os.path.abspath(path)
        if self.current_mode == "write" and not self.confirm_discard(tr("辞書(カセット)の切り替え")):
            return False
        try:
            new_db = DatabaseManager(path)       # 先に開けることを確認してから切り替える
        except (sqlite3.Error, OSError) as e:
            self.log(f"Cartridge Error: {os.path.basename(path)}: {e}", "error")
            messagebox.showerror(tr("カセットを開けません"),
                                 trf("{name} を開けませんでした。\n\n{e}", name=os.path.basename(path), e=e))
            return False
        old_path = self.db_manager.db_path
        old_db, self.db_manager = self.db_manager, new_db
        if self.data_changed:
            self.run_auto_backup(old_db, "before switching")
        old_db.close()
        self.data_changed = False

        self.cfg_set("last_db_path", to_config_path(path))
        self.add_recent(path, old_path)

        self.link_filter = None
        self.reset_filters()
        self.back_stack.clear()
        self.fwd_stack.clear()
        self.clear_detail()
        self.clear_form()
        self.search_var.set("")
        self.update_title()
        self.reload_data()
        self.refresh_list()
        self.refresh_pos_menu()
        self.refresh_preset_menu()
        self.refresh_tag_menu()
        self.log(f"Switched Cartridge: {os.path.basename(path)} ({len(self.data_cache)} words)", "success")
        self.log_backup_notice()
        self.run_auto_backup(self.db_manager, "on open")
        return True

    # ---------- 設定ダイアログ ----------
    def tr_option(self, text):
        """選択肢の表示名 (カスタム並び順の「★ 名前」は、そのまま)。"""
        return text if text.startswith("\u2605") else tr(text)

    def open_config_dialog(self):
        dlg = self.make_dialog("Settings")
        self.mk(tk.Label, dlg, "label", text="CONFIGURATION", font=self.F(14, "bold")).pack(pady=(15, 8))

        var_theme = tk.StringVar(value=self.theme_name)
        var_splash = tk.StringVar(value=self.splash_style)
        var_sort = tk.StringVar(value=self.effective_sort())
        var_link = tk.StringVar(value=self.link_match)
        var_lang = tk.StringVar(value=self.sys_config.get("language"))
        var_backup = tk.StringVar(value=self.sys_config.get("auto_backup"))
        var_font = tk.IntVar(value=self.fonts.size)
        old_font = self.fonts.size

        def group(title, options, var, command=None, per_row=4):
            lf = self.mk(tk.LabelFrame, dlg, "labelframe", text=title, font=self.F(10), relief="solid", bd=1)
            lf.pack(fill=tk.X, padx=20, pady=4)
            for i, (text, value) in enumerate(options):
                rb = self.mk(tk.Radiobutton, lf, "radio", text=self.tr_option(text), variable=var, value=value,
                             command=command, font=self.F(10))
                rb.grid(row=i // per_row, column=i % per_row, sticky="w", padx=12, pady=2)

        group("UI Theme", [("Dark", "Dark"), ("Light", "Light")], var_theme,
              lambda: self.apply_theme(var_theme.get()))
        group(tr("UI Language (次回起動時から)"), LANGUAGES, var_lang)
        lf_font = self.mk(tk.LabelFrame, dlg, "labelframe", text=tr("文字サイズ (Font Size)"), font=self.F(10),
                          relief="solid", bd=1)
        lf_font.pack(fill=tk.X, padx=20, pady=4)
        scale = self.mk(tk.Scale, lf_font, "scale", from_=MIN_FONT_SIZE, to=MAX_FONT_SIZE, orient=tk.HORIZONTAL,
                        variable=var_font, length=300, font=self.F(9),
                        command=lambda v: self.fonts.set_size(int(float(v))))
        scale.pack(padx=12, pady=2)
        group(tr("自動バックアップ (Auto Backup)"), BACKUP_CHOICES, var_backup)
        group(tr("Splash Screen (次回起動時から)"), SPLASH_STYLES, var_splash)
        group(tr("並び順 (Sort Order)"), self.settings.sort_choices(), var_sort)
        group(tr("[ ] リンクの一致方法 (Link Match)"), LINK_MODES, var_link)

        def apply_and_save():
            old_lang = self.sys_config.get("language")
            self.theme_name = var_theme.get()
            self.splash_style = var_splash.get()
            self.sort_mode = var_sort.get()
            self.link_match = var_link.get()
            for key, value in (("theme", self.theme_name), ("splash_style", self.splash_style),
                               ("sort_mode", self.sort_mode), ("link_match", self.link_match),
                               ("language", var_lang.get()), ("auto_backup", var_backup.get()),
                               ("font_size", self.fonts.size)):
                self.cfg_set(key, value)
            self.apply_theme(self.theme_name)
            self.after_data_changed()
            self.log("Config Saved.", "success")
            if var_lang.get() != old_lang:
                messagebox.showinfo("Language", tr("言語の変更は、次回起動時から反映されます。\n"
                                    "The language change takes effect after restarting the app."))

        def save():
            apply_and_save()
            dlg.destroy()

        def open_advanced():
            apply_and_save()
            dlg.destroy()
            self.open_advanced_dialog()

        def cancel():
            self.fonts.set_size(old_font)        # プレビューした文字サイズ・テーマを元に戻す
            self.apply_theme(self.theme_name)
            dlg.destroy()

        self.mk(tk.Button, dlg, "neutral", text=tr("⚙ 詳細設定 (並び順・品詞・ラベル) ▶"), command=open_advanced,
                relief="flat", padx=15, font=self.F(10, "bold")).pack(pady=(10, 0))
        btns = self.mk(tk.Frame, dlg, "frame")
        btns.pack(pady=16)
        self.mk(tk.Button, btns, "accent", text="SAVE & CLOSE", command=save, relief="flat", padx=15,
                font=self.F(10, "bold")).pack(side=tk.LEFT, padx=5)
        self.mk(tk.Button, btns, "neutral", text="CANCEL", command=cancel, relief="flat",
                padx=15).pack(side=tk.LEFT, padx=5)
        dlg.protocol("WM_DELETE_WINDOW", cancel)
        self.show_dialog(dlg)

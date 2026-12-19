# -*- coding: utf-8 -*-
"""メインウィンドウ: 起動処理・画面の骨組み・モード切り替え・ログ・テーマ。"""
import logging
import os
import sqlite3
import time
import tkinter as tk
import traceback

from .. import fontfiles, media
from ..constants import (FONT, APP_NAME, APP_SHORT, APP_VERSION, DEFAULT_DB_NAME, MATCH_MODES, RELATION_KINDS,
                         SEARCH_FIELDS, THEMES, logger, theme_colors)
from ..database import DatabaseManager
from ..i18n import set_language, tr
from ..logic import format_list_entry
from ..paths import resolve_db_path, resource_path, same_path
from ..search import parse_query
from ..settings import SystemConfig
from .advanced import AdvancedMixin
from .browse import BrowseMixin
from .dialogs import DialogsMixin
from .fonts import FontManager
from .form import FormMixin
from .media_tab import MediaMixin
from .themer import Themer
from .tooltip import HoverPreview


class ReDicApp(FormMixin, MediaMixin, BrowseMixin, DialogsMixin, AdvancedMixin):
    def __init__(self, root):
        self.root = root
        self.root.geometry("1000x920")
        self.root.withdraw()
        self.root.report_callback_exception = self.handle_exception
        self._set_icon()

        self.startup_warnings = []
        self.sys_config = SystemConfig()
        if self.sys_config.load_error:
            self.startup_warnings.append(f"Config load failed (defaults used): {self.sys_config.load_error}")
        set_language(self.sys_config.get("language"))
        self.ALL = tr("(すべて)")
        self.fonts = self.create_font_manager()
        self.db_manager = self._open_startup_db()

        self.theme_name = self.sys_config.get("theme")
        self.splash_style = self.sys_config.get("splash_style")
        self.sort_mode = self.sys_config.get("sort_mode")
        self.link_match = self.sys_config.get("link_match")
        self.themer = Themer(theme_colors(self.theme_name))
        self.hover = HoverPreview(root, lambda: self.colors, self.F)

        self.search_var = tk.StringVar()
        self.search_mode = tk.StringVar(value="contains")
        self.search_field = tk.StringVar(value="term")
        self.regex_var = tk.BooleanVar(value=False)
        self.loose_var = tk.BooleanVar(value=True)
        self.fav_only = tk.BooleanVar(value=False)
        self.pos_var = tk.StringVar(value=self.default_pos())
        self.fav_var = tk.BooleanVar(value=False)

        self.data_cache = []
        self.cache_by_id = {}
        self.display_items = []
        self.search_index = None
        self.current_query = parse_query("")
        self.link_filter = None      # (表示名, {id, ...}) リンク先が複数のときの絞り込み
        self.current_id = None       # 詳細表示中の単語ID
        self.editing_id = None       # 編集フォームが対象にしている単語ID (None=新規)
        self.back_stack = []
        self.fwd_stack = []
        self.current_mode = "read"
        self.fields = {}
        self.mode_radios = []
        self._link_counter = 0
        self._detail_widgets = []
        self.backlinks = {}
        self.pending_return_id = None   # 赤字リンクから新規登録したときの、戻り先の単語ID
        self.relation_index = {}
        self.form_senses = [self.new_form_sense()]
        self.form_relations = []
        self.form_media = []
        self.sense_sel = 0
        self.example_sel = 0
        self.media_sel = 0
        self.write_tab = "basic"
        self.pos_filter = tk.StringVar(value=self.ALL)
        self.label_filter = tk.StringVar(value=self.ALL)
        self.tag_filter = tk.StringVar(value=self.ALL)
        self.rel_kind_var = tk.StringVar(value=tr(RELATION_KINDS[0][0]))
        self._suggest_current = []
        self.suggest_widgets = []
        self.last_field_key = "pronunciation"
        self.clean_sig = None
        self._undo, self._undo_i = [], -1
        self._restoring = False
        self._cp_job = self._dup_job = self._search_job = None
        self.data_changed = False

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.configure(bg=self.colors["bg"])
        self.update_title()
        self.setup_shortcuts()
        self.show_splash()

    # ---------- 基本 ----------
    def create_font_manager(self):
        """fonts フォルダの読み込み済みフォントを登録し、設定のフォントで FontManager を作る。"""
        for name in self.sys_config.get("font_files"):
            path = os.path.join(fontfiles.fonts_dir(), name)
            if not os.path.isfile(path):
                self.startup_warnings.append(f"Font file not found (skipped): fonts/{name}")
            elif not fontfiles.register_font_file(path):
                self.startup_warnings.append(f"Could not load font file: fonts/{name}")
        installed = set(fontfiles.installed_families(self.root))
        latin, cjk = self.sys_config.get("font_latin"), self.sys_config.get("font_cjk")
        if latin != FONT and latin not in installed:
            self.startup_warnings.append(f"Font '{latin}' is not available. Using {FONT}.")
            latin = FONT
        if cjk and cjk not in installed:
            self.startup_warnings.append(f"Font '{cjk}' is not available. Using the system default for Japanese.")
            cjk = ""
        return FontManager(self.root, self.sys_config.get("font_size"), latin, cjk,
                           self.sys_config.get("font_single"))

    def F(self, size, *styles):
        """文字サイズの設定に追従するフォント。"""
        return self.fonts.get(size, "bold" in styles)

    @property
    def settings(self):
        return self.db_manager.settings

    @property
    def colors(self):
        return self.themer.colors

    def _set_icon(self):
        path = resource_path("icon.ico")
        if os.path.exists(path):
            try:
                self.root.iconbitmap(path)
            except tk.TclError:
                pass

    def _open_startup_db(self):
        path = resolve_db_path(self.sys_config.get("last_db_path"))
        default_path = resolve_db_path(DEFAULT_DB_NAME)
        if not os.path.exists(path) and not same_path(path, default_path):
            self.startup_warnings.append(
                f"Cartridge not found: {os.path.basename(path)}. Using {DEFAULT_DB_NAME}.")
            path = default_path
        try:
            return DatabaseManager(path)
        except sqlite3.Error as e:
            if same_path(path, default_path):
                raise
            self.startup_warnings.append(
                f"Could not open {os.path.basename(path)} ({e}). Using {DEFAULT_DB_NAME}.")
            return DatabaseManager(default_path)


    def update_title(self):
        name = os.path.basename(self.db_manager.db_path)
        mark = " *" if getattr(self, "lbl_editing", None) is not None and self.is_dirty() else ""
        self.root.title(f"{APP_NAME} {APP_VERSION} [Cartridge: {name}]{mark}")

    def log_backup_notice(self):
        path = self.db_manager.backup_path
        if path:
            self.log(f"Cartridge upgraded to {APP_SHORT} format. "
                     f"Backup of the old data: {os.path.basename(path)}", "warn")

    def mk(self, cls, parent, role, **opts):
        """ウィジェットを作ってテーマ役割を登録する。"""
        return self.themer.register(cls(parent, **opts), role)

    def handle_exception(self, exc, val, tb):
        logger.error("Unhandled error:\n%s", "".join(traceback.format_exception(exc, val, tb)))
        if hasattr(self, "log_text"):
            self.log(f"Unexpected error: {val}", "error")

    def cfg_set(self, key, value):
        if not self.sys_config.set(key, value):
            self.log(f"Config save failed: {self.sys_config.last_error}", "warn")

    def on_close(self):
        if self.current_mode == "write" and not self.confirm_discard(tr("アプリの終了")):
            return
        if self.data_changed:
            self.run_auto_backup(self.db_manager, "on exit")
        try:
            self.db_manager.close()
        except sqlite3.Error as e:
            logger.warning("DB close failed: %s", e)
        media.cleanup_temp()
        self.root.destroy()

    # ---------- ショートカット ----------
    def setup_shortcuts(self):
        actions = {"f": self.focus_search, "s": self.save_entry, "m": self.toggle_mode, "n": self.action_new,
                   "z": self.undo, "y": self.redo, "i": self.open_ipa}
        for key, func in actions.items():
            for k in (key, key.upper()):          # CapsLock 時も有効
                self.root.bind(f"<Control-{k}>", lambda e, f=func: f())
        self.root.bind("<Control-Shift-Z>", lambda e: self.redo())
        self.root.bind("<Control-Shift-z>", lambda e: self.redo())
        self.root.bind("<Escape>", lambda e: self.clear_search())
        self.root.bind("<Alt-Left>", lambda e: self.history_back())
        self.root.bind("<Alt-Right>", lambda e: self.history_forward())

    def focus_search(self):
        if self.current_mode == "read":
            self.entry_search.focus_set()
            self.entry_search.select_range(0, tk.END)


    def show_splash(self):
        c = self.colors
        splash = tk.Toplevel(self.root)
        splash.overrideredirect(True)
        splash.attributes("-topmost", True)
        w, h = 500, 300
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        splash.geometry(f"{w}x{h}+{x}+{y}")
        splash.configure(bg=c["bg"])
        db_name = os.path.basename(self.db_manager.db_path)

        if self.splash_style == "Modern":
            self._splash_modern(splash, db_name)
        else:
            self._splash_classic(splash, db_name, w, h)

    def _splash_modern(self, splash, db_name):
        c = self.colors
        try:
            from PIL import Image, ImageTk
            img_path = resource_path("logo.png")
            if os.path.exists(img_path):
                raw = Image.open(img_path)
                raw.thumbnail((100, 100))
                img = ImageTk.PhotoImage(raw)
                lbl = tk.Label(splash, image=img, bg=c["bg"])
                lbl.image = img
                lbl.pack(pady=20)
        except (ImportError, OSError, tk.TclError):
            pass
        tk.Label(splash, text=f"{APP_SHORT} {APP_VERSION}", font=self.F(30, "bold"),
                 bg=c["bg"], fg=c["fg"]).pack(pady=10)
        tk.Label(splash, text=f"Loading: {db_name}", font=self.F(10),
                 bg=c["bg"], fg=c["fg"]).pack(side=tk.BOTTOM, pady=20)
        splash.after(1500, lambda: self.startup_sequence(splash))

    def _splash_classic(self, splash, db_name, w, h):
        c = self.colors
        tk.Frame(splash, bg=c["fg"], width=w, height=2).pack(side=tk.TOP)
        tk.Frame(splash, bg=c["fg"], width=w, height=2).pack(side=tk.BOTTOM)
        tk.Frame(splash, bg=c["fg"], width=2, height=h).place(x=0, y=0)
        tk.Frame(splash, bg=c["fg"], width=2, height=h).place(x=w - 2, y=0)

        content = tk.Frame(splash, bg=c["bg"])
        content.pack(expand=True)
        tk.Label(content, text=f"[{APP_SHORT.upper()} {APP_VERSION}]", font=self.F(16, "bold"),
                 bg=c["bg"], fg=c["fg"]).pack(pady=10)
        tk.Label(content, text=f"MOUNTING: {db_name}", font=self.F(10),
                 bg=c["bg"], fg=c["fg"]).pack(pady=5)
        loading = tk.Label(content, text="", font=self.F(12), bg=c["bg"], fg=c["fg"])
        loading.pack(pady=10)

        spinner = "|/-\\"

        def tick(count=0):
            loading.config(text=f"LOADING MODULES {spinner[count % 4]}")
            if count < 20:
                splash.after(80, tick, count + 1)
            else:
                self.startup_sequence(splash)
        tick()

    def startup_sequence(self, splash):
        self.setup_ui()
        splash.destroy()
        self.root.deiconify()
        self.log(f"System ready {APP_VERSION}. Cartridge loaded: "
                 f"{os.path.basename(self.db_manager.db_path)}", "success")
        self.log_backup_notice()
        for message in self.startup_warnings:
            self.log(message, "warn")
        self.run_auto_backup(self.db_manager, "on open")

    # ---------- UI 構築 ----------
    def setup_ui(self):
        header = self.mk(tk.Frame, self.root, "frame", pady=10, padx=10)
        header.pack(fill=tk.X)
        self.btn_db = self.mk(tk.Button, header, "button", text="💾 CARTRIDGE",
                              command=self.open_db_menu, relief="flat", padx=10)
        self.btn_db.pack(side=tk.LEFT, padx=(0, 5))
        self.btn_config = self.mk(tk.Button, header, "button", text="⚙ CONFIG",
                                  command=self.open_config_dialog, relief="flat", padx=10)
        self.btn_config.pack(side=tk.LEFT, padx=(0, 5))
        self.btn_check = self.mk(tk.Button, header, "button", text="🩺 CHECK",
                                 command=self.open_health_dialog, relief="flat", padx=10)
        self.btn_check.pack(side=tk.LEFT)
        self.btn_mode = self.mk(tk.Button, header, "accent", text="MODE: READ (Ctrl+M)",
                                command=self.toggle_mode, relief="flat", padx=15,
                                font=self.F(11, "bold"))
        self.btn_mode.pack(side=tk.RIGHT)

        # ログ欄は先に BOTTOM へ配置 (ウィンドウが小さくなっても残す)
        log_frame = self.mk(tk.Frame, self.root, "frame", padx=10, pady=10)
        log_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.mk(tk.Label, log_frame, "label", text="--- SYSTEM LOG ---",
                font=self.F(9)).pack(anchor="w")
        self.log_text = self.mk(tk.Text, log_frame, "log", height=4, font=self.F(10),
                                state="disabled", relief="solid", bd=1)
        self.log_text.pack(fill=tk.X)
        self.configure_log_tags()

        self.content_frame = self.mk(tk.Frame, self.root, "frame")
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.frame_read = self.mk(tk.Frame, self.content_frame, "frame")
        self.frame_write = self.mk(tk.Frame, self.content_frame, "frame")
        self.build_read_mode()
        self.build_write_mode()
        self.frame_read.pack(fill=tk.BOTH, expand=True)

        self.reload_data()
        self.update_search_option_state()
        self.refresh_list()
        self.reset_history()
        self.update_editing_label()
        self.search_var.trace_add("write", self.on_search_changed)

    def build_read_mode(self):
        f = self.frame_read
        search_frame = self.search_frame = self.mk(tk.Frame, f, "frame", pady=5)
        search_frame.pack(fill=tk.X)
        row1 = self.mk(tk.Frame, search_frame, "frame")
        row1.pack(fill=tk.X)
        self.mk(tk.Label, row1, "label", text="SEARCH >", font=self.F(11, "bold")).pack(side=tk.LEFT)
        self.entry_search = self.mk(tk.Entry, row1, "entry", textvariable=self.search_var,
                                    font=self.F(11), relief="flat")
        self.entry_search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 0), ipady=3)
        self.entry_search.bind("<Down>", self.on_search_down)
        self.entry_search.bind("<Return>", self.on_search_enter)
        self.btn_clear_search = self.mk(tk.Button, row1, "clear", text="×", command=self.clear_search,
                                        relief="flat", width=3, font=self.F(10, "bold"))
        self.btn_clear_search.pack(side=tk.LEFT, padx=(0, 5))

        row2 = self.mk(tk.Frame, search_frame, "frame")
        row2.pack(fill=tk.X, pady=(4, 0))
        self.mk(tk.Label, row2, "dim", text=tr("対象:"), font=self.F(9)).pack(side=tk.LEFT)
        for text, value in SEARCH_FIELDS:
            rb = self.mk(tk.Radiobutton, row2, "radio", text=tr(text), variable=self.search_field,
                         value=value, command=self.on_search_options_changed, font=self.F(9))
            rb.pack(side=tk.LEFT)
        self.mk(tk.Label, row2, "dim", text=tr("  |  一致:"), font=self.F(9)).pack(side=tk.LEFT)
        for text, value in MATCH_MODES:
            rb = self.mk(tk.Radiobutton, row2, "radio", text=text, variable=self.search_mode,
                         value=value, command=self.on_search_options_changed, font=self.F(9))
            rb.pack(side=tk.LEFT)
            self.mode_radios.append(rb)

        row3 = self.mk(tk.Frame, search_frame, "frame")
        row3.pack(fill=tk.X, pady=(4, 0))
        self.mk(tk.Label, row3, "dim", text=tr("絞り込み  品詞:"), font=self.F(9)).pack(side=tk.LEFT)
        self.pos_filter_menu = tk.OptionMenu(row3, self.pos_filter, self.ALL)
        self.themer.register(self.pos_filter_menu, "optionmenu")
        self.pos_filter_menu.config(relief="flat", highlightthickness=0, font=self.F(9))
        self.pos_filter_menu.pack(side=tk.LEFT, padx=(2, 12))
        self.mk(tk.Label, row3, "dim", text=tr("ラベル:"), font=self.F(9)).pack(side=tk.LEFT)
        self.label_filter_menu = tk.OptionMenu(row3, self.label_filter, self.ALL)
        self.themer.register(self.label_filter_menu, "optionmenu")
        self.label_filter_menu.config(relief="flat", highlightthickness=0, font=self.F(9))
        self.label_filter_menu.pack(side=tk.LEFT, padx=2)
        self.mk(tk.Label, row3, "dim", text=tr("タグ:"), font=self.F(9)).pack(side=tk.LEFT, padx=(12, 0))
        self.tag_filter_menu = tk.OptionMenu(row3, self.tag_filter, self.ALL)
        self.themer.register(self.tag_filter_menu, "optionmenu")
        self.tag_filter_menu.config(relief="flat", highlightthickness=0, font=self.F(9))
        self.tag_filter_menu.pack(side=tk.LEFT, padx=2)
        self.mk(tk.Checkbutton, row3, "radio", text=tr("\u2605 お気に入りのみ"), variable=self.fav_only,
                command=self.on_search_options_changed, font=self.F(9)).pack(side=tk.LEFT, padx=12)

        row4 = self.mk(tk.Frame, search_frame, "frame")
        row4.pack(fill=tk.X, pady=(4, 0))
        self.mk(tk.Checkbutton, row4, "radio", text=tr("ゆるい一致 (大文字小文字・全角半角・かなカナ・アクセントを無視)"),
                variable=self.loose_var, command=self.on_search_options_changed, font=self.F(9)).pack(side=tk.LEFT)
        self.mk(tk.Checkbutton, row4, "radio", text=tr("正規表現"), variable=self.regex_var,
                command=self.on_search_options_changed, font=self.F(9)).pack(side=tk.LEFT, padx=10)
        self.mk(tk.Label, row4, "dim", text=tr('空白=AND  -語=除外  "語 句"=句で検索'), font=self.F(9)).pack(side=tk.LEFT)
        self.suggest_frame = self.mk(tk.Frame, f, "frame")

        paned = self.mk(tk.PanedWindow, f, "paned", orient=tk.HORIZONTAL, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True, pady=5)
        left = self.mk(tk.Frame, paned, "frame")
        paned.add(left, minsize=280)

        order_frame = self.mk(tk.Frame, left, "frame")
        order_frame.pack(side=tk.LEFT, fill=tk.Y)
        self.btn_up = self.mk(tk.Button, order_frame, "button", text="▲",
                              command=lambda: self._move(-1), relief="flat", width=2)
        self.btn_up.pack(side=tk.TOP, pady=2)
        self.btn_down = self.mk(tk.Button, order_frame, "button", text="▼",
                                command=lambda: self._move(1), relief="flat", width=2)
        self.btn_down.pack(side=tk.TOP, pady=2)

        sb = tk.Scrollbar(left, orient=tk.VERTICAL)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = self.mk(tk.Listbox, left, "list", font=self.F(11), borderwidth=1,
                               relief="solid", exportselection=False, yscrollcommand=sb.set)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self.show_detail)
        self.listbox.bind("<Up>", self.on_list_up)

        detail = self.mk(tk.Frame, paned, "frame", padx=15)
        paned.add(detail, minsize=400)
        head = self.mk(tk.Frame, detail, "frame")
        head.pack(fill=tk.X, pady=(0, 10))
        self.btn_back = self.mk(tk.Button, head, "button", text="◀", command=self.history_back,
                                relief="flat", width=3, state="disabled")
        self.btn_back.pack(side=tk.LEFT, padx=(0, 2))
        self.btn_fwd = self.mk(tk.Button, head, "button", text="▶", command=self.history_forward,
                               relief="flat", width=3, state="disabled")
        self.btn_fwd.pack(side=tk.LEFT, padx=(0, 10))
        self.lbl_detail_term = self.mk(tk.Label, head, "label", text="", font=self.F(20, "bold"),
                                       anchor="w")
        self.lbl_detail_term.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.btn_fav = self.mk(tk.Button, head, "button", text="\u2606", command=self.toggle_favorite,
                               relief="flat", width=3, font=self.F(12, "bold"))
        self.btn_fav.pack(side=tk.RIGHT)
        sb_detail = tk.Scrollbar(detail, orient=tk.VERTICAL)
        sb_detail.pack(side=tk.RIGHT, fill=tk.Y)
        self.detail_text = self.mk(tk.Text, detail, "detail", font=self.F(11), height=15,
                                   state="disabled", relief="flat", wrap="word",
                                   yscrollcommand=sb_detail.set)
        self.detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb_detail.config(command=self.detail_text.yview)

        self.lbl_count = self.mk(tk.Label, f, "dim", text="", font=self.F(9), anchor="w")
        self.lbl_count.pack(fill=tk.X)

    def build_write_mode(self):
        f = self.frame_write
        head = self.mk(tk.Frame, f, "frame")
        head.pack(fill=tk.X, pady=(0, 5))
        self.mk(tk.Label, head, "label", text="EDITOR / REGISTRATION", font=self.F(14, "bold"),
                anchor="w").pack(side=tk.LEFT)
        self.btn_return = self.mk(tk.Button, head, "button", text="", command=self.return_from_new,
                                  relief="flat", padx=10)
        self.lbl_editing = self.mk(tk.Label, f, "accent_label", text="", font=self.F(10), anchor="w")
        self.lbl_editing.pack(anchor="w", pady=(0, 6))

        btn_box = self.mk(tk.Frame, f, "frame", pady=8)
        btn_box.pack(side=tk.BOTTOM, fill=tk.X)
        self.btn_save = self.mk(tk.Button, btn_box, "accent", text="💾 SAVE (Ctrl+S)",
                                command=self.save_entry, relief="flat", padx=20,
                                font=self.F(10, "bold"))
        self.btn_save.pack(side=tk.LEFT, padx=5)
        self.btn_clear = self.mk(tk.Button, btn_box, "neutral", text="CLEAR (Ctrl+N)",
                                 command=self.action_new, relief="flat", padx=10)
        self.btn_clear.pack(side=tk.LEFT, padx=5)
        self.mk(tk.Button, btn_box, "button", text="↶ UNDO (Ctrl+Z)", command=self.undo, relief="flat",
                padx=8).pack(side=tk.LEFT, padx=(15, 3))
        self.mk(tk.Button, btn_box, "button", text="↷ REDO (Ctrl+Y)", command=self.redo, relief="flat",
                padx=8).pack(side=tk.LEFT, padx=3)
        self.btn_delete = self.mk(tk.Button, btn_box, "danger", text="🗑 DELETE",
                                  command=self.delete_entry, relief="flat", padx=10)
        self.btn_delete.pack(side=tk.RIGHT)

        tabbar = self.mk(tk.Frame, f, "frame")
        tabbar.pack(fill=tk.X, pady=(0, 6))
        self.tab_buttons = {}
        for key, text in (("basic", tr("基本")), ("senses", tr("語義・例文")), ("relations", tr("関連語")), ("media", tr("メディア"))):
            btn = self.mk(tk.Button, tabbar, "button", text=tr(text), relief="flat", padx=14,
                          command=lambda k=key: self.show_write_tab(k))
            btn.pack(side=tk.LEFT, padx=(0, 3))
            self.tab_buttons[key] = btn
        self.tab_area = self.mk(tk.Frame, f, "frame")
        self.tab_area.pack(fill=tk.BOTH, expand=True)
        self.tab_frames = {k: self.mk(tk.Frame, self.tab_area, "frame")
                           for k in ("basic", "senses", "relations", "media")}
        self._build_tab_basic(self.tab_frames["basic"])
        self._build_tab_senses(self.tab_frames["senses"])
        self._build_tab_relations(self.tab_frames["relations"])
        self._build_tab_media(self.tab_frames["media"])
        self.show_write_tab("basic")

    # ---------- モード切り替え ----------
    def toggle_mode(self):
        if self.current_mode == "read":
            sel = self.listbox.curselection()
            item = self.display_items[sel[0]] if sel and sel[0] < len(self.display_items) else None
            if item is None and self.current_id is not None:
                item = self.cache_by_id.get(self.current_id)
            self.enter_write_mode(item)
        else:
            if not self.confirm_discard(tr("閲覧モードへの切り替え")):
                return
            self.enter_read_mode()

    def enter_write_mode(self, item=None, tab="basic"):
        self.frame_read.pack_forget()
        self.frame_write.pack(fill=tk.BOTH, expand=True)
        self.current_mode = "write"
        self.btn_mode.config(text="MODE: WRITE (Ctrl+M)")
        if item:
            self.fill_form(item)
        self.show_write_tab(tab)
        self.fields["term"].focus_set()

    def enter_read_mode(self):
        self.frame_write.pack_forget()
        self.frame_read.pack(fill=tk.BOTH, expand=True)
        self.current_mode = "read"
        self.btn_mode.config(text="MODE: READ (Ctrl+M)")
        self.update_title()
        self.redraw_detail()      # 新しく登録した単語へのリンクが青字になるように

    # ---------- ログ ----------

    def configure_log_tags(self):
        c = self.colors
        self.log_text.tag_config("info", foreground=c["log_fg_info"])
        self.log_text.tag_config("error", foreground=c["log_fg_err"])
        self.log_text.tag_config("success", foreground=c["accent_hover"])
        self.log_text.tag_config("warn", foreground=c["warn_fg"])

    def log(self, message, level="info"):
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, f"{time.strftime('[%H:%M:%S]')} ", "info")
        self.log_text.insert(tk.END, f"{message}\n", level)
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")

    # ---------- テーマ ----------
    def apply_theme(self, name):
        self.themer.set_colors(theme_colors(name))
        self.root.configure(bg=self.colors["bg"])
        if hasattr(self, "log_text"):
            self.configure_log_tags()
        self.redraw_detail()
        if hasattr(self, "lbl_dup"):
            self.update_dup_warning()


# ==========================================
#  起動
# ==========================================
def main():
    from tkinter import messagebox

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except (ImportError, AttributeError, OSError):
        pass
    root = tk.Tk()
    try:
        ReDicApp(root)
    except (sqlite3.Error, OSError) as e:
        messagebox.showerror(
            tr("起動エラー / Startup Error"),
            f"辞書データベースを開けませんでした。 / Could not open the dictionary database.\n\n{e}\n\n"
            "フォルダが読み取り専用、または ZIP の中ではないか確認してください。\n"
            "Check that the folder is not read-only or inside a ZIP file.")
        root.destroy()
        return 1
    root.mainloop()
    return 0

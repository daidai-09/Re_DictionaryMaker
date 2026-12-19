# -*- coding: utf-8 -*-
"""設定: アプリ全体の設定 (system.config) と、カセット (辞書DB) ごとの設定。"""
import json
import os

from .constants import (BACKUP_KEEP_DEFAULT, BASE_FONT_SIZE, CONFIG_FILE_NAME, CUSTOM_SORT_PREFIX,
                        DEFAULT_DB_NAME, DEFAULT_POS_LIST, FONT, DEFAULT_PRESET_LABELS, MAX_FONT_SIZE,
                        MIN_FONT_SIZE, SORT_MODES, SPLASH_STYLES, LINK_MODES, THEMES, logger)
from .logic import split_labels
from .paths import app_dir


# ==========================================
#  アプリ全体の設定 (system.config)
# ==========================================
class SystemConfig:
    CHOICES = {
        "theme": set(THEMES),
        "splash_style": {v for _, v in SPLASH_STYLES},
        "link_match": {v for _, v in LINK_MODES},
        "html_columns": {"1", "2"},
        "language": {"ja", "en"},
        "auto_backup": {"Y", "N"},
        "font_single": {"latin", "cjk"},
    }

    def __init__(self, path=None):
        self.path = path or os.path.join(app_dir(), CONFIG_FILE_NAME)
        self.config = {
            "last_db_path": DEFAULT_DB_NAME,
            "theme": "Dark",
            "splash_style": "Classic",
            "sort_mode": "registered",
            "link_match": "exact",
            "recent_dbs": [],
            "html_sort": "alpha",
            "html_columns": "1",
            "html_backlinks": True,
            "language": "ja",
            "font_size": BASE_FONT_SIZE,
            "auto_backup": "Y",
            "backup_keep": BACKUP_KEEP_DEFAULT,
            "font_latin": FONT,         # 英数字フォント
            "font_cjk": "",             # 日本語フォント ("" = システムにおまかせ)
            "font_single": "latin",     # 1行の入力欄・一覧・ボタンの基本にする方: latin / cjk
            "font_files": [],           # fonts フォルダに置いた、読み込み済みのフォントファイル名
        }
        self.load_error = None
        self.last_error = None
        self.load()

    @staticmethod
    def _valid_sort(value):
        return isinstance(value, str) and (value in {v for _, v in SORT_MODES}
                                           or value.startswith(CUSTOM_SORT_PREFIX))

    def load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("設定ファイルの形式が不正です")
        except (OSError, ValueError) as e:
            self.load_error = str(e)
            logger.warning("Config load failed: %s", e)
            return
        for key, value in data.items():
            if key in self.CHOICES and not (isinstance(value, str) and value in self.CHOICES[key]):
                continue
            if key in ("sort_mode", "html_sort") and not self._valid_sort(value):
                continue
            if key == "last_db_path" and not isinstance(value, str):
                continue
            if key == "html_backlinks" and not isinstance(value, bool):
                continue
            if key == "font_size":
                if isinstance(value, bool) or not isinstance(value, int) \
                        or not MIN_FONT_SIZE <= value <= MAX_FONT_SIZE:
                    continue
            if key == "backup_keep":
                if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 200:
                    continue
            if key in ("font_latin", "font_cjk") and not isinstance(value, str):
                continue
            if key == "font_files":
                value = [v for v in value if isinstance(v, str) and v and os.path.basename(v) == v] \
                    if isinstance(value, list) else []
            if key == "recent_dbs":
                value = [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
            self.config[key] = value

    def save(self):
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            os.replace(tmp, self.path)
            self.last_error = None
            return True
        except OSError as e:
            self.last_error = str(e)
            logger.warning("Config save failed: %s", e)
            return False

    def get(self, key):
        return self.config.get(key)

    def set(self, key, value):
        self.config[key] = value
        return self.save()


# ==========================================
#  カセットごとの設定 (品詞・ラベルのプリセット・カスタム並び順)
#  辞書DBの db_metadata に JSON で保存するので、DBファイルを渡せば設定も一緒に渡る。
# ==========================================
class CartridgeSettings:
    META_KEYS = {"pos_list": "pos_list", "preset_labels": "preset_labels", "custom_sorts": "custom_sorts"}

    def __init__(self):
        self.pos_list = list(DEFAULT_POS_LIST)
        self.preset_labels = list(DEFAULT_PRESET_LABELS)
        self.custom_sorts = []       # [{"name", "tokens": [...], "ignore_case": bool, "use_reading": bool}]

    # ---- 検証付きの読み込み ----
    @staticmethod
    def _clean_str_list(value, fallback):
        if not isinstance(value, list):
            return list(fallback)
        out, seen = [], set()
        for v in value:
            if isinstance(v, str) and v.strip() and v.strip() not in seen:
                seen.add(v.strip())
                out.append(v.strip())
        return out

    @staticmethod
    def clean_custom_sort(raw):
        if not isinstance(raw, dict):
            return None
        name = str(raw.get("name", "")).strip()
        tokens = raw.get("tokens")
        if not name or not isinstance(tokens, list):
            return None
        clean, seen = [], set()
        for t in tokens:
            if isinstance(t, str) and t.strip() and t.strip() not in seen:
                seen.add(t.strip())
                clean.append(t.strip())
        return {"name": name, "tokens": clean,
                "ignore_case": bool(raw.get("ignore_case", True)),
                "use_reading": bool(raw.get("use_reading", False))}

    def load(self, conn):
        rows = dict(conn.execute(
            "SELECT key, value FROM db_metadata WHERE key IN ('pos_list', 'preset_labels', 'custom_sorts')"))

        def parse(key):
            try:
                return json.loads(rows[key]) if key in rows else None
            except (ValueError, TypeError):
                return None

        pos = parse("pos_list")
        if pos is not None:
            self.pos_list = self._clean_str_list(pos, DEFAULT_POS_LIST)
        labels = parse("preset_labels")
        if labels is not None:
            self.preset_labels = self._clean_str_list(labels, DEFAULT_PRESET_LABELS)
        sorts = parse("custom_sorts")
        if isinstance(sorts, list):
            cleaned, names = [], set()
            for raw in sorts:
                item = self.clean_custom_sort(raw)
                if item and item["name"].casefold() not in names:
                    names.add(item["name"].casefold())
                    cleaned.append(item)
            self.custom_sorts = cleaned

    def save(self, conn):
        with conn:
            for key, value in (("pos_list", self.pos_list), ("preset_labels", self.preset_labels),
                               ("custom_sorts", self.custom_sorts)):
                conn.execute("INSERT OR REPLACE INTO db_metadata (key, value) VALUES (?, ?)",
                             (key, json.dumps(value, ensure_ascii=False)))

    # ---- 参照 ----
    def custom_sort(self, mode):
        """内部値 'custom:<名前>' に対応するカスタム並び順 (無ければ None)。"""
        if not mode.startswith(CUSTOM_SORT_PREFIX):
            return None
        name = mode[len(CUSTOM_SORT_PREFIX):].casefold()
        return next((s for s in self.custom_sorts if s["name"].casefold() == name), None)

    def sort_choices(self):
        """[(表示名, 内部値)]: 標準 + カスタム並び順。表示名は tr() 済みでなく、元の文字列。"""
        return list(SORT_MODES) + [(f"★ {s['name']}", CUSTOM_SORT_PREFIX + s["name"])
                                   for s in self.custom_sorts]

    def is_valid_sort(self, mode):
        return mode in {v for _, v in SORT_MODES} or self.custom_sort(mode) is not None

    @staticmethod
    def parse_tokens(text):
        """入力欄の文字列 (空白・改行・カンマ区切り) → トークンのリスト。"""
        return split_labels(text.replace("\n", "、").replace(" ", "、").replace("\u3000", "、"))

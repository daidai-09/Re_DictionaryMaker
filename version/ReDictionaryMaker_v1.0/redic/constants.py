# -*- coding: utf-8 -*-
"""定数・テーマ・形式名。"""
import logging
import re

APP_NAME = "Re Dictionary Maker"
APP_SHORT = "ReDic"
APP_VERSION = "v1.0"
DEFAULT_DB_NAME = "dictionary.db"
CONFIG_FILE_NAME = "system.config"

SCHEMA_VERSION = 5
EXPORT_FORMAT_NAME = "Re Dictionary Maker Export"
PREV_EXPORT_FORMAT_NAME = "DicMaker Export"             # Dictionary Maker v1.0 / v2.0 の書き出し (読み込みのみ対応)
LEGACY_EXPORT_FORMAT_NAME = "Re.DicSearcher Export"     # v7.0 の書き出し (読み込みのみ対応)
EXPORT_FORMAT_VERSION = 3
MAX_RECENT_DBS = 8
SHOWN_RECENT_DBS = 5

FONT = "Consolas"
IPA_FONT = "Segoe UI"
BASE_FONT_SIZE = 11
MIN_FONT_SIZE, MAX_FONT_SIZE = 8, 24

MAX_MEDIA_BYTES = 15 * 1024 * 1024         # 添付1件の上限
MAX_IMAGE_SIDE = 1600                      # これより大きい画像は(Pillowがあれば)縮小して保存
BACKUP_KEEP_DEFAULT = 10

logger = logging.getLogger("redic")

LEGACY_EXPORT_FORMAT_NAME = "Re.DicSearcher Export"   # v7.0 の書き出し (読み込みのみ対応)
EXPORT_FORMAT_VERSION = 2
MAX_RECENT_DBS = 8
SHOWN_RECENT_DBS = 5

FONT = "Consolas"

logger = logging.getLogger("redic")

THEMES = {
    "Dark": {
        "bg": "#252525", "fg": "#00FF00", "fg_dim": "#008800",
        "input_bg": "#111111", "input_fg": "#FFFFFF",
        "accent": "#006600", "accent_hover": "#009900",
        "list_bg": "#080808", "list_fg": "#00FF00",
        "select_bg": "#006600", "select_fg": "#FFFFFF",
        "log_bg": "#050505", "log_fg_info": "#00FF00", "log_fg_err": "#FF0000",
        "warn_fg": "#FFD700",
        "btn_bg": "#333333", "btn_fg": "#FFFFFF", "neutral_bg": "#444444",
        "link_fg": "#00FFFF", "link_missing_fg": "#FF5555", "hit_bg": "#665500",
        "clear_btn_bg": "#440000", "clear_btn_fg": "#FF8888",
    },
    "Light": {
        "bg": "#F0F0F0", "fg": "#000000", "fg_dim": "#555555",
        "input_bg": "#FFFFFF", "input_fg": "#000000",
        "accent": "#4CAF50", "accent_hover": "#45a049",
        "list_bg": "#FFFFFF", "list_fg": "#000000",
        "select_bg": "#4CAF50", "select_fg": "#FFFFFF",
        "log_bg": "#FFFFFF", "log_fg_info": "#000000", "log_fg_err": "#FF0000",
        "warn_fg": "#FF8C00",
        "btn_bg": "#DDDDDD", "btn_fg": "#000000", "neutral_bg": "#AAAAAA",
        "link_fg": "#0000FF", "link_missing_fg": "#CC0000", "hit_bg": "#FFF176",
        "clear_btn_bg": "#FFDDDD", "clear_btn_fg": "#FF0000",
    },
}

# 新しいバージョンで増えた色。古いテーマ表 (v1.0 などを元にした編集済みのもの) に無くても、
# 既定の色で補ってエラーにしない。
THEME_FALLBACKS = {
    "Dark": {"link_missing_fg": "#FF5555", "hit_bg": "#665500"},
    "Light": {"link_missing_fg": "#CC0000", "hit_bg": "#FFF176"},
}


def theme_colors(name):
    """テーマの色一式。足りない色は THEME_FALLBACKS の既定値で補う。"""
    colors = dict(THEMES.get(name) or THEMES["Dark"])
    for key, value in THEME_FALLBACKS.get(name, THEME_FALLBACKS["Dark"]).items():
        colors.setdefault(key, value)
    return colors


DEFAULT_POS_LIST = [
    "N(名詞)", "V(動詞)", "Adj(形容詞)", "Adv(副詞)",
    "Conj(接続詞)", "Prep(前置詞)", "Pro(代名詞)",
    "Det(限定詞)", "Aux(助動詞)", "Part(助詞)", "Num(数詞)", "Other",
]
DEFAULT_PRESET_LABELS = ["口語", "俗語", "古語", "文語", "方言", "略語", "専門用語"]

# (表示名, 内部値)。カスタム並び順は内部値 "custom:<名前>" で別途追加される
SORT_MODES = [("登録順", "registered"), ("abc順", "alpha"), ("五十音順", "kana"), ("品詞順", "pos")]
CUSTOM_SORT_PREFIX = "custom:"
LINK_MODES = [("完全一致", "exact"), ("あいまい", "fuzzy")]
SPLASH_STYLES = [("Classic", "Classic"), ("Modern", "Modern")]
LANGUAGES = [("日本語", "ja"), ("English", "en")]
BACKUP_CHOICES = [("Y", "Y"), ("N", "N")]
SEARCH_FIELDS = [("単語", "term"), ("意味", "meaning"), ("例文", "example"), ("すべて", "all")]
MATCH_MODES = [("In", "contains"), ("Start", "startswith"), ("End", "endswith")]

WORD_FIELDS = ("term", "pronunciation", "pos", "note", "senses", "relations")      # JSON v2
WORD_FIELDS_V3 = ("term", "reading", "pronunciation", "pos", "note", "favorite", "tags",
                  "senses", "relations", "media")                                  # JSON v3
SENSE_FIELDS = ("meaning", "labels", "examples")
EXAMPLE_FIELDS = ("text", "translation")
RELATION_FIELDS = ("kind", "target")
MEDIA_FIELDS = ("kind", "filename", "mime", "caption", "data")
WORD_FIELDS_V1 = ("term", "pronunciation", "pos", "senses")                       # DicMaker v1.0 の JSON
SENSE_FIELDS_V1 = ("meaning", "example")
LEGACY_WORD_FIELDS = ("term", "pronunciation", "pos", "meaning", "example")
LINK_PATTERN = re.compile(r"\[(.*?)\]")

MAX_BACKLINKS_SHOWN = 100
RELATION_KINDS = [("同義語", "synonym"), ("対義語", "antonym"), ("関連語", "related")]
RELATION_KIND_VALUES = {v for _, v in RELATION_KINDS}
ALL_FILTER = "(すべて)"
MEDIA_KINDS = ("image", "audio")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")
AUDIO_EXTS = (".wav", ".mp3", ".ogg", ".m4a", ".flac", ".aac")
HEALTH_CATEGORIES = [
    ("missing_links", "未登録リンク"),
    ("no_senses", "語義がない単語"),
    ("no_examples", "例文のない語義がある単語"),
    ("no_pos", "品詞が未設定の単語"),
    ("dup_candidates", "表記違いの重複候補"),
    ("isolated", "孤立語 (リンク・関連語なし)"),
]
CSV_COLUMNS = ["term", "pos", "reading", "pronunciation", "note", "tags", "favorite",
               "synonyms", "antonyms", "related",
               "sense_no", "labels", "meaning", "example", "translation"]
CSV_RELATION_COLUMNS = {"synonyms": "synonym", "antonyms": "antonym", "related": "related"}

# -*- coding: utf-8 -*-
"""並べ替え: 登録順 / abc順 / 五十音順 / 品詞順 / カスタム並び順。"""
import unicodedata

from .constants import CUSTOM_SORT_PREFIX
from .i18n import tr
from .logic import normalize_text

_SMALL = str.maketrans("ぁぃぅぇぉっゃゅょゎゕゖ", "あいうえおつやゆよわかけ")
_ROWS = [("あ", "あいうえお"), ("か", "かきくけこ"), ("さ", "さしすせそ"), ("た", "たちつてと"),
         ("な", "なにぬねの"), ("は", "はひふへほ"), ("ま", "まみむめも"), ("や", "やゆよ"),
         ("ら", "らりるれろ"), ("わ", "わをん")]
_ROW_OF = {ch: head for head, chars in _ROWS for ch in chars}
_VOWEL_OF = {}
for _chars in ("あかさたなはまやらわ", "いきしちにひみり", "うくすつぬふむゆる", "えけせてねへめれ", "おこそとのほもよろを"):
    for _c in _chars:
        _VOWEL_OF[_c] = _chars[0]
_VOWEL_OF["ん"] = "ん"


def kana_primary(text):
    """五十音順の比較用: カタカナ→ひらがな、濁点・半濁点・小書きを無視、長音「ー」は直前の母音に。"""
    s = unicodedata.normalize("NFD", normalize_text(text))
    s = "".join(c for c in s if c not in ("\u3099", "\u309a")).translate(_SMALL)
    out = []
    for ch in s:
        if ch == "ー" and out and out[-1] in _VOWEL_OF:
            out.append(_VOWEL_OF[out[-1]])
        else:
            out.append(ch)
    return "".join(out)


def _char_rank(ch):
    if "ぁ" <= ch <= "ゖ":
        return 0
    if ch.isascii() and ch.isalpha():
        return 1
    if ch.isdigit():
        return 2
    return 3


def kana_key(word):
    """読み(ふりがな)があれば読み、なければ単語そのもので五十音順にする。"""
    source = word.get("reading", "").strip() or word["term"]
    primary = kana_primary(source)
    return (_char_rank(primary[:1]) if primary else 4, primary, normalize_text(source))


def pos_rank(pos, pos_list):
    try:
        return pos_list.index(pos)
    except ValueError:
        return len(pos_list)


class _CustomOrder:
    """カスタム並び順: 登録したトークン (複数文字可: ch, ng, ...) の並びで比較する。"""

    def __init__(self, spec):
        self.ignore_case = spec["ignore_case"]
        self.use_reading = spec["use_reading"]
        self.index = {}
        for i, tok in enumerate(spec["tokens"]):
            self.index.setdefault(self._fold(tok), i)
        self.max_len = max((len(t) for t in self.index), default=1)
        self.unknown = len(spec["tokens"])

    def _fold(self, text):
        return text.casefold() if self.ignore_case else text

    def tokenize(self, text):
        """最長一致で分割。(登録順位, 0) / 未登録文字は (トークン数, 文字コード)。"""
        s, i, out = self._fold(text), 0, []
        while i < len(s):
            for n in range(min(self.max_len, len(s) - i), 0, -1):
                idx = self.index.get(s[i:i + n])
                if idx is not None:
                    out.append((idx, 0))
                    i += n
                    break
            else:
                out.append((self.unknown, ord(s[i])))
                i += 1
        return out

    def source(self, word):
        return (word.get("reading", "").strip() or word["term"]) if self.use_reading else word["term"]

    def key(self, word):
        return self.tokenize(self.source(word))


def sort_words(words, mode, settings):
    """mode: registered / alpha / kana / pos / custom:<名前>"""
    pos_list = settings.pos_list
    if mode == "alpha":
        return sorted(words, key=lambda w: (w["term"].casefold(), pos_rank(w["pos"], pos_list), w["id"]))
    if mode == "kana":
        return sorted(words, key=lambda w: (kana_key(w), pos_rank(w["pos"], pos_list), w["id"]))
    if mode == "pos":
        return sorted(words, key=lambda w: (pos_rank(w["pos"], pos_list), w["term"].casefold(), w["id"]))
    if mode.startswith(CUSTOM_SORT_PREFIX):
        spec = settings.custom_sort(mode)
        if spec is not None:
            order = _CustomOrder(spec)
            return sorted(words, key=lambda w: (order.key(w), pos_rank(w["pos"], pos_list), w["id"]))
        return sort_words(words, "alpha", settings)
    return sorted(words, key=lambda w: (w["sort_order"] is None, w["sort_order"] or 0, w["id"]))


def preview_custom_sort(spec, words, settings, limit=20):
    """設定画面のプレビュー用: カスタム並び順で単語を並べた見出し語のリスト。"""
    order = _CustomOrder(spec)
    items = sorted(words, key=lambda w: (order.key(w), pos_rank(w["pos"], settings.pos_list), w["id"]))
    return [w["term"] for w in items[:limit]]


def group_label(word, mode, settings):
    """HTML 書き出しなどの見出しグループ。"""
    if mode == "pos":
        return word["pos"] or tr("(品詞なし)")
    if mode == "alpha":
        ch = word["term"][:1]
        return ch.upper() if ch.isascii() and ch.isalpha() else tr("その他")
    if mode == "kana":
        primary = kana_key(word)[1]
        ch = primary[:1]
        if ch in _ROW_OF:
            return _ROW_OF[ch] + tr("行")
        return ch.upper() if ch.isascii() and ch.isalpha() else tr("その他")
    if mode.startswith(CUSTOM_SORT_PREFIX):
        spec = settings.custom_sort(mode)
        if spec is not None:
            order = _CustomOrder(spec)
            first = order.key(word)[:1]
            if first and first[0][0] < order.unknown:
                tokens = spec["tokens"]
                return tokens[first[0][0]]
        return tr("その他")
    return ""

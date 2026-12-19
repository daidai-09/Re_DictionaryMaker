# -*- coding: utf-8 -*-
"""高速検索: 検索用の索引 (正規化済みの文字列を事前に作っておく) と、検索式の解析。

検索式
  ・空白区切り            … すべてを含む (AND)
  ・-語                  … その語を含むものを除く
  ・"語 句"              … 空白を含む語句として検索
  ・正規表現モード        … 式全体を正規表現として扱う (In/Start/End は無視。^ $ を使う)
ゆるい一致 (既定) は、大文字小文字・全角半角・ひらがな/カタカナ・アクセント記号の違いを無視する。
"""
import difflib
import re

from .logic import normalize_text, split_labels

_TOKEN = re.compile(r'(-?)"([^"]*)"|(\S+)')


class Query:
    __slots__ = ("include", "exclude", "include_raw", "regex", "error", "loose")

    def __init__(self):
        self.include, self.exclude, self.include_raw = [], [], []
        self.regex = None
        self.error = ""
        self.loose = True

    @property
    def empty(self):
        return self.regex is None and not self.include and not self.exclude


def parse_query(text, use_regex=False, loose=True):
    q = Query()
    q.loose = loose
    text = (text or "").strip()
    if not text:
        return q
    if use_regex:
        try:
            q.regex = re.compile(text, re.IGNORECASE)
        except re.error as e:
            q.error = str(e)
        return q
    fold = normalize_text if loose else str.casefold
    for m in _TOKEN.finditer(text):
        if m.group(3) is not None:
            raw = m.group(3)
            negative = raw.startswith("-") and len(raw) > 1
            raw = raw[1:] if negative else raw
        else:
            negative, raw = bool(m.group(1)), m.group(2)
        if not raw.strip():
            continue
        (q.exclude if negative else q.include).append(fold(raw))
        if not negative:
            q.include_raw.append(raw)
    return q


def highlight_spans(text, query):
    """詳細画面の強調用: 検索語のヒット位置 [(開始, 終了)]。"""
    if query.regex is not None:
        return [(m.start(), m.end()) for m in query.regex.finditer(text) if m.end() > m.start()]
    if not query.include:
        return []
    spans = []
    haystack = normalize_text(text) if query.loose else text.casefold()
    if len(haystack) != len(text):                 # 正規化で文字数が変わるときは、素直に大文字小文字無視で探す
        for raw in query.include_raw:
            spans += [(m.start(), m.end()) for m in re.finditer(re.escape(raw), text, re.IGNORECASE)]
        return spans
    for tok in query.include:
        start = 0
        while tok:
            i = haystack.find(tok, start)
            if i < 0:
                break
            spans.append((i, i + len(tok)))
            start = i + len(tok)
    return spans


def _match(text, tok, mode):
    if mode == "startswith":
        return text.startswith(tok)
    if mode == "endswith":
        return text.endswith(tok)
    return tok in text


class _Row:
    __slots__ = ("w", "term", "read", "meaning", "example", "note", "tagtext", "labels", "tags",
                 "pos", "fav", "raw_term", "raw_read", "raw_meaning", "raw_example", "raw_note", "raw_tags")


class SearchIndex:
    """単語リスト (表示順) から作る検索索引。キー入力ごとの検索は、この索引の上でだけ行う。"""

    def __init__(self, words, loose=True):
        self.loose = loose
        fold = normalize_text if loose else str.casefold
        self.rows = []
        self._by_norm = {}
        for w in words:
            r = _Row()
            r.w = w
            r.raw_term, r.raw_read, r.raw_note = w["term"], w.get("reading", ""), w["note"]
            r.raw_meaning = "\n".join(s["meaning"] for s in w["senses"])
            r.raw_example = "\n".join(f"{ex['text']}\n{ex['translation']}" for s in w["senses"] for ex in s["examples"])
            tags = w.get("tags", [])
            r.raw_tags = " ".join(tags)
            r.term, r.read = fold(r.raw_term), fold(r.raw_read)
            r.meaning, r.example, r.note, r.tagtext = (fold(r.raw_meaning), fold(r.raw_example),
                                                       fold(r.raw_note), fold(r.raw_tags))
            r.labels = {l.casefold() for s in w["senses"] for l in split_labels(s["labels"])}
            r.tags = {t.casefold() for t in tags}
            r.pos, r.fav = w["pos"], bool(w.get("favorite"))
            self.rows.append(r)
            self._by_norm.setdefault(r.term, []).append(r)
        self._term_list = list(self._by_norm)

    # ---- 絞り込み・検索 ----
    @staticmethod
    def _hit_plain(r, tok, field, mode):
        if field == "term":
            return _match(r.term, tok, mode) or bool(r.read and _match(r.read, tok, mode))
        if field == "meaning":
            return tok in r.meaning
        if field == "example":
            return tok in r.example
        return (_match(r.term, tok, mode) or bool(r.read and _match(r.read, tok, mode))
                or tok in r.meaning or tok in r.example or tok in r.note or tok in r.tagtext)

    @staticmethod
    def _hit_regex(r, rx, field):
        if field == "term":
            return bool(rx.search(r.raw_term) or (r.raw_read and rx.search(r.raw_read)))
        if field == "meaning":
            return bool(rx.search(r.raw_meaning))
        if field == "example":
            return bool(rx.search(r.raw_example))
        return any(rx.search(t) for t in (r.raw_term, r.raw_read, r.raw_meaning, r.raw_example,
                                          r.raw_note, r.raw_tags) if t)

    def filter(self, query, field="term", mode="contains", pos="", label="", tag="",
               favorite_only=False, ids=None):
        """query: parse_query() の結果。条件を満たす単語を、索引の順序のまま返す。"""
        label_cf, tag_cf = label.strip().casefold(), tag.strip().casefold()
        use_query = not query.empty
        out = []
        for r in self.rows:
            if ids is not None and r.w["id"] not in ids:
                continue
            if pos and r.pos != pos:
                continue
            if favorite_only and not r.fav:
                continue
            if label_cf and label_cf not in r.labels:
                continue
            if tag_cf and tag_cf not in r.tags:
                continue
            if use_query:
                if query.regex is not None:
                    if not self._hit_regex(r, query.regex, field):
                        continue
                else:
                    if any(not self._hit_plain(r, t, field, mode) for t in query.include):
                        continue
                    if any(self._hit_plain(r, t, field, mode) for t in query.exclude):
                        continue
            out.append(r.w)
        return out

    # ---- 入力中の重複・類似チェック ----
    def find_similar(self, term, pos, exclude_id=None, limit=5):
        """
        入力中の単語に近い既存の単語を探す。
          exact     … 同じ単語 + 同じ品詞 (保存すると重複エラーになる)
          same_term … 同じ単語で品詞が違う
          variant   … 表記違いだけ (全角半角・大文字小文字・ひらがなカタカナ・アクセント)
          similar   … 綴りが近い
        """
        term = term.strip()
        result = {"exact": [], "same_term": [], "variant": [], "similar": []}
        if not term:
            return result
        fold = normalize_text if self.loose else str.casefold
        norm = fold(term)
        seen = set()
        for r in self._by_norm.get(norm, []):
            w = r.w
            if w["id"] == exclude_id:
                continue
            seen.add(w["id"])
            if w["term"] == term and w["pos"] == pos:
                result["exact"].append(w)
            elif w["term"] == term:
                result["same_term"].append(w)
            else:
                result["variant"].append(w)
        if len(norm) >= 3 and len(self._term_list) <= 30000:
            for cand in difflib.get_close_matches(norm, self._term_list, n=limit + 2, cutoff=0.8):
                if cand == norm:
                    continue
                for r in self._by_norm[cand]:
                    if r.w["id"] != exclude_id and r.w["id"] not in seen and len(result["similar"]) < limit:
                        seen.add(r.w["id"])
                        result["similar"].append(r.w)
        return result

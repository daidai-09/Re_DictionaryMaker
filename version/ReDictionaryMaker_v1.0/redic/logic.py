# -*- coding: utf-8 -*-
"""語義・ラベル・例文・関連語・リンクまわりの純粋ロジック (画面・DBに依存しない)。"""
import difflib
import re
import unicodedata
from functools import lru_cache

from .constants import (ALL_FILTER, LINK_PATTERN, RELATION_KIND_VALUES, RELATION_KINDS)
from .i18n import tr


def resolve_link(words, link_word, mode):
    """[ ] リンクの飛び先候補。exact=大文字小文字無視の完全一致 / fuzzy=部分一致。"""
    q = link_word.strip().casefold()
    if not q:
        return []
    if mode == "fuzzy":
        return [w for w in words if q in w["term"].casefold()]
    return [w for w in words if w["term"].casefold() == q]


def format_list_entry(word):
    label = word["pos"].split("(")[0]
    return f"{word['term']} ({label})" if label else word["term"]


def list_label(word):
    """一覧用の表示名 (お気に入りには ★ が付く)。"""
    text = format_list_entry(word)
    return f"\u2605 {text}" if word.get("favorite") else text


def label_of(options, value):
    """内部値 → 表示名 (現在の UI 言語)。"""
    for text, val in options:
        if val == value:
            return tr(text)
    return str(value)


def value_of(options, label):
    """表示名 (現在の UI 言語) → 内部値。"""
    for text, val in options:
        if tr(text) == label or text == label:
            return val
    return options[0][1]


def split_labels(text):
    """「口語、俗語」のような文字列を、重複を除いたラベルのリストにする。"""
    seen, out = set(), []
    for part in re.split(r"[,、，;；]+", text or ""):
        part = part.strip()
        if part and part.casefold() not in seen:
            seen.add(part.casefold())
            out.append(part)
    return out


def normalize_labels(text):
    return "、".join(split_labels(text))


def blank_example():
    return {"text": "", "translation": ""}


def blank_sense():
    return {"meaning": "", "labels": "", "examples": []}


def clean_tags(tags):
    """タグ: 前後の空白を除き、大文字小文字違いの重複を捨てる。(文字列でもリストでも可)"""
    if isinstance(tags, str):
        return split_labels(tags)
    return split_labels("、".join(t for t in tags if isinstance(t, str)))



def clean_examples(examples):
    cleaned = []
    for ex in examples:
        text = (ex.get("text") or "").strip()
        translation = (ex.get("translation") or "").strip()
        if text or translation:
            cleaned.append({"text": text, "translation": translation})
    return cleaned


def clean_senses(senses):
    """前後の空白を除き、意味・ラベル・例文がすべて空の語義を捨てる。"""
    cleaned = []
    for s in senses:
        meaning = (s.get("meaning") or "").strip()
        labels = normalize_labels(s.get("labels") or "")
        examples = clean_examples(s.get("examples") or [])
        if meaning or labels or examples:
            cleaned.append({"meaning": meaning, "labels": labels, "examples": examples})
    return cleaned


def clean_relations(relations):
    """種類が正しく、相手の単語名が空でない関連語だけを、重複を除いて残す。"""
    cleaned, seen = [], set()
    for r in relations:
        kind = r.get("kind")
        target = (r.get("target") or "").strip()
        key = (kind, target.casefold())
        if kind in RELATION_KIND_VALUES and target and key not in seen:
            seen.add(key)
            cleaned.append({"kind": kind, "target": target})
    return cleaned


def sense_marker(n):
    return chr(0x2460 + n - 1) if 1 <= n <= 20 else f"({n})"


def senses_text(word, key):
    return "\n".join(s[key] for s in word["senses"])


def examples_text(word):
    return "\n".join(f"{ex['text']}\n{ex['translation']}" for s in word["senses"] for ex in s["examples"])


def word_texts(word):
    """[ ] リンクを書ける、単語内のすべての文章 (意味・例文・訳・メモ)。"""
    for s in word["senses"]:
        yield s["meaning"]
        for ex in s["examples"]:
            yield ex["text"]
            yield ex["translation"]
    yield word["note"]


def extract_link_targets(word):
    targets = []
    for text in word_texts(word):
        for m in LINK_PATTERN.finditer(text):
            name = m.group(1).strip()
            if name:
                targets.append(name)
    return targets


def build_backlinks(words, mode):
    """{単語ID: [その単語を [ ] で参照している単語IDのリスト]} 。自己参照は除く。"""
    by_term = {}
    for w in words:
        by_term.setdefault(w["term"].casefold(), []).append(w["id"])
    backlinks = {w["id"]: [] for w in words}
    for w in words:
        seen = set()
        for name in extract_link_targets(w):
            q = name.casefold()
            if mode == "fuzzy":
                target_ids = [x["id"] for x in words if q in x["term"].casefold()]
            else:
                target_ids = by_term.get(q, [])
            for tid in target_ids:
                if tid != w["id"] and tid not in seen:
                    seen.add(tid)
                    backlinks[tid].append(w["id"])
    return backlinks


def build_relation_index(words):
    """
    {単語ID: [{"kind", "word_id"(未登録ならNone), "name", "incoming"}]}
    自分で登録した関連語 (incoming=False) と、他の単語が自分を相手にして登録した関連語
    (incoming=True) を合わせたもの。同義語・対義語・関連語は、片方に登録すれば両方に表示される。
    """
    by_term = {}
    for w in words:
        by_term.setdefault(w["term"].casefold(), []).append(w)
    index = {w["id"]: [] for w in words}
    seen = {w["id"]: set() for w in words}

    def add(owner, kind, other, name, incoming):
        key = (kind, other["id"] if other else name.casefold())
        if key in seen[owner["id"]]:
            return
        seen[owner["id"]].add(key)
        index[owner["id"]].append({"kind": kind, "word_id": other["id"] if other else None,
                                   "name": name, "incoming": incoming})

    for w in words:
        for r in w["relations"]:
            cf = r["target"].strip().casefold()
            targets = [t for t in by_term.get(cf, []) if t["id"] != w["id"]]
            if targets:
                for t in targets:
                    add(w, r["kind"], t, t["term"], False)
            elif cf not in by_term:
                add(w, r["kind"], None, r["target"].strip(), False)
    for w in words:
        for r in w["relations"]:
            for t in by_term.get(r["target"].strip().casefold(), []):
                if t["id"] != w["id"]:
                    add(t, r["kind"], w, w["term"], True)
    order = {k: i for i, (_, k) in enumerate(RELATION_KINDS)}
    for entries in index.values():
        entries.sort(key=lambda e: order[e["kind"]])
    return index


def suggest_terms(words, query, limit=5, cutoff=0.6):
    """検索で0件のときの「もしかして」候補。綴りの近い見出し語を返す。"""
    q = query.strip().casefold()
    if len(q) < 2:
        return []
    q = normalize_text(query.strip())
    pool = {}
    for w in words:
        pool.setdefault(normalize_text(w["term"]), w["term"])
    return [pool[c] for c in difflib.get_close_matches(q, list(pool), n=limit, cutoff=cutoff)]


@lru_cache(maxsize=300000)
def normalize_text(s):
    """表記ゆれの比較用: 全角半角・大文字小文字・カタカナ/ひらがな・欧文のアクセント記号を無視。"""
    if s.isascii():
        return s.casefold()
    s = unicodedata.normalize("NFKC", s).casefold()
    s = "".join(chr(ord(ch) - 0x60) if "ァ" <= ch <= "ヶ" else ch for ch in s)
    out = []
    for ch in s:
        if ord(ch) < 0x250:
            out.extend(c for c in unicodedata.normalize("NFD", ch) if unicodedata.category(c) != "Mn")
        else:
            out.append(ch)
    return "".join(out)


def rewrite_links(text, old, new):
    """text 中の [old] リンク (大文字小文字・前後の空白を無視) を [new] に置き換える。(新しい文, 件数)"""
    old_cf = old.strip().casefold()
    count = 0

    def repl(m):
        nonlocal count
        if old_cf and m.group(1).strip().casefold() == old_cf:
            count += 1
            return f"[{new}]"
        return m.group(0)

    return LINK_PATTERN.sub(repl, text), count


def run_health_check(words, link_mode):
    """辞書の健康診断。{カテゴリ: [{"label", "word_id" または "term"/"sources"}]} を返す。"""
    terms_cf = {w["term"].casefold() for w in words}
    terms_list = list(terms_cf)

    def exists(name, mode):
        q = name.strip().casefold()
        if not q or q in terms_cf:
            return True
        return mode == "fuzzy" and any(q in t for t in terms_list)

    missing = {}

    def add_missing(name, word_id):
        entry = missing.setdefault(name.strip().casefold(), {"name": name.strip(), "sources": []})
        if word_id not in entry["sources"]:
            entry["sources"].append(word_id)

    for w in words:
        for name in extract_link_targets(w):
            if not exists(name, link_mode):
                add_missing(name, w["id"])
        for r in w["relations"]:
            if not exists(r["target"], "exact"):
                add_missing(r["target"], w["id"])
    missing_items = [{"label": f"{e['name']}  ({len(e['sources'])}件の項目から参照)",
                      "term": e["name"], "sources": e["sources"]}
                     for e in sorted(missing.values(), key=lambda e: (-len(e["sources"]), e["name"].casefold()))]

    no_examples = []
    for w in words:
        lacking = sum(1 for s in w["senses"] if not s["examples"])
        if w["senses"] and lacking:
            no_examples.append({"label": f"{format_list_entry(w)}  ({lacking}/{len(w['senses'])} 語義)",
                                "word_id": w["id"]})

    groups = {}
    for w in words:
        groups.setdefault(normalize_text(w["term"]), []).append(w)
    dups = [{"label": " / ".join(format_list_entry(x) for x in g), "word_id": g[0]["id"]}
            for g in groups.values() if len({x["term"] for x in g}) > 1]

    backlinks = build_backlinks(words, link_mode)
    relations = build_relation_index(words)
    isolated = [{"label": format_list_entry(w), "word_id": w["id"]} for w in words
                if not backlinks[w["id"]] and not extract_link_targets(w) and not relations[w["id"]]]

    return {
        "missing_links": missing_items,
        "no_senses": [{"label": format_list_entry(w), "word_id": w["id"]} for w in words if not w["senses"]],
        "no_examples": no_examples,
        "no_pos": [{"label": format_list_entry(w), "word_id": w["id"]} for w in words if not w["pos"]],
        "dup_candidates": dups,
        "isolated": isolated,
    }

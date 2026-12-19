# -*- coding: utf-8 -*-
"""HTML / 印刷用の書き出し (1ファイルで完結。画像も埋め込む)。"""
import base64
import html
from datetime import datetime

from .constants import APP_NAME, APP_SHORT, APP_VERSION, LINK_PATTERN, RELATION_KINDS
from .i18n import get_language, tr
from .logic import (build_backlinks, build_relation_index, format_list_entry, resolve_link, split_labels)
from .sorting import group_label, sort_words


HTML_CSS = """
:root { color-scheme: light; }
body { font-family: "Yu Gothic UI", "Hiragino Sans", Meiryo, system-ui, sans-serif; color: #1a1a1a;
       background: #fff; margin: 0; padding: 24px; line-height: 1.6; }
header, nav.index, main { max-width: 960px; margin: 0 auto; }
header h1 { margin: 0 0 4px; font-size: 1.8em; }
.meta { color: #666; margin: 0 0 16px; font-size: .9em; }
nav.index { margin-bottom: 16px; padding: 8px 0; border-top: 1px solid #ccc; border-bottom: 1px solid #ccc; }
nav.index a { display: inline-block; margin: 2px 6px; font-weight: bold; }
a { color: #0b5cad; }
a.ref { text-decoration: none; border-bottom: 1px dotted #0b5cad; }
.missing { color: #b00020; border-bottom: 1px dotted #b00020; }
h2 { font-size: 1.3em; margin: 22px 0 6px; padding-bottom: 2px; border-bottom: 2px solid #333; column-span: all; }
main.cols-2 { column-count: 2; column-gap: 10mm; }
.entry { break-inside: avoid; margin: 0 0 14px; padding-bottom: 8px; border-bottom: 1px solid #e3e3e3; }
.term { margin: 0 0 4px; font-size: 1.15em; }
.pos { font-size: .75em; font-weight: normal; color: #fff; background: #555; border-radius: 3px; padding: 1px 6px; }
.pron { font-size: .85em; font-weight: normal; color: #555; }
ol.senses { margin: 0; padding-left: 1.6em; }
ol.senses li { margin: 0 0 6px; }
.sense.single { margin: 0; }
p { margin: 0; white-space: pre-wrap; }
p.example { color: #333; margin-left: .6em; }
p.trans { color: #666; margin-left: 2.2em; font-size: .92em; }
p.note { margin-top: 4px; font-size: .9em; color: #333; }
p.rels { margin-top: 4px; font-size: .9em; }
.tag { display: inline-block; font-size: .72em; color: #7a4b00; background: #fff1d6; border: 1px solid #e0b565;
       border-radius: 3px; padding: 0 5px; margin-right: 4px; }
.lbl { font-size: .75em; color: #666; border: 1px solid #bbb; border-radius: 3px; padding: 0 4px; margin-right: 4px; }
p.backs { margin-top: 4px; font-size: .85em; color: #444; }
.fav { color: #d49a00; }
.read { font-size: .8em; font-weight: normal; color: #555; }
figure.media { display: inline-block; margin: 6px 10px 2px 0; vertical-align: top; }
figure.media img { max-width: 220px; max-height: 180px; border: 1px solid #ddd; }
figure.media figcaption { font-size: .8em; color: #555; max-width: 220px; }
p.audio { font-size: .85em; color: #444; margin-top: 4px; }
footer { max-width: 960px; margin: 24px auto 0; color: #888; font-size: .8em; }
@media (max-width: 700px) { main.cols-2 { column-count: 1; } }
@page { size: A4; margin: 15mm; }
@media print {
  body { padding: 0; font-size: 10pt; }
  nav.index { display: none; }
  a, a.ref { color: inherit; text-decoration: none; border-bottom: none; }
  .missing { color: inherit; border-bottom: none; }
  .pos { color: #000; background: none; border: 1px solid #555; }
  .tag { color: #000; background: none; border-color: #777; }
}
"""


def build_html(words, title, sort_mode, columns, include_backlinks, link_mode, settings, media_data=None):
    """
    辞書全体を、印刷にも向く 1 枚の自己完結 HTML 文字列にする。
    media_data: {添付ID: bytes}。渡すと画像を埋め込む (None なら画像は入れない)。
    """
    esc = html.escape
    words = sort_words(words, sort_mode, settings)
    backlinks = build_backlinks(words, link_mode) if include_backlinks else {}
    rel_index = build_relation_index(words)
    by_id = {w["id"]: w for w in words}

    def linkify(text):
        out, last = [], 0
        for m in LINK_PATTERN.finditer(text):
            out.append(esc(text[last:m.start()]))
            last = m.end()
            name = m.group(1).strip()
            if not name:
                out.append(esc(m.group(0)))
                continue
            candidates = resolve_link(words, name, link_mode)
            if candidates:
                out.append(f'<a class="ref" href="#w{candidates[0]["id"]}">{esc(name)}</a>')
            else:
                out.append(f'<span class="missing">{esc(name)}</span>')
        out.append(esc(text[last:]))
        return "".join(out)

    def sense_html(s):
        parts = []
        tags = "".join(f'<span class="tag">{esc(label)}</span>' for label in split_labels(s["labels"]))
        if s["meaning"].strip() or tags:
            parts.append(f'<p class="meaning">{tags}{linkify(s["meaning"])}</p>')
        for ex in s["examples"]:
            parts.append(f'<p class="example"><span class="lbl">{esc(tr("例"))}</span>{linkify(ex["text"])}</p>')
            if ex["translation"].strip():
                parts.append(f'<p class="trans">→ {linkify(ex["translation"])}</p>')
        return "".join(parts)

    def relations_html(w):
        entries = rel_index.get(w["id"], [])
        out = []
        for kind_label, kind in RELATION_KINDS:
            items = []
            for e in (x for x in entries if x["kind"] == kind):
                if e["word_id"] in by_id:
                    items.append(f'<a class="ref" href="#w{e["word_id"]}">{esc(format_list_entry(by_id[e["word_id"]]))}</a>')
                else:
                    items.append(f'<span class="missing">{esc(e["name"])}</span>')
            if items:
                out.append(f'<p class="rels"><span class="lbl">{esc(tr(kind_label))}</span>{"、".join(items)}</p>')
        return "".join(out)

    def entry_html(w):
        head = '<h3 class="term">' + ('<span class="fav">\u2605</span> ' if w["favorite"] else "") + esc(w["term"])
        if w["reading"]:
            head += f' <span class="read">{esc(w["reading"])}</span>'
        if w["pos"]:
            head += f' <span class="pos">{esc(w["pos"])}</span>'
        if w["pronunciation"]:
            head += f' <span class="pron">{esc(w["pronunciation"])}</span>'
        head += "</h3>"
        senses = w["senses"]
        if len(senses) == 1:
            body = f'<div class="sense single">{sense_html(senses[0])}</div>'
        elif senses:
            body = '<ol class="senses">' + "".join(f"<li>{sense_html(s)}</li>" for s in senses) + "</ol>"
        else:
            body = ""
        tags = ""
        if w["tags"]:
            tags = '<p class="rels">' + "".join(f'<span class="tag">#{esc(t)}</span>' for t in w["tags"]) + "</p>"
        medias = ""
        for m in w["media"]:
            cap = esc(m["caption"] or m["filename"])
            if m["kind"] == "image" and media_data is not None and m["id"] in media_data:
                uri = base64.b64encode(media_data[m["id"]]).decode("ascii")
                medias += (f'<figure class="media"><img alt="{cap}" src="data:{esc(m["mime"])};base64,{uri}">'
                           f'<figcaption>{cap}</figcaption></figure>')
            elif m["kind"] == "audio":
                medias += f'<p class="audio">\U0001F50A {cap}</p>'
        note = ""
        if w["note"].strip():
            note = f'<p class="note"><span class="lbl">{esc(tr("メモ"))}</span>{linkify(w["note"])}</p>'
        backs = ""
        refs = [by_id[i] for i in backlinks.get(w["id"], []) if i in by_id]
        if refs:
            links = ", ".join(f'<a href="#w{r["id"]}">{esc(format_list_entry(r))}</a>' for r in refs)
            backs = f'<p class="backs"><span class="lbl">{esc(tr("参照元"))}</span>{links}</p>'
        return f'<article class="entry" id="w{w["id"]}">{head}{body}{medias}{relations_html(w)}{tags}{note}{backs}</article>'

    groups = []
    for w in words:
        label = group_label(w, sort_mode, settings)
        if not groups or groups[-1][0] != label:
            groups.append((label, []))
        groups[-1][1].append(w)

    nav = ""
    if sort_mode != "registered" and len(groups) > 1:
        nav = '<nav class="index">' + "".join(
            f'<a href="#g{i}">{esc(label)}</a>' for i, (label, _) in enumerate(groups)) + "</nav>"
    body = []
    for i, (label, items) in enumerate(groups):
        if label:
            body.append(f'<h2 id="g{i}">{esc(label)}</h2>')
        body.extend(entry_html(w) for w in items)

    cols = 2 if columns == 2 else 1
    today = datetime.now().strftime("%Y-%m-%d")
    return (
        f'<!DOCTYPE html>\n<html lang="{get_language()}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{esc(title)}</title>\n<style>{HTML_CSS}</style>\n</head>\n<body>\n"
        f'<header><h1>{esc(title)}</h1>'
        f'<p class="meta">{len(words)} words · {today} · {esc(APP_NAME)} {esc(APP_VERSION)}</p></header>\n'
        f"{nav}\n<main class=\"cols-{cols}\">\n" + "\n".join(body) + "\n</main>\n"
        f'<footer>Generated by {esc(APP_NAME)} ({esc(APP_SHORT)}) {esc(APP_VERSION)}</footer>\n'
        "</body>\n</html>\n")
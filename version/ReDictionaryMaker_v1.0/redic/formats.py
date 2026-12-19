# -*- coding: utf-8 -*-
"""書き出し・読み込みの形式: JSON (チェックサム付き) と CSV (Excel 用)。"""
import base64
import binascii
import hashlib
import json
import re
from datetime import datetime

from .constants import (APP_SHORT, APP_VERSION, CSV_COLUMNS, CSV_RELATION_COLUMNS, EXAMPLE_FIELDS,
                        EXPORT_FORMAT_NAME, EXPORT_FORMAT_VERSION, LEGACY_EXPORT_FORMAT_NAME,
                        LEGACY_WORD_FIELDS, MAX_MEDIA_BYTES, MEDIA_FIELDS, MEDIA_KINDS,
                        PREV_EXPORT_FORMAT_NAME, RELATION_FIELDS, RELATION_KIND_VALUES, SENSE_FIELDS,
                        SENSE_FIELDS_V1, WORD_FIELDS, WORD_FIELDS_V1, WORD_FIELDS_V3)
from .logic import clean_relations, clean_tags, normalize_labels


class ImportFormatError(Exception):
    """読み込もうとしたJSONが、このアプリの書き出しファイルではない/壊れている。"""


def _words_checksum(words):
    blob = json.dumps(words, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_export_payload(words, source_name):
    """words は DatabaseManager.export_words() の結果 (media[i]["data"] に中身が入っている)。"""
    items = [{
        "term": w["term"], "reading": w["reading"], "pronunciation": w["pronunciation"], "pos": w["pos"],
        "note": w["note"], "favorite": bool(w["favorite"]), "tags": list(w["tags"]),
        "senses": [{"meaning": s["meaning"], "labels": s["labels"],
                    "examples": [{"text": ex["text"], "translation": ex["translation"]} for ex in s["examples"]]}
                   for s in w["senses"]],
        "relations": [{"kind": r["kind"], "target": r["target"]} for r in w["relations"]],
        "media": [{"kind": m["kind"], "filename": m["filename"], "mime": m["mime"], "caption": m["caption"],
                   "data": base64.b64encode(m["data"]).decode("ascii")} for m in w["media"]],
    } for w in words]
    return {
        "format": EXPORT_FORMAT_NAME,
        "format_version": EXPORT_FORMAT_VERSION,
        "app_version": f"{APP_SHORT} {APP_VERSION}",
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "source_db": source_name,
        "count": len(items),
        "checksum": _words_checksum(items),
        "words": items,
    }


def _expect(cond, message):
    if not cond:
        raise ImportFormatError(message)


def _is_str_list_of(items, fields):
    return isinstance(items, list) and all(
        isinstance(x, dict) and set(x.keys()) == set(fields) and all(isinstance(x[k], str) for k in fields)
        for x in items)


def _convert_word(i, w, kind):
    """kind: legacy (Re.DicSearcher v7.0) / v1 (DicMaker v1.0) / v2 (DicMaker v2.0) / v3 → 共通の単語データへ。
    v3 より前の形式には、読み・お気に入り・タグ・添付が無いので None にする (上書き取り込みでも既存の値を残す)。"""
    where = f"{i} 件目"
    fields = {"legacy": LEGACY_WORD_FIELDS, "v1": WORD_FIELDS_V1, "v2": WORD_FIELDS, "v3": WORD_FIELDS_V3}[kind]
    _expect(isinstance(w, dict) and set(w.keys()) == set(fields), f"{where}のデータの形式が正しくありません。")
    _expect(all(isinstance(w[k], str) for k in fields
                if k not in ("senses", "relations", "favorite", "tags", "media")),
            f"{where}のデータの形式が正しくありません。")
    _expect(w["term"].strip(), f"{where}の単語が空です。")
    word = {"term": w["term"], "pronunciation": w["pronunciation"], "pos": w["pos"],
            "note": w.get("note", ""), "senses": [], "relations": [],
            "reading": None, "favorite": None, "tags": None, "media": None}
    if kind == "legacy":
        if w["meaning"].strip() or w["example"].strip():
            word["senses"] = [{"meaning": w["meaning"], "labels": "",
                               "examples": [{"text": w["example"], "translation": ""}] if w["example"].strip() else []}]
    elif kind == "v1":
        _expect(_is_str_list_of(w["senses"], SENSE_FIELDS_V1), f"{where}の語義データの形式が正しくありません。")
        word["senses"] = [{"meaning": s["meaning"], "labels": "",
                           "examples": [{"text": s["example"], "translation": ""}] if s["example"].strip() else []}
                          for s in w["senses"]]
    else:
        senses = w["senses"]
        if kind == "v3":
            _expect(isinstance(w["favorite"], bool), f"{where}のお気に入りデータの形式が正しくありません。")
            _expect(isinstance(w["tags"], list) and all(isinstance(t, str) for t in w["tags"]),
                    f"{where}のタグデータの形式が正しくありません。")
            media = w["media"]
            _expect(isinstance(media, list) and all(
                isinstance(m, dict) and set(m.keys()) == set(MEDIA_FIELDS)
                and all(isinstance(m[k], str) for k in MEDIA_FIELDS) and m["kind"] in MEDIA_KINDS
                for m in media), f"{where}の添付データの形式が正しくありません。")
            decoded = []
            for m in media:
                try:
                    blob = base64.b64decode(m["data"].encode("ascii"), validate=True)
                except (binascii.Error, ValueError):
                    raise ImportFormatError(f"{where}の添付ファイルのデータが壊れています。") from None
                _expect(0 < len(blob) <= MAX_MEDIA_BYTES, f"{where}の添付ファイルのサイズが正しくありません。")
                decoded.append({"id": None, "kind": m["kind"], "filename": m["filename"],
                                "mime": m["mime"], "caption": m["caption"], "data": blob})
            word.update(reading=w["reading"], favorite=w["favorite"], tags=clean_tags(w["tags"]), media=decoded)
        _expect(isinstance(senses, list) and all(
            isinstance(s, dict) and set(s.keys()) == set(SENSE_FIELDS)
            and isinstance(s["meaning"], str) and isinstance(s["labels"], str)
            and _is_str_list_of(s["examples"], EXAMPLE_FIELDS) for s in senses),
            f"{where}の語義データの形式が正しくありません。")
        _expect(_is_str_list_of(w["relations"], RELATION_FIELDS)
                and all(r["kind"] in RELATION_KIND_VALUES and r["target"].strip() for r in w["relations"]),
                f"{where}の関連語データの形式が正しくありません。")
        word["senses"] = [{"meaning": s["meaning"], "labels": s["labels"],
                           "examples": [{"text": e["text"], "translation": e["translation"]} for e in s["examples"]]}
                          for s in senses]
        word["relations"] = [{"kind": r["kind"], "target": r["target"]} for r in w["relations"]]
    return word


def parse_export_payload(payload):
    """
    検証に通れば単語リスト (共通の単語データ) を返す。通らなければ ImportFormatError。
    読めるのは Dictionary Maker (v1.0 / v2.0) と Re.DicSearcher v7.0 の書き出しだけ。
    """
    fmt = payload.get("format") if isinstance(payload, dict) else None
    if fmt not in (EXPORT_FORMAT_NAME, PREV_EXPORT_FORMAT_NAME, LEGACY_EXPORT_FORMAT_NAME):
        raise ImportFormatError(
            "このファイルは Re Dictionary Maker (または Dictionary Maker / Re.DicSearcher v7.0) の\n"
            "[EXPORT TO JSON] で書き出したJSONではありません。\n"
            "(それらのアプリが書き出したファイルのみ読み込めます)")
    version = payload.get("format_version")
    if fmt == LEGACY_EXPORT_FORMAT_NAME:
        kind, ok = "legacy", version == 1
    elif fmt == PREV_EXPORT_FORMAT_NAME:
        kind, ok = ({1: "v1", 2: "v2"}.get(version), version in (1, 2))
    else:
        kind, ok = "v3", version == EXPORT_FORMAT_VERSION
    if not isinstance(version, int) or isinstance(version, bool) or not ok:
        raise ImportFormatError("このファイルは新しい形式、または不明な形式のため読み込めません。")
    words = payload.get("words")
    if not isinstance(words, list):
        raise ImportFormatError("単語データ (words) が見つかりません。")
    cleaned = [_convert_word(i, w, kind) for i, w in enumerate(words, 1)]
    if payload.get("count") != len(words):
        raise ImportFormatError("件数が一致しません。ファイルが壊れている可能性があります。")
    if payload.get("checksum") != _words_checksum(words):
        raise ImportFormatError(
            "チェックサムが一致しません。\n"
            "ファイルが編集された、または壊れている可能性があります。")
    return cleaned


# ==========================================
#  CSV (Excel で一括編集するための書き出し / 取り込み)
# ==========================================
class CsvFormatError(Exception):
    def __init__(self, errors):
        super().__init__("\n".join(errors))
        self.errors = list(errors)


def decode_csv_bytes(data):
    """Excel が保存する Shift_JIS(CP932) と、UTF-8 (BOM 付き可) の両方を読む。"""
    for encoding in ("utf-8-sig", "cp932"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CsvFormatError(["文字コードを判別できません (UTF-8 または Shift_JIS のCSVのみ対応)。"])


def words_to_csv_rows(words):
    """
    1行 = 1つの例文 (例文がない語義は1行、語義がない単語も1行)。
    term / pos / sense_no は全行に入れ、発音・メモ・関連語は単語の最初の行、
    ラベル・意味は語義の最初の行だけに入れる (取り込み時は、空でない最初の値を採用)。
    """
    rows = [list(CSV_COLUMNS)]
    for w in words:
        rel = {col: "\n".join(r["target"] for r in w["relations"] if r["kind"] == kind)
               for col, kind in CSV_RELATION_COLUMNS.items()}
        first = True
        for n, s in enumerate(w["senses"] or [None], 1):
            for j, ex in enumerate((s["examples"] if s else []) or [None]):
                word_cols = ([w["reading"], w["pronunciation"], w["note"], "、".join(w["tags"]),
                              "1" if w["favorite"] else "", rel["synonyms"], rel["antonyms"], rel["related"]]
                             if first else [""] * 8)
                first = False
                rows.append([w["term"], w["pos"]] + word_cols + [
                    str(n) if s else "",
                    s["labels"] if s and j == 0 else "",
                    s["meaning"] if s and j == 0 else "",
                    ex["text"] if ex else "",
                    ex["translation"] if ex else ""])
    return rows


def _split_cell_targets(cell):
    return [t.strip() for t in re.split(r"[\n；;]+", cell) if t.strip()]


_TRUE_CELLS = {"1", "true", "yes", "y", "on", "t", "\u2605", "\u25cb", "\u2713", "\u2714", "はい"}


def parse_csv_rows(rows, pos_list):
    """CSV の行リストを単語データに変換する。(単語リスト, 注意メッセージ)。形式エラーは CsvFormatError。
    reading / tags / favorite の列が無い CSV では、その項目は None (上書き取り込みでも既存の値を残す)。"""
    if not rows or not any(c.strip() for c in rows[0]):
        raise CsvFormatError(["ファイルが空です。"])
    header = [h.strip().lstrip("\ufeff").lower() for h in rows[0]]
    if "term" not in header:
        raise CsvFormatError(["1行目 (見出し行) に 'term' 列がありません。"])
    idx = {name: header.index(name) for name in CSV_COLUMNS if name in header}
    errors, warnings = [], []
    entries, order, last_sense = {}, [], {}
    for lineno, row in enumerate(rows[1:], 2):
        if not any(c.strip() for c in row):
            continue

        def get(name, row=row):
            i = idx.get(name)
            return row[i] if i is not None and i < len(row) else ""

        term = get("term").strip()
        if not term:
            errors.append(f"{lineno} 行目: term が空です。")
            continue
        pos = get("pos").strip()
        key = (term, pos)
        raw_no = get("sense_no").strip()
        if raw_no:
            try:
                number = int(float(raw_no))
            except (ValueError, OverflowError):
                errors.append(f"{lineno} 行目: sense_no '{raw_no}' が数字ではありません。")
                continue
            if number < 1:
                errors.append(f"{lineno} 行目: sense_no は 1 以上にしてください。")
                continue
        else:
            number = last_sense.get(key, 1)
        if key not in entries:
            entries[key] = {"term": term, "pos": pos, "pronunciation": "", "note": "", "reading": "",
                            "tags": "", "favorite": False, "relations": [], "senses": {}}
            order.append(key)
            if pos and pos not in pos_list:
                warnings.append(f"品詞 '{pos}' は、この辞書の品詞一覧にありません。")
        e = entries[key]
        last_sense[key] = number
        if not e["pronunciation"]:
            e["pronunciation"] = get("pronunciation").strip()
        if not e["note"]:
            e["note"] = get("note").strip()
        if not e["reading"]:
            e["reading"] = get("reading").strip()
        if not e["tags"]:
            e["tags"] = get("tags").strip()
        if get("favorite").strip().casefold() in _TRUE_CELLS:
            e["favorite"] = True
        for col, kind in CSV_RELATION_COLUMNS.items():
            e["relations"].extend({"kind": kind, "target": t} for t in _split_cell_targets(get(col)))
        s = e["senses"].setdefault(number, {"meaning": "", "labels": "", "examples": []})
        if not s["meaning"]:
            s["meaning"] = get("meaning").strip()
        if not s["labels"]:
            s["labels"] = normalize_labels(get("labels"))
        ex_text, ex_tr = get("example").strip(), get("translation").strip()
        if ex_text or ex_tr:
            s["examples"].append({"text": ex_text, "translation": ex_tr})
    if errors:
        raise CsvFormatError(errors)
    if not entries:
        raise CsvFormatError(["取り込める行がありません。"])
    words = []
    for key in order:
        e = entries[key]
        senses = [s for _, s in sorted(e["senses"].items()) if s["meaning"] or s["labels"] or s["examples"]]
        words.append({"term": e["term"], "pos": e["pos"], "pronunciation": e["pronunciation"],
                      "note": e["note"], "senses": senses, "relations": clean_relations(e["relations"]),
                      "reading": e["reading"] if "reading" in idx else None,
                      "tags": clean_tags(e["tags"]) if "tags" in idx else None,
                      "favorite": e["favorite"] if "favorite" in idx else None,
                      "media": None})
    return words, list(dict.fromkeys(warnings))
# -*- coding: utf-8 -*-
"""データベース (カセット) の管理。SQLite。"""
import os
import sqlite3
from datetime import datetime

from .constants import APP_SHORT, APP_VERSION, SCHEMA_VERSION
from .logic import clean_relations, clean_senses, clean_tags, rewrite_links, split_labels, normalize_labels
from .paths import same_path
from .settings import CartridgeSettings


class DuplicateWordError(Exception):
    """同じ (単語, 品詞) の組み合わせが既に存在する。"""


class NotCartridgeError(sqlite3.DatabaseError):
    """辞書カセット (Dictionary Maker の DB) ではないファイル。"""


REQUIRED_COLUMNS = {"id", "term", "pronunciation", "pos", "sort_order"}
SELECT_COLUMNS = "id, term, pronunciation, pos, note, sort_order, reading, favorite"


class DatabaseManager:
    """
    スキーマ v5:
      dictionary(id, term, pronunciation, pos, note, sort_order, reading, favorite)   UNIQUE(term, pos)
      senses(id, word_id, sense_order, meaning, labels)             ← 1単語に複数の語義 (ラベル付き)
      examples(id, sense_id, example_order, text, translation)      ← 1語義に複数の例文 (訳付き)
      relations(id, word_id, rel_order, kind, target)               ← 同義語・対義語・関連語 (相手は単語名)
      tags(id, word_id, tag_order, tag)                             ← タグ
      media(id, word_id, media_order, kind, filename, mime, caption, data)   ← 画像・音声 (DB内に保存)
      db_metadata(key, value)                                       ← schema_version / pos_list / preset_labels / custom_sorts
    旧形式 (Re.DicSearcher v6/v7, DicMaker v1.0 / v2.0) は、初回オープン時に自動変換し、
    変換前のコピーを <名前>_before_ReDic_v1.0.db として残す。
    """

    def __init__(self, db_path):
        self.db_path = os.path.abspath(db_path)
        self.conn = None
        self.backup_path = None      # 旧形式を変換したときの、変換前コピーの場所
        self.settings = CartridgeSettings()
        self._open()

    # ---- 接続・マイグレーション ----
    def _open(self):
        is_new = (not os.path.exists(self.db_path)) or os.path.getsize(self.db_path) == 0
        self.conn = sqlite3.connect(self.db_path)
        try:
            self.conn.execute("PRAGMA foreign_keys = ON")
            if not is_new:
                self._check_cartridge()
                self._backup_before_migration()
            self._migrate()
            self.settings.load(self.conn)
        except Exception:
            self.conn.close()
            self.conn = None
            raise

    def _check_cartridge(self):
        row = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='dictionary'").fetchone()
        if row is None:
            raise NotCartridgeError("辞書データ (dictionary テーブル) が見つかりません。")
        if not REQUIRED_COLUMNS <= self._table_columns("dictionary"):
            raise NotCartridgeError("dictionary テーブルの構造が辞書カセットのものと違います。")

    def _table_columns(self, table):
        return {r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")}

    def _schema_version(self):
        try:
            row = self.conn.execute(
                "SELECT value FROM db_metadata WHERE key='schema_version'").fetchone()
        except sqlite3.OperationalError:
            return 1
        return int(row[0]) if row and str(row[0]).isdigit() else 1

    def _backup_before_migration(self):
        if self._schema_version() >= SCHEMA_VERSION:
            return
        base, ext = os.path.splitext(self.db_path)
        ext = ext or ".db"
        dest = f"{base}_before_{APP_SHORT}_{APP_VERSION}{ext}"
        if os.path.exists(dest):
            dest = f"{base}_before_{APP_SHORT}_{APP_VERSION}_{datetime.now():%Y%m%d%H%M%S}{ext}"
        out = sqlite3.connect(dest)
        try:
            self.conn.backup(out)
        finally:
            out.close()
        self.backup_path = dest

    def _ensure_column(self, table, column, definition):
        if column not in self._table_columns(table):
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def _migrate(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS dictionary (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    term TEXT,
                    pronunciation TEXT,
                    pos TEXT,
                    note TEXT NOT NULL DEFAULT '',
                    sort_order INTEGER,
                    UNIQUE(term, pos)
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS db_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS senses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word_id INTEGER NOT NULL REFERENCES dictionary(id) ON DELETE CASCADE,
                    sense_order INTEGER NOT NULL,
                    meaning TEXT NOT NULL DEFAULT '',
                    labels TEXT NOT NULL DEFAULT ''
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS examples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sense_id INTEGER NOT NULL REFERENCES senses(id) ON DELETE CASCADE,
                    example_order INTEGER NOT NULL,
                    text TEXT NOT NULL DEFAULT '',
                    translation TEXT NOT NULL DEFAULT ''
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS relations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word_id INTEGER NOT NULL REFERENCES dictionary(id) ON DELETE CASCADE,
                    rel_order INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    target TEXT NOT NULL
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word_id INTEGER NOT NULL REFERENCES dictionary(id) ON DELETE CASCADE,
                    tag_order INTEGER NOT NULL,
                    tag TEXT NOT NULL
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS media (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word_id INTEGER NOT NULL REFERENCES dictionary(id) ON DELETE CASCADE,
                    media_order INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    filename TEXT NOT NULL DEFAULT '',
                    mime TEXT NOT NULL DEFAULT '',
                    caption TEXT NOT NULL DEFAULT '',
                    data BLOB NOT NULL
                )
            """)
            self._ensure_column("dictionary", "note", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column("dictionary", "reading", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column("dictionary", "favorite", "INTEGER NOT NULL DEFAULT 0")
            self._ensure_column("senses", "labels", "TEXT NOT NULL DEFAULT ''")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_senses_word ON senses(word_id, sense_order)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_examples_sense ON examples(sense_id, example_order)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_relations_word ON relations(word_id, rel_order)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_tags_word ON tags(word_id, tag_order)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_media_word ON media(word_id, media_order)")
            version = self._schema_version()
            if version < 3:
                self._migrate_legacy_senses()
            if version < 4:
                self._migrate_legacy_examples()
            if version < SCHEMA_VERSION:
                self.conn.execute(
                    "INSERT OR REPLACE INTO db_metadata (key, value) VALUES ('schema_version', ?)",
                    (str(SCHEMA_VERSION),))

    def _migrate_legacy_senses(self):
        """v1/v2 の dictionary.meaning / example を、1つ目の語義 (と例文) へ移す。旧列は残す。"""
        if not {"meaning", "example"} <= self._table_columns("dictionary"):
            return
        rows = self.conn.execute("SELECT id, meaning, example FROM dictionary ORDER BY id").fetchall()
        for word_id, meaning, example in rows:
            meaning, example = meaning or "", example or ""
            if not (meaning.strip() or example.strip()):
                continue
            if self.conn.execute("SELECT 1 FROM senses WHERE word_id = ?", (word_id,)).fetchone():
                continue
            cur = self.conn.execute(
                "INSERT INTO senses (word_id, sense_order, meaning) VALUES (?, 1, ?)", (word_id, meaning))
            if example.strip():
                self.conn.execute(
                    "INSERT INTO examples (sense_id, example_order, text) VALUES (?, 1, ?)",
                    (cur.lastrowid, example))

    def _migrate_legacy_examples(self):
        """v3 (DicMaker v1.0) の senses.example を、独立した例文の1件目へ移す。旧列は残す。"""
        if "example" not in self._table_columns("senses"):
            return
        for sense_id, example in self.conn.execute(
                "SELECT id, example FROM senses ORDER BY id").fetchall():
            if not (example or "").strip():
                continue
            if self.conn.execute("SELECT 1 FROM examples WHERE sense_id = ?", (sense_id,)).fetchone():
                continue
            self.conn.execute(
                "INSERT INTO examples (sense_id, example_order, text) VALUES (?, 1, ?)", (sense_id, example))

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    # ---- 参照 ----
    @staticmethod
    def _to_dict(row):
        return {"id": row[0], "term": row[1] or "", "pronunciation": row[2] or "", "pos": row[3] or "",
                "note": row[4] or "", "sort_order": row[5], "reading": row[6] or "",
                "favorite": bool(row[7]), "senses": [], "relations": [], "tags": [], "media": []}

    def _load_children(self, words, word_id=None):
        by_id = {w["id"]: w for w in words}
        where, args = ("", ()) if word_id is None else (" WHERE word_id = ?", (word_id,))
        senses = {}
        for sid, wid, meaning, labels in self.conn.execute(
                "SELECT id, word_id, meaning, labels FROM senses" + where + " ORDER BY word_id, sense_order, id", args):
            if wid in by_id:
                s = {"id": sid, "meaning": meaning or "", "labels": labels or "", "examples": []}
                by_id[wid]["senses"].append(s)
                senses[sid] = s
        ex_where = "" if word_id is None else " WHERE s.word_id = ?"
        for eid, sid, text, translation in self.conn.execute(
                "SELECT e.id, e.sense_id, e.text, e.translation FROM examples e "
                "JOIN senses s ON s.id = e.sense_id" + ex_where + " ORDER BY e.sense_id, e.example_order, e.id", args):
            if sid in senses:
                senses[sid]["examples"].append({"id": eid, "text": text or "", "translation": translation or ""})
        for rid, wid, kind, target in self.conn.execute(
                "SELECT id, word_id, kind, target FROM relations" + where + " ORDER BY word_id, rel_order, id", args):
            if wid in by_id:
                by_id[wid]["relations"].append({"id": rid, "kind": kind, "target": target})
        for wid, tag in self.conn.execute(
                "SELECT word_id, tag FROM tags" + where + " ORDER BY word_id, tag_order, id", args):
            if wid in by_id:
                by_id[wid]["tags"].append(tag)
        for mid, wid, kind, filename, mime, caption, size in self.conn.execute(
                "SELECT id, word_id, kind, filename, mime, caption, LENGTH(data) FROM media" + where
                + " ORDER BY word_id, media_order, id", args):
            if wid in by_id:
                by_id[wid]["media"].append({"id": mid, "kind": kind, "filename": filename, "mime": mime,
                                            "caption": caption, "size": size})

    def get_all_words(self):
        """登録順 (sort_order) で全件を返す。表示用の並べ替えは呼び出し側で行う。"""
        cur = self.conn.execute(
            f"SELECT {SELECT_COLUMNS} FROM dictionary ORDER BY sort_order IS NULL, sort_order, id")
        words = [self._to_dict(r) for r in cur.fetchall()]
        self._load_children(words)
        return words

    def export_words(self):
        """書き出し用: 全件 + 添付ファイルの中身 (media[i]["data"] に bytes)。"""
        words = self.get_all_words()
        blobs = dict(self.conn.execute("SELECT id, data FROM media"))
        for w in words:
            for m in w["media"]:
                m["data"] = bytes(blobs.get(m["id"], b""))
        return words

    def get_media_data(self, media_id):
        row = self.conn.execute("SELECT data FROM media WHERE id = ?", (media_id,)).fetchone()
        return bytes(row[0]) if row else None

    def all_tags(self):
        """辞書内のタグ一覧 (大文字小文字を区別せず、先に見つけた表記を採用)。"""
        found = {}
        for (tag,) in self.conn.execute("SELECT tag FROM tags ORDER BY id"):
            found.setdefault(tag.casefold(), tag)
        return sorted(found.values(), key=str.casefold)

    def get_word(self, word_id):
        row = self.conn.execute(
            f"SELECT {SELECT_COLUMNS} FROM dictionary WHERE id = ?", (word_id,)).fetchone()
        if not row:
            return None
        words = [self._to_dict(row)]
        self._load_children(words, word_id)
        return words[0]

    def find_id(self, term, pos):
        row = self.conn.execute(
            "SELECT id FROM dictionary WHERE term = ? AND pos = ?", (term, pos)).fetchone()
        return row[0] if row else None

    def count(self):
        return self.conn.execute("SELECT COUNT(*) FROM dictionary").fetchone()[0]

    # ---- 更新 ----
    def _next_order(self):
        row = self.conn.execute("SELECT MAX(sort_order) FROM dictionary").fetchone()
        return 1 if row[0] is None else row[0] + 1

    def _write_children(self, word_id, data):
        """語義・例文・関連語を丸ごと入れ替える (呼び出し元のトランザクション内で使う)。"""
        self.conn.execute(
            "DELETE FROM examples WHERE sense_id IN (SELECT id FROM senses WHERE word_id = ?)", (word_id,))
        self.conn.execute("DELETE FROM senses WHERE word_id = ?", (word_id,))
        self.conn.execute("DELETE FROM relations WHERE word_id = ?", (word_id,))
        for n, s in enumerate(clean_senses(data["senses"]), 1):
            cur = self.conn.execute(
                "INSERT INTO senses (word_id, sense_order, meaning, labels) VALUES (?, ?, ?, ?)",
                (word_id, n, s["meaning"], s["labels"]))
            self.conn.executemany(
                "INSERT INTO examples (sense_id, example_order, text, translation) VALUES (?, ?, ?, ?)",
                [(cur.lastrowid, j, ex["text"], ex["translation"]) for j, ex in enumerate(s["examples"], 1)])
        self.conn.executemany(
            "INSERT INTO relations (word_id, rel_order, kind, target) VALUES (?, ?, ?, ?)",
            [(word_id, n, r["kind"], r["target"]) for n, r in enumerate(clean_relations(data["relations"]), 1)])
        if data.get("tags") is not None:
            self.conn.execute("DELETE FROM tags WHERE word_id = ?", (word_id,))
            self.conn.executemany(
                "INSERT INTO tags (word_id, tag_order, tag) VALUES (?, ?, ?)",
                [(word_id, n, t) for n, t in enumerate(clean_tags(data["tags"]), 1)])
        if data.get("media") is not None:
            self._sync_media(word_id, data["media"])

    def _sync_media(self, word_id, items):
        """添付を入れ替える。id が既存のものは中身を残して順番・キャプションだけ更新、id なしは新規追加。"""
        existing = {r[0] for r in self.conn.execute("SELECT id FROM media WHERE word_id = ?", (word_id,))}
        keep = set()
        for n, m in enumerate(items, 1):
            mid = m.get("id")
            if mid in existing:
                self.conn.execute("UPDATE media SET media_order = ?, caption = ? WHERE id = ?",
                                  (n, m.get("caption", ""), mid))
                keep.add(mid)
            elif m.get("data"):
                self.conn.execute(
                    "INSERT INTO media (word_id, media_order, kind, filename, mime, caption, data) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (word_id, n, m["kind"], m.get("filename", ""), m.get("mime", ""),
                     m.get("caption", ""), sqlite3.Binary(m["data"])))
        for mid in existing - keep:
            self.conn.execute("DELETE FROM media WHERE id = ?", (mid,))

    def _insert_word_row(self, data, order):
        cur = self.conn.execute(
            "INSERT INTO dictionary (term, pronunciation, pos, note, sort_order, reading, favorite) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (data["term"], data["pronunciation"], data["pos"], data["note"], order,
             data.get("reading") or "", 1 if data.get("favorite") else 0))
        return cur.lastrowid

    def _update_word_row(self, word_id, data):
        """reading / favorite は、data に無い (None の) ときは今の値を残す。"""
        sets = ["term=?", "pronunciation=?", "pos=?", "note=?"]
        args = [data["term"], data["pronunciation"], data["pos"], data["note"]]
        if data.get("reading") is not None:
            sets.append("reading=?")
            args.append(data["reading"])
        if data.get("favorite") is not None:
            sets.append("favorite=?")
            args.append(1 if data["favorite"] else 0)
        cur = self.conn.execute(f"UPDATE dictionary SET {', '.join(sets)} WHERE id=?", (*args, word_id))
        return cur.rowcount

    def add_word(self, data):
        with self.conn:
            if self.find_id(data["term"], data["pos"]) is not None:
                raise DuplicateWordError()
            word_id = self._insert_word_row(data, self._next_order())
            self._write_children(word_id, data)
            return word_id

    def update_word(self, word_id, data, rewrite_from=None):
        """
        ID を指定して更新 (単語名・品詞・語義・例文・関連語すべて変更可)。
        rewrite_from を渡すと、辞書全体の [rewrite_from] リンクと関連語の相手を、新しい単語名へ書き換える。
        書き換えたリンクの件数を返す。
        """
        with self.conn:
            other = self.find_id(data["term"], data["pos"])
            if other is not None and other != word_id:
                raise DuplicateWordError()
            if self._update_word_row(word_id, data) == 0:
                raise KeyError(word_id)
            self._write_children(word_id, data)
            if rewrite_from:
                return self._link_refs(rewrite_from, data["term"])[0]
            return 0

    def delete_word(self, word_id):
        with self.conn:
            self.conn.execute(
                "DELETE FROM examples WHERE sense_id IN (SELECT id FROM senses WHERE word_id = ?)", (word_id,))
            self.conn.execute("DELETE FROM senses WHERE word_id = ?", (word_id,))
            self.conn.execute("DELETE FROM relations WHERE word_id = ?", (word_id,))
            self.conn.execute("DELETE FROM tags WHERE word_id = ?", (word_id,))
            self.conn.execute("DELETE FROM media WHERE word_id = ?", (word_id,))
            self.conn.execute("DELETE FROM dictionary WHERE id = ?", (word_id,))

    def set_favorite(self, word_id, flag):
        with self.conn:
            self.conn.execute("UPDATE dictionary SET favorite = ? WHERE id = ?", (1 if flag else 0, word_id))

    # ---- 品詞・ラベルの一括変更 (詳細設定から) ----
    def rename_pos(self, mapping):
        """{旧品詞: 新品詞}。同じ (単語, 品詞) が既にあって衝突する単語は、変更せず一覧で返す。"""
        skipped = []
        with self.conn:
            for old, new in mapping.items():
                if old == new:
                    continue
                for wid, term in self.conn.execute(
                        "SELECT id, term FROM dictionary WHERE pos = ?", (old,)).fetchall():
                    if self.find_id(term, new) is not None:
                        skipped.append(f"{term} ({old} → {new})")
                    else:
                        self.conn.execute("UPDATE dictionary SET pos = ? WHERE id = ?", (new, wid))
        return skipped

    def rename_label(self, old, new):
        """全語義の「ラベル」欄の old を new に置き換える (new が空なら取り除く)。変更した語義の数を返す。"""
        changed = 0
        old_cf = old.casefold()
        with self.conn:
            for sid, labels in self.conn.execute("SELECT id, labels FROM senses").fetchall():
                names = split_labels(labels)
                if old_cf not in {n.casefold() for n in names}:
                    continue
                replaced = [new if n.casefold() == old_cf else n for n in names]
                self.conn.execute("UPDATE senses SET labels = ? WHERE id = ?",
                                  (normalize_labels("、".join(x for x in replaced if x)), sid))
                changed += 1
        return changed

    def save_settings(self):
        self.settings.save(self.conn)

    # ---- リンクの検索・書き換え (単語名の変更に追従するため) ----
    def _link_rows(self):
        """[ ] リンクを書ける全テキスト: (テーブル, 列, 行ID, 本文, 単語ID)。"""
        c = self.conn
        for rid, text, wid in c.execute("SELECT id, meaning, word_id FROM senses"):
            yield ("senses", "meaning", rid, text or "", wid)
        for rid, text, tr, wid in c.execute(
                "SELECT e.id, e.text, e.translation, s.word_id FROM examples e JOIN senses s ON s.id = e.sense_id"):
            yield ("examples", "text", rid, text or "", wid)
            yield ("examples", "translation", rid, tr or "", wid)
        for rid, note in c.execute("SELECT id, note FROM dictionary"):
            yield ("dictionary", "note", rid, note or "", rid)

    def _link_refs(self, old, new=None):
        """[old] リンクと関連語の相手を数える。new を渡すと、書き換えも行う。(リンク数, 単語数)。"""
        links, owners = 0, set()
        for table, column, rid, text, wid in list(self._link_rows()):
            new_text, n = rewrite_links(text, old, new if new is not None else old)
            if n:
                links += n
                owners.add(wid)
                if new is not None and new_text != text:
                    self.conn.execute(f"UPDATE {table} SET {column} = ? WHERE id = ?", (new_text, rid))
        old_cf = old.strip().casefold()
        for rid, target, wid in list(self.conn.execute("SELECT id, target, word_id FROM relations")):
            if old_cf and target.strip().casefold() == old_cf:
                links += 1
                owners.add(wid)
                if new is not None:
                    self.conn.execute("UPDATE relations SET target = ? WHERE id = ?", (new, rid))
        return links, len(owners)

    def count_link_refs(self, old):
        """(リンク数, 単語数): [old] と書かれたリンク・関連語の相手の数。"""
        return self._link_refs(old)

    def move_word(self, word_id, delta):
        """登録順を1つ上下に動かす。番号を振り直すので sort_order の重複・欠番があっても安全。"""
        with self.conn:
            ids = [r[0] for r in self.conn.execute(
                "SELECT id FROM dictionary ORDER BY sort_order IS NULL, sort_order, id")]
            if word_id not in ids:
                return False
            i = ids.index(word_id)
            j = i + delta
            if not 0 <= j < len(ids):
                return False
            ids[i], ids[j] = ids[j], ids[i]
            self.conn.executemany(
                "UPDATE dictionary SET sort_order = ? WHERE id = ?",
                [(n, wid) for n, wid in enumerate(ids, 1)])
            return True

    # ---- インポート / バックアップ ----
    def preview_import(self, words):
        """(新規件数, 重複件数)。ファイル内の重複も2件目以降は重複として数える。"""
        existing = {(t, p) for t, p in self.conn.execute("SELECT term, pos FROM dictionary")}
        new = dup = 0
        for w in words:
            key = (w["term"], w["pos"])
            if key in existing:
                dup += 1
            else:
                new += 1
                existing.add(key)
        return new, dup

    def import_words(self, words, overwrite):
        """1トランザクションで取り込む。失敗時は全体をロールバック。"""
        added = updated = skipped = 0
        with self.conn:
            existing = {(t, p): i for i, t, p in self.conn.execute(
                "SELECT id, term, pos FROM dictionary")}
            order = self._next_order()
            for w in words:
                key = (w["term"], w["pos"])
                if key in existing:
                    if overwrite:
                        self._update_word_row(existing[key], w)
                        self._write_children(existing[key], w)
                        updated += 1
                    else:
                        skipped += 1
                else:
                    new_id = self._insert_word_row(w, order)
                    self._write_children(new_id, w)
                    existing[key] = new_id
                    order += 1
                    added += 1
        return added, updated, skipped

    def backup_to(self, path):
        """SQLite の backup API でコピー (書き込み中でも整合性が保たれる)。"""
        if same_path(path, self.db_path):
            raise ValueError("現在使用中のファイルには書き出せません。")
        dest = sqlite3.connect(path)
        try:
            self.conn.backup(dest)
        finally:
            dest.close()
# -*- coding: utf-8 -*-
"""自動バックアップ: 辞書ファイルと同じ場所の backups フォルダに、日時付きのコピーを世代管理で残す。"""
import os
import re
from datetime import datetime

from .constants import logger


def backup_dir(db_path):
    return os.path.join(os.path.dirname(os.path.abspath(db_path)), "backups")


def _pattern(db_path):
    stem = os.path.splitext(os.path.basename(db_path))[0]
    return re.compile(re.escape(stem) + r"_\d{8}_\d{6}\.db$")


def list_backups(db_path):
    """この辞書のバックアップ (新しい順)。"""
    folder, pat = backup_dir(db_path), _pattern(db_path)
    if not os.path.isdir(folder):
        return []
    files = [os.path.join(folder, n) for n in os.listdir(folder) if pat.match(n)]
    return sorted(files, key=lambda p: (os.path.getmtime(p), p), reverse=True)


def auto_backup(db, keep):
    """
    バックアップを1つ作る。(作ったパス or None, 理由)。
    前回のバックアップ以降に辞書が変更されていなければ、作らない。失敗しても例外は出さない。
    """
    try:
        existing = list_backups(db.db_path)
        if existing and os.path.getmtime(existing[0]) >= os.path.getmtime(db.db_path):
            return None, "unchanged"
        folder = backup_dir(db.db_path)
        os.makedirs(folder, exist_ok=True)
        stem = os.path.splitext(os.path.basename(db.db_path))[0]
        dest = os.path.join(folder, f"{stem}_{datetime.now():%Y%m%d_%H%M%S}.db")
        db.backup_to(dest)
        for old in list_backups(db.db_path)[max(keep, 1):]:
            try:
                os.remove(old)
            except OSError as e:
                logger.warning("Backup prune failed: %s", e)
        return dest, "created"
    except Exception as e:             # noqa: BLE001 - バックアップの失敗でアプリを止めない
        logger.warning("Auto backup failed: %s", e)
        return None, f"error: {e}"

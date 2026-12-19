# -*- coding: utf-8 -*-
"""パスのユーティリティ。"""
import os
import sys

from .constants import DEFAULT_DB_NAME


def app_dir():
    """exe (PyInstaller) / .py のあるフォルダ。設定・DBの基準位置。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def resource_path(name):
    """exe に同梱したリソース (logo.png / icon.ico) の場所。"""
    base = getattr(sys, "_MEIPASS", app_dir())
    return os.path.join(base, name)


def same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def resolve_db_path(path):
    """設定ファイル上のパス (相対 or 絶対) を絶対パスにする。相対は app_dir 基準。"""
    if os.path.isabs(path):
        return path
    return os.path.join(app_dir(), path)


def to_config_path(abs_path):
    """app_dir 直下のファイルは相対名で、それ以外は絶対パスで保存する。"""
    abs_path = os.path.abspath(abs_path)
    if same_path(os.path.dirname(abs_path), app_dir()):
        return os.path.basename(abs_path)
    return abs_path

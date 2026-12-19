# -*- coding: utf-8 -*-
"""UI 言語の切り替え (日本語 / English)。

画面の文言は日本語を「キー」として tr() に通す。英語表示のときだけ EN 辞書で置き換え、
辞書に無い文言はそのまま (日本語のまま) 表示する。言語の変更は次回起動時に反映される。
"""
_lang = "ja"


def set_language(code):
    global _lang
    _lang = code if code in ("ja", "en") else "ja"


def get_language():
    return _lang


def tr(text):
    if _lang == "en":
        from .i18n_en import EN
        return EN.get(text, text)
    return text


def trf(template, **kwargs):
    """tr() で訳してから {名前} を埋める。"""
    return tr(template).format(**kwargs)

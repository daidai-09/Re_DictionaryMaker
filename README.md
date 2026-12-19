# Re Dictionary Maker

**自分だけの辞書を作る、基礎辞書アプリ** / A basic desktop app for building your own dictionary

[日本語](#日本語) ・ [English](#english)

<!-- スクリーンショットを入れるときは、docs/ に画像を置いて次の行を有効にします:
![Re Dictionary Maker](docs/screenshot.png)
-->

---

## 日本語

語学学習、用語集づくり、創作言語や世界観の設定集まで、同じ使い方で使えるデスクトップアプリです。
辞書のデータは「カセット」と呼ぶ 1 つのファイル(`.db`)に入っていて、切り替えて複数の辞書を使い分けられます。

### 特長

- **単語・語義・例文**: 1 つの単語に語義を複数、各語義に例文(訳つき)とラベルを登録
- **`[リンク]`と関連語**: 辞書の中の単語どうしをリンク。マウスを乗せると意味をプレビュー。被リンクも表示
- **読み(ふりがな)と五十音順**: 独自の並び順(「ch」「ng」など複数文字の単位も可)も作れます
- **画像・音声の添付**と **IPA 入力パレット**
- **品詞・ラベルを自由に編集**(名前を変えると登録済みの単語もまとめて更新)
- **高速な検索**: AND・除外・句検索・正規表現、「ゆるい一致」(全角半角・かなカナ・大文字小文字・アクセントを無視)
- **お気に入り・タグ**、入力中の**重複・類似の警告**
- **未保存の警告**と **Undo / Redo**、**自動バックアップ**(世代管理)
- **文字サイズ・フォント(英数字/日本語を別々に、.ttf/.otf の読み込みも可)**、**日本語 / English** の画面切り替え
- 書き出し・取り込み: **JSON**(チェックサム付き)、**CSV**(Excel 用)、**HTML**(印刷用)、辞書ファイルのコピー
- 辞書の**健康診断**(未登録リンク・語義なし・重複候補など)

### 動作環境

- Windows 10 / 11 (64bit)
- Python 3.9 以上(標準の `tkinter` だけで動きます)
- 任意: [Pillow](https://python-pillow.org/)(JPEG/WEBP の表示、大きな画像の自動縮小)

### 使い方

**ソースから起動**

```
python run.py
```

**`.exe` を作る**(任意)

```
pip install pyinstaller pillow
build.bat
```

`dist\ReDictionaryMaker_v1.exe` ができます。配布済みの `.exe` は [Releases](../../releases) にあります。

初回起動時に、同じフォルダに `dictionary.db`(辞書)、`system.config`(設定)、`backups\`(自動バックアップ)が作られます。
フォルダが読み取り専用、または ZIP の中だと起動できません。展開してからお使いください。

### ドキュメント

- [取扱説明書 (日本語)](https://github.com/daidai-09/Re_DictionaryMaker/edit/main/docs/readme_JPN.md)
- [User Manual (English)](https://github.com/daidai-09/Re_DictionaryMaker/edit/main/docs/readme_ENG.md)

### 旧バージョンの辞書をお使いの方へ

Dictionary Maker (v1.0 / v2.0) や Re.DicSearcher (v6 / v7) の辞書は、そのまま開けます。
初めて開いたときに自動で新しい形式へ変換し、変換前のコピーを `*_before_ReDic_v1.0.db` として残します。
新しい形式に変換した辞書は、古いアプリでは開けません。

### 既知の制限

- **Undo / Redo** は、編集中のフォームの中だけです(保存済みの内容や削除した単語は戻せません)
- 画面の部品の仕様上、**英数字と日本語で別々のフォントが同時に効くのは**、詳細表示と複数行の入力欄だけです
  (1 行の入力欄・一覧・ボタンは、どちらか一方のフォントを使います)
- フォントファイルの読み込みは Windows のみ対応です
- 英語表示でも、一部のメッセージは日本語のまま表示されることがあります

### フィードバック

不具合の報告や要望は [Issues](../../issues) へお願いします。

### ファイル構成

```
run.py              起動ファイル
build.bat           .exe の作成用
requirements.txt    任意の追加ライブラリ (Pillow)
redic/
  constants.py      定数・テーマ
  settings.py       設定 (アプリ全体 / カセットごと)
  database.py       データベース (SQLite)
  search.py         高速検索の索引・検索式・重複チェック
  sorting.py        並び順 (五十音順・カスタム)
  logic.py          リンク・語義などの共通処理
  formats.py        JSON / CSV
  htmlexport.py     HTML 書き出し
  media.py          画像・音声
  backup.py         自動バックアップ
  fontfiles.py      フォントファイルの読み込み
  i18n.py, i18n_en.py   言語切り替え
  ui/               画面 (tkinter)
```

### ライセンス

[LICENSE](LICENSE.md) を参照してください。

---

## English

A desktop app for building, searching and growing a dictionary of your own — language learning, glossaries,
or constructed languages and worldbuilding, all with the same workflow. A dictionary lives in a single file
(`.db`) called a "cartridge", and you can switch between several of them.

### Features

- **Words, senses and examples**: several senses per word; each with examples (with translations) and labels
- **`[links]` and related words**: link entries to each other, hover for a preview, see backlinks
- **Readings (furigana) and kana sorting**, plus **custom sort orders** (multi-letter units such as "ch" or "ng" work)
- **Image / audio attachments** and an **IPA input palette**
- **Editable parts of speech and labels** (renaming also updates registered words)
- **Fast search**: AND, exclusion, phrase, regex, and "loose match" (ignores full/half width, hiragana/katakana, case, accents)
- **Favorites and tags**, and **duplicate / similar-word warnings** while you type
- **Unsaved-changes warning**, **Undo / Redo**, **automatic backups** (with generations)
- **Font size and fonts (separate Latin / Japanese fonts; load your own .ttf / .otf)**, **Japanese / English** UI
- Export / import: **JSON** (with checksum), **CSV** (for Excel), **HTML** (for printing), dictionary file copy
- A dictionary **health check** (unregistered links, senses missing, possible duplicates, …)

### Requirements

- Windows 10 / 11 (64-bit)
- Python 3.9 or later (runs on the standard `tkinter` alone)
- Optional: [Pillow](https://python-pillow.org/) (JPEG/WEBP display, automatic shrinking of large images)

### Getting started

**Run from source**

```
python run.py
```

**Build an `.exe`** (optional)

```
pip install pyinstaller pillow
build.bat
```

This creates `dist\ReDictionaryMaker_v1.exe`. Prebuilt files are available under [Releases](../../releases).

On first launch, `dictionary.db` (your dictionary), `system.config` (settings) and `backups\` (automatic backups)
are created in the same folder. The app cannot start from a read-only folder or from inside a ZIP file — extract it first.

### Documentation

- [取扱説明書 (日本語)](https://github.com/daidai-09/Re_DictionaryMaker/edit/main/docs/readme_JPN.md)
- [User Manual (English)](https://github.com/daidai-09/Re_DictionaryMaker/edit/main/docs/readme_ENG.md)

### Coming from an older version

Dictionaries from Dictionary Maker (v1.0 / v2.0) and Re.DicSearcher (v6 / v7) open as they are. The first time you
open one, it is converted to the new format automatically, and a copy from before the conversion is kept as
`*_before_ReDic_v1.0.db`. A converted dictionary cannot be opened by the old apps.

### Known limitations

- **Undo / Redo** works only inside the form being edited (saved content and deleted words cannot be undone)
- Because of the UI toolkit, **separate Latin / Japanese fonts apply together** only in the detail view and multi-line
  input fields (one-line fields, lists and buttons use just one of the two)
- Loading font files works on Windows only
- Some messages may still appear in Japanese when the UI is set to English

### Feedback

Please report bugs and requests in [Issues](../../issues).

### Project layout

```
run.py              entry point
build.bat           builds the .exe
requirements.txt    optional extra library (Pillow)
redic/
  constants.py      constants, themes
  settings.py       settings (app-wide / per cartridge)
  database.py       database (SQLite)
  search.py         fast-search index, search syntax, duplicate check
  sorting.py        sort orders (kana, custom)
  logic.py          shared logic for links, senses, etc.
  formats.py        JSON / CSV
  htmlexport.py     HTML export
  media.py          images and audio
  backup.py         automatic backups
  fontfiles.py      loading font files
  i18n.py, i18n_en.py   language switch
  ui/               screens (tkinter)
```

### License

See [LICENSE](LICENSE.md).

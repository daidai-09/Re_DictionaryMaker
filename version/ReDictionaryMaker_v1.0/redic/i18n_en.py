# -*- coding: utf-8 -*-
"""英語表示用の文言。キーは画面に出る日本語そのまま。ここに無い文言は日本語のまま表示される。"""
EN = {
    # --- 一般 ---
    "(すべて)": "(All)", "(空)": "(empty)", "(未設定)": "(not set)", "(品詞なし)": "(no part of speech)",
    "(名前なし)": "(unnamed)", "(まだタグがありません)": "(no tags yet)", "(添付はありません)": "(no attachments)",
    "すべて": "All", "その他": "Other", "行": " row", "例": "Ex", "例文": "Examples", "意味": "Meaning",
    "発音": "Pronunciation", "品詞": "Part of speech", "読み": "Reading", "タグ": "Tags", "語義": "Senses",
    "語源・メモ": "Etymology / Notes", "メモ": "Notes", "メディア": "Media", "お気に入り": "Favorite",
    "単語": "Term", "関連語": "Related", "同義語": "Synonyms", "対義語": "Antonyms", "ラベル": "Labels",
    "基本": "Basic", "語義・例文": "Senses / Examples", "並び順": "Sort order", "詳細設定": "Advanced settings",
    "名前": "Name", "追加": "Add", "複製": "Duplicate", "停止": "Stop", "再生": "Play", "閉じる": "Close",
    "重複": "Duplicate", "画像": "Images", "含める": "Include", "含めない": "Exclude", "埋め込む": "Embed",
    "参照元": "Referenced by", "参照元: ": "Referenced by: ", "この語を参照している項目": "Entries that reference this word",
    "…ほか {n} 件": "…and {n} more", "{n} 件の候補": "{n} candidates", "使用中 {n}": "in use: {n}",
    "1段": "1 column", "2段": "2 columns", "段組 (印刷時)": "Columns (when printing)",
    # --- 並び順・検索 ---
    "登録順": "Registered", "abc順": "A–Z", "五十音順": "Gojūon (kana)", "品詞順": "Part of speech",
    "完全一致": "Exact", "あいまい": "Fuzzy", "対象:": "Search in:", "絞り込み  品詞:": "Filter  POS:",
    "ラベル:": "Label:", "タグ:": "Tag:", "★ お気に入りのみ": "★ Favorites only", "もしかして:": "Did you mean:",
    "  |  一致:": "  |  Match:", "正規表現": "Regex", "正規表現が正しくありません": "Invalid regular expression",
    "ゆるい一致 (大文字小文字・全角半角・かなカナ・アクセントを無視)":
        "Loose match (ignore case, full/half width, hiragana/katakana, accents)",
    "空白=AND  -語=除外  \"語 句\"=句で検索": "space=AND  -word=exclude  \"a phrase\"=phrase",
    "並び順 (Sort Order)": "Sort Order", "[ ] リンクの一致方法 (Link Match)": "[ ] Link Match",
    "OPEN / 登録": "OPEN / Register",
    # --- 入力フォーム ---
    "単語 (Term)": "Term", "読み・ふりがな (Reading) ※ 五十音順の並べ替えに使います":
        "Reading (furigana)  — used for kana sorting",
    "発音 (Pronunciation)": "Pronunciation", "品詞 (Part of Speech)": "Part of Speech",
    "IPA パレット (Ctrl+I)": "IPA palette (Ctrl+I)", "IPA 入力パレット": "IPA Input Palette",
    "押すと、直前に入力していた欄のカーソル位置に挿入します": "Click to insert at the cursor of the field you were just typing in",
    "タグ(「、」区切り):": "Tags (separate with commas):", "＋ 既存のタグ ▼": "+ Existing tag ▼",
    "■ 語源・用法メモ (Etymology / Notes)  ※ [単語] でリンクできます": "■ Etymology / Usage notes  (use [word] to link)",
    "■ 語義 (Senses)  ※ 意味・例文の中で [単語] と書くとリンクになります":
        "■ Senses  (write [word] in a meaning or example to make a link)",
    "意味 (Meaning)": "Meaning", "例文 (Examples) ― 1つの語義に複数登録できます": "Examples — several per sense",
    "訳 (任意)": "Translation (optional)", "ラベル(「、」区切りで複数):": "Labels (separate with commas):",
    "＋ プリセット ▼": "+ Preset ▼",
    "■ 関連語  ※ 相手の単語名を入力します。まだ辞書にない単語名も登録できます":
        "■ Related words  (enter the other word; words not yet in the dictionary are OK)",
    "他の項目から登録されている関連語 (その項目側で編集できます): ": "Related words registered from other entries (edit them there): ",
    "未登録リンク": "Unregistered links", "   ⚠ 未登録": "   ⚠ not registered", "\n\n注意:\n": "\n\nNotes:\n",
    # --- 重複警告・未保存 ---
    "⚠ 同じ単語・同じ品詞がすでにあります: {names}": "⚠ The same term and part of speech already exists: {names}",
    "ℹ 同じ単語の別の品詞があります: {names}": "ℹ The same term exists with another part of speech: {names}",
    "ℹ 表記違いの単語があります: {names}": "ℹ A spelling variant exists: {names}",
    "ℹ 綴りの近い単語があります: {names}": "ℹ Similar words exist: {names}",
    "(このままでは保存できません。単語か品詞を変えてください)": "(cannot be saved as is — change the term or part of speech)",
    "(保存すると上書きの確認が出ます)": "(saving will ask whether to overwrite)",
    "未保存の変更": "Unsaved changes", "未保存の変更があります": "You have unsaved changes",
    "未保存の変更があります。\n\n{action}の前に保存しますか?\n\nはい\u3000\u3000\u3000: 保存してから続ける\nいいえ\u3000\u3000: 変更を破棄して続ける\nキャンセル: 戻る":
        "You have unsaved changes.\n\nSave before {action}?\n\nYes: save, then continue\nNo: discard changes and continue\nCancel: go back",
    "フォームを空にする": "clearing the form", "閲覧モードへの切り替え": "switching to READ mode",
    "アプリの終了": "quitting the app", "辞書(カセット)の切り替え": "switching cartridges",
    "別の項目を開く": "opening another entry", "閲覧画面へ戻る": "returning to the viewer", "詳細設定を開く": "opening advanced settings",
    "上書き確認": "Confirm overwrite", "'{label}' はすでに登録されています。\n上書きしますか?": "'{label}' already exists.\nOverwrite it?",
    "'{label}' はすでに別のエントリとして登録されています。\n単語または品詞を変更してください。":
        "'{label}' is already registered as another entry.\nPlease change the term or part of speech.",
    "\n\nこの語は {refs} 件の項目から [ ] で参照されています。削除すると、それらのリンクは赤字になります。":
        "\n\nThis word is referenced from {refs} entries via [ ]. Deleting it turns those links red.",
    "リンクの書き換え": "Rewrite links",
    "単語名を「{old}」から「{new_term}」に変更します。\n\n辞書の中に [{old}] というリンク(関連語を含む)が {links} 件({owners} 項目)あります。\n\nはい\u3000\u3000\u3000: すべて [{new_term}] に書き換える\nいいえ\u3000\u3000: 書き換えない(それらのリンクは赤字になります)\nキャンセル: 保存を中止":
        "You are renaming the term from \"{old}\" to \"{new_term}\".\n\nThere are {links} links to [{old}] (including related words) in {owners} entries.\n\nYes: rewrite them all to [{new_term}]\nNo: leave them (they will turn red)\nCancel: abort saving",
    "保存エラー": "Save error", "未登録です。クリックすると、この名前で新規登録できます。": "Not registered. Click to register it under this name.",
    # --- メディア・IPA ---
    "画像・音声の添付 (辞書ファイルの中に保存されます / 1件 {mb} MB まで)": "Image / audio attachments (stored inside the dictionary file; up to {mb} MB each)",
    "＋ 画像": "+ Image", "＋ 音声": "+ Audio", "キャプション(任意)": "Caption (optional)",
    "(プレビューできません。Pillow を入れると JPEG/WEBP も表示できます)": "(no preview — install Pillow to show JPEG/WEBP too)",
    "画像を選ぶ": "Choose an image", "音声を選ぶ": "Choose an audio file", "対応ファイル": "Supported files",
    "添付できません": "Cannot attach", "{name} は {kind} ではありません。": "{name} is not a(n) {kind} file.",
    "対応していない形式です。(画像: png/jpg/gif/bmp/webp, 音声: wav/mp3/ogg/m4a/flac/aac)":
        "Unsupported format. (images: png/jpg/gif/bmp/webp, audio: wav/mp3/ogg/m4a/flac/aac)",
    "空のファイルです。": "The file is empty.", "ファイルが大きすぎます。(上限 {mb} MB)": "The file is too large. (limit {mb} MB)",
    "画像として読み込めませんでした: {error}": "Could not read the image: {error}",
    "子音 (肺気流)": "Consonants (pulmonic)", "子音 (その他)": "Consonants (other)", "母音": "Vowels",
    "超分節・声調": "Suprasegmentals / tones", "補助記号 (結合)": "Diacritics (combining)",
    # --- 詳細設定 ---
    "※ この設定は、いま開いている辞書ファイル(カセット)ごとに保存されます": "* These settings are saved per dictionary file (cartridge)",
    "自分で並び順を作れます。文字(「ch」「ng」のような複数文字もOK)を、並べたい順に空白区切りで書いてください。リストにない文字は、最後に文字コード順で並びます。作った並び順は、設定の「並び順」から選べます。":
        "Create your own sort order. Write letters (multi-letter units such as \"ch\" or \"ng\" are fine) separated by spaces, in the order you want. Characters not listed come last, in code-point order. Your custom orders appear under \"Sort Order\" in Settings.",
    "並び順 (空白・改行・「、」区切り)": "Order (separate with spaces, line breaks or commas)",
    "大文字小文字を区別しない": "Ignore case", "読み(ふりがな)があれば読みで並べる": "Sort by reading when one is set",
    "ひらがな50音を入れる": "Insert hiragana", "a〜z を入れる": "Insert a–z", "辞書の文字から作る": "Build from this dictionary",
    "プレビュー (この辞書の単語を、この並び順で先頭から20語)": "Preview (first 20 words of this dictionary in this order)",
    "(名前と並び順を入力すると表示されます)": "(enter a name and an order to preview)", "新しい並び順 {n}": "New order {n}",
    "品詞の一覧です。名前を変えると、保存時にその品詞の単語もまとめて更新されます。\n一覧から消しても、すでに登録した単語の品詞は変わりません。":
        "The list of parts of speech. Renaming one also updates its words when you save.\nRemoving one from the list does not change words already registered.",
    "語義ラベルの「＋プリセット」に出る候補です。名前を変えると、保存時に全語義のラベルもまとめて更新されます。":
        "Candidates shown under \"+ Preset\" for sense labels. Renaming one also updates every sense's labels when you save.",
    "名前を変更": "Rename", "一覧から削除": "Remove from list", "初期値に戻す": "Reset to defaults",
    "一覧を初期値に戻しますか?\n(名前の変更の予定は取り消されます。保存するまで確定しません)":
        "Reset the list to defaults?\n(Pending renames are discarded. Nothing is final until you save.)",
    "「{name}」はすでにあります。": "\"{name}\" already exists.",
    "名前が空の並び順があります。": "A sort order has no name.", "同じ名前の並び順があります。": "Two sort orders have the same name.",
    "並び順の文字が1つもない並び順があります。": "A sort order has no characters.",
    "一部の品詞を変更できませんでした": "Some parts of speech could not be changed",
    "同じ単語・同じ品詞がすでにあるため、次の単語の品詞は変更していません:":
        "The same term and part of speech already exist, so these words were left unchanged:",
    # --- 設定ダイアログ・バックアップ ---
    "UI Language (次回起動時から)": "UI Language (applies after restart)", "Splash Screen (次回起動時から)": "Splash Screen (applies after restart)",
    "文字サイズ (Font Size)": "Font Size", "自動バックアップ (Auto Backup)": "Auto Backup",
    "⚙ 詳細設定 (並び順・品詞・ラベル) ▶": "⚙ Advanced settings (sort order / parts of speech / labels) ▶",
    "言語の変更は、次回起動時から反映されます。\nThe language change takes effect after restarting the app.":
        "The language change takes effect after restarting the app.",
    "🛟 BACKUP NOW (今すぐバックアップ)": "🛟 BACKUP NOW", "バックアップエラー": "Backup error",
    # --- 書き出し・取り込み・診断 ---
    "HTML / 印刷用の書き出し": "Export HTML / for printing", "並び順 (見出しも並び順に合わせて付きます)": "Sort order (headings follow the order)",
    "「参照元」(被リンク)": "\"Referenced by\" (backlinks)",
    "HTML を書き出しました。ブラウザで開きますか?\n(印刷は、ブラウザで Ctrl+P)": "HTML exported. Open it in your browser?\n(Print from the browser with Ctrl+P)",
    "書き出しエラー": "Export error", "書き出し完了": "Export complete",
    "次の問題を直してから、もう一度お試しください。\n\n": "Please fix the following problems and try again.\n\n",
    "CSVを取り込めません": "Cannot import CSV", "CSVファイルを読み込めませんでした。\n\n{e}": "Could not read the CSV file.\n\n{e}",
    "JSONファイルとして読み込めませんでした。\n\n{e}": "Could not read the file as JSON.\n\n{e}", "読み込めません": "Cannot load",
    "取り込み確認": "Confirm import", "取り込みエラー": "Import error", "重複の確認": "Duplicates found",
    "{new} 件を取り込みます。よろしいですか?": "Import {new} entries. Continue?",
    "取り込みに失敗しました (変更はありません)。\n\n{e}": "Import failed (nothing was changed).\n\n{e}",
    "{total} 件中、{dup} 件は同じ単語・品詞がすでに登録されています。(新規 {new} 件)\n\nはい\u3000\u3000\u3000: 重複を上書きして取り込む\nいいえ\u3000\u3000: 重複はスキップ (既存を残す)\nキャンセル: 取り込みを中止":
        "Of {total} entries, {dup} already exist with the same term and part of speech. ({new} are new)\n\nYes: overwrite duplicates\nNo: skip duplicates (keep existing)\nCancel: abort import",
    "カセットを開けません": "Cannot open cartridge", "{name} を開けませんでした。\n\n{e}": "Could not open {name}.\n\n{e}",
    "HEALTH CHECK  (辞書の健康診断)": "HEALTH CHECK  (dictionary diagnostics)",
    "{n} words / 要確認 {issues} 件 (孤立語は参考情報)": "{n} words / {issues} to review (isolated words are informational)",
    "語義がない単語": "Words with no senses", "例文のない語義がある単語": "Words with a sense that has no example",
    "品詞が未設定の単語": "Words with no part of speech", "表記違いの重複候補": "Possible duplicates (spelling variants)",
    "孤立語 (リンク・関連語なし)": "Isolated words (no links or related words)",
    # --- フォント ---
    "フォント": "Fonts", "英数字のフォント": "Latin font", "日本語のフォント": "Japanese font",
    "(システムにおまかせ)": "(system default)", "プレビュー": "Preview",
    "1行の入力欄・一覧・ボタンの基本フォント:": "Base font for one-line fields, lists and buttons:",
    "フォントファイル (.ttf / .otf) を読み込む…": "Load a font file (.ttf / .otf)…",
    "フォントファイルを選ぶ": "Choose a font file", "フォントファイル": "Font files",
    "フォントを読み込めません": "Cannot load the font", "フォントを読み込みました": "Font loaded",
    "「{family}」を読み込みました。\n\nはい\u3000\u3000\u3000: 英数字のフォントにする\nいいえ\u3000\u3000: 日本語のフォントにする\nキャンセル: 一覧に追加するだけ":
        "Loaded \"{family}\".\n\nYes: use it as the Latin font\nNo: use it as the Japanese font\nCancel: just add it to the list",
    "英数字と日本語で、別々のフォントを選べます。選ぶとすぐ画面に反映され、[SAVE & CLOSE] で確定します。\n※ 画面の部品の仕様上、詳細表示と、意味・例文・メモなどの複数行の欄では2つのフォントを同時に使えますが、1行の入力欄・一覧・ボタンでは、下で選んだ方のフォントだけを使います。\n※ この設定は、辞書ファイル(カセット)ではなく、アプリ全体に保存されます。":
        "You can choose separate fonts for Latin text and Japanese text. Your choice is applied immediately and made final with [SAVE & CLOSE].\n* Because of how the UI toolkit works, the detail view and multi-line fields (meaning, examples, notes) can use both fonts at once, while one-line fields, lists and buttons use only the one you pick below.\n* This setting is saved for the whole app, not per cartridge.",
    "対応していない形式です。(.ttf / .otf / .ttc / .otc)": "Unsupported format. (.ttf / .otf / .ttc / .otc)",
    "フォントファイルではありません。": "This is not a font file.", "フォントファイルが壊れています。": "The font file is damaged.",
    "フォント名を読み取れませんでした。": "Could not read the font name.", "ファイルが大きすぎます。": "The file is too large.",
    "このOSでは、フォントファイルを読み込めません。(Windows のみ対応)": "Font files can only be loaded on Windows.",
}

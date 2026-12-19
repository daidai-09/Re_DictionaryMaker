========================================================================
  Re Dictionary Maker  v1.0   User Manual
  A basic dictionary app for building your own dictionary
========================================================================

Note on screen names: this manual uses the names shown when the app is set
to English (Settings -> UI Language -> English; applied after a restart).
Where the Japanese UI differs, the Japanese name is not repeated here.


■ 1. About this app
------------------------------------------------------------------------
Re Dictionary Maker is a desktop app for building, searching and growing a
dictionary of your own. The same workflow covers uses such as:

  - Language learning ... collect words with meanings, example sentences
                          and pronunciation
  - Glossaries ......... organize technical terms for work or hobbies
  - Constructed languages and worldbuilding ... build a dictionary of an
                          invented language with your own sort order and
                          parts of speech

The data of a dictionary lives in a single file (.db) called a "cartridge".
By switching cartridges, one app can handle several dictionaries.


■ 2. Requirements and starting the app
------------------------------------------------------------------------
- Windows 10 / 11 (64-bit)
- Python 3.9 or later (runs on the standard tkinter alone)
- Pillow (optional): lets the app show JPEG / WEBP images and automatically
  shrink large images

[Starting]
  From source : in the app folder, run   python run.py
  As an .exe  : pip install pyinstaller pillow -> run build.bat
                -> dist\ReDictionaryMaker_v1.exe is created

On first launch, the following are created automatically in the same folder:

  dictionary.db   your first dictionary (cartridge)
  system.config   app settings
  backups\        automatic backups

* The app cannot start from a read-only folder or from inside a ZIP file.
  Extract the ZIP first.
* If you place icon.ico / logo.png in the same folder, they are used for the
  window icon and the splash screen (the app works without them).


■ 3. Reading the screen
------------------------------------------------------------------------
The window is split into left and right halves.

  Left : search bar, filters, word list
  Right: word details (READ mode) / input form (WRITE mode)

Buttons at the top:
  MODE: READ / WRITE   switch between READ mode and WRITE mode (Ctrl+M)
  CARTRIDGE            switch dictionaries (cartridges), export / import,
                       backups
  CHECK                dictionary health check
  CONFIG               settings
  < >                  go back / forward through the words you viewed

At the bottom, SYSTEM LOG shows the result of your actions.

■ Modes
  READ  : searching and viewing only. You cannot change anything by accident.
  WRITE : add, edit and delete words.


■ 4. Keyboard shortcuts
------------------------------------------------------------------------
  Ctrl+M      switch between READ / WRITE mode
  Ctrl+F      go to the search box
  Ctrl+S      save (WRITE mode)
  Ctrl+N      empty the form to register a new word (WRITE mode)
  Ctrl+Z      undo (WRITE mode)
  Ctrl+Y      redo (WRITE mode; Ctrl+Shift+Z also works)
  Ctrl+I      open the IPA input palette (WRITE mode)
  Esc         clear the search box and all filters
  Alt+Left/Right   go back / forward through viewed words
  Down arrow in the search box   move to the result list
                  (press Up at the top of the list to return to the search box)
  Enter in the search box        show the first result


■ 5. Registering words
------------------------------------------------------------------------
1. Press the [MODE] button (or Ctrl+M) to enter WRITE mode.
   (The word you had selected in READ mode is loaded into the form.)
2. To register a new word, press Ctrl+N to empty the form.
3. Fill in the form and save with [SAVE] (Ctrl+S). Nothing is written to
   the dictionary until you save.

The top of the form shows either "NEW ENTRY" or "EDITING: <word>".
If you change the term or part of speech while editing and save, that word
is modified.

■ 5-1. [Basic] tab
  Term            the headword. If a similar word already exists, a warning
                  appears below the field while you type (see 5-5).
  Reading         furigana. Used for kana (gojuon) sorting. Handy to fill in
                  for words written in kanji.
  Pronunciation   phonetic notation. Use the [IPA palette] button to enter
                  IPA symbols (see 9).
  Part of Speech  choose from the list. You can edit the list (see 8).
  Favorite        tick the star to make the word a favorite.
  Tags            several tags, separated by commas. [+ Existing tag] adds
                  a tag that already exists in the dictionary.
  Notes           free notes on etymology, usage, etc. [ ] links work here too.

■ 5-2. [Senses / Examples] tab
  One word can have several senses.
  Each sense has a "Meaning", "Labels", and "Examples" (several allowed; each
  example can have a translation).
  - Labels such as "colloquial" or "slang", separated by commas. Pick from
    [+ Preset].
  - Senses and examples can be added, deleted and reordered.

■ 5-3. [Related] tab
  Register synonyms, antonyms and related words: enter the other word and
  choose the type.
  - Words not yet in the dictionary can be registered too (they appear in red
    in the detail view).
  - Registering on one word automatically shows it in the other word's
    details as well.

■ 5-4. [Media] tab -> see 9

■ 5-5. Duplicate / similar-word warnings while typing
  While you type in the Term field, these warnings appear automatically:
  ⚠ The same term and part of speech already exist ... a new entry asks
    whether to overwrite when saving; while editing, it cannot be saved
  ℹ The same term exists with another part of speech
  ℹ A spelling variant exists (differences in case, full/half width,
    hiragana/katakana, accents)
  ℹ Words with similar spelling exist
* The same term can be registered more than once if the parts of speech
  differ (e.g. "Run (verb)" and "Run (noun)").

■ 5-6. Deleting
  Delete with [DELETE]. If other entries reference the word via [ ], you are
  asked to confirm.
  (A deleted word cannot be restored. If in doubt, make a backup first.)


■ 6. Links and related words
------------------------------------------------------------------------
Enclose a word in [ ] inside a meaning, example or note to make it a link.

  Blue link ... registered in the dictionary. Click to jump to the word.
  Red link .... not registered. Click to start registering a new word with
                that name (afterwards, [< BACK] returns you to the original
                word).
  Hover preview ... hold the mouse over a link, related word or "referenced
                by" entry to see the beginning of its meaning in a small
                pop-up.

At the end of the detail view, "Entries that reference this word"
(backlinks) are listed.

When you rename a word and save, and other entries contain links to [old
name], the app asks whether to rewrite them to [new name] automatically.

How links are matched is chosen in Settings under "Link Match":
  Exact ... exact match, ignoring case
  Fuzzy ... partial match (if there are several candidates, the list is
            narrowed down to them)


■ 7. Searching, filtering and sorting
------------------------------------------------------------------------
■ 7-1. Searching
As soon as you stop typing in the search box, the list is narrowed down.

  Search in   Term / Meaning / Examples / All
              - Meaning and Examples cover all senses (Examples also covers
                the translations).
              - "All" covers term, meaning, examples, notes and tags.
              - Searching "Term" also covers the Reading (furigana).
  Match       In (contains) / Start (starts with) / End (ends with)
              * Applies only to the term part of "Term" and "All".

[Search syntax]
  apple orange     separated by spaces = contains all (AND)
  apple -orange    words prefixed with "-" are excluded
  "red apple"      in double quotes: searched as a phrase containing a space
  Regex            when ticked, the whole input is treated as a regular
                   expression (In/Start/End are ignored; use ^ for the start
                   and $ for the end)
  Loose match      on by default. Ignores differences in case, full/half
                   width, hiragana/katakana and accents (searching the
                   katakana form also finds the hiragana form).

When you search in Meaning, Examples or All, the matching characters are
highlighted in the detail view.
When there are 0 results, "Did you mean" suggestions appear as buttons.

■ 7-2. Filtering
  Narrow the list with the POS / Label / Tag menus and the "Favorites only"
  checkbox. The menus list only the items that actually exist in the
  dictionary. Filters also work with an empty search box (for example:
  "nouns that have a sense labelled colloquial").
  The [x] button or Esc clears the search and all filters.

■ 7-3. Sort order
  Choose it under "Sort Order" in CONFIG.

  Registered         the order you registered words. Only in this order can
                     you reorder manually with the up/down buttons (not
                     while a search or filter is active).
  A-Z                alphabetical (same spelling: by part of speech).
  Gojuon (kana)      kana order, by Reading (or by the term if there is
                     none). Differences in dakuten / handakuten / small kana
                     are ignored at first and only compared afterwards when
                     everything else is equal. The long-vowel mark is treated
                     as the preceding vowel. Order: kana -> Latin letters ->
                     digits -> kanji and others.
  Part of speech     the order of the parts-of-speech list.
  * (name)           a sort order you created yourself (see 8-1).

* A custom sort order exists only in the dictionary (cartridge) where you
  created it. If you switch to a cartridge that lacks it, the list is shown
  in Registered order.


■ 8. Advanced settings (sort order, parts of speech, labels, fonts)
------------------------------------------------------------------------
Open it with CONFIG -> [Advanced settings] button. It has 4 tabs.
Sort order, parts of speech and labels are saved per cartridge (dictionary
file) that is currently open. Only the font settings are saved for the whole
app.
(If you have unsaved changes while editing, the app first asks whether to
save them.)

■ 8-1. Sort order tab - create your own sort order
  Give it a name and write the characters in the order you want, separated
  by spaces.
    Example (alphabet + multi-letter units):  a b c ch d e f g h i j k l m n ng o ...
  - Multi-letter units such as "ch" and "ng" are treated as a single unit
    (longest match).
  - Characters not in the list are placed last, in character-code order.
  - You can choose [Ignore case] and [Sort by reading when one is set].
  - [Insert hiragana], [Insert a-z] and [Build from this dictionary] create
    a starting draft.
  - The preview below shows the first 20 words of this dictionary in that
    order.
  - [+] new / [Duplicate] / [x] delete. After saving, the order appears under
    "Sort Order" in Settings with a star and its name.

■ 8-2. Part of speech tab
  Edit the list of parts of speech (add, rename, reorder with the up/down
  buttons, remove from the list, reset to defaults).
  - Each entry shows "in use: n" (the number of words with that part of
    speech).
  - If you rename an entry, the words that use it are updated too when you
    press [SAVE & CLOSE]. (Words that cannot be changed because the same
    term and part of speech already exist are left unchanged and listed for
    you.)
  - Removing an entry from the list does not change the part of speech of
    words already registered.

■ 8-3. Labels tab
  Edit the candidates shown under "+ Preset" for sense labels. It works like
  the part-of-speech tab. If you rename a label, the labels of all senses are
  updated too.

■ 8-4. Fonts tab - choose separate fonts for Latin and Japanese text
  - Choose the "Latin font" from the left list and the "Japanese font" from
    the right list. The choice is applied to the screen immediately (check
    the look in the preview box). [SAVE & CLOSE] makes it final; [CANCEL]
    restores the previous fonts.
  - If you set the Japanese font to "(system default)", Japanese text is
    shown in the font Windows picks.
  - With [Load a font file (.ttf / .otf)...] you can use fonts that are not
    installed on your PC (.ttf / .otf / .ttc / .otc; Windows only).
    A loaded font is copied into the app's fonts folder and loaded
    automatically from the next launch on. If you move the app to another
    location, move the fonts folder with it.
  - After loading, you can choose "use as the Latin font / use as the
    Japanese font / just add it to the list".

  [Where both fonts apply, and where they do not]
  Because of how the screen components work, one component can only use one
  typeface. Therefore:
    - Detail view, and multi-line input fields such as meaning, examples and
      notes
        -> character by character: Latin text uses the Latin font and
           Japanese text uses the Japanese font.
    - One-line fields (term, reading, tags, etc.), lists, buttons, labels
        -> use only the one chosen as "Base font for one-line fields, lists
           and buttons" (Latin or Japanese). Characters of the other kind
           are shown in a font that Windows chooses automatically.
  Either way, choosing a single font that covers both Japanese and Latin
  characters (for example, a Japanese monospaced font) gives the whole app
  the same look.


■ 9. Images, audio and IPA
------------------------------------------------------------------------
■ 9-1. Media (image and audio attachments)
  Attach files in the [Media] tab in WRITE mode.
  - Images: png / jpg / gif / bmp / webp    Audio: wav / mp3 / ogg / m4a / flac / aac
  - Up to 15 MB each. Files are stored inside the dictionary file (.db).
    -> If you hand over the .db, the attachments go with it.
  - With Pillow, large images (longest side over 1600 px) are shrunk
    automatically when saved.
  - You can add a caption. Reorder with the up/down buttons, delete with [x].
  - Audio: [Play] / [Stop]. WAV is played directly; other formats are opened
    in your default player.

  In READ mode, the detail view shows images as thumbnails (click to enlarge)
  and audio can be played with the play mark.

■ 9-2. IPA input palette
  Open it with the [IPA palette] button on the [Basic] tab, or with Ctrl+I.
  Clicking a symbol inserts it at the cursor of "the field you were typing
  in just before" (not only the Pronunciation field; it also works in the
  Meaning and Example fields).
  Consonants, vowels, suprasegmentals / tones and combining diacritics are
  laid out, and the pairs / /, [ ] and ( ) can be inserted with one click.
  You can keep the palette open while you continue typing.


■ 10. Saving, undo and backups
------------------------------------------------------------------------
■ 10-1. Unsaved-changes warning
  While you have unsaved changes, the top of the form shows "You have unsaved
  changes" and the window title gets an *. Before the following actions, the
  app asks whether to save:
    - switching to READ mode   - quitting the app   - switching cartridges
    - clearing the form        - opening another entry
  [Yes] save, then continue / [No] discard changes and continue /
  [Cancel] go back

■ 10-2. Undo / Redo
  In WRITE mode: Ctrl+Z / Ctrl+Y (or the UNDO / REDO buttons on the screen).
  Typing is recorded in the history each time you pause. Adding or deleting
  senses, examples, related words and attachments, and changing the part of
  speech or favorite status can also be undone.
  * Only what is inside the form you are editing can be undone. Saved
    content and deleted words cannot be undone.

■ 10-3. Automatic backup
  Choose Y / N under "Auto Backup" in Settings (default: Y).
  When Y, a copy named "<dictionary name>_<date>_<time>.db" is created in the
  backups folder next to the dictionary file at these times:
    - when the app starts   - when a cartridge is opened
    - when the app quits (only if something changed in that session)
  - No backup is made if the dictionary has not changed since the last backup.
  - The newest 10 generations are kept; older ones are deleted automatically
    (the number kept can be changed with "backup_keep" in system.config).
  - Manual: CARTRIDGE -> [BACKUP NOW] / [OPEN BACKUP FOLDER].
  - To restore: quit the app, rename the backup file to the name of the
    dictionary (for example dictionary.db), after moving the original file
    aside under another name.


■ 11. Managing cartridges (dictionary files)
------------------------------------------------------------------------
From the CARTRIDGE button:

  [SWITCH / NEW]
    CREATE NEW DB        create a new, empty dictionary and switch to it
    LOAD EXISTING DB     open an existing .db
  [RECENT]               recently used cartridges (click to switch)
  [BACKUP]               manual backup / open the backup folder
  [EXPORT / IMPORT]
    EXPORT TO DB (COPY)       save a copy of the dictionary file
    EXPORT TO JSON            export all data as JSON (including readings,
                              tags and attachments)
    IMPORT (JSON)             import from JSON
    EXPORT TO CSV (EXCEL)     export a CSV you can edit in Excel
    IMPORT FROM CSV           import from CSV
    EXPORT TO HTML (PRINT)    export to a single HTML file (also good for
                              printing)

■ Importing (JSON / CSV)
  - If the same "term + part of speech" already exists, you can choose
    overwrite / skip / cancel.
  - An import is "all or nothing": if it fails midway, nothing is changed.
  - JSON files carry a checksum; a file that was edited by hand is refused.
  - If a CSV has no "reading / tags / favorite" columns, those items keep
    their existing values (even when overwriting).
  - JSON files from Dictionary Maker v1.0 / v2.0 and Re.DicSearcher v7.0 can
    also be imported.

■ CSV columns
  term, pos, reading, pronunciation, note, tags, favorite, synonyms, antonyms,
  related, sense_no, labels, meaning, example, translation
  - One word becomes several rows, one per sense / example.
  - Attachments (images and audio) are not included in CSV.

■ HTML export
  You can choose the sort order (including custom ones), the number of columns
  (1 or 2), whether to include "Referenced by", and whether to embed images.
  Headings follow the chosen sort order. Images are embedded in the HTML file
  (audio is listed by name only). To print, press Ctrl+P in the browser.


■ 12. Health check (CHECK)
------------------------------------------------------------------------
Lists gaps and irregularities in the dictionary. Double-click an item to open
that word.

  Unregistered links / Words with no senses / Words with a sense that has no
  example / Words with no part of speech / Possible duplicates (spelling
  variants) / Isolated words (no links or related words: informational)


■ 13. Settings (CONFIG)
------------------------------------------------------------------------
  UI Theme         Dark / Light (applied immediately)
  UI Language      Japanese / English (applies after restart)
  Font Size        8-24 (slider; applied immediately; CANCEL restores it)
  Fonts            Advanced settings -> [Fonts] tab (see 8-4)
  Auto Backup      Y / N
  Splash Screen    Classic / Modern (applies after restart)
  Sort Order       the 4 standard orders + sort orders you created
  Link Match       how [ ] links are matched
  Advanced settings   edit sort orders, parts of speech, labels (see 8)

Settings are saved in system.config.

[About text]
  The font size is changed in Settings; the typefaces (for Latin and for
  Japanese) are changed in the [Fonts] tab of Advanced settings. By default,
  Latin text uses Consolas and Japanese is left to Windows.


■ 14. Files
------------------------------------------------------------------------
  run.py             startup file
  build.bat          for building the .exe
  requirements.txt   optional extra library (Pillow)
  dictionary.db      dictionary data (auto-created; also holds attachments,
                     sort orders, parts of speech and other settings)
  system.config      app settings (auto-created; includes the font choice)
  backups\           automatic backups (auto-created)
  fonts\             loaded font files (created when you load a font)
  redic\             source code
    constants.py  constants, themes     settings.py   settings (app-wide / per cartridge)
    database.py   database              search.py     fast search, search syntax, duplicate check
    sorting.py    sort orders           logic.py      shared logic for links, senses, etc.
    formats.py    JSON / CSV            htmlexport.py HTML export
    media.py      images, audio         backup.py     automatic backup
    fontfiles.py  loading font files
    i18n.py / i18n_en.py  language switch    ui\      screens (tkinter)

[How data is stored]
  - The dictionary content, attachments, sort orders, parts of speech and
    labels are all in one .db file. To move to another PC, hand over the .db.
  - A JSON export contains the dictionary content (including readings, tags
    and attachments) but not "settings" such as sort orders.


■ 15. Troubleshooting (Q&A)
------------------------------------------------------------------------
Q. The app does not start / "Could not open the dictionary database" appears.
A. Check that the folder is not read-only and not inside a ZIP file. Extract
   the files before use.

Q. I chose kana order, but kanji words do not land where I expect.
A. If the Reading field is empty, words are sorted by the character codes of
   the kanji themselves. Fill in the Reading. (You can also import readings in
   bulk by adding a reading column to a CSV.)

Q. JPEG / WEBP images do not show in the preview.
A. Pillow is not installed. Install it with: pip install pillow
   (PNG / GIF can be shown without Pillow.)

Q. A loaded font does not appear in the list / is not used.
A. Loading font files is supported on Windows only. Files other than .ttf /
   .otf / .ttc / .otc cannot be loaded. If you delete or move files in the
   fonts folder, the log says the file was not found at the next start and
   the standard font is used again.

Q. I switched to English, but some text is still Japanese.
A. The main screens and dialogs are translated, but some messages may still
   appear in Japanese.

Q. After renaming a part of speech, "Some parts of speech could not be
   changed" appeared.
A. The same term with the same part of speech already exists under the new
   name. Tidy up those words first.

Q. I saved or deleted by mistake.
A. Saving and deleting cannot be undone. You can restore from a backup in the
   backups folder (see 10-3).

========================================================================
  Re Dictionary Maker v1.0
========================================================================
========================================================================

###### &#x20; Re Dictionary Maker  v1.0   User Manual

###### &#x20; A basic dictionary app for building your own dictionary

========================================================================



Note on screen names: this manual uses the names shown when the app is set

to English (Settings -> UI Language -> English; applied after a restart).

Where the Japanese UI differs, the Japanese name is not repeated here.





■ 1. About this app

\------------------------------------------------------------------------

Re Dictionary Maker is a desktop app for building, searching and growing a

dictionary of your own. The same workflow covers uses such as:



&#x20; - Language learning ... collect words with meanings, example sentences

&#x20;                         and pronunciation

&#x20; - Glossaries ......... organize technical terms for work or hobbies

&#x20; - Constructed languages and worldbuilding ... build a dictionary of an

&#x20;                         invented language with your own sort order and

&#x20;                         parts of speech



The data of a dictionary lives in a single file (.db) called a "cartridge".

By switching cartridges, one app can handle several dictionaries.





■ 2. Requirements and starting the app

\------------------------------------------------------------------------

\- Windows 10 / 11 (64-bit)

\- Python 3.9 or later (runs on the standard tkinter alone)

\- Pillow (optional): lets the app show JPEG / WEBP images and automatically

&#x20; shrink large images



\[Starting]

&#x20; From source : in the app folder, run   python run.py

&#x20; As an .exe  : pip install pyinstaller pillow -> run build.bat

&#x20;               -> dist\\ReDictionaryMaker\_v1.exe is created



On first launch, the following are created automatically in the same folder:



&#x20; dictionary.db   your first dictionary (cartridge)

&#x20; system.config   app settings

&#x20; backups\\        automatic backups



\* The app cannot start from a read-only folder or from inside a ZIP file.

&#x20; Extract the ZIP first.

\* If you place icon.ico / logo.png in the same folder, they are used for the

&#x20; window icon and the splash screen (the app works without them).





■ 3. Reading the screen

\------------------------------------------------------------------------

The window is split into left and right halves.



&#x20; Left : search bar, filters, word list

&#x20; Right: word details (READ mode) / input form (WRITE mode)



Buttons at the top:

&#x20; MODE: READ / WRITE   switch between READ mode and WRITE mode (Ctrl+M)

&#x20; CARTRIDGE            switch dictionaries (cartridges), export / import,

&#x20;                      backups

&#x20; CHECK                dictionary health check

&#x20; CONFIG               settings

&#x20; < >                  go back / forward through the words you viewed



At the bottom, SYSTEM LOG shows the result of your actions.



■ Modes

&#x20; READ  : searching and viewing only. You cannot change anything by accident.

&#x20; WRITE : add, edit and delete words.





■ 4. Keyboard shortcuts

\------------------------------------------------------------------------

&#x20; Ctrl+M      switch between READ / WRITE mode

&#x20; Ctrl+F      go to the search box

&#x20; Ctrl+S      save (WRITE mode)

&#x20; Ctrl+N      empty the form to register a new word (WRITE mode)

&#x20; Ctrl+Z      undo (WRITE mode)

&#x20; Ctrl+Y      redo (WRITE mode; Ctrl+Shift+Z also works)

&#x20; Ctrl+I      open the IPA input palette (WRITE mode)

&#x20; Esc         clear the search box and all filters

&#x20; Alt+Left/Right   go back / forward through viewed words

&#x20; Down arrow in the search box   move to the result list

&#x20;                 (press Up at the top of the list to return to the search box)

&#x20; Enter in the search box        show the first result





■ 5. Registering words

\------------------------------------------------------------------------

1\. Press the \[MODE] button (or Ctrl+M) to enter WRITE mode.

&#x20;  (The word you had selected in READ mode is loaded into the form.)

2\. To register a new word, press Ctrl+N to empty the form.

3\. Fill in the form and save with \[SAVE] (Ctrl+S). Nothing is written to

&#x20;  the dictionary until you save.



The top of the form shows either "NEW ENTRY" or "EDITING: <word>".

If you change the term or part of speech while editing and save, that word

is modified.



■ 5-1. \[Basic] tab

&#x20; Term            the headword. If a similar word already exists, a warning

&#x20;                 appears below the field while you type (see 5-5).

&#x20; Reading         furigana. Used for kana (gojuon) sorting. Handy to fill in

&#x20;                 for words written in kanji.

&#x20; Pronunciation   phonetic notation. Use the \[IPA palette] button to enter

&#x20;                 IPA symbols (see 9).

&#x20; Part of Speech  choose from the list. You can edit the list (see 8).

&#x20; Favorite        tick the star to make the word a favorite.

&#x20; Tags            several tags, separated by commas. \[+ Existing tag] adds

&#x20;                 a tag that already exists in the dictionary.

&#x20; Notes           free notes on etymology, usage, etc. \[ ] links work here too.



■ 5-2. \[Senses / Examples] tab

&#x20; One word can have several senses.

&#x20; Each sense has a "Meaning", "Labels", and "Examples" (several allowed; each

&#x20; example can have a translation).

&#x20; - Labels such as "colloquial" or "slang", separated by commas. Pick from

&#x20;   \[+ Preset].

&#x20; - Senses and examples can be added, deleted and reordered.



■ 5-3. \[Related] tab

&#x20; Register synonyms, antonyms and related words: enter the other word and

&#x20; choose the type.

&#x20; - Words not yet in the dictionary can be registered too (they appear in red

&#x20;   in the detail view).

&#x20; - Registering on one word automatically shows it in the other word's

&#x20;   details as well.



■ 5-4. \[Media] tab -> see 9



■ 5-5. Duplicate / similar-word warnings while typing

&#x20; While you type in the Term field, these warnings appear automatically:

&#x20; ⚠ The same term and part of speech already exist ... a new entry asks

&#x20;   whether to overwrite when saving; while editing, it cannot be saved

&#x20; ℹ The same term exists with another part of speech

&#x20; ℹ A spelling variant exists (differences in case, full/half width,

&#x20;   hiragana/katakana, accents)

&#x20; ℹ Words with similar spelling exist

\* The same term can be registered more than once if the parts of speech

&#x20; differ (e.g. "Run (verb)" and "Run (noun)").



■ 5-6. Deleting

&#x20; Delete with \[DELETE]. If other entries reference the word via \[ ], you are

&#x20; asked to confirm.

&#x20; (A deleted word cannot be restored. If in doubt, make a backup first.)





■ 6. Links and related words

\------------------------------------------------------------------------

Enclose a word in \[ ] inside a meaning, example or note to make it a link.



&#x20; Blue link ... registered in the dictionary. Click to jump to the word.

&#x20; Red link .... not registered. Click to start registering a new word with

&#x20;               that name (afterwards, \[< BACK] returns you to the original

&#x20;               word).

&#x20; Hover preview ... hold the mouse over a link, related word or "referenced

&#x20;               by" entry to see the beginning of its meaning in a small

&#x20;               pop-up.



At the end of the detail view, "Entries that reference this word"

(backlinks) are listed.



When you rename a word and save, and other entries contain links to \[old

name], the app asks whether to rewrite them to \[new name] automatically.



How links are matched is chosen in Settings under "Link Match":

&#x20; Exact ... exact match, ignoring case

&#x20; Fuzzy ... partial match (if there are several candidates, the list is

&#x20;           narrowed down to them)





■ 7. Searching, filtering and sorting

\------------------------------------------------------------------------

■ 7-1. Searching

As soon as you stop typing in the search box, the list is narrowed down.



&#x20; Search in   Term / Meaning / Examples / All

&#x20;             - Meaning and Examples cover all senses (Examples also covers

&#x20;               the translations).

&#x20;             - "All" covers term, meaning, examples, notes and tags.

&#x20;             - Searching "Term" also covers the Reading (furigana).

&#x20; Match       In (contains) / Start (starts with) / End (ends with)

&#x20;             \* Applies only to the term part of "Term" and "All".



\[Search syntax]

&#x20; apple orange     separated by spaces = contains all (AND)

&#x20; apple -orange    words prefixed with "-" are excluded

&#x20; "red apple"      in double quotes: searched as a phrase containing a space

&#x20; Regex            when ticked, the whole input is treated as a regular

&#x20;                  expression (In/Start/End are ignored; use ^ for the start

&#x20;                  and $ for the end)

&#x20; Loose match      on by default. Ignores differences in case, full/half

&#x20;                  width, hiragana/katakana and accents (searching the

&#x20;                  katakana form also finds the hiragana form).



When you search in Meaning, Examples or All, the matching characters are

highlighted in the detail view.

When there are 0 results, "Did you mean" suggestions appear as buttons.



■ 7-2. Filtering

&#x20; Narrow the list with the POS / Label / Tag menus and the "Favorites only"

&#x20; checkbox. The menus list only the items that actually exist in the

&#x20; dictionary. Filters also work with an empty search box (for example:

&#x20; "nouns that have a sense labelled colloquial").

&#x20; The \[x] button or Esc clears the search and all filters.



■ 7-3. Sort order

&#x20; Choose it under "Sort Order" in CONFIG.



&#x20; Registered         the order you registered words. Only in this order can

&#x20;                    you reorder manually with the up/down buttons (not

&#x20;                    while a search or filter is active).

&#x20; A-Z                alphabetical (same spelling: by part of speech).

&#x20; Gojuon (kana)      kana order, by Reading (or by the term if there is

&#x20;                    none). Differences in dakuten / handakuten / small kana

&#x20;                    are ignored at first and only compared afterwards when

&#x20;                    everything else is equal. The long-vowel mark is treated

&#x20;                    as the preceding vowel. Order: kana -> Latin letters ->

&#x20;                    digits -> kanji and others.

&#x20; Part of speech     the order of the parts-of-speech list.

&#x20; \* (name)           a sort order you created yourself (see 8-1).



\* A custom sort order exists only in the dictionary (cartridge) where you

&#x20; created it. If you switch to a cartridge that lacks it, the list is shown

&#x20; in Registered order.





■ 8. Advanced settings (sort order, parts of speech, labels, fonts)

\------------------------------------------------------------------------

Open it with CONFIG -> \[Advanced settings] button. It has 4 tabs.

Sort order, parts of speech and labels are saved per cartridge (dictionary

file) that is currently open. Only the font settings are saved for the whole

app.

(If you have unsaved changes while editing, the app first asks whether to

save them.)



■ 8-1. Sort order tab - create your own sort order

&#x20; Give it a name and write the characters in the order you want, separated

&#x20; by spaces.

&#x20;   Example (alphabet + multi-letter units):  a b c ch d e f g h i j k l m n ng o ...

&#x20; - Multi-letter units such as "ch" and "ng" are treated as a single unit

&#x20;   (longest match).

&#x20; - Characters not in the list are placed last, in character-code order.

&#x20; - You can choose \[Ignore case] and \[Sort by reading when one is set].

&#x20; - \[Insert hiragana], \[Insert a-z] and \[Build from this dictionary] create

&#x20;   a starting draft.

&#x20; - The preview below shows the first 20 words of this dictionary in that

&#x20;   order.

&#x20; - \[+] new / \[Duplicate] / \[x] delete. After saving, the order appears under

&#x20;   "Sort Order" in Settings with a star and its name.



■ 8-2. Part of speech tab

&#x20; Edit the list of parts of speech (add, rename, reorder with the up/down

&#x20; buttons, remove from the list, reset to defaults).

&#x20; - Each entry shows "in use: n" (the number of words with that part of

&#x20;   speech).

&#x20; - If you rename an entry, the words that use it are updated too when you

&#x20;   press \[SAVE \& CLOSE]. (Words that cannot be changed because the same

&#x20;   term and part of speech already exist are left unchanged and listed for

&#x20;   you.)

&#x20; - Removing an entry from the list does not change the part of speech of

&#x20;   words already registered.



■ 8-3. Labels tab

&#x20; Edit the candidates shown under "+ Preset" for sense labels. It works like

&#x20; the part-of-speech tab. If you rename a label, the labels of all senses are

&#x20; updated too.



■ 8-4. Fonts tab - choose separate fonts for Latin and Japanese text

&#x20; - Choose the "Latin font" from the left list and the "Japanese font" from

&#x20;   the right list. The choice is applied to the screen immediately (check

&#x20;   the look in the preview box). \[SAVE \& CLOSE] makes it final; \[CANCEL]

&#x20;   restores the previous fonts.

&#x20; - If you set the Japanese font to "(system default)", Japanese text is

&#x20;   shown in the font Windows picks.

&#x20; - With \[Load a font file (.ttf / .otf)...] you can use fonts that are not

&#x20;   installed on your PC (.ttf / .otf / .ttc / .otc; Windows only).

&#x20;   A loaded font is copied into the app's fonts folder and loaded

&#x20;   automatically from the next launch on. If you move the app to another

&#x20;   location, move the fonts folder with it.

&#x20; - After loading, you can choose "use as the Latin font / use as the

&#x20;   Japanese font / just add it to the list".



&#x20; \[Where both fonts apply, and where they do not]

&#x20; Because of how the screen components work, one component can only use one

&#x20; typeface. Therefore:

&#x20;   - Detail view, and multi-line input fields such as meaning, examples and

&#x20;     notes

&#x20;       -> character by character: Latin text uses the Latin font and

&#x20;          Japanese text uses the Japanese font.

&#x20;   - One-line fields (term, reading, tags, etc.), lists, buttons, labels

&#x20;       -> use only the one chosen as "Base font for one-line fields, lists

&#x20;          and buttons" (Latin or Japanese). Characters of the other kind

&#x20;          are shown in a font that Windows chooses automatically.

&#x20; Either way, choosing a single font that covers both Japanese and Latin

&#x20; characters (for example, a Japanese monospaced font) gives the whole app

&#x20; the same look.





■ 9. Images, audio and IPA

\------------------------------------------------------------------------

■ 9-1. Media (image and audio attachments)

&#x20; Attach files in the \[Media] tab in WRITE mode.

&#x20; - Images: png / jpg / gif / bmp / webp    Audio: wav / mp3 / ogg / m4a / flac / aac

&#x20; - Up to 15 MB each. Files are stored inside the dictionary file (.db).

&#x20;   -> If you hand over the .db, the attachments go with it.

&#x20; - With Pillow, large images (longest side over 1600 px) are shrunk

&#x20;   automatically when saved.

&#x20; - You can add a caption. Reorder with the up/down buttons, delete with \[x].

&#x20; - Audio: \[Play] / \[Stop]. WAV is played directly; other formats are opened

&#x20;   in your default player.



&#x20; In READ mode, the detail view shows images as thumbnails (click to enlarge)

&#x20; and audio can be played with the play mark.



■ 9-2. IPA input palette

&#x20; Open it with the \[IPA palette] button on the \[Basic] tab, or with Ctrl+I.

&#x20; Clicking a symbol inserts it at the cursor of "the field you were typing

&#x20; in just before" (not only the Pronunciation field; it also works in the

&#x20; Meaning and Example fields).

&#x20; Consonants, vowels, suprasegmentals / tones and combining diacritics are

&#x20; laid out, and the pairs / /, \[ ] and ( ) can be inserted with one click.

&#x20; You can keep the palette open while you continue typing.





■ 10. Saving, undo and backups

\------------------------------------------------------------------------

■ 10-1. Unsaved-changes warning

&#x20; While you have unsaved changes, the top of the form shows "You have unsaved

&#x20; changes" and the window title gets an \*. Before the following actions, the

&#x20; app asks whether to save:

&#x20;   - switching to READ mode   - quitting the app   - switching cartridges

&#x20;   - clearing the form        - opening another entry

&#x20; \[Yes] save, then continue / \[No] discard changes and continue /

&#x20; \[Cancel] go back



■ 10-2. Undo / Redo

&#x20; In WRITE mode: Ctrl+Z / Ctrl+Y (or the UNDO / REDO buttons on the screen).

&#x20; Typing is recorded in the history each time you pause. Adding or deleting

&#x20; senses, examples, related words and attachments, and changing the part of

&#x20; speech or favorite status can also be undone.

&#x20; \* Only what is inside the form you are editing can be undone. Saved

&#x20;   content and deleted words cannot be undone.



■ 10-3. Automatic backup

&#x20; Choose Y / N under "Auto Backup" in Settings (default: Y).

&#x20; When Y, a copy named "<dictionary name>\_<date>\_<time>.db" is created in the

&#x20; backups folder next to the dictionary file at these times:

&#x20;   - when the app starts   - when a cartridge is opened

&#x20;   - when the app quits (only if something changed in that session)

&#x20; - No backup is made if the dictionary has not changed since the last backup.

&#x20; - The newest 10 generations are kept; older ones are deleted automatically

&#x20;   (the number kept can be changed with "backup\_keep" in system.config).

&#x20; - Manual: CARTRIDGE -> \[BACKUP NOW] / \[OPEN BACKUP FOLDER].

&#x20; - To restore: quit the app, rename the backup file to the name of the

&#x20;   dictionary (for example dictionary.db), after moving the original file

&#x20;   aside under another name.





■ 11. Managing cartridges (dictionary files)

\------------------------------------------------------------------------

From the CARTRIDGE button:



&#x20; \[SWITCH / NEW]

&#x20;   CREATE NEW DB        create a new, empty dictionary and switch to it

&#x20;   LOAD EXISTING DB     open an existing .db

&#x20; \[RECENT]               recently used cartridges (click to switch)

&#x20; \[BACKUP]               manual backup / open the backup folder

&#x20; \[EXPORT / IMPORT]

&#x20;   EXPORT TO DB (COPY)       save a copy of the dictionary file

&#x20;   EXPORT TO JSON            export all data as JSON (including readings,

&#x20;                             tags and attachments)

&#x20;   IMPORT (JSON)             import from JSON

&#x20;   EXPORT TO CSV (EXCEL)     export a CSV you can edit in Excel

&#x20;   IMPORT FROM CSV           import from CSV

&#x20;   EXPORT TO HTML (PRINT)    export to a single HTML file (also good for

&#x20;                             printing)



■ Importing (JSON / CSV)

&#x20; - If the same "term + part of speech" already exists, you can choose

&#x20;   overwrite / skip / cancel.

&#x20; - An import is "all or nothing": if it fails midway, nothing is changed.

&#x20; - JSON files carry a checksum; a file that was edited by hand is refused.

&#x20; - If a CSV has no "reading / tags / favorite" columns, those items keep

&#x20;   their existing values (even when overwriting).

&#x20; - JSON files from Dictionary Maker v1.0 / v2.0 and Re.DicSearcher v7.0 can

&#x20;   also be imported.



■ CSV columns

&#x20; term, pos, reading, pronunciation, note, tags, favorite, synonyms, antonyms,

&#x20; related, sense\_no, labels, meaning, example, translation

&#x20; - One word becomes several rows, one per sense / example.

&#x20; - Attachments (images and audio) are not included in CSV.



■ HTML export

&#x20; You can choose the sort order (including custom ones), the number of columns

&#x20; (1 or 2), whether to include "Referenced by", and whether to embed images.

&#x20; Headings follow the chosen sort order. Images are embedded in the HTML file

&#x20; (audio is listed by name only). To print, press Ctrl+P in the browser.





■ 12. Health check (CHECK)

\------------------------------------------------------------------------

Lists gaps and irregularities in the dictionary. Double-click an item to open

that word.



&#x20; Unregistered links / Words with no senses / Words with a sense that has no

&#x20; example / Words with no part of speech / Possible duplicates (spelling

&#x20; variants) / Isolated words (no links or related words: informational)





■ 13. Settings (CONFIG)

\------------------------------------------------------------------------

&#x20; UI Theme         Dark / Light (applied immediately)

&#x20; UI Language      Japanese / English (applies after restart)

&#x20; Font Size        8-24 (slider; applied immediately; CANCEL restores it)

&#x20; Fonts            Advanced settings -> \[Fonts] tab (see 8-4)

&#x20; Auto Backup      Y / N

&#x20; Splash Screen    Classic / Modern (applies after restart)

&#x20; Sort Order       the 4 standard orders + sort orders you created

&#x20; Link Match       how \[ ] links are matched

&#x20; Advanced settings   edit sort orders, parts of speech, labels (see 8)



Settings are saved in system.config.



\[About text]

&#x20; The font size is changed in Settings; the typefaces (for Latin and for

&#x20; Japanese) are changed in the \[Fonts] tab of Advanced settings. By default,

&#x20; Latin text uses Consolas and Japanese is left to Windows.





■ 14. Files

\------------------------------------------------------------------------

&#x20; run.py             startup file

&#x20; build.bat          for building the .exe

&#x20; requirements.txt   optional extra library (Pillow)

&#x20; dictionary.db      dictionary data (auto-created; also holds attachments,

&#x20;                    sort orders, parts of speech and other settings)

&#x20; system.config      app settings (auto-created; includes the font choice)

&#x20; backups\\           automatic backups (auto-created)

&#x20; fonts\\             loaded font files (created when you load a font)

&#x20; redic\\             source code

&#x20;   constants.py  constants, themes     settings.py   settings (app-wide / per cartridge)

&#x20;   database.py   database              search.py     fast search, search syntax, duplicate check

&#x20;   sorting.py    sort orders           logic.py      shared logic for links, senses, etc.

&#x20;   formats.py    JSON / CSV            htmlexport.py HTML export

&#x20;   media.py      images, audio         backup.py     automatic backup

&#x20;   fontfiles.py  loading font files

&#x20;   i18n.py / i18n\_en.py  language switch    ui\\      screens (tkinter)



\[How data is stored]

&#x20; - The dictionary content, attachments, sort orders, parts of speech and

&#x20;   labels are all in one .db file. To move to another PC, hand over the .db.

&#x20; - A JSON export contains the dictionary content (including readings, tags

&#x20;   and attachments) but not "settings" such as sort orders.





■ 15. Troubleshooting (Q\&A)

\------------------------------------------------------------------------

Q. The app does not start / "Could not open the dictionary database" appears.

A. Check that the folder is not read-only and not inside a ZIP file. Extract

&#x20;  the files before use.



Q. I chose kana order, but kanji words do not land where I expect.

A. If the Reading field is empty, words are sorted by the character codes of

&#x20;  the kanji themselves. Fill in the Reading. (You can also import readings in

&#x20;  bulk by adding a reading column to a CSV.)



Q. JPEG / WEBP images do not show in the preview.

A. Pillow is not installed. Install it with: pip install pillow

&#x20;  (PNG / GIF can be shown without Pillow.)



Q. A loaded font does not appear in the list / is not used.

A. Loading font files is supported on Windows only. Files other than .ttf /

&#x20;  .otf / .ttc / .otc cannot be loaded. If you delete or move files in the

&#x20;  fonts folder, the log says the file was not found at the next start and

&#x20;  the standard font is used again.



Q. I switched to English, but some text is still Japanese.

A. The main screens and dialogs are translated, but some messages may still

&#x20;  appear in Japanese.



Q. After renaming a part of speech, "Some parts of speech could not be

&#x20;  changed" appeared.

A. The same term with the same part of speech already exists under the new

&#x20;  name. Tidy up those words first.



Q. I saved or deleted by mistake.

A. Saving and deleting cannot be undone. You can restore from a backup in the

&#x20;  backups folder (see 10-3).



========================================================================

&#x20; Re Dictionary Maker v1.0

========================================================================


# arabic-to-English-letters

> Rename MP3 files with Arabic names to the same names written in English (Latin) letters.

[English](#english) | [العربية](#arabic)

![Python](https://img.shields.io/badge/python-3-blue?logo=python&logoColor=white)
![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue)

---

<a id="english"></a>

## English

### Overview

`arabic.py` is a small Python 3 script that goes through a folder and renames every `.mp3` file whose name contains Arabic characters, replacing each Arabic letter with its Latin-letter equivalent. It is handy for music players, car stereos, and devices that cannot display Arabic file names.

Planning and executing are separate: `--list` and `--dry-run` only read the folder, so what they print is exactly what a real run would do.

Every real run writes what it did to a journal inside the folder (`.arabic-rename-journal.jsonl`), which is what `--undo` reads to put the names back.

### Features

- Transliterates Arabic letters to Latin letters (e.g. `ش` → `sh`, `خ` → `kh`, `ع` → `aa`).
- Converts Arabic-Indic digits (`٠`–`٩`) to `0`–`9`.
- Strips Arabic diacritics (tashkeel) and tatweel (`ـ`).
- Keeps Western digits, Latin letters, spaces, and the file extension unchanged.
- Processes `.mp3` files in any letter case (e.g. `.MP3`); the renamed file gets a lowercase `.mp3` extension.
- Never overwrites an existing file: if the new name is taken, `_2`, `_3`, … is appended.
- Skips files whose name would not change, and prints each rename plus a final count.
- Accepts an optional folder path; by default it works in the folder where `arabic.py` is located.
- `--list` (`-l`) prints only the names that need conversion, one per line, ready to pipe.
- Dry-run mode (`--dry-run` / `-n`) shows the planned renames without changing any file.
- Counters go to stderr, so `arabic.py -l | xargs ...` stays clean.
- Clear exit codes: `0` success, `1` bad folder or nothing to undo, `2` finished but a file was skipped.
- **Undo:** every real run is journalled inside the folder, and `--undo` puts the names back — the last run, the N-th run, or a specific run id.
- `--undo --dry-run` shows what would be restored, and `--history` lists every recorded run and whether it has been undone.
- **Text mode:** `-t "..."` transliterates a message instead of files, and `-t -` reads it from stdin — same mapping as the file names.
- **Interactive menu:** run `arabic.py` with no arguments on a terminal and it opens a numbered menu (list, preview, convert, undo, history, text, change folder).

### Requirements

- Python 3 (standard library only, no extra packages).

### Installation

```bash
git clone https://github.com/fahad4x4/arabic-to-English-letters.git
cd arabic-to-English-letters
```

### Usage

```bash
# Rename the MP3 files in a specific folder
python3 arabic.py /path/to/folder

# Or rename the MP3 files in the same folder as arabic.py
python3 arabic.py

# Preview the renames first without changing anything (dry run)
python3 arabic.py --dry-run /path/to/folder
python3 arabic.py -n /path/to/folder

# Show help
python3 arabic.py --help
```

| Option | Meaning |
| --- | --- |
| `directory` | Folder to process (default: the folder containing `arabic.py`) |
| `-l`, `--list` | List the files that need conversion; change nothing |
| `-n`, `--dry-run` | Show `old -> new` for every file; change nothing |
| `--history` | List the runs recorded in this folder's journal |
| `--undo [RUN]` | Restore the last run, the N-th run (`--undo 2`), or a run id |
| `-t`, `--text TEXT` | Transliterate a message instead of files; `-t -` reads stdin |
| `--collapse-spaces` | With `--text`, turn runs of spaces into one space |
| `-i`, `--interactive` | Open the numbered menu (also the default with no arguments on a terminal) |
| `--no-menu` | Never open the menu, even on a terminal with no arguments |
| `-q`, `--quiet` | Hide the summary lines |
| `-V`, `--version` | Print the version |
| `-h`, `--help` | Show help |

### Undo

```bash
python3 arabic.py --history          # what has been done here?
python3 arabic.py --undo --dry-run   # what would be restored?
python3 arabic.py --undo             # put the last run back
python3 arabic.py --undo 2           # the run before it
python3 arabic.py --undo 20261206T154423-b753
```

`--undo` is deliberately cautious: it restores a file only when the renamed file still exists **and** the original name is free. Anything else is skipped with a message and the run ends with exit code `2` — nothing is overwritten and nothing is guessed. Undone entries stay in the journal marked `"undone": true`, so `--history` remains a full record.

The journal is plain JSON Lines, one line per file:

```json
{"run": "20261206T154423-b753", "ts": "2026-12-06T15:44:23+03:00", "old": "أغنية.mp3", "new": "aghnyh.mp3", "undone": false, "undone_ts": null}
```

It stays inside the folder it describes, so moving the folder keeps the ability to undo. Delete it if you do not want the folder to remember anything.

### Interactive menu

```bash
$ python3 arabic.py
arabic.py 1.1.0 — folder: /home/fahad/Music  (3 files to convert)
  1) list the files that need conversion
  2) preview the renames
  3) convert now
  4) undo the last run
  5) history
  6) convert a message
  7) change folder
  8) quit
  (Enter = redraw, q = quit)
Choose a number:
```

The menu is a thin front-end: every entry calls the same function the command line calls, so the two can never disagree. Converting and undoing ask for confirmation first, and any error returns you to the menu instead of ending the program.

It only opens when there is a terminal and no arguments — pipes, cron jobs and scripts keep the old behaviour, and `--no-menu` forces that explicitly. `Ctrl-C` exits with code 130, `Ctrl-D` with 0, without a traceback.

### Text mode

```bash
$ python3 arabic.py -t "محاضرة عن الصبر"
mhadrh aan alsbr

$ echo "ملف أغنية قديمة" | python3 arabic.py -t -
mlf aghnyh qdymh

$ python3 arabic.py -t "track 01 — أغنية"
track 01 — aghnyh
```

Latin text, digits and punctuation are left alone, Arabic-Indic digits are converted, and line breaks inside the message are kept. Add `--collapse-spaces` to squeeze repeated spaces. The result goes to stdout, so it pipes:

```bash
python3 arabic.py -t "أغنية" | pbcopy
```

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done, or nothing to do |
| `1` | The folder does not exist, is not a folder, or there is nothing to undo |
| `2` | Finished, but at least one file was skipped or could not be renamed |

Example output:

```text
01 الفاتحة.mp3  ->  01 alfathh.mp3
02 البَقَرَة.MP3  ->  02 albqrh.mp3
Conversion completed successfully! (2 files renamed)
Script by Fahad ALGhathbar
```

If `01 alfathh.mp3` already existed, the new file would be named `01 alfathh_2.mp3`.

With `--dry-run`, the same list is printed but no file is renamed, and the last line reads `Dry run: nothing was renamed.`

`--list` prints only the names, one per line, with the counters on stderr:

```text
$ python3 arabic.py -l ~/Music
To convert: 2 · already Latin: 14 · other files: 1
01 الفاتحة.mp3
02 البَقَرَة.mp3
```

### Project structure

```text
arabic-to-English-letters/
├── arabic.py              # the script
├── tests/test_arabic.py   # unit tests
├── .github/workflows/     # CI: tests on Python 3.10–3.14
├── LICENSE                # GNU GPL v3
└── README.md
```

### Tests

```bash
python3 -m unittest discover -s tests -v
```

39 tests cover the transliteration table, planning (including collisions and the journal file), execution, undo (missing file, occupied name, N-th run, damaged journal), text mode and the command-line refusals. CI runs them on Python 3.10, 3.12, 3.13 and 3.14.

### License

Released under the GNU General Public License v3.0. See [LICENSE](LICENSE).

### Author

**Fahad ALGhathbar** — GitHub: [@fahad4x4](https://github.com/fahad4x4)

Special thanks to Eng. Fahad Al-Duraibi ([@fduraibi](https://github.com/fduraibi)) — see the original discussion at <https://aosus.org/t/topic/188>.

---

<a id="arabic"></a>

<div dir="rtl">

## العربية

### نظرة عامة

`arabic.py` سكربت صغير بلغة Python 3 يمرّ على ملفات مجلد معيّن، ويعيد تسمية كل ملف `.mp3` يحتوي اسمه على حروف عربية، بحيث يُستبدل كل حرف عربي بما يقابله من الحروف اللاتينية (الإنجليزية). وهو مفيد لمشغلات الصوت وأنظمة السيارات والأجهزة التي لا تعرض أسماء الملفات العربية.

التخطيط والتنفيذ منفصلان: `--list` و`--dry-run` يقرآن المجلد فقط، فما تطبعه هو بالضبط ما سيفعله التشغيل الحقيقي.

وكل تشغيل حقيقي يكتب ما فعله في سجل داخل المجلد (`.arabic-rename-journal.jsonl`)، وهو ما يقرأه `--undo` لإعادة الأسماء.

### المزايا

- تحويل الحروف العربية إلى حروف لاتينية (مثل `ش` ← `sh`، و`خ` ← `kh`، و`ع` ← `aa`).
- تحويل الأرقام العربية الهندية (`٠`–`٩`) إلى `0`–`9`.
- حذف التشكيل وحرف التطويل (`ـ`).
- الإبقاء على الأرقام والحروف الإنجليزية والمسافات وامتداد الملف كما هي.
- معالجة ملفات `.mp3` بأي حالة أحرف (مثل `.MP3`)، ويُحفظ الملف الجديد بامتداد `.mp3` بأحرف صغيرة.
- عدم الكتابة فوق أي ملف موجود: إذا كان الاسم الجديد مستخدمًا تُضاف اللاحقة `_2` أو `_3` وهكذا.
- تجاهل الملفات التي لن يتغير اسمها، مع طباعة كل عملية إعادة تسمية وعدد الملفات في النهاية.
- يقبل مسار مجلد اختياريًا، وإذا لم يُحدَّد يعمل على المجلد الموجود فيه `arabic.py`.
- `--list` (`-l`) يطبع أسماء الملفات التي تحتاج تحويلًا فقط، اسمًا في كل سطر، جاهزة للأنابيب.
- وضع التجربة (`--dry-run` أو `-n`) يعرض الأسماء الجديدة المقترحة دون تغيير أي ملف.
- العدّادات تذهب إلى stderr، فيبقى `arabic.py -l | xargs ...` نظيفًا.
- رموز خروج واضحة: `0` نجاح، `1` مجلد غير صالح أو لا شيء للتراجع، `2` انتهى مع تخطّي ملف.
- **التراجع:** كل تشغيل حقيقي يُسجَّل داخل المجلد، و`--undo` يعيد الأسماء — آخر تشغيل، أو التشغيل رقم N، أو تشغيلًا بمعرّفه.
- `--undo --dry-run` يعرض ما سيُعاد، و`--history` يسرد كل التشغيلات المسجّلة وهل تُرجع عنها.
- **وضع النص:** `-t "..."` يحوّل رسالة بدل الملفات، و`-t -` يقرؤها من stdin — بنفس خريطة الحروف المستخدمة في الأسماء.
- **قائمة تفاعلية:** شغّل `arabic.py` بلا وسائط في طرفية فتفتح قائمة مرقّمة (عرض، معاينة، تحويل، تراجع، سجل، رسالة، تغيير المجلد).

### المتطلبات

- Python 3 (المكتبة القياسية فقط، دون حزم إضافية).

### التثبيت

```bash
git clone https://github.com/fahad4x4/arabic-to-English-letters.git
cd arabic-to-English-letters
```

### طريقة الاستخدام

```bash
# إعادة تسمية ملفات MP3 في مجلد محدد
python3 arabic.py /path/to/folder

# أو إعادة تسمية ملفات MP3 الموجودة في نفس مجلد السكربت
python3 arabic.py

# معاينة الأسماء الجديدة أولًا دون تغيير أي ملف (وضع التجربة)
python3 arabic.py --dry-run /path/to/folder
python3 arabic.py -n /path/to/folder

# عرض المساعدة
python3 arabic.py --help
```

| الخيار | المعنى |
| --- | --- |
| `directory` | المجلد المراد معالجته (الافتراضي: مجلد `arabic.py`) |
| `-l`، `--list` | عرض الملفات التي تحتاج تحويلًا فقط دون أي تغيير |
| `-n`، `--dry-run` | عرض الخطة (`القديم -> الجديد`) دون تغيير أي ملف |
| `--history` | سرد التشغيلات المسجّلة في هذا المجلد |
| `--undo [RUN]` | إعادة آخر تشغيل، أو التشغيل رقم N (`--undo 2`)، أو بمعرّفه |
| `-t`، `--text TEXT` | تحويل رسالة بدل الملفات؛ و`-t -` يقرأ من stdin |
| `--collapse-spaces` | مع `--text`، تحويل المسافات المتكررة إلى مسافة واحدة |
| `-i`، `--interactive` | فتح القائمة المرقّمة (وهي الافتراضي بلا وسائط في طرفية) |
| `--no-menu` | عدم فتح القائمة إطلاقًا حتى في طرفية بلا وسائط |
| `-q`، `--quiet` | إخفاء أسطر الملخص |
| `-V`، `--version` | طباعة الإصدار |
| `-h`، `--help` | عرض المساعدة |

### التراجع

```bash
python3 arabic.py --history          # وش صار هنا؟
python3 arabic.py --undo --dry-run   # وش بيرجع؟
python3 arabic.py --undo             # رجّع آخر تشغيل
python3 arabic.py --undo 2           # اللي قبله
python3 arabic.py --undo 20261206T154423-b753
```

`--undo` حذر بطبيعته: يعيد الملف فقط إذا كان الاسم الجديد ما زال موجودًا **والاسم الأصلي حرّ**. أي حالة أخرى تُتخطّى برسالة، وينتهي التشغيل بالرمز `2` — بلا كتابة فوق شيء وبلا تخمين. والسطور المُتراجَع عنها تبقى في السجل معلَّمة `"undone": true`، فيظل `--history` سجلًا كاملًا.

السجل نصّي بصيغة JSON Lines، سطر لكل ملف:

```json
{"run": "20261206T154423-b753", "ts": "2026-12-06T15:44:23+03:00", "old": "أغنية.mp3", "new": "aghnyh.mp3", "undone": false, "undone_ts": null}
```

ويبقى داخل المجلد الذي يصفه، فنقل المجلد يحفظ إمكانية التراجع. واحذفه إن لم تُرد أن يتذكّر المجلد شيئًا.

### القائمة التفاعلية

```bash
$ python3 arabic.py
arabic.py 1.1.0 — المجلد: /home/fahad/Music  (3 ملف يحتاج تحويلًا)
  1) عرض الملفات التي تحتاج تحويلًا
  2) معاينة التحويل (القديم -> الجديد)
  3) تنفيذ التحويل
  4) التراجع عن آخر تشغيل
  5) سجل التشغيلات
  6) تحويل رسالة
  7) تغيير المجلد
  8) خروج
  (Enter = إعادة العرض، q = خروج)
اختر رقمًا:
```

القائمة واجهة رقيقة: كل خيار يستدعي نفس الدالة التي يستدعيها سطر الأوامر، فلا يمكن أن يختلفا. والتحويل والتراجع يسألان للتأكيد أولًا، وأي خطأ يعيدك إلى القائمة بدل إنهاء البرنامج.

وهي تفتح فقط عند وجود طرفية وبلا وسائط — فالأنابيب وcron والسكربتات تحتفظ بالسلوك القديم، و`--no-menu` يفرض ذلك صراحة. و`Ctrl-C` يخرج بالرمز 130 و`Ctrl-D` بالرمز 0 دون أثر مكدّس.

### وضع النص

```bash
$ python3 arabic.py -t "محاضرة عن الصبر"
mhadrh aan alsbr

$ echo "ملف أغنية قديمة" | python3 arabic.py -t -
mlf aghnyh qdymh

$ python3 arabic.py -t "track 01 — أغنية"
track 01 — aghnyh
```

النص اللاتيني والأرقام اللاتينية وعلامات الترقيم تبقى كما هي، والأرقام العربية الهندية تُحوَّل، وفواصل الأسطر داخل الرسالة تُحفظ. أضف `--collapse-spaces` لضغط المسافات المتكررة. والنتيجة تذهب إلى stdout فتصلح للأنابيب:

```bash
python3 arabic.py -t "أغنية" | pbcopy
```

### رموز الخروج

| الرمز | المعنى |
| --- | --- |
| `0` | تمّ، أو لا يوجد ما يُحوَّل |
| `1` | المجلد غير موجود أو ليس مجلدًا، أو لا يوجد ما يُتراجع عنه |
| `2` | انتهى، لكن ملفًا واحدًا على الأقل تُخطّي أو تعذّرت إعادة تسميته |

مثال على المخرجات:

```text
01 الفاتحة.mp3  ->  01 alfathh.mp3
02 البَقَرَة.MP3  ->  02 albqrh.mp3
Conversion completed successfully! (2 files renamed)
Script by Fahad ALGhathbar
```

ولو كان الملف `01 alfathh.mp3` موجودًا مسبقًا، فسيُسمّى الملف الجديد `01 alfathh_2.mp3`.

ومع الخيار `--dry-run` تُطبع القائمة نفسها دون إعادة تسمية أي ملف، ويكون السطر الأخير: `Dry run: nothing was renamed.`

أما `--list` فيطبع الأسماء فقط، اسمًا في كل سطر، والعدّادات في stderr:

```text
$ python3 arabic.py -l ~/Music
To convert: 2 · already Latin: 14 · other files: 1
01 الفاتحة.mp3
02 البَقَرَة.mp3
```

### هيكل المشروع

```text
arabic-to-English-letters/
├── arabic.py              # سكربت إعادة التسمية
├── tests/test_arabic.py   # اختبارات الوحدة
├── .github/workflows/     # فحص آلي على Python 3.10–3.14
├── LICENSE                # رخصة GNU GPL v3
└── README.md
```

### الاختبارات

```bash
python3 -m unittest discover -s tests -v
```

39 اختبارًا تغطي جدول الحروف، والتخطيط (بما فيه التعارض وملف السجل)، والتنفيذ، والتراجع (ملف مفقود، اسم محجوز، التشغيل رقم N، سجل تالف)، ووضع النص، ورفض التركيبات. ويشغّلها CI على Python 3.10 و3.12 و3.13 و3.14.

### الرخصة

المشروع منشور بموجب رخصة GNU العمومية العامة، الإصدار 3.0. راجع ملف [LICENSE](LICENSE).

### المؤلف

**فهد الغثبر** — حساب GitHub: [@fahad4x4](https://github.com/fahad4x4)

شكر خاص للمهندس فهد الدريبي ([@fduraibi](https://github.com/fduraibi))، ويمكن الاطلاع على النقاش الأصلي عبر <https://aosus.org/t/topic/188>.

</div>

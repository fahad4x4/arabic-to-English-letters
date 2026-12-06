# arabic-to-English-letters

**Rename Arabic-named files to Latin letters — with a preview and an undo.**
**إعادة تسمية الملفات ذات الأسماء العربية بحروف لاتينية — مع معاينة وتراجع.**

[English](#english) | [العربية](#arabic)

---

<a id="english"></a>

## English

Turns `01 الفاتحة.mp3` into `01 alfathh.mp3`. It also converts Arabic-Indic digits (`٢` → `2`), drops diacritics, never overwrites a file, and journals every run so you can put the names back.

Works on Linux, macOS and Windows · Python 3.10+ · standard library only · GPL-3.0.

### Download and run

```bash
git clone https://github.com/fahad4x4/arabic-to-English-letters.git
cd arabic-to-English-letters
python3 arabic.py --help        # nothing to install; it is one file
```

Or fetch only the script, since there is nothing else to install:

```bash
curl -fsSLO https://raw.githubusercontent.com/fahad4x4/arabic-to-English-letters/master/arabic.py
chmod +x arabic.py
./arabic.py ~/Music             # or: python3 arabic.py ~/Music
```

On Windows use `python arabic.py` instead of `python3`, and `%USERPROFILE%\Music` as the folder.

### Use it

```bash
python3 arabic.py             # numbered menu (on a terminal)
python3 arabic.py -l ~/Music  # what needs converting?
python3 arabic.py -n ~/Music  # preview: old -> new
python3 arabic.py  ~/Music    # do it
python3 arabic.py --undo      # put the names back
python3 arabic.py -t "محاضرة عن الصبر"   # transliterate a message
```

### Options

| Option | What it does |
| --- | --- |
| `FOLDER` | Folder to process (default: the current one) |
| `-l`, `--list` | List the files that need conversion |
| `-n`, `--dry-run` | Show `old -> new` for every file |
| `-t`, `--text TEXT` | Transliterate a message, not files (`-t -` reads stdin) |
| `--undo [RUN]` | Undo the last run, the N-th run (`--undo 2`) or a run id |
| `--history` | Show recorded runs and whether they were undone |
| `-i`, `--interactive` | Open the menu |
| `--no-menu` | Never open the menu |
| `--collapse-spaces` | With `--text`, squeeze repeated spaces |
| `-q`, `--quiet` | Hide summary lines |

`--list`, `--dry-run` and `--history` never change anything. `--dry-run` and a real run are produced by the same planner, so the preview is exact.

### The menu

Run it with no arguments on a terminal:

```text
1) list the files that need conversion      5) history
2) preview the renames                      6) convert a message
3) convert now                              7) change folder
4) undo the last run                        8) quit
```

Every entry calls the same code as the options above. Converting and undoing ask for confirmation. The menu only opens on a terminal, so pipes and cron jobs behave as before.

### Undo

Each real run appends `{run, ts, old, new}` to `.arabic-rename-journal.jsonl` inside the folder, so moving the folder keeps the undo.

```bash
python3 arabic.py --history   # what happened here?
python3 arabic.py --undo -n   # what would be restored?
python3 arabic.py --undo      # restore it
```

Undo restores a file only when the renamed file still exists and the original name is free; otherwise it skips it with a message. Nothing is overwritten and nothing is guessed. Delete the journal to make the folder forget.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done, or nothing to do |
| `1` | Bad folder, or nothing to undo |
| `2` | Finished, but a file was skipped |

### Tests

```bash
python3 -m unittest discover -s tests -v
```

58 tests, run by CI on Python 3.10, 3.12, 3.13 and 3.14.

### Credits

The first version of this script (2019) was written by **Fahad Alduraibi** ([@fduraibi](https://github.com/fduraibi)), with thanks to him for the original idea and code. It has been rewritten and extended here since.

### License

GPL-3.0. Copyright © 2026 Fahad ALGhathbar (فهد الغثبر) · [@fahad4x4](https://github.com/fahad4x4)

---

<a id="arabic"></a>

<div dir="rtl">

## العربية

يحوّل `01 الفاتحة.mp3` إلى `01 alfathh.mp3`، ويحوّل الأرقام الهندية (`٢` ← `2`)، ويحذف التشكيل، ولا يكتب فوق أي ملف، ويسجّل كل تشغيل لتستطيع إرجاع الأسماء.

يعمل على لينكس وماك وويندوز · Python 3.10+ · المكتبة القياسية فقط · GPL-3.0.

### التحميل والتشغيل

```bash
git clone https://github.com/fahad4x4/arabic-to-English-letters.git
cd arabic-to-English-letters
python3 arabic.py --help        # لا شيء يُثبَّت؛ الملف واحد
```

أو نزّل السكربت وحده، فلا يوجد غيره لتثبيته:

```bash
curl -fsSLO https://raw.githubusercontent.com/fahad4x4/arabic-to-English-letters/master/arabic.py
chmod +x arabic.py
./arabic.py ~/Music             # أو: python3 arabic.py ~/Music
```

وفي ويندوز استخدم `python arabic.py` بدل `python3`، والمجلد بصيغة `%USERPROFILE%\Music`.

### الاستخدام

```bash
python3 arabic.py             # قائمة مرقّمة (في الطرفية)
python3 arabic.py -l ~/Music  # وش يحتاج تحويل؟
python3 arabic.py -n ~/Music  # معاينة: القديم -> الجديد
python3 arabic.py  ~/Music    # نفّذ التحويل
python3 arabic.py --undo      # رجّع الأسماء
python3 arabic.py -t "محاضرة عن الصبر"   # حوّل رسالة
```

### الخيارات

| الخيار | وظيفته |
| --- | --- |
| `FOLDER` | المجلد المطلوب (الافتراضي: المجلد الحالي) |
| `-l`، `--list` | عرض الملفات التي تحتاج تحويلًا |
| `-n`، `--dry-run` | عرض `القديم -> الجديد` لكل ملف |
| `-t`، `--text TEXT` | تحويل رسالة بدل الملفات (`-t -` يقرأ من stdin) |
| `--undo [RUN]` | تراجع عن آخر تشغيل، أو التشغيل رقم N (`--undo 2`)، أو بمعرّفه |
| `--history` | عرض التشغيلات المسجّلة وهل تُرجع عنها |
| `-i`، `--interactive` | فتح القائمة |
| `--no-menu` | عدم فتح القائمة إطلاقًا |
| `--collapse-spaces` | مع `--text`، ضغط المسافات المتكررة |
| `-q`، `--quiet` | إخفاء أسطر الملخص |

`--list` و`--dry-run` و`--history` لا تغيّر شيئًا. والمعاينة والتشغيل الحقيقي من نفس المخطِّط، فالمعاينة مطابقة تمامًا.

### القائمة

شغّله بلا وسائط في الطرفية:

```text
1) عرض الملفات التي تحتاج تحويلًا          5) سجل التشغيلات
2) معاينة التحويل (القديم -> الجديد)        6) تحويل رسالة
3) تنفيذ التحويل                            7) تغيير المجلد
4) التراجع عن آخر تشغيل                     8) خروج
```

كل خيار يستدعي نفس الكود الذي يستدعيه الخيار المكافئ أعلاه. والتحويل والتراجع يسألان للتأكيد. والقائمة تفتح في الطرفية فقط، فالأنابيب وcron تعمل كما كانت.

### التراجع

كل تشغيل حقيقي يضيف `{run, ts, old, new}` إلى `.arabic-rename-journal.jsonl` داخل المجلد، فنقل المجلد يحفظ القدرة على التراجع.

```bash
python3 arabic.py --history   # وش صار هنا؟
python3 arabic.py --undo -n   # وش بيرجع؟
python3 arabic.py --undo      # رجّعه
```

التراجع يعيد الملف فقط إذا كان الاسم الجديد موجودًا والاسم الأصلي حرًّا؛ وإلا يتخطّاه برسالة. لا كتابة فوق شيء ولا تخمين. واحذف السجل إن أردت أن ينسى المجلد.

### رموز الخروج

| الرمز | المعنى |
| --- | --- |
| `0` | تمّ، أو لا يوجد ما يُحوَّل |
| `1` | مجلد غير صالح، أو لا يوجد ما يُتراجع عنه |
| `2` | انتهى مع تخطّي ملف |

### الاختبارات

```bash
python3 -m unittest discover -s tests -v
```

58 اختبارًا، يشغّلها CI على Python 3.10 و3.12 و3.13 و3.14.

### شكر وتقدير

النسخة الأولى من هذا السكربت (2019) كتبها **المهندس فهد الدريبي** ([@fduraibi](https://github.com/fduraibi))، وله الشكر على الفكرة والكود الأصلي. وقد أُعيدت كتابته وتطويره هنا منذ ذلك الحين.

### الرخصة

GPL-3.0. حقوق النشر © 2026 فهد الغثبر (Fahad ALGhathbar) · [@fahad4x4](https://github.com/fahad4x4)

</div>

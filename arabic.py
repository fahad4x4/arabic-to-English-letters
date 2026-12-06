#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
arabic-to-English-letters — rename files whose names are in Arabic letters.

تحويل أسماء الملفات العربية إلى أسماء بحروف إنجليزية.

The work is split in two steps: *planning* reads the folder and decides the new
names without touching anything, and *executing* applies that plan. --list and
--dry-run only ever run the planner, so what you see is exactly what a real run
would do.

Every real run appends what it did to a journal inside the folder, which is what
--undo reads to put the names back. --list, --dry-run and --history never touch
a file.

Based on the original arabic.py by Fahad Alduraibi (@fduraibi), 2019.
Rewritten and extended by Fahad ALGhathbar (فهد الغثبر) — GPL-3.0.
Repository: https://github.com/fahad4x4/arabic-to-English-letters
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

__version__ = "1.1.1"

# Files handled in this version. Anything else is listed and left alone.
TARGET_EXT = ".mp3"

# Journal of applied renames, kept inside the folder so it travels with it.
JOURNAL_NAME = ".arabic-rename-journal.jsonl"

# Arabic letter -> Latin letters.
ARABIC_TO_ENGLISH = {
    'ا': 'a', 'أ': 'a', 'إ': 'a', 'آ': 'a', 'ء': 'a', 'ئ': 'e', 'ؤ': 'o', 'ى': 'a',
    'ب': 'b', 'ت': 't', 'ث': 'th', 'ج': 'j',
    'ح': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'th',
    'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 'sh',
    'ص': 's', 'ض': 'd', 'ط': 't', 'ظ': 'z',
    'ع': 'aa', 'غ': 'gh', 'ف': 'f', 'ق': 'q',
    'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h', 'ة': 'h', 'و': 'w', 'ي': 'y',
    # Arabic-Indic digits
    '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4',
    '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9',
}

# Diacritics (harakat) and tatweel are dropped.
DIACRITICS = re.compile(r'[\u064B-\u0652\u0670\u0640]')


# --------------------------------------------------------------------------- #
# transliteration
# --------------------------------------------------------------------------- #
def replace_arabic_with_english(text: str) -> str:
    """Return ``text`` with every Arabic letter replaced by its Latin match."""
    text = DIACRITICS.sub('', text)
    return ''.join(ARABIC_TO_ENGLISH.get(ch, ch) for ch in text)


def convert_text(text: str, collapse_spaces: bool = False) -> str:
    """Transliterate a message, keeping line breaks, punctuation and Latin text."""
    converted = replace_arabic_with_english(text)
    if collapse_spaces:
        converted = re.sub(r'[ \t]{2,}', ' ', converted)
    return converted


def needs_conversion(stem: str) -> bool:
    """True when the name would actually change."""
    converted = replace_arabic_with_english(stem).strip()
    return bool(converted) and converted != stem


# --------------------------------------------------------------------------- #
# planning
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Rename:
    """One planned rename, kept as names (not paths) so it is easy to print."""

    old: str
    new: str
    collided: bool = False


@dataclass
class Plan:
    """Everything the planner found, with no side effect at all."""

    directory: Path
    renames: list[Rename] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)   # already Latin
    others: list[str] = field(default_factory=list)      # not a target extension

    @property
    def empty(self) -> bool:
        return not self.renames


def _unique_name(candidate: str, taken: set[str]) -> str:
    """Add ``_2``, ``_3``… until the name is free, so nothing is overwritten."""
    if candidate not in taken:
        return candidate
    stem, ext = os.path.splitext(candidate)
    n = 2
    while f"{stem}_{n}{ext}" in taken:
        n += 1
    return f"{stem}_{n}{ext}"


def plan(directory: Path) -> Plan:
    """Read ``directory`` and decide every rename without changing anything."""
    result = Plan(directory=directory)
    files = sorted(p for p in directory.iterdir() if p.is_file())
    taken = {p.name for p in files}

    for path in files:
        if path.name == JOURNAL_NAME:
            continue                      # our own bookkeeping, never a target
        stem, ext = os.path.splitext(path.name)
        if ext.lower() != TARGET_EXT:
            result.others.append(path.name)
            continue
        if not needs_conversion(stem):
            result.unchanged.append(path.name)
            continue

        new_stem = replace_arabic_with_english(stem).strip()
        wanted = new_stem + ext.lower()

        # The file's own name is freed by the rename, so it must not count as taken.
        taken.discard(path.name)
        new_name = _unique_name(wanted, taken)
        taken.add(new_name)

        result.renames.append(Rename(old=path.name, new=new_name, collided=new_name != wanted))

    return result


# --------------------------------------------------------------------------- #
# rendering
# --------------------------------------------------------------------------- #
def render_list(plan_result: Plan) -> None:
    """Print only the names that need conversion, one per line, to stdout."""
    for rename in plan_result.renames:
        print(rename.old)


def _mapping_width(plan_result: Plan) -> int:
    return max((len(r.old) for r in plan_result.renames), default=0)


def format_mapping(rename: Rename, width: int) -> str:
    """One line of the preview; the real run prints the same text."""
    note = "   (name already taken, suffix added)" if rename.collided else ""
    return f"{rename.old.ljust(width)}  ->  {rename.new}{note}"


def render_dry_run(plan_result: Plan) -> None:
    """Print the planned mapping to stdout."""
    width = _mapping_width(plan_result)
    for rename in plan_result.renames:
        print(format_mapping(rename, width))


def report_summary(plan_result: Plan, quiet: bool) -> None:
    """Counters go to stderr so stdout stays pipe-friendly."""
    sys.stdout.flush()          # keep stdout lines above the stderr counters
    if quiet:
        return
    total = len(plan_result.renames)
    print(
        f"To convert: {total} · already Latin: {len(plan_result.unchanged)}"
        f" · other files: {len(plan_result.others)}",
        file=sys.stderr,
    )


# --------------------------------------------------------------------------- #
# executing
# --------------------------------------------------------------------------- #
def execute(plan_result: Plan, quiet: bool, run_id: str) -> int:
    """Apply the plan and journal it. Returns the number of files not renamed."""
    failures = 0
    applied: list[Rename] = []
    width = _mapping_width(plan_result)
    for rename in plan_result.renames:
        source = plan_result.directory / rename.old
        target = plan_result.directory / rename.new
        # Re-check right before touching the filesystem: never overwrite.
        if target.exists():
            print(f"skip: {rename.old} (target appeared meanwhile: {rename.new})", file=sys.stderr)
            failures += 1
            continue
        try:
            source.rename(target)
        except OSError as error:
            print(f"failed: {rename.old}: {error.strerror or error}", file=sys.stderr)
            failures += 1
            continue
        print(format_mapping(rename, width))
        applied.append(rename)

    if applied:
        append_journal(plan_result.directory, run_id, applied)
    return failures


# --------------------------------------------------------------------------- #
# journal: what was done, so it can be undone
# --------------------------------------------------------------------------- #
def journal_path(directory: Path) -> Path:
    return directory / JOURNAL_NAME


def new_run_id() -> str:
    return datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(2)


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def read_journal(directory: Path) -> list[dict]:
    """Read the journal; unreadable lines are skipped, never fatal."""
    path = journal_path(directory)
    if not path.exists():
        return []
    entries: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                print(f"warning: journal line {number} is damaged, ignoring it", file=sys.stderr)
                continue
            if {"run", "old", "new"} <= entry.keys():
                entries.append(entry)
            else:
                print(f"warning: journal line {number} is incomplete, ignoring it", file=sys.stderr)
    return entries


def write_journal(directory: Path, entries: list[dict]) -> None:
    """Rewrite the journal atomically: a crash must not truncate it."""
    path = journal_path(directory)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def append_journal(directory: Path, run_id: str, applied: list[Rename]) -> None:
    stamp = now()
    with journal_path(directory).open("a", encoding="utf-8") as handle:
        for rename in applied:
            handle.write(json.dumps(
                {"run": run_id, "ts": stamp, "old": rename.old, "new": rename.new,
                 "undone": False, "undone_ts": None},
                ensure_ascii=False) + "\n")


def group_runs(entries: list[dict]) -> list[tuple[str, list[dict]]]:
    """Runs in the order they happened, each with its own entries."""
    order: list[str] = []
    grouped: dict[str, list[dict]] = {}
    for entry in entries:
        run = entry["run"]
        if run not in grouped:
            grouped[run] = []
            order.append(run)
        grouped[run].append(entry)
    return [(run, grouped[run]) for run in order]


def pick_run(entries: list[dict], selector: str) -> str | None:
    """Resolve --undo's argument: empty = newest active run, N = N-th, else id."""
    runs = group_runs(entries)
    if not runs:
        return None
    if selector == "":
        for run, run_entries in reversed(runs):
            if any(not entry.get("undone") for entry in run_entries):
                return run
        return runs[-1][0]
    if selector.isdigit():
        index = int(selector)
        if 1 <= index <= len(runs):
            return runs[-index][0]
        return None
    if any(run == selector for run, _ in runs):
        return selector
    return None


def render_history(directory: Path, entries: list[dict]) -> None:
    runs = group_runs(entries)
    if not runs:
        print(f"no journal in {directory} — nothing has been renamed here yet", file=sys.stderr)
        return
    print(f"journal: {journal_path(directory)}", file=sys.stderr)
    for position, (run, run_entries) in enumerate(reversed(runs), start=1):
        pending = [e for e in run_entries if not e.get("undone")]
        status = "active" if pending else "undone"
        stamp = run_entries[0].get("ts", "?")
        print(f"{position:>2}. {run}  {stamp}  {len(run_entries)} file(s)  [{status}]")
        for entry in run_entries:
            mark = "  (undone)" if entry.get("undone") else ""
            print(f"      {entry['old']}  ->  {entry['new']}{mark}")


def undo(directory: Path, selector: str, dry_run: bool, quiet: bool) -> int:
    """Put the names of one run back. Returns the process exit code."""
    entries = read_journal(directory)
    if not entries:
        print(f"error: no journal in {directory}, nothing to undo", file=sys.stderr)
        return 1

    run = pick_run(entries, selector)
    if run is None:
        print(f"error: no such run: {selector or '(none)'} (see --history)", file=sys.stderr)
        return 1

    selected = [entry for entry in entries if entry["run"] == run]
    if all(entry.get("undone") for entry in selected):
        print(f"error: run {run} is already undone", file=sys.stderr)
        return 1

    restored = 0
    skipped = 0
    # Undo in reverse so a chain of renames unwinds in the right order.
    for entry in reversed(selected):
        if entry.get("undone"):
            continue
        current = directory / entry["new"]
        original = directory / entry["old"]
        if not current.exists():
            print(f"skip: {entry['new']} is gone (moved or deleted by hand)", file=sys.stderr)
            skipped += 1
            continue
        if original.exists():
            print(f"skip: cannot restore {entry['old']} — a file with that name exists", file=sys.stderr)
            skipped += 1
            continue
        if dry_run:
            print(f"would restore: {entry['new']}  ->  {entry['old']}")
            restored += 1
            continue
        try:
            current.rename(original)
        except OSError as error:
            print(f"failed: {entry['new']}: {error.strerror or error}", file=sys.stderr)
            skipped += 1
            continue
        entry["undone"] = True
        entry["undone_ts"] = now()
        print(f"{entry['new']}  ->  {entry['old']}")
        restored += 1

    if not dry_run and restored:
        write_journal(directory, entries)

    sys.stdout.flush()
    if not quiet:
        if dry_run:
            print(f"Dry run: nothing was restored. ({restored} file(s) would be)", file=sys.stderr)
        else:
            print(f"Restored {restored} file(s) from run {run}.", file=sys.stderr)
    if skipped:
        print(f"Finished with {skipped} skipped file(s).", file=sys.stderr)
        return 2
    return 0


# --------------------------------------------------------------------------- #
# interactive menu
# --------------------------------------------------------------------------- #
MENU_ITEMS = [
    ("1", "عرض الملفات التي تحتاج تحويلًا"),
    ("2", "معاينة التحويل (القديم -> الجديد)"),
    ("3", "تنفيذ التحويل"),
    ("4", "التراجع عن آخر تشغيل"),
    ("5", "سجل التشغيلات"),
    ("6", "تحويل رسالة"),
    ("7", "تغيير المجلد"),
    ("8", "خروج"),
]


def ask(prompt: str) -> str:
    """Read one line from the user. Separate so tests can replace it."""
    return input(prompt)


def confirm(question: str) -> bool:
    answer = ask(f"{question} [y/N] ").strip().lower()
    return answer in {"y", "yes", "نعم", "ن"}


def menu_header(directory: Path) -> None:
    pending = len(plan(directory).renames) if directory.is_dir() else 0
    print(f"\narabic.py {__version__} — المجلد: {directory}  ({pending} ملف يحتاج تحويلًا)")
    for key, label in MENU_ITEMS:
        print(f"  {key}) {label}")
    print("  (Enter = إعادة العرض، q = خروج)")


def menu_list(directory: Path) -> None:
    pending = plan(directory)
    render_list(pending)
    report_summary(pending, quiet=False)


def menu_preview(directory: Path) -> None:
    pending = plan(directory)
    if pending.empty:
        print("لا يوجد ما يُحوَّل هنا.")
        return
    render_dry_run(pending)
    report_summary(pending, quiet=False)


def menu_convert(directory: Path) -> None:
    pending = plan(directory)
    if pending.empty:
        print("لا يوجد ما يُحوَّل هنا.")
        return
    if not confirm(f"تحويل {len(pending.renames)} ملفًا في {directory}؟"):
        print("أُلغي.")
        return
    failures = execute(pending, quiet=False, run_id=new_run_id())
    if failures:
        print(f"انتهى مع {failures} ملفًا متخطّى أو فاشل.", file=sys.stderr)


def menu_undo(directory: Path) -> None:
    if not read_journal(directory):
        print("لا يوجد سجل تراجع في هذا المجلد.")
        return
    if not confirm("إرجاع أسماء آخر تشغيل؟"):
        print("أُلغي.")
        return
    undo(directory, "", dry_run=False, quiet=False)


def menu_text() -> None:
    message = ask("الرسالة: ").strip()
    if not message:
        print("لا يوجد نص للتحويل.")
        return
    print(convert_text(message))


def menu_folder(directory: Path) -> Path:
    raw = ask("مسار المجلد (Enter للإلغاء): ").strip()
    if not raw:
        return directory
    candidate = Path(raw).expanduser()
    if not candidate.is_dir():
        print(f"خطأ: ليس مجلدًا: {candidate}", file=sys.stderr)
        return directory
    return candidate


def menu(directory: Path) -> int:
    """Numbered menu that dispatches to the same functions the CLI uses."""
    try:
        while True:
            menu_header(directory)
            choice = ask("اختر رقمًا: ").strip().lower()

            if choice in {"8", "q", "quit"}:
                return 0
            if choice == "":
                continue
            if choice == "1":
                menu_list(directory)
            elif choice == "2":
                menu_preview(directory)
            elif choice == "3":
                menu_convert(directory)
            elif choice == "4":
                menu_undo(directory)
            elif choice == "5":
                render_history(directory, read_journal(directory))
            elif choice == "6":
                menu_text()
            elif choice == "7":
                directory = menu_folder(directory)
            else:
                print(f"اختيار غير معروف: {choice}", file=sys.stderr)
    except EOFError:
        print()
        return 0
    except KeyboardInterrupt:
        print()
        return 130


# --------------------------------------------------------------------------- #
# command line
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arabic.py",
        description="Rename Arabic-named files to Latin letters, without overwriting anything.",
        epilog="Script by Fahad ALGhathbar (فهد الغثبر) — MIT Licence",
    )
    parser.add_argument(
        "directory", nargs="?",
        default=None,
        help="folder to process (default: the current folder)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "-l", "--list", action="store_true",
        help="list the files that need conversion; change nothing",
    )
    mode.add_argument(
        "-n", "--dry-run", action="store_true",
        help="show old -> new (or, with --undo, what would be restored); change nothing",
    )
    mode.add_argument(
        "--history", action="store_true",
        help="show the runs recorded in this folder's journal",
    )
    mode.add_argument(
        "-t", "--text", metavar="TEXT",
        help="transliterate a message instead of files; use - to read stdin",
    )
    parser.add_argument(
        "--collapse-spaces", action="store_true",
        help="with --text, turn runs of spaces into a single space",
    )
    parser.add_argument(
        "--undo", nargs="?", const="", default=None, metavar="RUN",
        help="restore the names of the last run, the N-th run, or the given run id",
    )
    parser.add_argument(
        "-i", "--interactive", action="store_true",
        help="open the numbered menu (also the default when run with no arguments on a terminal)",
    )
    parser.add_argument(
        "--no-menu", action="store_true",
        help="never open the menu, even on a terminal with no arguments",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="no summary lines")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def run_text(args: argparse.Namespace) -> int:
    """--text mode: transliterate a message. Data on stdout, errors on stderr."""
    if args.text == "-":
        if sys.stdin.isatty():
            print("error: --text - reads from stdin, but nothing is piped in", file=sys.stderr)
            return 1
        text = sys.stdin.read()
    else:
        text = args.text

    if not text.strip():
        print("error: nothing to convert", file=sys.stderr)
        return 1

    # One trailing newline on output, however the message arrived; explicit
    # line breaks inside the message are kept.
    converted = convert_text(text.rstrip("\n"), collapse_spaces=args.collapse_spaces)
    print(converted)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    directory = Path(args.directory or ".").expanduser()
    if not directory.exists():
        print(f"error: no such folder: {directory}", file=sys.stderr)
        return 1
    if not directory.is_dir():
        print(f"error: not a folder: {directory}", file=sys.stderr)
        return 1

    if args.undo is not None and args.list:
        print("error: --undo cannot be combined with --list", file=sys.stderr)
        return 1

    if args.text is not None:
        if args.undo is not None:
            print("error: --undo cannot be combined with --text", file=sys.stderr)
            return 1
        if args.directory is not None:
            print("error: --text takes no folder argument", file=sys.stderr)
            return 1
        return run_text(args)

    if args.collapse_spaces:
        print("error: --collapse-spaces is only used with --text", file=sys.stderr)
        return 1

    bare_invocation = (
        args.directory is None
        and not args.list and not args.dry_run and not args.history
        and args.text is None and args.undo is None
    )
    if args.interactive and not bare_invocation:
        print("error: --interactive takes no other mode or folder", file=sys.stderr)
        return 1
    if args.interactive or (bare_invocation and not args.no_menu and sys.stdin.isatty()):
        return menu(Path(".").resolve())

    if args.history:
        render_history(directory, read_journal(directory))
        return 0

    if args.undo is not None:
        return undo(directory, args.undo, dry_run=args.dry_run, quiet=args.quiet)

    plan_result = plan(directory)

    if args.list:
        render_list(plan_result)
        report_summary(plan_result, args.quiet)
        return 0

    if args.dry_run:
        render_dry_run(plan_result)
        report_summary(plan_result, args.quiet)
        if not args.quiet:
            print("Dry run: nothing was renamed.", file=sys.stderr)
        return 0

    if plan_result.empty and not args.quiet:
        print(f"Nothing to rename in {directory}.", file=sys.stderr)
        return 0

    failures = execute(plan_result, args.quiet, new_run_id())
    report_summary(plan_result, args.quiet)
    if failures:
        print(
            f"Finished with {failures} skipped/failed file(s); "
            f"{len(plan_result.renames) - failures} renamed.",
            file=sys.stderr,
        )
        return 2
    if not args.quiet:
        print(f"Conversion completed successfully! ({len(plan_result.renames)} files renamed)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

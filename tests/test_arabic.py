#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for arabic.py — run with: python3 -m unittest discover -s tests -v"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import arabic  # noqa: E402  (import after sys.path tweak)


def make_folder(files: dict[str, str] | None = None) -> Path:
    """Temporary folder; the caller is responsible for cleaning it up via addCleanup."""
    directory = Path(tempfile.mkdtemp(prefix="atel-test-"))
    for name in (files or {}):
        (directory / name).write_text("x", encoding="utf-8")
    return directory


class FolderTestCase(unittest.TestCase):
    """Creates a fresh folder per test and removes it afterwards."""

    def folder(self, *names: str) -> Path:
        directory = make_folder({name: "" for name in names})
        self.addCleanup(lambda: __import__("shutil").rmtree(directory, ignore_errors=True))
        return directory


class TransliterationTests(unittest.TestCase):
    def test_letters(self):
        self.assertEqual(arabic.replace_arabic_with_english("ش"), "sh")
        self.assertEqual(arabic.replace_arabic_with_english("خ"), "kh")
        self.assertEqual(arabic.replace_arabic_with_english("ع"), "aa")

    def test_diacritics_and_tatweel_are_removed(self):
        self.assertEqual(arabic.replace_arabic_with_english("مُحَمَّد"), "mhmd")
        self.assertEqual(arabic.replace_arabic_with_english("مـــح"), "mh")

    def test_arabic_indic_digits(self):
        self.assertEqual(arabic.replace_arabic_with_english("١٢٣"), "123")

    def test_latin_text_is_untouched(self):
        self.assertEqual(arabic.replace_arabic_with_english("track 01 (mix)"), "track 01 (mix)")

    def test_empty_string(self):
        self.assertEqual(arabic.replace_arabic_with_english(""), "")


class NeedsConversionTests(unittest.TestCase):
    def test_arabic_name_needs_conversion(self):
        self.assertTrue(arabic.needs_conversion("أغنية"))

    def test_latin_name_does_not(self):
        self.assertFalse(arabic.needs_conversion("song"))

    def test_name_that_would_become_empty_does_not(self):
        self.assertFalse(arabic.needs_conversion("ـــ"))


class PlanTests(FolderTestCase):
    def test_arabic_file_is_planned(self):
        folder = self.folder("أغنية.mp3")
        result = arabic.plan(folder)
        self.assertEqual([(r.old, r.new) for r in result.renames], [("أغنية.mp3", "aghnyh.mp3")])
        self.assertFalse(result.renames[0].collided)

    def test_latin_and_other_files_are_separated(self):
        folder = self.folder("song.mp3", "notes.txt")
        result = arabic.plan(folder)
        self.assertEqual(result.renames, [])
        self.assertEqual(result.unchanged, ["song.mp3"])
        self.assertEqual(result.others, ["notes.txt"])

    def test_uppercase_extension_becomes_lowercase(self):
        folder = self.folder("أغنية.MP3")
        result = arabic.plan(folder)
        self.assertEqual(result.renames[0].new, "aghnyh.mp3")

    def test_collision_gets_a_suffix(self):
        folder = self.folder("قصيدة.mp3", "قصيده.mp3")
        result = arabic.plan(folder)
        targets = sorted(r.new for r in result.renames)
        self.assertEqual(targets, ["qsydh.mp3", "qsydh_2.mp3"])
        self.assertTrue(any(r.collided for r in result.renames))

    def test_existing_file_is_never_a_target(self):
        folder = self.folder("أغنية.mp3", "aghnyh.mp3")
        result = arabic.plan(folder)
        self.assertEqual(result.renames[0].new, "aghnyh_2.mp3")

    def test_journal_is_not_a_target(self):
        folder = self.folder("أغنية.mp3")
        (folder / arabic.JOURNAL_NAME).write_text("", encoding="utf-8")
        result = arabic.plan(folder)
        self.assertEqual(result.others, [])
        self.assertEqual(len(result.renames), 1)


class ExecuteTests(FolderTestCase):
    def test_renames_files_and_writes_journal(self):
        folder = self.folder("أغنية.mp3")
        result = arabic.plan(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(arabic.execute(result, quiet=True, run_id="run-1"), 0)
        self.assertTrue((folder / "aghnyh.mp3").exists())
        self.assertFalse((folder / "أغنية.mp3").exists())

        entries = arabic.read_journal(folder)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["run"], "run-1")
        self.assertEqual(entries[0]["old"], "أغنية.mp3")
        self.assertFalse(entries[0]["undone"])

    def test_dry_run_never_touches_anything(self):
        folder = self.folder("أغنية.mp3")
        result = arabic.plan(folder)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            arabic.render_dry_run(result)
        self.assertTrue((folder / "أغنية.mp3").exists())
        self.assertFalse((folder / arabic.JOURNAL_NAME).exists())
        self.assertIn("aghnyh.mp3", out.getvalue())

    def test_preview_matches_the_real_run(self):
        folder = self.folder("أغنية.mp3", "قصيدة.mp3", "قصيده.mp3")
        preview = io.StringIO()
        with contextlib.redirect_stdout(preview):
            arabic.render_dry_run(arabic.plan(folder))
        applied = io.StringIO()
        with contextlib.redirect_stdout(applied):
            arabic.execute(arabic.plan(folder), quiet=True, run_id="run-1")
        self.assertEqual(preview.getvalue(), applied.getvalue())


class UndoTests(FolderTestCase):
    def _run(self, folder: Path, run_id: str = "run-1") -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            arabic.execute(arabic.plan(folder), quiet=True, run_id=run_id)

    def test_undo_restores_every_name(self):
        folder = self.folder("أغنية.mp3", "قصيدة.mp3")
        self._run(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            code = arabic.undo(folder, "", dry_run=False, quiet=True)
        self.assertEqual(code, 0)
        self.assertTrue((folder / "أغنية.mp3").exists())
        self.assertTrue((folder / "قصيدة.mp3").exists())
        self.assertFalse((folder / "aghnyh.mp3").exists())
        self.assertTrue(all(e["undone"] for e in arabic.read_journal(folder)))

    def test_second_undo_is_refused(self):
        folder = self.folder("أغنية.mp3")
        self._run(folder)
        arabic.undo(folder, "", dry_run=False, quiet=True)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.undo(folder, "", dry_run=False, quiet=True), 1)

    def test_undo_dry_run_changes_nothing(self):
        folder = self.folder("أغنية.mp3")
        self._run(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            code = arabic.undo(folder, "", dry_run=True, quiet=True)
        self.assertEqual(code, 0)
        self.assertTrue((folder / "aghnyh.mp3").exists())
        self.assertFalse((folder / "أغنية.mp3").exists())

    def test_missing_renamed_file_is_skipped(self):
        folder = self.folder("أغنية.mp3")
        self._run(folder)
        (folder / "aghnyh.mp3").unlink()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = arabic.undo(folder, "", dry_run=False, quiet=True)
        self.assertEqual(code, 2)

    def test_occupied_original_name_is_skipped(self):
        folder = self.folder("أغنية.mp3")
        self._run(folder)
        (folder / "أغنية.mp3").write_text("new file", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = arabic.undo(folder, "", dry_run=False, quiet=True)
        self.assertEqual(code, 2)
        self.assertTrue((folder / "aghnyh.mp3").exists())
        self.assertEqual((folder / "أغنية.mp3").read_text(encoding="utf-8"), "new file")

    def test_no_journal(self):
        folder = self.folder("أغنية.mp3")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.undo(folder, "", dry_run=False, quiet=True), 1)

    def test_nth_run_selector(self):
        folder = self.folder("أغنية.mp3")
        self._run(folder, "run-1")
        (folder / "محاضرة.mp3").write_text("x", encoding="utf-8")
        self._run(folder, "run-2")

        # newest first: 1 = run-2, 2 = run-1
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.undo(folder, "1", dry_run=False, quiet=True), 0)
        self.assertTrue((folder / "محاضرة.mp3").exists())

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.undo(folder, "2", dry_run=False, quiet=True), 0)
        self.assertTrue((folder / "أغنية.mp3").exists())

    def test_damaged_journal_line_is_ignored(self):
        folder = self.folder("أغنية.mp3")
        self._run(folder)
        with (folder / arabic.JOURNAL_NAME).open("a", encoding="utf-8") as handle:
            handle.write("{not json\n")
        with contextlib.redirect_stderr(io.StringIO()):
            entries = arabic.read_journal(folder)
        self.assertEqual(len(entries), 1)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.undo(folder, "", dry_run=False, quiet=True), 0)
        # the damaged line is dropped when the journal is rewritten
        for line in (folder / arabic.JOURNAL_NAME).read_text(encoding="utf-8").splitlines():
            json.loads(line)


class TextModeTests(unittest.TestCase):
    def test_message(self):
        self.assertEqual(arabic.convert_text("محاضرة عن الصبر"), "mhadrh aan alsbr")

    def test_punctuation_and_digits_survive(self):
        self.assertEqual(arabic.convert_text("الجزء ٢: مقدمة!"), "aljza 2: mqdmh!")

    def test_collapse_spaces(self):
        self.assertEqual(arabic.convert_text("أغنية    جديدة", collapse_spaces=True), "aghnyh jdydh")
        self.assertEqual(arabic.convert_text("أغنية    جديدة"), "aghnyh    jdydh")

    def test_cli_text(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(arabic.main(["-t", "محاضرة عن الصبر"]), 0)
        self.assertEqual(out.getvalue().strip(), "mhadrh aan alsbr")

    def test_cli_empty_text_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["-t", ""]), 1)

    def test_cli_text_with_folder_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["-t", "أغنية", "."]), 1)

    def test_cli_collapse_without_text_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["--collapse-spaces"]), 1)

    def test_cli_text_with_undo_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["-t", "أغنية", "--undo"]), 1)


class CommandLineTests(FolderTestCase):
    def test_list_prints_only_names(self):
        folder = self.folder("أغنية.mp3", "song.mp3")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["-l", str(folder)]), 0)
        self.assertEqual(out.getvalue().split(), ["أغنية.mp3"])

    def test_list_never_changes_anything(self):
        folder = self.folder("أغنية.mp3")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            arabic.main(["-l", str(folder)])
        self.assertTrue((folder / "أغنية.mp3").exists())

    def test_real_run_then_history(self):
        folder = self.folder("أغنية.mp3")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main([str(folder)]), 0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["--history", str(folder)]), 0)
        self.assertIn("[active]", out.getvalue())

    def test_bad_folder_exits_one(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["/definitely/not/here"]), 1)

    def test_path_that_is_a_file_exits_one(self):
        folder = self.folder("أغنية.mp3")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main([str(folder / "أغنية.mp3")]), 1)

    def test_empty_folder_succeeds_quietly(self):
        folder = self.folder()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main([str(folder)]), 0)


class MenuTests(FolderTestCase):
    """The menu is driven by scripted answers, so no terminal is needed."""

    def drive(self, folder: Path, answers: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(arabic, "ask", side_effect=answers), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = arabic.menu(folder)
        return code, out.getvalue(), err.getvalue()

    def test_quit_with_8(self):
        self.assertEqual(self.drive(self.folder(), ["8"])[0], 0)

    def test_quit_with_q(self):
        self.assertEqual(self.drive(self.folder(), ["q"])[0], 0)

    def test_menu_shows_the_numbered_choices(self):
        _, out, _ = self.drive(self.folder("أغنية.mp3"), ["8"])
        for number in "12345678":
            self.assertIn(f"{number})", out)
        self.assertIn("1 ملف يحتاج تحويلًا", out)

    def test_list_choice(self):
        _, out, _ = self.drive(self.folder("أغنية.mp3"), ["1", "8"])
        self.assertIn("أغنية.mp3", out)
        self.assertNotIn("aghnyh.mp3", out)

    def test_preview_choice(self):
        _, out, _ = self.drive(self.folder("أغنية.mp3"), ["2", "8"])
        self.assertIn("aghnyh.mp3", out)

    def test_convert_needs_confirmation(self):
        folder = self.folder("أغنية.mp3")
        _, out, _ = self.drive(folder, ["3", "n", "8"])
        self.assertIn("أُلغي", out)
        self.assertTrue((folder / "أغنية.mp3").exists())

    def test_convert_with_yes(self):
        folder = self.folder("أغنية.mp3")
        self.drive(folder, ["3", "y", "8"])
        self.assertTrue((folder / "aghnyh.mp3").exists())
        self.assertEqual(len(arabic.read_journal(folder)), 1)

    def test_undo_choice_restores_names(self):
        folder = self.folder("أغنية.mp3")
        self.drive(folder, ["3", "y", "4", "y", "8"])
        self.assertTrue((folder / "أغنية.mp3").exists())

    def test_history_choice(self):
        folder = self.folder("أغنية.mp3")
        _, out, _ = self.drive(folder, ["3", "y", "5", "8"])
        self.assertIn("[active]", out)

    def test_text_choice(self):
        _, out, _ = self.drive(self.folder(), ["6", "محاضرة عن الصبر", "8"])
        self.assertIn("mhadrh aan alsbr", out)

    def test_change_folder_choice(self):
        other = self.folder("قصيدة.mp3")
        _, out, _ = self.drive(self.folder("أغنية.mp3"), ["7", str(other), "1", "8"])
        self.assertIn("قصيدة.mp3", out)
        self.assertNotIn("أغنية.mp3", out)

    def test_unknown_choice_is_reported(self):
        code, _, err = self.drive(self.folder(), ["x", "8"])
        self.assertEqual(code, 0)
        self.assertIn("اختيار غير معروف", err)

    def test_empty_answer_redraws(self):
        code, out, _ = self.drive(self.folder(), ["", "8"])
        self.assertEqual(code, 0)
        # the menu is drawn once per loop, so an empty answer draws it again
        self.assertEqual(out.count("1) عرض الملفات"), 2)

    def test_eof_exits_cleanly(self):
        with mock.patch.object(arabic, "ask", side_effect=EOFError), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(arabic.menu(self.folder()), 0)

    def test_ctrl_c_exits_with_130(self):
        with mock.patch.object(arabic, "ask", side_effect=KeyboardInterrupt), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(arabic.menu(self.folder()), 130)

    # ---- when does the menu open at all? ----
    def enter_folder(self, folder: Path) -> None:
        previous = os.getcwd()
        os.chdir(folder)
        self.addCleanup(os.chdir, previous)

    def test_no_menu_without_a_terminal(self):
        folder = self.folder("أغنية.mp3")
        self.enter_folder(folder)
        with mock.patch("sys.stdin.isatty", return_value=False), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main([]), 0)
        self.assertTrue((folder / "aghnyh.mp3").exists())

    def test_menu_opens_on_a_terminal_with_no_arguments(self):
        folder = self.folder("أغنية.mp3")
        self.enter_folder(folder)
        with mock.patch("sys.stdin.isatty", return_value=True), \
                mock.patch.object(arabic, "menu", return_value=0) as opener, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(arabic.main([]), 0)
        opener.assert_called_once()
        self.assertTrue((folder / "أغنية.mp3").exists())

    def test_no_menu_flag_wins(self):
        folder = self.folder("أغنية.mp3")
        self.enter_folder(folder)
        with mock.patch("sys.stdin.isatty", return_value=True), \
                mock.patch.object(arabic, "menu") as opener, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["--no-menu"]), 0)
        opener.assert_not_called()
        self.assertTrue((folder / "aghnyh.mp3").exists())

    def test_interactive_with_a_folder_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(arabic.main(["-i", "."]), 1)


if __name__ == "__main__":
    unittest.main()

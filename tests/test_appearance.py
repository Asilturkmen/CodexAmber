import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import appearance as a
from settings import Editor


class AppearanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "settings.json"

    def test_shared_vectors(self):
        cases = Path(__file__).with_name("fixtures") / "appearance.json"
        for item in json.loads(cases.read_text("utf8")):
            with self.subTest(item["name"]):
                if item["width"] is None:
                    with self.assertRaises(ValueError):
                        a.decode(item["raw"].encode())
                else:
                    style = a.decode(item["raw"].encode())
                    self.assertEqual(a.marker_width(style.marker), item["width"])
                    if item["name"] in a.PALETTES:
                        self.assertEqual(style, a.PALETTES[item["name"]])

    def test_defaults_custom_and_contrast(self):
        old = a.load(self.file)
        self.assertEqual(old.style, a.PALETTES["Amber"])
        self.assertFalse(self.file.exists())
        self.assertEqual(a.color("12aBef"), "#12ABEF")
        for value in ("#ff", "##123456", "1234567", "abcdef\n", "ffffff\x1b"):
            with self.assertRaises(ValueError):
                a.color(value)
        self.assertTrue(a.low_contrast(a.Style(foreground="#302519")))
        self.assertFalse(a.low_contrast(a.Style(background=None)))
        self.assertEqual(a.name(a.Style(italic=True)), "Custom")
        self.assertEqual(len(a.PALETTES), 5)

    def test_invalid_files_are_preserved(self):
        for data in (b'{', b'\xff', b' ' * 4097, b'{"schema_version":2}'):
            self.file.write_bytes(data)
            old = a.load(self.file)
            self.assertTrue(old.error)
            self.assertEqual(old.style, a.Style())
            with self.assertRaises(ValueError):
                a.save(self.file, old, a.PALETTES["Matrix"])
            self.assertEqual(self.file.read_bytes(), data)

    def test_atomic_save_conflict_and_failure(self):
        first = a.load(self.file)
        a.save(self.file, first, a.PALETTES["Ocean"])
        self.assertEqual(a.load(self.file).style, a.PALETTES["Ocean"])
        with self.assertRaises(a.Conflict):
            a.save(self.file, first, a.Style())
        original = self.file.read_bytes()
        with patch.object(a.os, "replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                a.save(self.file, a.load(self.file), a.Style())
        self.assertEqual(self.file.read_bytes(), original)
        self.assertEqual(list(self.file.parent.iterdir()), [self.file])

    def test_menu_preview_escape_reset_and_cancel(self):
        ui = Editor(self.file)
        ui.key("RIGHT")
        self.assertIn("Ocean", "".join(ui.lines()))
        self.assertIn("38;2;120;217;255", "".join(ui.lines()))
        ui.key("DOWN")
        ui.key("ENTER")
        for ch in "abcdef":
            ui.key(ch)
        self.assertIn("38;2;171;205;239", "".join(ui.lines()))
        ui.key("ESC")
        self.assertEqual(ui.draft, a.PALETTES["Ocean"])
        ui.key("ESC")
        self.assertTrue(ui.confirm)
        ui.key("n")
        ui.row = 7
        ui.key("ENTER")
        self.assertEqual(ui.draft, a.Style())
        ui.key("CTRL_C")
        self.assertFalse(self.file.exists())
        self.assertTrue(all(len(s) < 24 for s in ui.lines(24, 12, False)))

    def test_menu_concurrent_edit_and_write_error(self):
        first, second = Editor(self.file), Editor(self.file)
        first.key("RIGHT")
        first.row = second.row = 6
        first.key("ENTER")
        self.assertIn("Saved", first.done)
        second.key("ENTER")
        self.assertIn("Reload", second.message)
        second.key("r")
        self.assertEqual(second.draft, first.draft)
        with patch.object(a, "save", side_effect=PermissionError):
            second.key("ENTER")
        self.assertFalse(second.done)
        self.assertIn("Cannot write", second.message)
        second.row = 8
        second.key("ENTER")
        self.assertIn("Cancelled", second.done)

    def test_read_only_file_and_aborted_edit(self):
        a.save(self.file, a.load(self.file), a.Style())
        saved = self.file.read_bytes()
        ui = Editor(self.file)
        ui.key("RIGHT")
        ui.row = 6
        self.file.chmod(stat.S_IREAD)
        try:
            ui.key("ENTER")
            self.assertFalse(ui.done)
            self.assertEqual(self.file.read_bytes(), saved)
        finally:
            self.file.chmod(stat.S_IREAD | stat.S_IWRITE)
        ui.key("ESC")
        ui.key("y")
        self.assertEqual(self.file.read_bytes(), saved)

    def test_color_and_marker_entry(self):
        ui = Editor(self.file)
        for row, text in [(1, "12aBcD"), (2, "none"), (5, "⚡")]:
            ui.row = row
            ui.key("ENTER")
            for ch in text:
                ui.key(ch)
            ui.key("ENTER")
        self.assertEqual(ui.draft, a.Style("#12ABCD", None, True, False, "⚡"))
        ui.row = 5
        ui.key("ENTER")
        ui.key("\x1b")
        self.assertNotIn("\x1b", "".join(ui.lines(60, 24, False)))
        ui.key("ENTER")
        self.assertTrue(ui.message)
        ui.key("ESC")
        ui.row = 6
        ui.key("ENTER")
        self.assertEqual(a.load(self.file).style, ui.draft)

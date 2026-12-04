import dataclasses
import tempfile
import unittest
from pathlib import Path

from utter import config
from utter.shortcuts import build_combo, combo_key_from_tk, combo_label, hold_key_from_tk, key_label


class ShortcutTests(unittest.TestCase):
    def test_key_labels(self):
        self.assertEqual(key_label("ctrl_r"), "Right Ctrl")
        self.assertEqual(key_label("alt_l"), "Left Alt")
        self.assertEqual(key_label("f8"), "F8")
        self.assertEqual(key_label("caps_lock"), "Caps Lock")
        self.assertEqual(combo_label("<ctrl>+<alt>+<space>"), "Ctrl+Alt+Space")
        self.assertEqual(combo_label("<ctrl>+<alt>+m"), "Ctrl+Alt+M")

    def test_hold_keys_from_tk(self):
        self.assertEqual(hold_key_from_tk("Control_R"), "ctrl_r")
        self.assertEqual(hold_key_from_tk("F9"), "f9")
        self.assertIsNone(hold_key_from_tk("a"))        # would type letters
        self.assertIsNone(hold_key_from_tk("space"))

    def test_combos_from_tk(self):
        self.assertEqual(build_combo({"<alt>", "<ctrl>"}, combo_key_from_tk("space")), "<ctrl>+<alt>+<space>")
        self.assertEqual(build_combo({"<ctrl>", "<shift>"}, combo_key_from_tk("M")), "<ctrl>+<shift>+m")
        self.assertEqual(build_combo(set(), combo_key_from_tk("F10")), "<f10>")
        self.assertIsNone(build_combo({"<shift>"}, "m"))   # Shift+M is just a capital M
        self.assertIsNone(build_combo(set(), "m"))


class ConfigFileTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = Path(self._dir.name) / "config.toml"

    def tearDown(self):
        self._dir.cleanup()

    def test_save_and_load_round_trip(self):
        cfg = dataclasses.replace(
            config.Config(), push_to_talk="f9", hands_free="<ctrl>+<shift>+d", mode="claude", language=None,
            microphone='Mic "USB" 2', hints=["Ünïcode", "C:\\path"], replace={"git hub": "GitHub", 'say "x"': "x"},
            sounds=False,
        )
        config.save(cfg, self.path)
        self.assertEqual(config.load(self.path), cfg)

    def test_missing_file_gets_defaults(self):
        self.assertEqual(config.load(self.path), config.Config())
        self.assertTrue(self.path.exists())

    def test_bad_settings_raise_plain_errors(self):
        self.path.write_text("[cleanup]\nmode = 'fancy'\n", encoding="utf-8")
        with self.assertRaisesRegex(config.ConfigError, "Cleanup mode"):
            config.load(self.path)
        self.path.write_text("[hotkeys\n", encoding="utf-8")
        with self.assertRaisesRegex(config.ConfigError, "typing mistake"):
            config.load(self.path)
        same = dataclasses.replace(config.Config(), toggle_mode="<ctrl>+<alt>+<space>")
        self.assertIn("same", config.check(same))
        self.assertIsNotNone(config.check(dataclasses.replace(config.Config(), hands_free="<ctrl>+<nope>")))


if __name__ == "__main__":
    unittest.main()

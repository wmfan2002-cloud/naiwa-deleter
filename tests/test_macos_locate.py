"""Finder desktop coordinates must follow the selected item, not the mouse."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QGuiApplication

from naiwa_deleter import locate as location


@unittest.skipUnless(sys.platform == "darwin", "Finder coordinates require macOS")
class MacOSLocateTests(unittest.TestCase):
    def run_script(self, output, code=0, error=""):
        return patch.object(location.subprocess, "run", return_value=subprocess.CompletedProcess(
            [], code, stdout=output, stderr=error))

    def test_desktop_icon_center_wins_over_a_distant_cursor(self):
        with self.run_script("1020\t279\n"), \
                patch.object(location.QGuiApplication, "screenAt", return_value=object()), \
                patch.object(location.QCursor, "pos", return_value=QPoint(200, 900)):
            point, how = location.locate("/Users/example/Desktop/未命名文件夹")
        self.assertEqual((point.x(), point.y(), how), (1020, 279, "finder-desktop"))

    def test_negative_coordinates_on_another_screen_are_preserved(self):
        with self.run_script("-1200\t320\n"), \
                patch.object(location.QGuiApplication, "screenAt", return_value=object()):
            self.assertEqual(location._locate_macos_desktop("/Desktop/item"), QPoint(-1200, 320))

    def test_hidden_or_offscreen_icon_falls_back(self):
        with self.run_script("-1\t-1\n"):
            self.assertIsNone(location._locate_macos_desktop("/Desktop/item"))
        with self.run_script("2000\t2000\n"), \
                patch.object(location.QGuiApplication, "screenAt", return_value=None):
            self.assertIsNone(location._locate_macos_desktop("/Desktop/item"))

    def test_window_item_or_denied_finder_uses_the_original_cursor(self):
        for output, code, error in (("", 0, ""), ("", 1, "Not authorized (-1743)")):
            with self.subTest(code=code), self.run_script(output, code, error), \
                    patch.object(location.QCursor, "pos", return_value=QPoint(200, 300)):
                point, how = location.locate("/folder/item")
            self.assertEqual((point.x(), point.y(), how), (200, 300, "cursor"))

    def test_path_is_a_separate_argument_instead_of_applescript_source(self):
        path = "/Users/example/Desktop/文件 '\" & <测试>"
        with self.run_script("") as run:
            location._locate_macos_desktop(path)
        command = run.call_args[0][0]
        self.assertEqual(command[-1], path)
        self.assertNotIn(path, command[2])
        self.assertIn("desktop position", command[2])

    def test_real_finder_reads_a_known_desktop_icon_when_fixture_exists(self):
        fixture = Path.home() / "Desktop/Naiwa-position-check"
        if not fixture.exists():
            self.skipTest("Local Finder icon fixture is not present")
        app = QGuiApplication.instance() or QGuiApplication([])
        expected = subprocess.run(
            ["/usr/bin/osascript", "-e", location._FINDER_DESKTOP_SCRIPT, str(fixture)],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(expected.returncode, 0, expected.stderr)
        x, y = (int(value) for value in expected.stdout.strip().split("\t"))
        with patch.object(location.QCursor, "pos", return_value=QPoint(10, 900)):
            point, how = location.locate(str(fixture))
        self.assertEqual((point.x(), point.y(), how), (x, y, "finder-desktop"))
        self.assertIsNotNone(app)


if __name__ == "__main__":
    unittest.main()

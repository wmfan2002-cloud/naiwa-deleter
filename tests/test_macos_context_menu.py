"""Regressions for installing a Finder menu from the standalone App."""
import importlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from naiwa_deleter import platform_menu


@unittest.skipUnless(sys.platform == "darwin", "Finder integration requires macOS")
class MacOSContextMenuTests(unittest.TestCase):
    def test_bundled_app_runs_its_installer_with_the_current_app_path(self):
        with tempfile.TemporaryDirectory(prefix="奶蛙 App & '") as temporary:
            root = Path(temporary).resolve()
            app = root / "NaiwaDeleter.app"
            executable = app / "Contents/MacOS/NaiwaDeleter"
            executable.parent.mkdir(parents=True)
            executable.touch()
            installer = root / "install.sh"
            record = root / "target.txt"
            installer.write_text('#!/bin/bash\nprintf "%s" "$1" > "$NAIWA_RECORD"\n', encoding="utf-8")
            with patch.object(sys, "frozen", True, create=True), \
                    patch.object(sys, "executable", str(executable)), \
                    patch.object(platform_menu, "resource_path", return_value=str(installer)), \
                    patch.dict(os.environ, {"NAIWA_RECORD": str(record)}):
                self.assertTrue(platform_menu.register_context_menu())
            self.assertEqual(record.read_text(encoding="utf-8"), str(app))

    def test_failed_installer_returns_failure(self):
        with patch.object(platform_menu.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 1, stdout="", stderr="macOS did not register the service")):
            self.assertFalse(platform_menu.register_context_menu())

    def test_register_command_returns_failure_exit_code(self):
        entry = importlib.import_module("main")
        with patch.object(sys, "argv", ["NaiwaDeleter", "--register"]), \
                patch.object(entry, "register_context_menu", return_value=False):
            self.assertEqual(entry.main(), 1)

    def test_opening_app_and_reopening_over_an_older_resident_install_menu(self):
        entry = importlib.import_module("main")
        resident = types.ModuleType("naiwa_deleter.resident")
        from unittest.mock import Mock
        resident.try_forward = Mock(return_value=False)
        with patch.object(sys, "argv", ["NaiwaDeleter"]), \
                patch.object(entry, "_app"), patch.object(entry, "_run_resident", return_value=0) as run, \
                patch.object(entry, "register_context_menu", return_value=True) as register, \
                patch.dict(sys.modules, {"naiwa_deleter.resident": resident}):
            self.assertEqual(entry.main(), 0)
            run.assert_called_once_with(install_menu=True)
            resident.try_forward.assert_called_with({"show": True})
            register.assert_not_called()
            resident.try_forward.return_value = True
            run.reset_mock()
            self.assertEqual(entry.main(), 0)
            run.assert_not_called()
            register.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()

"""Windows 右键菜单必须同时覆盖文件和文件夹。"""
import unittest

from naiwa_deleter.platform_menu import MENU_KEYS


class WindowsMenuKeysTest(unittest.TestCase):
    def test_files_and_directories_are_registered(self):
        self.assertIn(r"Software\Classes\*\shell\SummonNaiwa", MENU_KEYS)
        self.assertIn(r"Software\Classes\Directory\shell\SummonNaiwa", MENU_KEYS)


if __name__ == "__main__":
    unittest.main()

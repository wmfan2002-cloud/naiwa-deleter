"""Verify that a download contains a signed App and a working Finder installer."""
from pathlib import Path
import plistlib
import shlex
import subprocess
import sys
import tempfile
import unittest
import zipfile


PROJECT = Path(__file__).resolve().parents[1]
ARCH = subprocess.check_output(["/usr/bin/uname", "-m"], text=True).strip() if sys.platform == "darwin" else ""
PACKAGE_NAME = "NaiwaDeleter-macOS-" + ARCH
ARCHIVE = PROJECT / "dist/releases" / (PACKAGE_NAME + ".zip")


@unittest.skipUnless(sys.platform == "darwin" and ARCHIVE.is_file(), "Requires a macOS release ZIP")
class MacOSReleaseTests(unittest.TestCase):
    def test_extracted_package_installs_service_with_special_path(self):
        with zipfile.ZipFile(ARCHIVE) as archive:
            for name in ("Install Finder Menu.command", "Uninstall Finder Menu.command"):
                mode = archive.getinfo(PACKAGE_NAME + "/" + name).external_attr >> 16
                self.assertTrue(mode & 0o111, name + " must remain executable")
            self.assertFalse(any("/__MACOSX/" in name or "/._" in name for name in archive.namelist()))
        with tempfile.TemporaryDirectory(prefix="奶蛙 & '下载<测试>'-") as temporary:
            sandbox = Path(temporary).resolve()
            subprocess.run(["/usr/bin/ditto", "-x", "-k", str(ARCHIVE), str(sandbox)], check=True)
            package = sandbox / PACKAGE_NAME
            app = package / "NaiwaDeleter.app"
            subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)], check=True)
            self.assertTrue((app / "Contents/Resources/scripts/install_macos_quick_action.sh").is_file(),
                            "The App needs its own installer for first launch and tray repair")
            installer = package / "scripts/install_macos_quick_action.sh"
            service = sandbox / "services/召唤奶蛙吃掉它.workflow"
            text = installer.read_text(encoding="utf-8")
            replacements = {
                'WORKFLOW="$HOME/Library/Services/$NAME.workflow"': "WORKFLOW=" + shlex.quote(str(service)),
                'OLD_WORKFLOW="$HOME/Library/Services/召唤奶蛙摧毁.workflow"':
                    "OLD_WORKFLOW=" + shlex.quote(str(sandbox / "services/old.workflow")),
                '/System/Library/CoreServices/pbs -flush': ":",
                '/System/Library/CoreServices/pbs -update': ":",
                '/System/Library/CoreServices/pbs -dump': "printf '%s' com.naiwa.deleter.quickaction",
            }
            for old, new in replacements.items():
                expected = 2 if old.endswith("pbs -update") else 1
                self.assertEqual(text.count(old), expected)
                text = text.replace(old, new)
            installer.write_text(text, encoding="utf-8")
            wrapper = package / "Install Finder Menu.command"
            text = wrapper.read_text(encoding="utf-8")
            for old, new in {
                '"/Applications/NaiwaDeleter.app"': shlex.quote(str(sandbox / "Applications/NaiwaDeleter.app")),
                '"$HOME/Applications/NaiwaDeleter.app"': shlex.quote(str(sandbox / "UserApplications/NaiwaDeleter.app")),
                '/usr/bin/open -a "$TARGET"': ":",
            }.items():
                self.assertEqual(text.count(old), 1)
                text = text.replace(old, new, 1)
            wrapper.write_text(text, encoding="utf-8")
            result = subprocess.run(["/bin/bash", str(wrapper)], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            with (service / "Contents/document.wflow").open("rb") as stream:
                source = plistlib.load(stream)["actions"][0]["action"]["ActionParameters"]["COMMAND_STRING"]
            record = sandbox / "open-arguments.bin"
            recorder = sandbox / "open-recorder"
            recorder.write_text(
                "#!/bin/sh\n" + "printf '%s\\0' \"$@\" > " + shlex.quote(str(record)) + "\n",
                encoding="utf-8",
            )
            recorder.chmod(0o755)
            source = source.replace("/usr/bin/open", shlex.quote(str(recorder)), 1)
            selected = sandbox / "测试 '文件 & <一>.txt"
            command = subprocess.run(["/bin/zsh", "-c", source, "service-test", str(selected)],
                                     capture_output=True, text=True, timeout=10)
            self.assertEqual(command.returncode, 0, command.stderr)
            self.assertEqual(record.read_bytes().decode("utf-8").split("\0")[:-1],
                             ["-n", "-a", str(app), "--args", str(selected)])


if __name__ == "__main__":
    unittest.main()

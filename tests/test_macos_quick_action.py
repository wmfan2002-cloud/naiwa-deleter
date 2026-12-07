"""Check generated Finder services without installing or launching an application."""
import os
from pathlib import Path
import plistlib
import shlex
import subprocess
import sys
import tempfile
import time
import unittest


INSTALLER = Path(__file__).resolve().parents[1] / "scripts" / "install_macos_quick_action.sh"


@unittest.skipUnless(sys.platform == "darwin", "Finder services require macOS")
class MacOSQuickActionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="naiwa-service-test-")
        self.addCleanup(self.temporary.cleanup)
        self.sandbox = Path(self.temporary.name).resolve()
        self.project = self.sandbox / "Code & Tools '奶蛙<测试>'"
        self.project.mkdir()
        (self.project / "main.py").write_text("# Test fixture only.\n", encoding="utf-8")
        self.workflow = self.sandbox / "services" / "召唤奶蛙吃掉它.workflow"
        script = INSTALLER.read_text(encoding="utf-8")
        replacements = {
            'WORKFLOW="$HOME/Library/Services/$NAME.workflow"':
                "WORKFLOW=" + shlex.quote(str(self.workflow)),
            'OLD_WORKFLOW="$HOME/Library/Services/召唤奶蛙摧毁.workflow"':
                "OLD_WORKFLOW=" + shlex.quote(str(self.sandbox / "services" / "old.workflow")),
            '/System/Library/CoreServices/pbs -flush': ":",
            '/System/Library/CoreServices/pbs -update': ":",
            '/System/Library/CoreServices/pbs -dump': "printf '%s' com.naiwa.deleter.quickaction",
        }
        for original, replacement in replacements.items():
            expected = 2 if original.endswith("pbs -update") else 1
            self.assertEqual(script.count(original), expected, "Installer isolation fixture needs updating")
            script = script.replace(original, replacement)
        scripts = self.project / "scripts"
        scripts.mkdir()
        self.installer = scripts / "install_macos_quick_action.sh"
        self.installer.write_text(script, encoding="utf-8")
        self.record = self.sandbox / "argv.bin"
        self.cwd_record = self.sandbox / "cwd.txt"
        self.finished = self.sandbox / "finished"

    def recording_command(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "#!/bin/sh\n"
            + "printf '%s\\0' \"$@\" > " + shlex.quote(str(self.record)) + "\n"
            + "printf '%s' \"$PWD\" > " + shlex.quote(str(self.cwd_record)) + "\n"
            + ": > " + shlex.quote(str(self.finished)) + "\n",
            encoding="utf-8",
        )
        path.chmod(0o755)
        return path

    def install(self, target=None, python=None, path=None):
        environment = os.environ.copy()
        # Reproduce Bash 3.2's multibyte quoting bug regardless of the runner's locale.
        environment["LC_ALL"] = "en_US.UTF-8"
        if python is not None:
            environment["PYTHON"] = str(python)
        if path is not None:
            environment["PATH"] = str(path) + os.pathsep + environment.get("PATH", "")
        command = ["/bin/bash", str(self.installer)]
        if target is not None:
            command.append(str(target))
        result = subprocess.run(command, cwd=self.sandbox, env=environment, capture_output=True,
                                text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with (self.workflow / "Contents" / "Info.plist").open("rb") as stream:
            info = plistlib.load(stream)
        self.assertEqual(info["NSServices"][0]["NSMenuItem"]["default"], "召唤奶蛙吃掉它")
        service = info["NSServices"][0]
        self.assertEqual(service["NSSendFileTypes"], ["public.item"])
        self.assertEqual(service["NSRequiredContext"], {"NSApplicationIdentifier": "com.apple.finder"})
        self.assertNotIn("NSSendTypes", service)
        with (self.workflow / "Contents" / "document.wflow").open("rb") as stream:
            document = plistlib.load(stream)
        parameters = document["actions"][0]["action"]["ActionParameters"]
        self.assertEqual(parameters["shell"], "/bin/zsh")
        self.assertEqual(parameters["inputMethod"], 1)
        self.assertEqual(document["workflowMetaData"]["workflowTypeIdentifier"], "com.apple.Automator.servicesMenu")
        syntax = subprocess.run(["/bin/zsh", "-n"], input=parameters["COMMAND_STRING"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(syntax.returncode, 0, syntax.stderr)
        return parameters["COMMAND_STRING"]

    def run_recording_source(self, source, selected_file):
        environment = os.environ.copy()
        # The generated service must not rely on the installer's PATH to find Python.
        environment["PATH"] = "/usr/bin:/bin"
        result = subprocess.run(["/bin/zsh", "-c", source, "service-test", str(selected_file)],
                                cwd=self.sandbox, env=environment, capture_output=True,
                                text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        deadline = time.monotonic() + 5
        while not self.finished.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(self.finished.exists(), "Recording command did not finish")
        return self.record.read_bytes().decode("utf-8").split("\0")[:-1]

    def test_default_app_preserves_special_path_and_file_argument(self):
        application = self.project / "dist" / "NaiwaDeleter.app"
        application.mkdir(parents=True)
        source = self.install()
        self.assertIn("/usr/bin/open", source)
        recorder = self.recording_command(self.sandbox / "tools" / "open-recorder")
        source = source.replace("/usr/bin/open", shlex.quote(str(recorder)), 1)
        selected = self.sandbox / "文件 'one & <two>.txt"
        arguments = self.run_recording_source(source, selected)
        self.assertEqual(arguments, ["-n", "-a", str(application), "--args", str(selected)])

    def test_moved_app_is_found_in_applications_when_the_saved_path_disappears(self):
        application = self.project / "Downloads" / "NaiwaDeleter.app"
        executable = application / "Contents" / "MacOS" / "NaiwaDeleter"
        self.recording_command(executable)
        with (application / "Contents" / "Info.plist").open("wb") as stream:
            plistlib.dump({"CFBundleIdentifier": "com.naiwa.deleter"}, stream)
        source = self.install(target=application)
        installed = self.sandbox / "Applications & '安装<目录>'" / "NaiwaDeleter.app"
        installed.parent.mkdir()
        application.rename(installed)
        source = source.replace('"/Applications/NaiwaDeleter.app"', shlex.quote(str(installed)))
        source = source.replace('"$HOME/Applications/NaiwaDeleter.app"',
                                shlex.quote(str(self.sandbox / "UnusedApplications/NaiwaDeleter.app")))
        recorder = self.recording_command(self.sandbox / "tools" / "open-recorder")
        source = source.replace("/usr/bin/open", shlex.quote(str(recorder)), 1)
        selected = self.sandbox / "文件 'one & <two>.txt"
        self.assertEqual(self.run_recording_source(source, selected),
                         ["-n", "-a", str(installed), "--args", str(selected)])

    def test_missing_app_reports_how_to_repair_instead_of_opening_a_stale_path(self):
        application = self.project / "Downloads" / "NaiwaDeleter.app"
        application.mkdir(parents=True)
        source = self.install(target=application)
        application.rmdir()
        for path in ('"/Applications/NaiwaDeleter.app"', '"$HOME/Applications/NaiwaDeleter.app"'):
            source = source.replace(path, shlex.quote(str(self.sandbox / "Missing/NaiwaDeleter.app")))
        recorder = self.recording_command(self.sandbox / "tools" / "open-recorder")
        source = source.replace("/usr/bin/open", shlex.quote(str(recorder)), 1)
        result = subprocess.run(["/bin/zsh", "-c", source, "service-test", "sample.txt"],
                                capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("找不到奶蛙 App", result.stderr)
        self.assertFalse(self.finished.exists(), "The missing App must not be opened")

    def test_default_source_saves_python_found_on_path(self):
        python = self.recording_command(self.sandbox / "Python & Tools '测试<环境>'" / "chosen-python")
        source = self.install(python="chosen-python", path=python.parent)
        selected = self.sandbox / "文件 'one & <two>.txt"
        arguments = self.run_recording_source(source, selected)
        self.assertEqual(arguments, [str(self.project / "main.py"), "--no-register", str(selected)])
        self.assertEqual(self.cwd_record.read_text(encoding="utf-8"), str(self.project))

    def test_explicit_source_and_python_paths_preserve_special_characters(self):
        target = self.sandbox / "Sources & Tools '测试<脚本>'" / "other main.py"
        target.parent.mkdir()
        target.write_text("# Test fixture only.\n", encoding="utf-8")
        python = self.recording_command(self.sandbox / "Python & Tools '测试<环境>'" / "chosen-python")
        source = self.install(target=target, python=python)
        selected = self.sandbox / "文件 'one & <two>.txt"
        self.assertEqual(self.run_recording_source(source, selected),
                         [str(target), "--no-register", str(selected)])
        self.assertEqual(self.cwd_record.read_text(encoding="utf-8"), str(self.project))

    def test_relative_python_path_is_saved_as_absolute(self):
        python = self.recording_command(self.sandbox / "tools" / "chosen-python")
        source = self.install(python=python.relative_to(self.sandbox))
        selected = self.sandbox / "sample.txt"
        self.assertEqual(self.run_recording_source(source, selected),
                         [str(self.project / "main.py"), "--no-register", str(selected)])

    def test_unregistered_service_does_not_report_success(self):
        script = self.installer.read_text(encoding="utf-8")
        script = script.replace("printf '%s' com.naiwa.deleter.quickaction", ":")
        script = script.replace("/bin/sleep 1", ":")
        self.installer.write_text(script, encoding="utf-8")
        result = subprocess.run(["/bin/bash", str(self.installer)], capture_output=True,
                                text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("macOS 尚未注册该服务", result.stderr)
        self.assertNotIn("已安装：", result.stdout)

    def test_automator_runs_the_workflow_and_passes_the_selected_file(self):
        application = self.project / "dist" / "NaiwaDeleter.app"
        application.mkdir(parents=True)
        source = self.install()
        recorder = self.recording_command(self.sandbox / "tools" / "open-recorder")
        document_path = self.workflow / "Contents" / "document.wflow"
        with document_path.open("rb") as stream:
            document = plistlib.load(stream)
        document["actions"][0]["action"]["ActionParameters"]["COMMAND_STRING"] = source.replace(
            "/usr/bin/open", shlex.quote(str(recorder)), 1)
        with document_path.open("wb") as stream:
            plistlib.dump(document, stream)
        selected = self.sandbox / "文件 'one & <two>.txt"
        selected.write_text("Keep this test file.\n", encoding="utf-8")
        result = subprocess.run(["/usr/bin/automator", "-i", str(selected), str(self.workflow)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.finished.exists(), "Automator did not execute the generated shell action")
        self.assertEqual(self.record.read_bytes().decode("utf-8").split("\0")[:-1],
                         ["-n", "-a", str(application), "--args", str(selected)])


if __name__ == "__main__":
    unittest.main()

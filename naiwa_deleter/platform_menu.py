"""平台相关：右键菜单注册。
Windows：写 HKCU 注册表（文件 * 和文件夹 Directory）。
macOS：调用随 App 打包的安装脚本，写入并注册 ~/Library/Services/*.workflow。
"""
import os
from pathlib import Path
import subprocess
import sys

from .resources import log, resource_path

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"

MENU_KEY = r"Software\Classes\*\shell\SummonNaiwa"
MENU_KEYS = (
    MENU_KEY,
    r"Software\Classes\Directory\shell\SummonNaiwa",
)
MENU_NAME = "召唤奶蛙吃掉它"
WORKFLOW_DIR = os.path.expanduser(f"~/Library/Services/{MENU_NAME}.workflow")


def _command_line():
    """右键菜单里要执行的命令：打包成 exe 直接运行；源码运行用 pythonw 避免弹黑框。"""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" "%1"', f'"{sys.executable}",0'
    python = sys.executable
    pythonw = os.path.join(os.path.dirname(python), "pythonw.exe" if IS_WINDOWS else "python3")
    if os.path.exists(pythonw):
        python = pythonw
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
    from .resources import asset
    return f'"{python}" "{script}" --no-register "%1"', f'"{asset("icon.ico")}",0'


def register_context_menu():
    """安装当前程序的右键菜单；失败时返回 False。"""
    if IS_WINDOWS:
        import winreg
        command, icon = _command_line()
        for menu_key in MENU_KEYS:
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, menu_key)
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, MENU_NAME)
            winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, icon)
            # 放在「显示更多选项」子菜单顶部，减少在长列表里找入口。
            winreg.SetValueEx(key, "Position", 0, winreg.REG_SZ, "Top")
            winreg.CloseKey(key)
            cmd_key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, menu_key + r"\command")
            winreg.SetValue(cmd_key, "", winreg.REG_SZ, command)
            winreg.CloseKey(cmd_key)
        return True
    if IS_MACOS:
        installer = resource_path("scripts", "install_macos_quick_action.sh")
        if getattr(sys, "frozen", False):
            # PyInstaller 的可执行文件位于 App/Contents/MacOS/。
            target = str(Path(sys.executable).resolve().parents[2])
        else:
            target = resource_path("main.py")
        try:
            result = subprocess.run(
                ["/bin/bash", installer, target],
                env={**os.environ, "PYTHON": sys.executable},
                capture_output=True, text=True, timeout=20,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            log(f"[menu] Finder 快速操作安装失败：{error}")
            return False
        log(result.stdout.strip(), result.stderr.strip())
        return result.returncode == 0
    return False


def unregister_context_menu():
    if IS_WINDOWS:
        import winreg
        removed = False
        for menu_key in MENU_KEYS:
            for suffix in (r"\command", ""):
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, menu_key + suffix)
                    removed = True
                except FileNotFoundError:
                    pass
        return removed
    if IS_MACOS:
        if os.path.exists(WORKFLOW_DIR):
            subprocess.run(["/bin/rm", "-rf", WORKFLOW_DIR], check=False)
        subprocess.run(["/System/Library/CoreServices/pbs", "-flush"], check=False)
        return True
    return False

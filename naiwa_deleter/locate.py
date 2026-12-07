"""找到被右键的文件图标在屏幕上的位置。

Windows：用 UI 自动化在资源管理器 / 桌面窗口里按文件名找图标，拿它的矩形中心。
macOS ：桌面项目读取 Finder 的 desktop position（屏幕逻辑坐标）；窗口内项目退回鼠标。
找不到：退回到鼠标当前位置（刚点完菜单，鼠标就在文件旁边），再不行就屏幕中央。

所有函数都返回 Qt 的逻辑像素坐标（QPoint），和 Qt 的全局坐标一致。
"""
import os
import subprocess
import sys
import time

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QCursor, QGuiApplication

from .resources import log

EXPLORER_CLASSES = {"CabinetWClass", "Progman", "WorkerW", "ExploreWClass"}


def locate(path):
    """返回 (QPoint, 方式说明)。"""
    if sys.platform == "win32":
        pt = _locate_windows(path)
        if pt is not None:
            return pt, "uia"
    fallback = QCursor.pos()
    if sys.platform == "darwin":
        pt = _locate_macos_desktop(path)
        if pt is not None:
            return pt, "finder-desktop"
    return fallback, "cursor"


def screen_center():
    screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
    g = screen.geometry()
    return QPoint(g.center())


# ---------- macOS ----------

# Finder 的普通 position 属于文件夹窗口，桌面项目经常返回 {-1, -1}。
# desktop position 已经是图标中心的屏幕坐标，不加图标半径，也不乘 Retina 缩放。
_FINDER_DESKTOP_SCRIPT = '''
on run argv
    set targetAlias to (POSIX file (item 1 of argv)) as alias
    tell application "Finder"
        set targetItem to item targetAlias
        if (container of targetItem as alias) is not (desktop as alias) then return ""
        set {px, py} to desktop position of targetItem
        return (px as text) & tab & (py as text)
    end tell
end run
'''


def _locate_macos_desktop(path):
    try:
        result = subprocess.run(
            ["/usr/bin/osascript", "-e", _FINDER_DESKTOP_SCRIPT, os.path.abspath(path)],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode:
            log(f"[locate] Finder 桌面定位失败：{result.stderr.strip()}")
            return None
        if not result.stdout.strip():
            return None
        x, y = (round(float(value)) for value in result.stdout.strip().split("\t"))
        if (x, y) == (-1, -1):
            return None
        point = QPoint(x, y)
        # 不拒绝负坐标：副屏可以位于主屏左侧或上方。
        if QGuiApplication.screenAt(point) is not None:
            return point
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        log(f"[locate] Finder 桌面定位失败：{error}")
    return None


# ---------- Windows ----------

def _physical_to_dip(x, y):
    """UIA 给的是物理像素。用鼠标当前位置在两套坐标系里的差来换算，兼容多屏和缩放。"""
    import ctypes

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
    dpr = screen.devicePixelRatio()
    qc = QCursor.pos()
    ox, oy = qc.x() - pt.x / dpr, qc.y() - pt.y / dpr
    return QPoint(round(x / dpr + ox), round(y / dpr + oy))


def _selected(c):
    try:
        return bool(c.GetSelectionItemPattern().IsSelected)
    except Exception:
        return False


def _locate_windows(path):
    try:
        import uiautomation as auto
    except Exception as e:
        log(f"[locate] uiautomation unavailable: {e}")
        return None

    name = os.path.basename(path.rstrip("\\/"))
    targets = {name.lower(), os.path.splitext(name)[0].lower()}
    try:
        root = auto.GetRootControl()
        wins = [w for w in root.GetChildren() if w.ClassName in EXPLORER_CLASSES]
        # 桌面优先：右键桌面图标是最常见的用法，而且桌面通常排在一堆资源管理器窗口后面
        desktop = [w for w in wins if w.ClassName in {"Progman", "WorkerW"}]
        folders = [w for w in wins if w.ClassName not in {"Progman", "WorkerW"}]
        fg = auto.GetForegroundControl()
        if fg is not None:
            folders.sort(key=lambda w: w.NativeWindowHandle != fg.NativeWindowHandle)
        wins = (desktop + folders[:2])[:4]
        list_type = auto.ControlType.ListItemControl

        for w in wins:
            deadline = time.monotonic() + 1.2
            c = auto.FindControl(
                w,
                lambda c, d: time.monotonic() < deadline
                and c.ControlType == list_type
                and c.Name.lower() in targets,
                maxDepth=20,
            )
            if c is not None:
                r = c.BoundingRectangle
                if r.right > r.left and r.bottom > r.top:
                    return _physical_to_dip((r.left + r.right) / 2, (r.top + r.bottom) / 2)

        # 按名字没找到（比如扩展名显示设置不同）：找那个窗口里被选中的项（右键会选中它）
        for w in wins[:3]:
            deadline = time.monotonic() + 1.2
            c = auto.FindControl(
                w,
                lambda c, d: time.monotonic() < deadline
                and c.ControlType == list_type
                and _selected(c),
                maxDepth=20,
            )
            if c is not None:
                r = c.BoundingRectangle
                if r.right > r.left and r.bottom > r.top:
                    return _physical_to_dip((r.left + r.right) / 2, (r.top + r.bottom) / 2)
    except Exception as e:
        log(f"[locate] failed: {e}")
    return None

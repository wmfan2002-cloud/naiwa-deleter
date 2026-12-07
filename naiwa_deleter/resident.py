"""常驻后台：托盘图标 + 单实例 + 逐个表演。

- 不带文件参数启动：只驻留托盘，不召唤奶蛙；
- 右键文件菜单调用 `NaiwaDeleter.exe "文件路径"`：把请求发给已驻留的实例；
  没有驻留实例就启动一个，并立刻处理这个文件；
- 每次表演是一个独立的 `NaiwaDeleter` 窗口，演完就关，托盘继续留着。
"""
import json
import os

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QStyle, QSystemTrayIcon

from .app import NaiwaDeleter
from .locate import locate, screen_center
from .platform_menu import IS_MACOS
from .resources import asset, log

SERVER_NAME = "naiwa-deleter-resident-v2"


def try_forward(request, timeout_ms=600):
    """把请求交给已经驻留的实例；没有实例返回 False。"""
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if not sock.waitForConnected(timeout_ms):
        return False
    try:
        sock.write((json.dumps(request) + "\n").encode("utf-8"))
        sock.flush()
        sock.waitForBytesWritten(1000)
        sock.disconnectFromServer()
        sock.waitForDisconnected(300)
    except Exception as e:
        log(f"[resident] forward failed: {e}")
        return False
    return True


class Resident(QObject):
    def __init__(self, initial=None, install_menu=False):
        super().__init__()
        self.queue = []
        self.current = None
        self.tray = None

        self.server = QLocalServer(self)
        self.server.newConnection.connect(self._on_new_connection)
        try:
            QLocalServer.removeServer(SERVER_NAME)  # 清掉上次异常退出留下的 socket 文件（Unix）
        except Exception:
            pass
        if not self.server.listen(SERVER_NAME):
            log(f"[resident] listen failed: {self.server.errorString()}")

        self._build_tray()
        if install_menu:
            QTimer.singleShot(0, self._register_menu)
        if initial:
            QTimer.singleShot(0, lambda: self.enqueue(initial))

    # ---------- 托盘 ----------

    def _build_tray(self):
        icon = QIcon(asset("icon.png"))
        if icon.isNull():
            icon = QApplication.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("奶蛙常驻后台；右键文件或文件夹 → 召唤奶蛙吃掉它")

        self.menu = QMenu()
        self.act_help = self.menu.addAction("使用说明")
        self.act_help.triggered.connect(self._show_help)
        self.act_register = self.menu.addAction("安装 / 修复 Finder 右键菜单" if IS_MACOS else "重新注册右键菜单")
        self.act_register.triggered.connect(self._register_menu)
        self.menu.addSeparator()
        self.act_quit = self.menu.addAction("退出奶蛙")
        self.act_quit.triggered.connect(self.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

        if QSystemTrayIcon.supportsMessages():
            self.tray.showMessage(
                "奶蛙已常驻后台",
                "右键任意文件或文件夹 → 「召唤奶蛙吃掉它」\n右键托盘图标可以退出。",
                QSystemTrayIcon.MessageIcon.Information,
                5000,
            )

    def _show_help(self):
        if self.tray is None or not QSystemTrayIcon.supportsMessages():
            return
        self.tray.showMessage(
            "奶蛙在后台待命",
            "右键任意文件或文件夹 → 「召唤奶蛙吃掉它」\n奶蛙只在召唤时出现，演完就消失。",
            QSystemTrayIcon.MessageIcon.Information,
            4000,
        )

    def _register_menu(self):
        from .platform_menu import register_context_menu
        ok = register_context_menu()
        if ok:
            self._show_help()
            log("右键菜单已重新注册")
        else:
            QMessageBox.warning(
                None, "右键菜单安装失败",
                "未能安装右键菜单。请运行完整安装包中的 Install Finder Menu.command 查看具体错误。"
                if IS_MACOS else "未能注册右键菜单，请重试。",
            )

    def _on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self._show_help()

    # ---------- 收请求 ----------

    def _on_new_connection(self):
        while self.server.hasPendingConnections():
            conn = self.server.nextPendingConnection()
            conn.readyRead.connect(lambda c=conn: self._on_ready_read(c))
            conn.disconnected.connect(lambda c=conn: c.deleteLater())

    def _on_ready_read(self, conn):
        while conn.canReadLine():
            try:
                req = json.loads(bytes(conn.readLine()).decode("utf-8").strip())
            except Exception as e:
                log(f"[resident] bad request: {e}")
                continue
            if req.get("quit"):
                QTimer.singleShot(0, self.quit)
                return
            if req.get("show"):
                self._show_help()
                continue
            self.enqueue(req)

    def enqueue(self, request):
        if len(self.queue) >= 3:
            self.queue = self.queue[-2:]
        self.queue.append(request)
        if self.current is None:
            self._next()

    def _next(self):
        if self.current is not None or not self.queue:
            return
        req = self.queue.pop(0)
        path = req.get("path")
        seed = req.get("seed")
        if path:
            if not os.path.exists(path):
                self._show_help()
                log(f"[resident] 文件不存在: {path}")
                QTimer.singleShot(100, self._next)
                return
            try:
                pos, how = locate(path)
                log(f"[resident] {path} -> {pos.x()},{pos.y()} ({how})")
            except Exception as e:
                log(f"[resident] locate failed: {e}")
                pos = screen_center()
            w = NaiwaDeleter(path, pos, demo=False, seed=seed)
        else:
            pos = screen_center()
            w = NaiwaDeleter(None, pos, demo=True, seed=seed)
        w.done.connect(self._on_done)
        self.current = w
        w.start()

    def _on_done(self):
        if self.current is not None:
            self.current.deleteLater()
            self.current = None
        QTimer.singleShot(180, self._next)

    # ---------- 退出 ----------

    def quit(self):
        if self.current is not None:
            try:
                self.current.cancel()
            except Exception:
                pass
            self.current.deleteLater()
            self.current = None
        if self.tray is not None:
            self.tray.hide()
        try:
            self.server.close()
        except Exception:
            pass
        QApplication.quit()

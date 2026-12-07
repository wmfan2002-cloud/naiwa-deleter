"""入口。

常驻模式（推荐，双击 exe 就是这个）：
    NaiwaDeleter.exe                      # 常驻托盘，不召唤奶蛙
    NaiwaDeleter.exe "D:\\某个文件.txt"    # 右键菜单调用：交给常驻实例去表演
    NaiwaDeleter.exe --quit               # 让常驻实例退出

调试 / 单次模式：
    NaiwaDeleter.exe --demo               # 直接演示一段，不删文件，演完退出
    NaiwaDeleter.exe --demo --seed 3
    NaiwaDeleter.exe --once "文件.txt"     # 单次表演，不常驻，演完退出（测试用）
    NaiwaDeleter.exe --register / --unregister
"""
import os
import sys

from naiwa_deleter import __version__
from naiwa_deleter.platform_menu import IS_MACOS, IS_WINDOWS, register_context_menu, unregister_context_menu
from naiwa_deleter.resources import log


def _parse_files(args):
    files = []
    skip = False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--seed":
            skip = True
            continue
        if a.startswith("--"):
            continue
        files.append(a)
    return files


def _app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("NaiwaDeleter")
    return app


def _run_once(target, demo, seed):
    app = _app()
    from naiwa_deleter.locate import locate, screen_center
    from naiwa_deleter.app import NaiwaDeleter

    if demo:
        pos = screen_center()
    else:
        pos, how = locate(target)
        log(f"[main] {target} -> {pos.x()},{pos.y()} ({how})")
    w = NaiwaDeleter(None if demo else target, pos, demo=demo, seed=seed)
    w.done.connect(app.quit)
    w.start()
    return app.exec()


def _run_resident(initial=None, install_menu=False):
    app = _app()
    from naiwa_deleter.resident import Resident
    resident = Resident(initial=initial, install_menu=install_menu)  # noqa: F841  必须留引用，否则托盘被回收
    return app.exec()


def main():
    args = sys.argv[1:]
    if "--register" in args:
        ok = register_context_menu()
        log("右键菜单已注册" if ok else "右键菜单注册失败")
        return 0 if ok else 1
    if "--unregister" in args:
        unregister_context_menu()
        app = _app()
        from naiwa_deleter.resident import try_forward
        if try_forward({"quit": True}):
            log("右键菜单已移除，常驻实例已退出")
        else:
            log("右键菜单已移除")
        return 0

    if "--quit" in args:
        _app()
        from naiwa_deleter.resident import try_forward
        if try_forward({"quit": True}):
            log("已通知常驻实例退出")
        else:
            log("没有正在运行的常驻实例")
        return 0

    demo = "--demo" in args
    once = "--once" in args
    seed = None
    if "--seed" in args:
        try:
            seed = int(args[args.index("--seed") + 1])
        except (IndexError, ValueError):
            pass

    files = _parse_files(args)
    target = files[0] if files else None
    if target and not os.path.exists(target):
        log(f"[main] 文件不存在: {target}")
        return 1

    if demo:
        return _run_once(None, True, seed)
    if once:
        if not target:
            log("[main] --once 需要文件路径")
            return 1
        return _run_once(target, False, seed)

    # 常驻/召唤模式：只有真正驻留时才写菜单，--demo / --once 不碰它
    if IS_WINDOWS and "--no-register" not in args:
        register_context_menu()

    app = _app()
    from naiwa_deleter.resident import try_forward

    if target:
        if try_forward({"path": target, "seed": seed}):
            log("[main] 已交给常驻实例")
            return 0
        return _run_resident(initial={"path": target, "seed": seed})

    if try_forward({"show": True}):
        # 旧版常驻进程不认识安装请求；由新打开的 App 安装，确保升级时也能修复。
        if IS_MACOS and "--no-register" not in args and not register_context_menu():
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(None, "右键菜单安装失败", "请运行安装包中的 Install Finder Menu.command 查看具体错误。")
            return 1
        log("[main] 奶蛙已经在后台待命")
        return 0
    # Mac 双击 App 时自动安装；从快速操作带文件启动时不反复刷新服务。
    return _run_resident(install_menu=IS_MACOS and "--no-register" not in args)


if __name__ == "__main__":
    log(f"NaiwaDeleter v{__version__}")
    sys.exit(main())

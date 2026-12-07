#!/bin/bash
# 打包 macOS App：dist/NaiwaDeleter.app + dist/NaiwaDeleter-macOS.zip
# 用法：bash scripts/build_macos.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
"$PYTHON" -m pip install -r requirements-macos-build.txt
ROOT="$(pwd)"
"$PYTHON" -m PyInstaller --noconfirm --clean --windowed \
    --name NaiwaDeleter \
    --icon "$ROOT/assets/icon.icns" \
    --add-data "$ROOT/assets/naiwa_win64:assets/naiwa_win64" \
    --add-data "$ROOT/assets/audio:assets/audio" \
    --add-data "$ROOT/assets/icon.png:assets" \
    --add-data "$ROOT/scripts/install_macos_quick_action.sh:scripts" \
    --hidden-import send2trash \
    --distpath "$ROOT/dist" --workpath "$ROOT/build/work" --specpath "$ROOT/build" \
    "$ROOT/main.py"

APP="dist/NaiwaDeleter.app"
# 设置真实版本和最低系统版本，并让常驻进程只显示菜单栏图标。
"$PYTHON" - "$APP/Contents/Info.plist" <<'PY'
from pathlib import Path
import plistlib
import sys
from naiwa_deleter import __version__

path = Path(sys.argv[1])
with path.open("rb") as stream:
    info = plistlib.load(stream)
info.update({
    "CFBundleIdentifier": "com.naiwa.deleter",
    "CFBundleShortVersionString": __version__,
    "CFBundleVersion": __version__,
    "LSMinimumSystemVersion": "14.0",
    "LSUIElement": True,
    "NSAppleEventsUsageDescription": "奶蛙需要读取访达中桌面文件图标的位置，才能在你选中的文件旁出现。",
})
with path.open("wb") as stream:
    plistlib.dump(info, stream)
PY

# 修改 Info.plist 后，PyInstaller 生成的签名已失效；重新做本地临时签名再压缩。
/usr/bin/codesign --force --deep --sign - "$APP"
/usr/bin/codesign --verify --deep --strict "$APP"
"$PYTHON" scripts/verify_macos_bundle.py "$APP"

rm -f dist/NaiwaDeleter-macOS.zip
ditto -c -k --keepParent "$APP" dist/NaiwaDeleter-macOS.zip

echo
echo "打包完成：${APP}（同时压缩为 dist/NaiwaDeleter-macOS.zip）"
echo "接下来安装 Finder 快速操作：bash scripts/install_macos_quick_action.sh"

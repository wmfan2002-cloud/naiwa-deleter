#!/bin/bash
# 给 macOS 安装 Finder「快速操作」：右键文件 → 服务 / 快速操作 → 「召唤奶蛙吃掉它」。
#
# 用法：
#   bash scripts/install_macos_quick_action.sh                      # 有 dist/NaiwaDeleter.app 就用它，否则用源码运行
#   bash scripts/install_macos_quick_action.sh /path/NaiwaDeleter.app
#   PYTHON=python3 bash scripts/install_macos_quick_action.sh /path/to/main.py
#
# 装好后如果右键菜单里没看到：系统设置 → 键盘 → 键盘快捷键 → 服务 → 文件和文件夹，勾上「召唤奶蛙吃掉它」。
set -euo pipefail

NAME="召唤奶蛙吃掉它"
WORKFLOW="$HOME/Library/Services/$NAME.workflow"
OLD_WORKFLOW="$HOME/Library/Services/召唤奶蛙摧毁.workflow"
[ -d "$OLD_WORKFLOW" ] && rm -rf "$OLD_WORKFLOW"
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-}"

if [ -z "$TARGET" ]; then
  if [ -d "$PROJECT/dist/NaiwaDeleter.app" ]; then
    TARGET="$PROJECT/dist/NaiwaDeleter.app"
  else
    TARGET="$PROJECT/main.py"
  fi
fi
if [ -d "$TARGET" ]; then
  TARGET="$(cd "$TARGET" && pwd)"
else
  TARGET="$(cd "$(dirname "$TARGET")" && pwd)/$(basename "$TARGET")"
fi
if [ ! -e "$TARGET" ]; then
  echo "找不到调用目标：$TARGET" >&2
  exit 1
fi

# Bash 3.2 必须先切换到 C locale 再调用 %q；只给 printf 临时赋值仍可能破坏中文编码。
# 在子 Shell 中生成 ASCII 转义，避免改变安装脚本其余部分的 locale。
quote_shell() (
  export LC_ALL=C
  printf '%q' "$1"
)
QUOTED_TARGET="$(quote_shell "$TARGET")"
if [[ "$TARGET" == *.app ]]; then
  SOURCE="# NaiwaDeleter
APP_PATH=$QUOTED_TARGET
# App 可能先在下载目录启动，再被移入「应用程序」；每次调用时重新检查位置。
if [ ! -d \"\$APP_PATH\" ]; then
  for candidate in \"/Applications/NaiwaDeleter.app\" \"\$HOME/Applications/NaiwaDeleter.app\"; do
    if [ -x \"\$candidate/Contents/MacOS/NaiwaDeleter\" ] &&
       [ \"\$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' \"\$candidate/Contents/Info.plist\" 2>/dev/null)\" = com.naiwa.deleter ]; then
      APP_PATH=\"\$candidate\"
      break
    fi
  done
fi
if [ ! -d \"\$APP_PATH\" ]; then
  echo '找不到奶蛙 App。请将 NaiwaDeleter.app 放入「应用程序」，退出旧实例后重新打开一次。' >&2
  exit 1
fi
/usr/bin/open -n -a \"\$APP_PATH\" --args \"\$1\""
else
  PYTHON="${PYTHON:-python3}"
  if ! PYTHON="$(command -v "$PYTHON")"; then
    echo "找不到 Python 解释器，请用 PYTHON 指定可执行文件。" >&2
    exit 1
  fi
  PYTHON="$(cd "$(dirname "$PYTHON")" && pwd)/$(basename "$PYTHON")"
  QUOTED_PROJECT="$(quote_shell "$PROJECT")"
  QUOTED_PYTHON="$(quote_shell "$PYTHON")"
  SOURCE="cd $QUOTED_PROJECT || exit 1
nohup $QUOTED_PYTHON $QUOTED_TARGET --no-register \"\$1\" >/dev/null 2>&1 &"
fi
# Shell 引用保护命令参数；这里再保护写入 plist 的 XML 文本。
SOURCE="$(printf '%s' "$SOURCE" | LC_ALL=C sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g')"

mkdir -p "$WORKFLOW/Contents"
cat > "$WORKFLOW/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>CFBundleIdentifier</key>
	<string>com.naiwa.deleter.quickaction</string>
	<key>CFBundleName</key>
	<string>$NAME</string>
	<key>CFBundleShortVersionString</key>
	<string>1.0</string>
	<key>CFBundleVersion</key>
	<string>1</string>
	<key>NSServices</key>
	<array>
		<dict>
			<key>NSBackgroundColorName</key>
			<string>background</string>
			<key>NSIconName</key>
			<string>NSTouchBarIconName</string>
			<key>NSMenuItem</key>
			<dict>
				<key>default</key>
				<string>$NAME</string>
			</dict>
			<key>NSMessage</key>
			<string>runWorkflowAsService</string>
			<key>NSRequiredContext</key>
			<dict>
				<key>NSApplicationIdentifier</key>
				<string>com.apple.finder</string>
			</dict>
			<key>NSSendFileTypes</key>
			<array>
				<string>public.item</string>
			</array>
			<key>NSReturnTypes</key>
			<array/>
		</dict>
	</array>
</dict>
</plist>
EOF

cat > "$WORKFLOW/Contents/document.wflow" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>AMApplicationBuild</key>
	<string>528</string>
	<key>AMApplicationVersion</key>
	<string>2.10</string>
	<key>AMDArchivingVersion</key>
	<string>2.0</string>
	<key>AMDocumentVersion</key>
	<string>2</string>
	<key>actions</key>
	<array>
		<dict>
			<key>action</key>
			<dict>
				<key>AMAccepts</key>
				<dict>
					<key>Container</key>
					<string>List</string>
					<key>Optional</key>
					<true/>
					<key>Types</key>
					<array>
						<string>com.apple.Automator.file.path</string>
					</array>
				</dict>
				<key>AMActionVersion</key>
				<string>2.0.1</string>
				<key>AMApplication</key>
				<array>
					<string>Automator</string>
					<string>Automator</string>
				</array>
				<key>AMProvides</key>
				<dict>
					<key>Container</key>
					<string>List</string>
					<key>Types</key>
					<array>
						<string>com.apple.cocoa.string</string>
					</array>
				</dict>
				<key>ActionBundlePath</key>
				<string>/System/Library/Automator/Run Shell Script.action</string>
				<key>ActionName</key>
				<string>Run Shell Script</string>
				<key>ActionParameters</key>
				<dict>
					<key>inputMethod</key>
					<integer>1</integer>
					<key>shell</key>
					<string>/bin/zsh</string>
					<key>COMMAND_STRING</key>
					<string>$SOURCE</string>
					<key>CheckedForUserDefaultShell</key>
					<true/>
				</dict>
				<key>BundleIdentifier</key>
				<string>com.apple.RunShellScript</string>
				<key>CFBundleVersion</key>
				<string>2.0.1</string>
				<key>CanShowSelectedItemsWhenRun</key>
				<false/>
				<key>CanShowWhenRun</key>
				<true/>
				<key>Category</key>
				<array>
					<string>AMCategoryUtilities</string>
				</array>
				<key>Class Name</key>
				<string>RunShellScriptAction</string>
				<key>InputUUID</key>
				<string>3E7A1D0E-6C1F-4E1B-9B5A-0A1B2C3D4E01</string>
				<key>Keywords</key>
				<array>
					<string>Shell</string>
					<string>Script</string>
					<string>Unix</string>
				</array>
				<key>OutputUUID</key>
				<string>3E7A1D0E-6C1F-4E1B-9B5A-0A1B2C3D4E02</string>
				<key>UUID</key>
				<string>3E7A1D0E-6C1F-4E1B-9B5A-0A1B2C3D4E03</string>
				<key>UnlocalizedApplication</key>
				<array>
					<string>Automator</string>
					<string>Automator</string>
				</array>
				<key>isViewVisible</key>
				<integer>1</integer>
				<key>nibPath</key>
				<string>/System/Library/Automator/Run Shell Script.action/Contents/Resources/Base.lproj/IAModel.nib</string>
			</dict>
			<key>isViewVisible</key>
			<integer>1</integer>
		</dict>
	</array>
	<key>connectors</key>
	<dict/>
	<key>workflowMetaData</key>
	<dict>
		<key>applicationBundleID</key>
		<string>com.apple.finder</string>
		<key>applicationBundleIDIsDefault</key>
		<false/>
		<key>inputType</key>
		<string>com.apple.Automator.fileSystemObject</string>
		<key>outputType</key>
		<string>com.apple.Automator.nothing</string>
		<key>presentationMode</key>
		<integer>11</integer>
		<key>processesInput</key>
		<integer>0</integer>
		<key>serviceInputTypeIdentifier</key>
		<string>com.apple.Automator.fileSystemObject</string>
		<key>serviceOutputTypeIdentifier</key>
		<string>com.apple.Automator.nothing</string>
		<key>serviceProcessesInput</key>
		<integer>0</integer>
		<key>serviceApplicationBundleID</key>
		<string>com.apple.finder</string>
		<key>serviceApplicationPath</key>
		<string>/System/Library/CoreServices/Finder.app</string>
		<key>serviceName</key>
		<string>$NAME</string>
		<key>systemImageName</key>
		<string>NSTouchBarIconName</string>
		<key>useAutomaticInputType</key>
		<integer>0</integer>
		<key>workflowTypeIdentifier</key>
		<string>com.apple.Automator.servicesMenu</string>
	</dict>
</dict>
</plist>
EOF

plutil -lint "$WORKFLOW/Contents/Info.plist" "$WORKFLOW/Contents/document.wflow"
# -flush 只清缓存；必须重新扫描并确认服务已被系统发现，才能报告安装完成。
/System/Library/CoreServices/pbs -flush
/System/Library/CoreServices/pbs -update
REGISTERED=0
for attempt in 1 2 3 4 5; do
  if /System/Library/CoreServices/pbs -dump | /usr/bin/grep -F 'com.naiwa.deleter.quickaction' >/dev/null; then
    REGISTERED=1
    break
  fi
  /bin/sleep 1
  /System/Library/CoreServices/pbs -update
done
if [ "$REGISTERED" -ne 1 ]; then
  echo "快速操作文件已写入，但 macOS 尚未注册该服务。请重新运行安装，或退出登录后重试。" >&2
  exit 1
fi
echo "已安装：$WORKFLOW"
echo "调用目标：$TARGET"
echo "现在在 Finder 里右键一个文件 → 服务 / 快速操作 → 「${NAME}」。"
echo "如果没看到：系统设置 → 键盘 → 键盘快捷键 → 服务 → 文件和文件夹，勾上「${NAME}」。"

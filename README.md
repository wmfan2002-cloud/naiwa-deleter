# 🐸 naiwa-deleter —— 召唤奶蛙吃掉文件或文件夹

> **Windows 用户请优先选择目录版（Portable，推荐）**：启动和右键转发更快；解压后保持整个文件夹，不要只把 exe 拿出来。单文件版仅作备用。

![naiwa-deleter 演示](docs/img/demo.gif)

> 实际运行录制的完整流程；演示桌面使用干净背景，不包含本机桌面内容。

右键一个文件或文件夹 → **「召唤奶蛙吃掉它」** → 常驻后台的奶蛙才从屏幕边跑出来，走到目标旁边：

1. 走路 60 帧 → 收步落地 31 帧 → 看目标 8 帧；
2. 捧腹大笑 87 帧（2.9 秒）；
3. 转身 28 帧，抬手指向目标、问 **「是它吗？」**，旁边显示名称和「是的就是它 / 不对，搞错了」；
4. 点「是」→ 再大笑 2.9 秒 → 吃 122 帧（约 4 秒，约 1 秒时进回收站）→ 打嗝 43 帧 → 弹出「嗝～ / 好吃 / 饱了」→ 得意 60 帧 → 起跑 10 帧 → 跑走 8 帧，然后窗口关闭；
5. 点「不是」→ 停留很短约 0.25 秒 → 起跑、跑走，不删目标。

**常驻的是后台托盘进程，不是奶蛙本身**：双击 exe 只会出现托盘图标，不会让奶蛙跑到桌面上；只有右键文件或文件夹选择菜单后，奶蛙才出现，演完就消失，托盘继续待命。常驻进程保留单实例、队列（最多 3 个）和 25 秒确认超时；macOS 使用 Finder 快速操作，文件和文件夹都可以。

### 流程一览

![naiwa-deleter 六个阶段](docs/img/process.png)

动作、音效、询问卡片和演出节奏参考 `repo/win-x64`（奶蛙吃文件 0.10.5）；走路、大笑、吃、打嗝、得意、跑走等 517 张 PNG 和 12 个音效均来自参考版。常规画布 400×446，`encore / launch / run` 使用参考版的 576×446 宽画布，运行时按原图宽高比缩放到 `PET_SCALE=0.42`，人物约 161px 高，不会横向压扁。旧的 `repo/naiwa-desktop-pet`、`repo/naiwa-pet-v2.5.1`、`repo/NaiJia` 仍保留作历史对照，但当前版本不再使用旧的 `assets/naiwa` 动作链。

## 下载

| 平台 | 版本 | 说明 |
| --- | --- | --- |
| Windows x64 | **[目录版（推荐）](https://github.com/wmfan2002-cloud/naiwa-deleter/releases/download/windows-v2.1.3/NaiwaDeleter-Windows-x64-Portable.zip)** | 启动、右键转发最快；解压后保持 `NaiwaDeleter` 文件夹完整 |
| Windows x64 | [单文件版](https://github.com/wmfan2002-cloud/naiwa-deleter/releases/download/windows-v2.1.3/NaiwaDeleter-Windows-x64.zip) | 只有一个 exe，适合备用；启动会慢 2~5 秒 |
| macOS Apple Silicon | [arm64 版](https://github.com/wmfan2002-cloud/naiwa-deleter/releases/download/v2.1.2/NaiwaDeleter-macOS-arm64.zip) | M1/M2/M3/M4 等 Apple Silicon |
| macOS Intel | [x86_64 版](https://github.com/wmfan2002-cloud/naiwa-deleter/releases/download/v2.1.2/NaiwaDeleter-macOS-x86_64.zip) | Intel Mac |

Windows 默认推荐目录版。单文件版只适合临时使用或只想要一个 exe 的场景。

## 安装与使用

### Windows

1. 下载上面的 **Windows 目录版（推荐）**，解压后双击 `NaiwaDeleter\NaiwaDeleter.exe`（不要只把 exe 拿出来）；如果下载的是单文件版，则直接双击 `NaiwaDeleter.exe`。**双击运行一次**：它只会缩到系统托盘常驻，并把右键菜单写进注册表；**不会**召唤奶蛙。托盘会弹一条「奶蛙已常驻后台」的提示。
2. 在桌面或任意文件夹里右键**具体文件或文件夹** → **召唤奶蛙吃掉它** → 奶蛙这时才跑出来。
   - Windows 11 默认把第三方菜单收进「显示更多选项」，点开后才能看到；也可以选中目标后按 `Shift+F10` 打开经典菜单。Windows 10 会直接显示在右键菜单里。
   - 桌面空白处没有目标，不会出现这个入口；文件和文件夹都支持。
3. 退出常驻进程：右键托盘图标 → **退出奶蛙**，或者运行 `NaiwaDeleter.exe --quit`。
4. 卸载右键菜单：`NaiwaDeleter.exe --unregister`（会同时让正在运行的常驻实例退出）。
5. 如果把 exe 挪到了别的文件夹：先退出旧的常驻实例，再双击新位置的 exe 一次，让菜单指向新路径（菜单里存的是绝对路径）。

### macOS

macOS 没有注册表，对应的是 Finder 的「快速操作」。

#### 直接下载 App（推荐）

[macOS 2.1.2 双架构版](https://github.com/wmfan2002-cloud/naiwa-deleter/releases/tag/v2.1.2)已发布到本项目 Releases：M 系列芯片选择 `arm64`，Intel 芯片选择 `x86_64`。需要 macOS 14 Sonoma 或更新版本。**不需要安装 Python、Git 或 Xcode。**

1. 解压 ZIP，把 `NaiwaDeleter.app` 拖入「应用程序」。
2. 双击「应用程序」里的 `NaiwaDeleter.app`。**2.1.2 起，App 会自动安装 Finder 右键菜单**；菜单栏图标里的 **安装 / 修复 Finder 右键菜单** 可重新安装。使用 2.1.1 时，仍需在完整解压的安装包中双击 `Install Finder Menu.command`；只打开旧版 App 不会安装菜单。
3. 右键文件 → **快速操作 / 服务 → 召唤奶蛙吃掉它**。

首次打开如被系统拦截，先尝试打开，再到「系统设置 → 隐私与安全性」中选择「仍要打开」。App 使用本地临时签名，尚未经过 Apple 公证。`Install Finder Menu.command` 仍可用于手动安装和查看错误；卸载右键菜单可双击 `Uninstall Finder Menu.command`。完整说明也附在 ZIP 中。

菜单缺失时，先点菜单栏图标 → **安装 / 修复 Finder 右键菜单**，再关掉原来的右键菜单、重新右键一个文件。如果仍未出现，到 **系统设置 → 键盘 → 键盘快捷键 → 服务 → 文件和文件夹** 中启用「召唤奶蛙吃掉它」。不要右键文件夹的空白区域。仅有 App 菜单栏图标不代表服务已安装；手动安装脚本会检查系统服务注册结果，失败时会显示错误。

如果先在下载目录运行、再把 App 移入「应用程序」，请从菜单栏退出旧实例，再从「应用程序」重新打开。快速操作会在原路径失效时查找 `/Applications/NaiwaDeleter.app` 和 `~/Applications/NaiwaDeleter.app`，避免继续调用已不存在的下载路径。

#### 从源码打包

```bash
python3 -m venv .venv
source .venv/bin/activate
bash scripts/build_macos.sh                   # 产出 dist/NaiwaDeleter.app（不显示 Dock 图标）
bash scripts/install_macos_quick_action.sh    # 安装右键菜单，默认指向 dist/NaiwaDeleter.app
```

装好后右键文件 → **服务 / 快速操作 → 召唤奶蛙吃掉它**。第一次点会启动常驻实例（菜单栏出现奶蛙图标），之后每次右键都交给它；奶蛙演完消失，菜单栏图标还在。退出常驻：点菜单栏奶蛙图标 → **退出奶蛙**，或运行 `NaiwaDeleter.app/Contents/MacOS/NaiwaDeleter --quit`。如果菜单里没有：系统设置 → 键盘 → 键盘快捷键 → 服务 → 文件和文件夹，勾上它。

Mac 版会读取桌面文件或文件夹的实际图标位置，召唤后移动鼠标也不会改变目标。首次使用时若系统询问是否允许奶蛙控制「访达」，请选择允许；也可在「系统设置 → 隐私与安全性 → 自动化」中启用 NaiwaDeleter 对访达的访问。这项权限用于读取图标位置。Finder 窗口内的项目，以及无法读取图标位置时，仍使用调用时的鼠标位置。若直接运行源码，也可在安装快速操作时用 `PYTHON=/绝对路径/.venv/bin/python` 指定已经安装依赖的解释器。

卸载：`bash scripts/uninstall_macos_quick_action.sh`。

> 打包脚本会进行本地临时签名。第一次打开自己打包的 App 仍可能被 macOS 拦（未经 Apple 公证），在「系统设置 → 隐私与安全性」里点「仍要打开」。快速操作的 `.workflow` 按 Automator 标准结构生成；如果没有正确出现，可以用 Automator 手动建一个：新建 → 快速操作 → 「工作流程收到」选「文件或文件夹」、位于「访达」→ 拖入「运行 Shell 脚本」→ 「传递输入」选「作为参数」→ 脚本写 `open -n -a "/路径/NaiwaDeleter.app" --args "$1"` → 保存为「召唤奶蛙吃掉它」。

## 从源码运行

需要 Python 3.9+。

```bash
pip install -r requirements.txt

python main.py                    # 常驻托盘，不召唤奶蛙
python main.py "某个文件.txt"      # 右键菜单的调用方式：交给常驻实例表演
python main.py --quit             # 让常驻实例退出
python main.py --demo             # 单次演示，不删文件，演完退出（调试用）
python main.py --demo --seed 3    # 固定随机种子，复现同一套节奏
python main.py --once "文件.txt"  # 单次表演，不常驻，演完退出（测试用）
python main.py --register         # 只注册 / 更新右键菜单（Windows）
python main.py --unregister       # 移除右键菜单，并让常驻实例退出
```

## 打包

```powershell
# Windows → dist\NaiwaDeleter.exe（单文件）
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
# Windows → dist\windows\NaiwaDeleter\（推荐，启动更快）
powershell -ExecutionPolicy Bypass -File scripts\build_windows_onedir.ps1
```

```bash
# macOS → dist/NaiwaDeleter.app + dist/NaiwaDeleter-macOS.zip
bash scripts/build_macos.sh
# 附上双击安装/卸载入口和使用说明 → dist/releases/NaiwaDeleter-macOS-{架构}.zip
bash scripts/package_macos_release.sh
```

GitHub Actions 的 `macOS release` 工作流程分别在 Intel 和 Apple Silicon 上原生打包、验证并运行演示。推送 `v*` 标签后，两个架构的 ZIP 和 SHA-256 校验文件会自动上传到该仓库的 GitHub Release；手动运行工作流程时，构建产物可从 Actions 页面下载。

Windows 推荐使用目录版 `dist/windows/NaiwaDeleter/NaiwaDeleter.exe`：启动和右键转发都不需要先解压 100MB，动画不会因为启动解包而显得卡。单文件 `dist/NaiwaDeleter.exe` 仍保留，适合只想要一个 exe 的场景，但每次右键会先解压自己，大约 2~5 秒才出现奶蛙（视机器而定）。两种包都带入 `assets/naiwa_win64/`、`assets/audio/` 和图标，不再带旧的 `assets/naiwa/` 精灵图。

## 项目结构

```
naiwa-deleter/
├── main.py                    # 入口：常驻/转发、--demo、--once、注册菜单
├── naiwa_deleter/
│   ├── app.py                 # 单次表演（跑近 → 大笑 → 指向问话 → 是/不是 → 吃掉 → 跑走）
│   ├── clips.py               # 从 assets/naiwa_win64/ 按需读帧、缩放、镜像、缓存
│   ├── widgets.py             # 米白询问卡片（问题 + 文件名 + 两个按钮）、状态气泡
│   ├── audio.py               # 参考版 12 个音效（脚/笑/问/吸/嚼/咽/嗝/得意）
│   ├── locate.py              # Windows UIAutomation / macOS 鼠标位置
│   ├── platform_menu.py       # Windows 注册表 / macOS 快速操作
│   ├── resources.py           # 资源路径（兼容 PyInstaller 的 _MEIPASS）、安全日志
│   └── resident.py            # 常驻托盘：单实例、接收路径、排队表演、25s 超时
├── assets/
│   ├── naiwa_win64/           # 参考版 517 张 PNG + manifest.json + meal.json + point-arm
│   ├── audio/                 # 12 个参考版音效
│   └── icon.ico / .icns / .png
├── scripts/
│   ├── build_windows.ps1
│   ├── build_macos.sh
│   └── install/uninstall_macos_quick_action.sh
├── docs/win64-reference-gap.md  # 与 repo/win-x64 的动作、流程、交互差异
└── repo/                      # 参考项目（本机保留，不纳入 git；运行时不需要）
```

> 仓库不包含 `dist/`、`build/`、`repo/`：克隆后按下面“打包”一节生成自己的 exe / app。

## 想改点什么

都在 `naiwa_deleter/app.py` 顶部：

- `PET_SCALE`：奶蛙大小（默认 0.42，400×446 画布下人物约 161px 高；改 0.34 更小，0.50 更大）。
- `ASK_TIMEOUT_MS`：确认超时（默认 25000ms）。
- `SECOND_LAUGH_SECONDS`：点「是」后再大笑多久（默认 2.9s）。
- 各阶段时间点：`LAND_START / LOOK_START / LAUGH_START / TURN_START / ASK_START`，与参考版一致。
- 右键菜单名在 `platform_menu.py` 的 `MENU_NAME`。
- 动画帧率：`app.py` 的 `QTimer` 是 33ms（30fps，和源素材一致；之前 15ms 只是重复画同一帧）；`clips.py` 的 `CACHE_FRAMES=600`，启动先加载 walk 第 0 帧，其余按 3 帧/tick 在表演空档预热，避免开头卡 2 秒、演到笑/吃再临时读盘。
- 音效：`QSoundEffect` 预先加载 12 个 WAV，音效 cue 统一用相对表演开始的秒数比较；之前拿绝对 `time.monotonic()` 和 2.99 比较，导致所有声音在 0 秒一起触发。

### 帧率说明

- 走路：60 帧分布在 2.75 秒内（含收步），比旧版 8 帧走路细腻很多。
- 大笑：87 帧 / 2.9 秒，正好 30fps；不吃插帧。
- 吃：122 帧 / 约 4.07 秒，30fps；不再在真实文件旁边叠一个假的文件图标（真实文件保持原位，约 1 秒后进回收站）。
- 打嗝 43 帧、得意 60 帧、起跑 10 帧、跑走 8 帧，均按 30fps 播放/循环。

没有强行把源帧插成 60fps：试过光流/交叉淡化插帧，角色边缘会出现明显重影，反而更假。

## 素材

`assets/naiwa_win64/` 来自 `repo/win-x64/Assets/Frog`：

- `walk/` 60 帧、`land/` 31 帧、`look/` 8 帧、`laugh/` 87 帧、`turn/` 28 帧、`ask/` 36 帧、`eat/` 122 帧、`burp/` 43 帧、`encore/` 60 帧、`launch/` 10 帧、`run/` 8 帧、`idle/` 1 帧；
- `meal_front/0008..0029.png`：吃到一半时的前景手；`meal.json` 保留作参考版原始轨迹资料，当前代码不再绘制假文件图标。
- `point-arm.png`：询问时单独叠加的指向手臂；
- `meal.json`：122 条文件图标逐帧轨迹；
- `manifest.json`：400×446 画布、脚底锚点 `[200,422]`。

音效在 `assets/audio/`：`laugh.wav`、`question.wav`、`step.wav`、`step-other.wav`、`step-heavy.wav`、`suck.wav`、`chew-1.wav`、`chew-2.wav`、`chew-3.wav`、`gulp.wav`、`burp.wav`、`encore.wav`，44.1kHz 单声道。

## 许可

仅供娱乐与学习。奶蛙形象版权归其权利人所有。

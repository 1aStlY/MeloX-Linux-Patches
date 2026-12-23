# MeloX Linux · 桌面增强补丁

为 **x86_64 Linux** 桌面提供独立补丁和用户级安装器。支持原生窗口拖动、实底双行歌词、界面缩放、网易云官网扫码与可选的密钥环登录记忆。

[下载补丁 ZIP](https://github.com/1aStlY/MeloX-Linux-Patches/archive/refs/heads/main.zip) · [上游固定版本](https://github.com/MeloX-Third/MeloX-Linux/tree/a9879162592bb86398d440a6956e0e64a78e51b2) · [改动记录](NOTICE.md) · [GPLv3](LICENSE)

> 非官方修改版。安装器会下载固定版本的原项目及其 Git LFS 文件，在你的电脑上构建。公开仓库不包含成品播放器或音乐内容。初次构建需要网络、完整 JDK 和数 GB 可用空间。仅在 Ubuntu 24.04 x86_64、GNOME/X11、JDK 21 环境实测。Debian、Arch 提供安装建议，尚未逐一实机验证。

## 1　准备依赖

以下命令包括可选的扫码登录、中文字体和登录记忆依赖。已有兼容的 Secret Service 时不必另装 GNOME Keyring。

**Ubuntu 24.04**

```bash
sudo apt update
sudo apt install git git-lfs curl openjdk-21-jdk python3 python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-secret-1 gnome-keyring fonts-noto-cjk
```

**Debian 12 / 13**

```bash
sudo apt update
sudo apt install git git-lfs curl default-jdk python3 python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-secret-1 gnome-keyring fonts-noto-cjk
```

**Arch Linux**

```bash
sudo pacman -Syu --needed git git-lfs curl jdk21-openjdk python python-gobject gtk3 webkit2gtk-4.1 libsecret gnome-keyring noto-fonts-cjk
```

需要 JDK 17 或更高版本，推荐 21。若系统同时安装了多个 Java 版本，先将 `JAVA_HOME` 指向含 `javac`、`jlink` 和 `jpackage` 的 JDK 目录。WebKitGTK 与 libsecret 接口通过 `/usr/bin/python3` 加载。

## 2　下载和安装

退出正在运行的 MeloX，使用普通用户执行以下命令。建议先查看 [安装器](install.py)、[依赖准备脚本](prefetch.py) 和 [修改记录](NOTICE.md)。已下载 ZIP 时，解压并进入有 `install.py` 的目录，跳过前两行。

```bash
git clone https://github.com/1aStlY/MeloX-Linux-Patches.git
cd MeloX-Linux-Patches
python3 install.py --check
python3 install.py --preset --prefetch
```

从应用菜单打开 **MeloX（Linux 增强版）**，或在终端执行

```bash
~/.local/bin/melox-patched
```

- `--check` 离线核对补丁和本机工具。缺少可选登录组件时会提示。
- `--prefetch` 使用 curl 按 [依赖清单](dependencies.sha256) 下载并核对 SHA-256，然后用本地依赖离线编译。缓存默认存放在 `~/.cache/melox-patches/`。网络中断可重新执行相同命令。若偏好由 Gradle 直接解析依赖，去掉这个参数。
- `--preset` 只对尚不存在的配置文件写入舒适预设。希望完全沿用原项目偏好时，运行 `python3 install.py`。不会自动同意服务条款或启用账号保存。
- 增强版安装在 `~/.local/opt/melox-patches/`，有独立的菜单项和命令。它与已有 MeloX **共享 `~/.melox` 用户数据**，请勿同时运行。不覆盖名为 `melox` 的原启动器。
- 版本固定在上游提交 `a9879162592bb86398d440a6956e0e64a78e51b2`。若安装中断，修复原因后重新运行即可。安装器只会在构建和解码器校验成功后切换自己的启动入口。

## 3　使用

| 功能 | 操作 |
| --- | --- |
| 主窗口 | 由桌面环境管理标题栏和边框。GNOME 下双击标题栏切换最大化，按住标题栏下拉可还原。 |
| 界面缩放 | 设置 → 通用 → 界面缩放。可选 100%、150%、175%，窄窗会自动下调。 |
| 沉浸模式 | 设置 → 通用 → 外观 → 沉浸式播放。舒适预设关闭自动沉浸。 |
| 双行悬浮歌词 | 设置 → 播放 → 悬浮窗歌词。拖文字移动，拖两侧调宽，× 只关闭歌词。第二行可显示译文、音译或下一句。 |
| 舒适预设 | 动态背景 30 FPS、悬浮歌词 24 sp、主歌词 112% 和无损音质偏好。可用音质由音源、账号权限和设备决定。 |

### 网易云登录与隐私

1. 在本应用内打开「登录网易云音乐 → 扫码登录」。使用手机网易云音乐扫码，确认后在官网窗口选择「用于 MeloX」。独立的临时 WebKitGTK 页面不导入你常用浏览器的账号资料。
2. 只有在可信任的个人设备上才建议勾选「在这台电脑上记住网易云登录」。可在扫码页或「设置 → 通用」切换。每台新设备首次都需要单独授权。
3. 开启后，应用将验证通过的网易云主账号会话放进系统默认密钥环。普通登录选项文件只记录开关、随机标识与状态。关闭选项会清除保存的凭据，已登录的当前进程仍可继续使用。主动退出账号会同时结束当前会话。
4. 如果系统密钥环已锁定，先解锁再重启。删除未完成时，应用会标记为待清理并停止恢复旧会话。授权过期或服务要求额外验证时仍需重新登录。不要分享登录凭据、密钥环或个人数据目录。

## 构建选项与排错

```bash
# 仅生成打好补丁的源码，目标目录必须尚不存在
python3 install.py --prepare ./build/source

# 构建并跑回归测试，生成本机可执行目录，不创建菜单或快捷方式
python3 install.py --prefetch --test --build-only ./build/MeloX
./build/MeloX/AppRun

# 使用 Gradle 自行下载时，可把不含密码的 HTTP_PROXY / HTTPS_PROXY 传给 Java
python3 install.py --env-proxy --preset

# 已完整下载预取缓存、保留了带 Git 记录及解码器的上游源码时，彻底离线重建
python3 install.py --source ./build/source --offline --prefetch --test

# 也可以复用现有 Gradle 缓存和同版本的本地安装
MELOX_GRADLE=/path/to/gradle-9.5.1/bin/gradle python3 install.py --offline --source /path/to/MeloX-Linux --test
```

- **下载失败**　GitHub、Git LFS、Gradle、Maven Central、Google Maven 和 JitPack 均可能需要网络访问。Gradle 依赖的 HTTPS 连接偶尔中断时，可重试并复用下载缓存。证书错误请检查系统时间、代理和 Java 信任库，不要关闭证书校验。
- **解码器校验失败**　安装器需要上游锁定的 172,690,600 字节 Linux 解码器，Git LFS 指针文件不能代替它。使用 `--source` 时，本地仓库需有固定提交及已还原的文件。该选项从 Git 提交取源码，忽略工作区源码改动。
- **临时目录或内存不足**　可把 `TMPDIR` 指向有足够空间、允许执行程序的目录。用 `--heap 2g` 或 `--heap 4g` 调整默认 3 GiB 的构建堆上限。Gradle 自身还会在用户缓存目录存储依赖。
- **窗口行为**　在 Wayland、平铺式窗口管理器和自定义桌面主题上，置顶、跨屏移动与窗口装饰可能有差异。需要图形桌面和可用的图形、音频系统库。此补丁不提供 ARM、macOS 或 Windows 版本。

## 更新与卸载

Git 克隆的补丁仓库可执行 `git pull --ff-only`，再运行安装命令。移除增强版前，如需清理登录记忆，先在应用内关闭该选项，确认清除后完全退出。只移除以下增强版专用路径即可，保留共享的个人数据目录。

- `~/.local/bin/melox-patched`
- `~/.local/share/applications/melox-patched.desktop`
- `~/.local/opt/melox-patches/`

## 许可与范围

补丁和安装脚本沿用 GNU GPL 第 3 版。详见 [LICENSE](LICENSE) 与 [修改声明](NOTICE.md)。保留原项目署名、版权与免责声明。本仓库不打包上游的字体、品牌图、FFmpeg、JVM 和第三方库。若另行发布成品，请先核实各项授权及对应源码义务。请遵守音乐服务条款及内容版权要求。

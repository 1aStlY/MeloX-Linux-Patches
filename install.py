#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 1aStlY and contributors. No warranty.
"""Build the independent Linux patch set in a fresh directory without root."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
UPSTREAM = "https://github.com/MeloX-Third/MeloX-Linux.git"
BASE = "a9879162592bb86398d440a6956e0e64a78e51b2"
DECODER = "desktop/src/main/resources/decoder/ffmpeg"
SERIES = ("0001-netease-qr", "0002-comfort", "0003-window",
          "0004-native-frame", "0005-remember-login")
MARKER = "MeloX-Linux-Patches / 1aStlY / v1"
HOME = Path.home()

def check(ok, message):
    if not ok:
        raise SystemExit("安装中止 · " + message)

def run(*args, cwd=None, capture=False, env=None):
    p = subprocess.run(list(map(str, args)), cwd=cwd, env=env, check=True, text=True,
                       stdout=subprocess.PIPE if capture else None)
    return p.stdout.strip() if capture else None

def verify():
    entries = {}
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split("  ", 1)
        check(not Path(filename).is_absolute() and ".." not in Path(filename).parts, "清单路径无效")
        entries[filename] = digest
    for filename in ["LICENSE", "NOTICE.md", "install.py", "launch.sh", "prefetch.py", "dependencies.sha256",
                     "presets/display.properties", "presets/playback.properties",
                     *["patches/" + key + ".patch" for key in SERIES]]:
        path = HERE / filename
        check(path.is_file() and not path.is_symlink(), "缺少安装文件 " + filename)
        check(hashlib.sha256(path.read_bytes()).hexdigest() == entries.get(filename),
              "文件校验失败 " + filename)
    print("安装文件和五个补丁校验通过。", flush=True)

def prerequisites(args):
    check(sys.platform == "linux" and platform.machine().lower() in ("x86_64", "amd64"),
          "此版本需要 x86_64 Linux。")
    check(shutil.which("git"), "请安装 Git。")
    if not args.source:
        check(shutil.which("git-lfs"), "请安装 git-lfs。")
    if args.prepare:
        return
    jdk = os.getenv("JAVA_HOME")
    if not jdk:
        check(shutil.which("javac"), "请安装完整的 JDK 21。")
        jdk = Path(shutil.which("javac")).resolve().parent.parent
    jdk = Path(jdk).resolve()
    for binary in ("java", "javac", "jlink", "jpackage"):
        check(os.access(jdk / "bin" / binary, os.X_OK), "缺少 JDK 工具 " + binary)
    os.environ["JAVA_HOME"] = str(jdk)
    os.environ["PATH"] = str(jdk / "bin") + os.pathsep + os.environ.get("PATH", "")
    ver = run("javac", "-version", capture=True).split()[-1].split(".")[0]
    check(ver.isdigit() and int(ver) >= 17, "需要 JDK 17 或更高版本，推荐 21。")
    print("JDK", ver, "·", jdk)
    for dep, version, title in [("WebKit2", "4.1", "扫码登录"), ("Secret", "1", "记住登录")]:
        cmd = ["/usr/bin/python3", "-I", "-c",
               "import gi; gi.require_version(%r, %r); from gi.repository import %s" % (dep, version, dep)]
        ok = Path(cmd[0]).is_file() and subprocess.run(cmd, stderr=subprocess.DEVNULL).returncode == 0
        print(title + (" · 已找到接口" if ok else " · 依赖缺失，可按 README 补装后再启动"))
    if not args.build_only:
        check(os.geteuid() != 0, "请以普通用户运行，无需 sudo。")

def prepare(src, args):
    print("获取固定版本", BASE, flush=True)
    src.mkdir(parents=True, exist_ok=False)
    def git(*params, **kw):
        return run("git", *params, cwd=src, **kw)
    git("init", "-q")
    if args.source:
        upstream = args.source.expanduser().resolve()
        check((upstream / DECODER).is_file(), "本地上游工作区缺少 FFmpeg。")
        git("fetch", "--depth=1", "--no-tags", str(upstream), BASE)
    else:
        git("remote", "add", "origin", UPSTREAM)
        git("lfs", "install", "--local", "--skip-smudge")
        git("fetch", "--depth=1", "--no-tags", "origin", BASE)
    git("checkout", "-q", "--detach", "FETCH_HEAD", env=dict(os.environ, GIT_LFS_SKIP_SMUDGE="1"))
    check(git("rev-parse", "HEAD", capture=True) == BASE, "上游版本不符。")
    if args.source:
        shutil.copyfile(upstream / DECODER, src / DECODER)
    else:
        git("lfs", "pull", "origin", "--include=" + DECODER, "--exclude=")
    check((src / "LICENSE").read_bytes() == (HERE / "LICENSE").read_bytes(), "上游许可文本不一致。")
    run(sys.executable, "tools/verify_linux_decoder.py", "--root", ".", cwd=src)
    for item in SERIES:
        path = HERE / "patches" / (item + ".patch")
        print("应用", item, flush=True)
        git("apply", "--check", path)
        git("apply", "--whitespace=error-all", path)
    shutil.copyfile(HERE / "NOTICE.md", src / "PATCHES.md")
    readme = src / "README.md"
    readme.write_text("> **非官方修改版** · 1aStlY · 2026-12-23 · GPL-3.0-only · "
                      "[修改说明](PATCHES.md)\n\n" + readme.read_text())
    print("已准备修改版源码", src, flush=True)

def gradle_proxy():
    """Forward only explicit HTTP proxies. Never put credentials in JVM arguments."""
    from urllib.parse import urlsplit
    import re
    params = []
    for proto in ("http", "https"):
        raw = os.getenv(proto + "_proxy") or os.getenv(proto.upper() + "_PROXY")
        if not raw:
            continue
        proxy = urlsplit(raw)
        check(proxy.scheme == "http" and proxy.hostname and proxy.username is None and
              proxy.password is None and re.fullmatch(r"[A-Za-z0-9.:-]+", proxy.hostname)
              and proxy.path in ("", "/") and not proxy.query and not proxy.fragment,
              "--env-proxy 只接受无账号密码的 HTTP 代理。")
        params += [f"-D{proto}.proxyHost={proxy.hostname}", f"-D{proto}.proxyPort={proxy.port or 80}"]
    check(params, "未设置 HTTP_PROXY 或 HTTPS_PROXY。")
    bypass = ["localhost", "127.*", "[::1]"]
    for entry in (os.getenv("no_proxy") or os.getenv("NO_PROXY", "")).split(","):
        host = entry.strip()
        if re.fullmatch(r"[A-Za-z0-9.*-]+", host):
            bypass.extend([host.lstrip("."), "*" + host] if host.startswith(".") else [host])
    # GRADLE_OPTS is parsed by the wrapper shell; only validated host and port go there.
    os.environ["GRADLE_OPTS"] = " ".join([os.getenv("GRADLE_OPTS", ""), *params]).strip()
    return params + ["-Dhttp.nonProxyHosts=" + "|".join(bypass)]

def build(src, args):
    exe = os.getenv("MELOX_GRADLE")
    gradle = str(Path(exe).expanduser().resolve()) if exe else str(src / "gradlew")
    if exe:
        check("Gradle 9.5.1" in run(gradle, "--version", capture=True, cwd=src),
              "MELOX_GRADLE 必须指向 Gradle 9.5.1 可执行文件。")
    flags = ["--no-daemon", "--max-workers=2", "--console=plain",
             "-Dorg.gradle.jvmargs=-Xmx" + args.heap + " -Dfile.encoding=UTF-8"]
    if args.prefetch:
        from prefetch import prefetch, configure
        m2, archive = prefetch(HERE / "dependencies.sha256", args.offline, not exe)
        flags.extend(["-I", str(configure(src, m2, archive, not exe))])
    elif args.env_proxy:
        flags.extend(gradle_proxy())
    if args.offline or args.prefetch:
        flags.append("--offline")
    tasks = [":desktop:packageAppImage"]
    if args.test:
        # Give the test JVM a clean profile. Never use an existing account for tests.
        test_config = src / "isolated-tests.init.gradle"
        test_config.write_text("""allprojects {
    tasks.withType(Test).configureEach {
        systemProperty 'user.home', new File(buildDir, 'patch-tests-home').absolutePath
    }
}
""")
        flags.extend(["-I", str(test_config)])
        tasks += [":shared:desktopTest"]
        for case in ["melox.layout.MeloXDesktop*GeometryTest", "melox.settings.DesktopShellLayoutTest",
                     "melox.account.NeteaseAccountLifecycleTest", "melox.account.LinuxNeteaseLoginTest"]:
            tasks += ["--tests", case]
        tasks += [":desktop:desktopTest"]
        for case in ["melox.ui.desktop.DesktopReadingScaleTest", "melox.ui.desktop.NeteaseWebSignInTest",
                     "melox.ui.screens.FloatingLyricsTest", "melox.ui.screens.LinuxFloatingLyricsTest"]:
            tasks += ["--tests", case]
    run(gradle, *flags, *tasks, cwd=src)
    image = src / "desktop/build/compose/binaries/main/app/MeloX"
    run(sys.executable, "tools/verify_linux_decoder.py", "--root", ".", "--artifact", image, cwd=src)
    launcher = image / "lib/runtime/bin/java"
    if not launcher.exists():
        launcher.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(os.environ["JAVA_HOME"]) / "bin/java", launcher)
    run(launcher, "-version", cwd=src)
    shutil.copyfile(HERE / "launch.sh", image / "AppRun")
    (image / "AppRun").chmod(0o755)
    shutil.copyfile(src / "desktop/src/main/resources/branding/melox-windows.png", image / "melox.png")
    for name in ("LICENSE", "NOTICE.md"):
        shutil.copyfile(HERE / name, image / name)
    (image / ".melox-patches").write_text(MARKER + "\n")
    return image

def install(image, args):
    if args.build_only:
        out = args.build_only.expanduser().resolve()
        check(not out.exists(), "输出目录已存在。")
        shutil.copytree(image, out, symlinks=True)
        print("已生成本机目录，启动文件", out / "AppRun")
        return
    root = HOME / ".local/opt/melox-patches"
    shortcut = HOME / ".local/bin/melox-patched"
    desktop = HOME / ".local/share/applications/melox-patched.desktop"
    for path in [root, shortcut.parent, desktop.parent]:
        path.mkdir(parents=True, exist_ok=True)
    current = root / "current"
    check(not any(c in str(HOME) for c in ['%', '"', '\n', '\r', '\\', '$', chr(96), ':']),
          "该主目录名不适合桌面启动器，请使用 --build-only。")
    check(not os.path.lexists(shortcut) or (shortcut.is_symlink() and
          os.readlink(shortcut) == str(current / "AppRun")), "命令入口已被其他程序使用。")
    check(not os.path.lexists(desktop) or (not desktop.is_symlink() and desktop.is_file() and
          "X-MeloX-Patches=true" in desktop.read_text().splitlines()), "桌面入口已被其他程序使用。")
    if os.path.lexists(current):
        check(current.is_symlink() and current.resolve().parent == root.resolve() and
              (current / ".melox-patches").read_text().strip() == MARKER,
              "现有 current 不是本安装器生成的目录。")
    version = hashlib.sha256((HERE / "SHA256SUMS").read_bytes()).hexdigest()[:12]
    target = root / ("release-" + version)
    with tempfile.TemporaryDirectory(dir=root, prefix=".stage-") as staging:
        stage = Path(staging)
        if not target.exists():
            shutil.copytree(image, stage / "app", symlinks=True)
            (stage / "app").rename(target)
        check(not target.is_symlink() and (target / ".melox-patches").read_text().strip() == MARKER
              and os.access(target / "AppRun", os.X_OK), "安装目录冲突。")
        (stage / "link").symlink_to(target.name)
        (stage / "link").replace(current)
    if not shortcut.is_symlink():
        shortcut.symlink_to(current / "AppRun")
    entry = ('[Desktop Entry]\nType=Application\nName=MeloX (Linux patches)\n'
             'Name[zh_CN]=MeloX（Linux 增强版）\nTerminal=false\nCategories=AudioVideo;Audio;Player;\n'
             'StartupWMClass=melox.MainKt\nX-MeloX-Patches=true\n'
             f'Exec="{shortcut}"\nIcon={current}/melox.png\n')
    with tempfile.NamedTemporaryFile(mode="w", dir=desktop.parent, delete=False) as tmp:
        tmp.write(entry)
    Path(tmp.name).chmod(0o644)
    Path(tmp.name).replace(desktop)
    if args.preset:
        config = HOME / ".melox"
        config.mkdir(exist_ok=True)
        for file, key in [("display", "app_settings"), ("playback", "playback")]:
            dest = config / ("prefs_melox_" + key + ".properties")
            try:
                with dest.open("xb") as handle:
                    handle.write((HERE / "presets" / (file + ".properties")).read_bytes())
            except FileExistsError:
                print("跳过已有配置", dest.name)
    print("已安装。可在应用菜单搜索 MeloX（Linux 增强版），或执行", shortcut)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="检查文件和环境，不构建或安装")
    mode.add_argument("--prepare", type=Path, metavar="DIR", help="仅在新目录准备打好补丁的源码")
    mode.add_argument("--build-only", type=Path, metavar="DIR", help="在新目录生成本机可运行版本，不安装")
    ap.add_argument("--source", type=Path, metavar="REPO", help="复用含固定提交和完整解码器的本地 Git 仓库")
    ap.add_argument("--offline", action="store_true", help="禁止 Gradle 解析在线依赖，需缓存与 --source")
    ap.add_argument("--prefetch", action="store_true", help="用 curl 预取和校验锁定的依赖，再离线编译")
    ap.add_argument("--env-proxy", action="store_true", help="将无密码的 HTTP(S)_PROXY 传给 Gradle")
    ap.add_argument("--preset", action="store_true", help="只在配置文件不存在时写入舒适显示与无损偏好")
    ap.add_argument("--test", action="store_true", help="构建时运行登录、歌词、布局回归测试")
    ap.add_argument("--heap", choices=("2g", "3g", "4g"), default="3g", help="Gradle 堆内存上限")
    args = ap.parse_args()
    check(not (args.prefetch and args.env_proxy), "--prefetch 依靠 curl 自带的代理支持，无需 --env-proxy。")
    check(not args.offline or args.source, "--offline 需要 --source。")
    check(not args.offline or args.prepare or args.prefetch or os.getenv("MELOX_GRADLE"),
          "离线构建请指定 MELOX_GRADLE，避免 Wrapper 尝试联网。")
    check(not args.preset or not (args.prepare or args.build_only), "--preset 仅用于安装。")
    verify()
    prerequisites(args)
    if args.check:
        return
    if args.prepare:
        prepare(args.prepare.expanduser().resolve(), args)
        return
    with tempfile.TemporaryDirectory(prefix="melox-build-") as temporary:
        src = Path(temporary) / "source"
        prepare(src, args)
        install(build(src, args), args)

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit("安装未完成 · " + str(error))

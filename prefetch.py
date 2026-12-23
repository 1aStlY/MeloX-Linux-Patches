# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 1aStlY and contributors.
"""Optional, HTTPS-only prefetch for the pinned Linux build; no server or background job."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time

ORIGINS = {
    "central": "https://repo.maven.apache.org/maven2/",
    "google": "https://dl.google.com/dl/android/maven2/",
    "jitpack": "https://jitpack.io/",
    "plugins": "https://plugins.gradle.org/m2/",
}
GRADLE = "gradle-9.5.1-bin.zip"
GRADLE_SHA = "bafc141b619ad6350fd975fc903156dd5c151998cc8b058e8c1044ab5f7b031f"

def matches(path, expected):
    if not path.is_file() or path.is_symlink():
        return False
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest() == expected

def download(target, urls, expected, offline):
    if matches(target, expected):
        return
    if offline:
        raise OSError("离线缓存缺失或校验失败 " + target.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".download-") as temporary:
        tmp = Path(temporary) / "artifact"
        for url in urls:
            reason = "连接失败"
            cmd = ["curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                   "--connect-timeout", "15", "--max-time", "360", "--retry", "2",
                   "--retry-delay", "1", "--output", str(tmp), url]
            for attempt in range(3):
                result = subprocess.run(cmd, stderr=subprocess.PIPE)
                if result.returncode == 0:
                    if matches(tmp, expected):
                        tmp.replace(target)
                        return
                    reason = "SHA-256 不匹配"
                    break
                reason = f"curl 退出码 {result.returncode}"
                if result.returncode not in (5, 6, 7, 18, 35, 52, 55, 56, 92) or attempt == 2:
                    break
                time.sleep(2 ** attempt)
    raise OSError(target.name + " · " + reason + "，请核对网络和依赖来源，稍后重新运行。")

def prefetch(lock, offline=False, wrapper=True):
    if not offline and not shutil.which("curl"):
        raise OSError("使用 --prefetch 需要 curl。")
    root = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache").resolve() / "melox-patches"
    m2 = root / hashlib.sha256(lock.read_bytes()).hexdigest()[:16] / "maven"
    records = {}
    for line in lock.read_text().splitlines():
        sha, coordinate = line.split("  ", 1)
        origin, path = coordinate.split("/", 1)
        if (origin not in ORIGINS or not re.fullmatch(r"[0-9a-f]{64}", sha)
                or not re.fullmatch(r"[A-Za-z0-9.+_-]+(?:/[A-Za-z0-9.+_-]+)+", path)
                or any(p in ("..", ".") for p in path.split("/")) or path in records):
            raise OSError("无效的依赖清单条目")
        urls = [ORIGINS[origin] + path]
        if origin == "plugins":
            urls.append(ORIGINS["central"] + path)
        records[path] = (m2 / path, urls, sha, offline)
    print(f"校验并准备 {len(records)} 个构建文件，可复用完整下载。", flush=True)
    failures = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(download, *row) for row in records.values()]
        for i, task in enumerate(as_completed(tasks), 1):
            try:
                task.result()
            except OSError as error:
                failures.append(str(error))
            if i % 50 == 0 or i == len(tasks):
                print(f"{i}/{len(tasks)} · {len(failures)} 个失败", flush=True)
    if failures:
        raise OSError("\n".join(failures[:8]))
    if wrapper:
        download(root / GRADLE, [h + GRADLE for h in
                 ("https://services.gradle.org/distributions/", "https://downloads.gradle.org/distributions/")],
                 GRADLE_SHA, offline)
    return m2, root / GRADLE

def configure(src, m2, archive, wrapper):
    if wrapper:
        props = src / "gradle/wrapper/gradle-wrapper.properties"
        lines = props.read_text().splitlines()
        if "distributionSha256Sum=" + GRADLE_SHA not in lines:
            raise OSError("上游 Gradle 校验值与锁定版本不一致。")
        props.write_text("\n".join(("distributionUrl=" + archive.as_uri())
                                   if l.startswith("distributionUrl=") else l for l in lines) + "\n")
    init = src / "verified-repos.init.gradle"
    init.write_text("""settingsEvaluated { settings ->
    [settings.pluginManagement.repositories, settings.dependencyResolutionManagement.repositories].each { repos ->
        repos.clear()
        repos.maven { url = new URI('""" + m2.as_uri().replace("'", "%27") + """') }
    }
}
""")
    return init

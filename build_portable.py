# -*- coding: utf-8 -*-
"""构建 MC-Launcher 便携版（PyInstaller one-dir + zip）。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
import zipfile

APP_DIR = os.path.dirname(os.path.abspath(__file__))
APP_NAME = "MC-Launcher"
EXE_NAME = f"{APP_NAME}.exe"
EXE_PATH = os.path.join(APP_DIR, EXE_NAME)
INTERNAL_DIR = os.path.join(APP_DIR, "_internal")
WORK_DIR = os.path.join(APP_DIR, "build")
RELEASE_DIR = os.path.join(APP_DIR, "release")
VERSION = "2.0.0"
STAMP = time.strftime("%Y%m%d-%H%M%S")
DIST_ROOT = os.path.join(WORK_DIR, f"dist-{STAMP}")
DIST_DIR = os.path.join(DIST_ROOT, APP_NAME)


def move_stale_artifacts() -> None:
    """把上次构建残留移到 build 下，避免 PyInstaller 触发批量删除。"""
    os.makedirs(WORK_DIR, exist_ok=True)
    for name in (APP_NAME, "MCBoots-Launcher"):
        stale = os.path.join(APP_DIR, name)
        if os.path.isdir(stale):
            os.rename(stale, os.path.join(WORK_DIR, f"stale-{name}-{STAMP}"))


def run_build() -> None:
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onedir", "--windowed",
        "--name", APP_NAME,
        "--distpath", DIST_ROOT,
        "--workpath", WORK_DIR,
        "--specpath", WORK_DIR,
        "--exclude-module", "PySide6.QtWebEngineCore",
        "--exclude-module", "PySide6.QtWebEngineWidgets",
        "--exclude-module", "PySide6.QtPdf",
        "--exclude-module", "PySide6.QtPdfWidgets",
        "--exclude-module", "tkinter",
        "--exclude-module", "customtkinter",
        os.path.join(APP_DIR, "pcl_launcher.py"),
    ]
    print("[*] 执行:", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=APP_DIR, check=True)


def install_to_root() -> None:
    """把 one-dir 产物放到项目根目录，使其直接使用已有的 .minecraft。"""
    dist_exe = os.path.join(DIST_DIR, EXE_NAME)
    dist_internal = os.path.join(DIST_DIR, "_internal")
    if not os.path.isfile(dist_exe) or not os.path.isdir(dist_internal):
        raise SystemExit(f"构建产物不完整：{DIST_DIR}")

    if os.path.isfile(EXE_PATH):
        os.replace(EXE_PATH, os.path.join(WORK_DIR, f"previous-{STAMP}.exe"))
    if os.path.isdir(INTERNAL_DIR):
        os.rename(INTERNAL_DIR, os.path.join(WORK_DIR, f"previous-internal-{STAMP}"))
    shutil.move(dist_exe, EXE_PATH)
    shutil.move(dist_internal, INTERNAL_DIR)
    for path in (DIST_DIR, DIST_ROOT):
        try:
            os.rmdir(path)
        except OSError:
            pass


def make_zip() -> str:
    os.makedirs(RELEASE_DIR, exist_ok=True)
    zip_path = os.path.join(
        RELEASE_DIR, f"{APP_NAME}-v{VERSION}-portable.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as archive:
        archive.write(EXE_PATH, EXE_NAME)
        for root, _dirs, files in os.walk(INTERNAL_DIR):
            for filename in files:
                full = os.path.join(root, filename)
                relative = os.path.relpath(full, APP_DIR)
                archive.write(full, relative)
        jar = os.path.join(APP_DIR, "authlib-injector.jar")
        if os.path.isfile(jar):
            archive.write(jar, "authlib-injector.jar")
        archive.writestr(".minecraft/", "")
    return zip_path


def main() -> None:
    if not os.path.isfile(os.path.join(APP_DIR, "pcl_launcher.py")):
        raise SystemExit("未找到 pcl_launcher.py，请在项目目录运行本脚本")
    move_stale_artifacts()
    run_build()
    install_to_root()
    if not os.path.isfile(EXE_PATH):
        raise SystemExit("构建失败：未生成 exe")
    path = make_zip()
    size_mb = os.path.getsize(path) / 1024 / 1024
    print(f"[+] 便携版压缩包：{path}（{size_mb:.1f} MB）")
    print(f"[+] 可执行文件：{EXE_PATH}")
    print("[提示] 压缩包不含 .minecraft 游戏数据；解压后将已有 .minecraft "
          "放到 exe 同级目录即可保留版本、Mod 和存档。")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""MC-Launcher 启动器核心逻辑：配置、账户、认证、版本安装、Modrinth。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import minecraft_launcher_lib as mll
import requests

APP_TITLE = "MC-Launcher"
APP_VERSION = "2.0.0"
AUTHLIB_JAR_NAME = "authlib-injector.jar"
MODRINTH_API = "https://api.modrinth.com/v2"
MODRINTH_UA = "MC-Launcher/2.0.0 (https://github.com/)"
DEFAULT_REDIRECT_URI = "http://127.0.0.1:19198/callback"


def get_app_dir() -> str:
    """程序所在目录，兼容脚本运行与 PyInstaller 打包。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


APP_DIR = get_app_dir()
MC_DIR = os.path.join(APP_DIR, ".minecraft")
CONFIG_FILE = os.path.join(APP_DIR, "launcher_config.json")
LEGACY_SETTINGS = os.path.join(APP_DIR, "launcher_settings.json")
AUTHLIB_JAR = os.path.join(APP_DIR, AUTHLIB_JAR_NAME)
MODS_DIR = os.path.join(MC_DIR, "mods")
SHADER_DIR = os.path.join(MC_DIR, "shaderpacks")
RESOURCEPACK_DIR = os.path.join(MC_DIR, "resourcepacks")

LOADERS = ["", "fabric", "forge", "neoforge", "quilt"]
LOADER_NAMES = {
    "": "原版",
    "fabric": "Fabric",
    "forge": "Forge",
    "neoforge": "NeoForge",
    "quilt": "Quilt",
}

DEFAULT_CONFIG = {
    "theme": "light",
    "memory_mb": 4096,
    "java_path": "",
    "selected_version": "",
    "selected_loader": "",
    "ms_client_id": "",
    "ms_redirect_uri": DEFAULT_REDIRECT_URI,
    "accounts": [],
    "current_account_id": "",
}


# ==================== 配置 ====================
def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if os.path.isfile(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    else:
        # 从旧版设置迁移用户名
        try:
            with open(LEGACY_SETTINGS, "r", encoding="utf-8") as f:
                old = json.load(f)
            name = str(old.get("username", "")).strip()
            if name:
                cfg["accounts"] = [make_offline_account(name)]
                cfg["current_account_id"] = cfg["accounts"][0]["id"]
        except Exception:
            pass
    if not isinstance(cfg.get("accounts"), list):
        cfg["accounts"] = []
    return cfg


def save_config(cfg: dict) -> None:
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_FILE)


# ==================== 账户工具 ====================
def offline_uuid(name: str) -> str:
    digest = hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest()
    b = bytearray(digest)
    b[6] = (b[6] & 0x0F) | 0x30
    b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))


def valid_username(name: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_]{1,16}", name.strip()))


def make_offline_account(name: str) -> dict:
    return {
        "id": uuid.uuid4().hex,
        "type": "offline",
        "username": name.strip(),
        "uuid": offline_uuid(name.strip()),
        "token": "0",
        "server": "",
        "refresh_token": "",
        "saved_at": 0,
    }


def make_external_account(name: str, server: str) -> dict:
    return {
        "id": uuid.uuid4().hex,
        "type": "external",
        "username": name.strip(),
        "uuid": offline_uuid(name.strip()),
        "token": "0",
        "server": server.strip().rstrip("/"),
        "refresh_token": "",
        "saved_at": 0,
    }


def make_microsoft_account(profile: dict) -> dict:
    return {
        "id": uuid.uuid4().hex,
        "type": "microsoft",
        "username": profile["name"],
        "uuid": profile["id"],
        "token": profile["access_token"],
        "refresh_token": profile.get("refresh_token", ""),
        "server": "",
        "saved_at": time.time(),
    }


def get_account(cfg: dict, account_id: str) -> dict | None:
    for acc in cfg.get("accounts", []):
        if acc.get("id") == account_id:
            return acc
    return None


def current_account(cfg: dict) -> dict | None:
    acc = get_account(cfg, cfg.get("current_account_id", ""))
    return acc or (cfg["accounts"][0] if cfg.get("accounts") else None)


def account_label(acc: dict) -> str:
    names = {"offline": "离线", "external": "外置", "microsoft": "微软"}
    return f"{names.get(acc.get('type'), '未知')} · {acc.get('username', '?')}"


# ==================== 认证 ====================
def authenticate_external(server: str, username: str, password: str) -> tuple[str, str, str]:
    """返回 (name, uuid, token)。密码仅保存在内存中，不写入配置。"""
    r = requests.post(
        f"{server.rstrip('/')}/authserver/authenticate",
        json={
            "username": username,
            "password": password,
            "clientToken": uuid.uuid4().hex,
            "requestUser": True,
        },
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    profile = data.get("selectedProfile") or data.get("availableProfiles", [{}])[0]
    return profile["name"], profile["id"], data["accessToken"]


class AuthCallbackServer:
    """本地回调服务器，捕获微软登录的 authorization code。"""

    def __init__(self, redirect_uri: str, expected_state: str):
        parts = urlsplit(redirect_uri)
        self.host = parts.hostname or "127.0.0.1"
        self.port = parts.port or 80
        self.path = parts.path or "/"
        self.expected_state = expected_state
        self.code: str | None = None
        self.error: str | None = None
        self.event = threading.Event()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                query = parse_qs(urlsplit(self.path).query)
                state = query.get("state", [""])[0]
                code = query.get("code", [""])[0]
                if state != outer.expected_state:
                    outer.error = "state 校验失败，请重新登录"
                elif code:
                    outer.code = code
                else:
                    outer.error = query.get("error_description", ["登录被取消"])[0]
                body = (
                    "<html><head><meta charset='utf-8'><title>MC-Launcher</title></head>"
                    "<body style='font-family:sans-serif;text-align:center;padding:60px'>"
                    "<h2>登录完成</h2><p>你可以关闭此页面，回到启动器。</p></body></html>"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                outer.event.set()

            def log_message(self, *_args):
                pass

        self.server = ThreadingHTTPServer((self.host, self.port), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self):
        self.thread.start()

    def wait(self, timeout: int = 300) -> str:
        if not self.event.wait(timeout):
            raise TimeoutError("等待浏览器授权超时（5 分钟）")
        self.server.shutdown()
        if self.error:
            raise RuntimeError(self.error)
        if not self.code:
            raise RuntimeError("未获取到授权码")
        return self.code

    def close(self):
        try:
            self.server.shutdown()
            self.server.server_close()
        except Exception:
            pass


def ms_login_start(client_id: str, redirect_uri: str):
    """返回 (登录网址, AuthCallbackServer, code_verifier)。"""
    from minecraft_launcher_lib.microsoft_account import get_secure_login_data

    url, state, verifier = get_secure_login_data(client_id, redirect_uri)
    server = AuthCallbackServer(redirect_uri, state)
    server.start()
    return url, server, verifier


def ms_login_complete(client_id: str, redirect_uri: str, code: str, verifier: str) -> dict:
    from minecraft_launcher_lib.microsoft_account import complete_login

    return complete_login(client_id, None, redirect_uri, code, verifier)


def ms_refresh(account: dict, client_id: str, redirect_uri: str) -> dict:
    from minecraft_launcher_lib.microsoft_account import complete_refresh

    return complete_refresh(client_id, None, redirect_uri, account["refresh_token"])


def account_needs_refresh(account: dict) -> bool:
    if account.get("type") != "microsoft":
        return False
    if not account.get("refresh_token"):
        return True
    return time.time() - float(account.get("saved_at") or 0) > 60 * 60


# ==================== 版本管理 ====================
def installed_versions() -> list[dict]:
    return mll.utils.get_installed_versions(MC_DIR)


def online_versions() -> list[dict]:
    return mll.utils.get_version_list()


def install_version(version: str, loader: str, callback: dict,
                    java: str | None = None) -> str:
    if loader:
        mod_loader = mll.mod_loader.get_mod_loader(loader)
        return mod_loader.install(version, MC_DIR, callback=callback, java=java or None)
    mll.install.install_minecraft_version(version, MC_DIR, callback)
    return version


def build_launch_options(account: dict, memory_mb: int, java_path: str,
                         password: str = "") -> dict:
    """根据账户类型构造启动参数。微软令牌刷新需在调用前完成。"""
    if account["type"] == "external":
        name, uid, token = authenticate_external(
            account["server"], account["username"], password)
    else:
        name, uid, token = account["username"], account["uuid"], account.get("token", "0")

    options = {
        "username": name,
        "uuid": uid,
        "token": token,
        "jvmArguments": [f"-Xmx{memory_mb}M", f"-Xms{memory_mb}M"],
        "launcherName": APP_TITLE,
        "launcherVersion": APP_VERSION,
    }
    if java_path:
        options["executablePath"] = java_path
    if account["type"] == "external" and os.path.isfile(AUTHLIB_JAR):
        options["jvmArguments"].append(
            f"-javaagent:{AUTHLIB_JAR}={account['server']}")
    return options


# ==================== Modrinth ====================
def search_projects(query: str, project_type: str = "mod",
                    game_version: str = "", loader: str = "",
                    limit: int = 30) -> list[dict]:
    """通用 Modrinth 搜索，project_type 支持 mod / shader / resourcepack。"""
    facets: list[list[str]] = []
    if game_version:
        facets.append([f"versions:{game_version}"])
    if loader:
        facets.append([f"categories:{loader}"])
    facets.append([f"project_type:{project_type}"])
    r = requests.get(
        f"{MODRINTH_API}/search",
        params={"query": query, "facets": json.dumps(facets), "limit": limit},
        headers={"User-Agent": MODRINTH_UA},
        timeout=20,
    )
    r.raise_for_status()
    return r.json()["hits"]


def search_mods(query: str, game_version: str, loader: str = "",
                limit: int = 30) -> list[dict]:
    return search_projects(query, "mod", game_version, loader, limit)


def get_download_info(project_id: str, game_version: str = "",
                      loader: str = "", extensions: tuple[str, ...] = (".jar",)) -> tuple[str, str]:
    params: dict = {}
    if game_version:
        params["game_versions"] = json.dumps([game_version])
    if loader:
        params["loaders"] = json.dumps([loader])
    r = requests.get(
        f"{MODRINTH_API}/project/{project_id}/version",
        params=params,
        headers={"User-Agent": MODRINTH_UA},
        timeout=20,
    )
    r.raise_for_status()
    versions = r.json()
    if not versions:
        raise RuntimeError(f"没有适用于 {game_version or '任意版本'} / "
                           f"{loader or '任意加载器'} 的版本")
    for version in versions:
        files = version.get("files", [])
        for file in files:
            if file.get("primary") and file["filename"].endswith(extensions):
                return file["url"], file["filename"]
        for file in files:
            if file["filename"].endswith(extensions):
                return file["url"], file["filename"]
    raise RuntimeError("该版本没有可下载的文件")


def download_mod(url: str, filename: str, mods_dir: str,
                 progress_cb=None) -> str:
    os.makedirs(mods_dir, exist_ok=True)
    dest = os.path.join(mods_dir, filename)
    tmp = dest + ".part"
    with requests.get(
        url, stream=True, headers={"User-Agent": MODRINTH_UA}, timeout=60
    ) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", 0))
        done = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    done += len(chunk)
                    if progress_cb and total:
                        progress_cb(done, total)
    os.replace(tmp, dest)
    return dest


def list_installed_mods(mods_dir: str) -> list[dict]:
    if not os.path.isdir(mods_dir):
        return []
    result = []
    for name in sorted(os.listdir(mods_dir)):
        if name.endswith(".jar"):
            result.append({"name": name, "enabled": True})
        elif name.endswith(".jar.disabled"):
            result.append({"name": name[:-len(".disabled")], "enabled": False})
    return result


def toggle_mod(mods_dir: str, name: str, enable: bool) -> None:
    src = os.path.join(mods_dir, name + ".disabled" if enable else name)
    dst = os.path.join(mods_dir, name if enable else name + ".disabled")
    if os.path.exists(src):
        os.rename(src, dst)


def delete_mod(mods_dir: str, name: str) -> None:
    for fn in (name, name + ".disabled"):
        path = os.path.join(mods_dir, fn)
        if os.path.exists(path):
            os.remove(path)
            return


# ==================== 光影 / 资源包 ====================
def list_packs(pack_dir: str) -> list[dict]:
    """列出 .zip 压缩包与文件夹形式的资源包，.disabled 表示已禁用。"""
    if not os.path.isdir(pack_dir):
        return []
    result = []
    for name in sorted(os.listdir(pack_dir)):
        path = os.path.join(pack_dir, name)
        if name.endswith(".disabled"):
            base = name[:-len(".disabled")]
            if os.path.isfile(os.path.join(pack_dir, base)) or os.path.isdir(os.path.join(pack_dir, base)):
                result.append({"name": base, "enabled": False})
        elif (name.endswith(".zip") or os.path.isdir(path)) and not name.startswith("."):
            result.append({"name": name, "enabled": True})
    return result


def toggle_pack(pack_dir: str, name: str, enable: bool) -> None:
    src = os.path.join(pack_dir, name + ".disabled" if enable else name)
    dst = os.path.join(pack_dir, name if enable else name + ".disabled")
    if os.path.exists(src):
        os.rename(src, dst)


def delete_pack(pack_dir: str, name: str) -> None:
    for fn in (name, name + ".disabled"):
        path = os.path.join(pack_dir, fn)
        if os.path.isdir(path):
            shutil.rmtree(path)
            return
        if os.path.isfile(path):
            os.remove(path)
            return

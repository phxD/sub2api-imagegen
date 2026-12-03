"""Local gateway configuration shared by the installer and image client."""

import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

APP_DIR = Path.home() / ".sub2api-imagegen"
CONFIG = APP_DIR / "settings.json"


def gateway(base_url):
    base = urlsplit(base_url.strip())
    if not (base.scheme == "https" and base.hostname and base.username is None
            and not base.query and not base.fragment and not base.netloc.endswith(":")):
        raise ValueError("请输入 Sub2API 的 HTTPS 网关地址")
    port = base.port
    host = base.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    authority = host + (f":{port}" if port and port != 443 else "")
    url = base.geturl().rstrip("/")
    api_root = url if base.path.rstrip("/").endswith("/v1") else url + "/v1"
    return api_root, f"sub2api-imagegen:{authority}"


def load_settings():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict):
        raise ValueError("本地配置格式无效，请重新运行安装器")
    return data


def credential_store(service):
    if sys.platform == "darwin":
        from mac_keychain import MacCredentialStore
        return MacCredentialStore(service)
    if sys.platform == "win32":
        from windows_credentials import WindowsCredentialStore
        return WindowsCredentialStore(service)
    raise OSError("当前系统不支持系统凭据存储，请改用 SUB2API_API_KEY")

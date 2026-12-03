"""Install the complete skill and configure the local gateway."""

import argparse
import getpass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1] / "skills" / "sub2api-imagegen"
sys.path.insert(0, str(SOURCE / "scripts"))
from settings import APP_DIR, CONFIG, credential_store, gateway, load_settings


def configure(change_key):
    previous = load_settings().get("base_url", "")
    suffix = f" [{previous}]" if previous else ""
    base_url = input(f"Sub2API 网关地址{suffix}: ").strip() or previous
    _, service = gateway(base_url)
    store = credential_store(service)
    if change_key or not store.read():
        if not sys.stdin.isatty():
            raise ValueError("请在本机终端运行安装器以输入 Key")
        key = getpass.getpass("Sub2API 客户端 Key（输入不显示）: ").strip()
        if not key:
            raise ValueError("未输入 Key")
        store.write(key)
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=APP_DIR) as work:
        config = Path(work) / CONFIG.name
        config.write_text(json.dumps({"base_url": base_url}, indent=2) + "\n", encoding="utf-8")
        os.replace(config, CONFIG)


def install_skill():
    skills = Path.home() / ".agents" / "skills"
    skills.mkdir(parents=True, exist_ok=True)
    target = skills / SOURCE.name
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        raise OSError(f"安装路径不是普通目录：{target}")
    with TemporaryDirectory(prefix=".sub2api-install-", dir=skills) as work:
        staged = Path(work) / SOURCE.name
        backup = Path(work) / "previous"
        shutil.copytree(SOURCE, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        subprocess.run([sys.executable, str(staged / "scripts" / "generate.py"), "--help"],
                       stdout=subprocess.DEVNULL, check=True)
        if target.exists():
            target.rename(backup)
        try:
            staged.rename(target)
        except OSError:
            if backup.exists():
                backup.rename(target)
            raise
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-only", action="store_true", help="安装 Skill，使用已有配置")
    parser.add_argument("--change-key", action="store_true", help="重新输入客户端 Key")
    args = parser.parse_args()
    if args.install_only and args.change_key:
        parser.error("--install-only 和 --change-key 不能同时使用")
    try:
        if not args.install_only:
            configure(args.change_key)
        target = install_skill()
    except (OSError, ValueError, EOFError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"安装未完成：{error}") from None
    print(f"安装成功：{target}")
    print("打开 Codex 新会话，输入 $sub2api-imagegen 开始使用。")


if __name__ == "__main__":
    main()

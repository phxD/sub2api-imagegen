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

from native_prompt import PromptCancelled, prompt as native_prompt

SOURCE = Path(__file__).resolve().parents[1] / "skills" / "sub2api-imagegen"
sys.path.insert(0, str(SOURCE / "scripts"))
from settings import APP_DIR, CONFIG, credential_store, gateway, load_settings


def configure(change_key, gui=False):
    previous = load_settings().get("base_url", "")
    suffix = f" [{previous}]" if previous else ""
    if gui:
        base_url = native_prompt("Sub2API HTTPS 网关地址", previous).strip()
        if not base_url:
            raise PromptCancelled
    else:
        base_url = input(f"Sub2API 网关地址{suffix}: ").strip() or previous
    _, service = gateway(base_url)
    store = credential_store(service)
    if change_key or not store.read():
        if not gui and not sys.stdin.isatty():
            raise ValueError("请在本机终端运行安装器以输入 Key")
        key = (native_prompt("Sub2API 客户端 Key", secret=True) if gui else
               getpass.getpass("Sub2API 客户端 Key（输入不显示）: ")).strip()
        if not key:
            raise PromptCancelled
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


def record_status(state):
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=APP_DIR) as work:
        temporary = Path(work) / "install-status.json"
        temporary.write_text(json.dumps({"status": state}) + "\n", encoding="utf-8")
        os.replace(temporary, APP_DIR / "install-status.json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-only", action="store_true", help="只安装 Skill，跳过配置")
    parser.add_argument("--change-key", action="store_true", help="重新输入客户端 Key")
    parser.add_argument("--gui", action="store_true", help="在本机窗口输入网关和 Key")
    args = parser.parse_args()
    if args.install_only and (args.change_key or args.gui):
        parser.error("--install-only 不能与 --change-key 或 --gui 同时使用")
    try:
        record_status("failed")
        target = install_skill()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"安装未完成：{error}") from None

    record_status("installed_configuration_pending")
    if not args.install_only:
        try:
            configure(args.change_key, args.gui)
        except (PromptCancelled, EOFError, KeyboardInterrupt):
            print(f"Skill 已安装，网关或 Key 待配置：{target}")
            return
        except (OSError, ValueError) as error:
            raise SystemExit(f"Skill 已安装，配置未完成：{error}") from None
        record_status("ready")
    print(f"安装成功：{target}")
    print("打开 Codex 新会话，输入 $sub2api-imagegen 开始使用。")


if __name__ == "__main__":
    main()

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
runtime="$HOME/.sub2api-imagegen"
python="$runtime/venv/bin/python"
mkdir -p "$runtime"
temporary="$(mktemp -d)"
trap 'rm -rf -- "$temporary"' EXIT

if ! "$python" -c 'import sys, ssl; assert sys.version_info >= (3, 10)' 2>/dev/null; then
    if command -v python3 >/dev/null && python3 -c 'import sys, ssl, venv; assert sys.version_info >= (3, 10)' 2>/dev/null &&
        python3 -m venv --without-pip "$runtime/venv"; then
        echo "Python 环境就绪。"
    else
        uv="$runtime/uv/uv"
        if [[ ! -x "$uv" ]]; then
            echo "正在下载 uv（Astral）…"
            installer="$temporary/uv-install.sh"
            curl -fsSL --max-time 120 https://astral.sh/uv/0.13.12/install.sh -o "$installer"
            UV_UNMANAGED_INSTALL="$runtime/uv" sh "$installer"
        fi
        UV_PYTHON_INSTALL_DIR="$runtime/python" "$uv" venv --clear --managed-python --python 3.12 "$runtime/venv"
    fi
fi

if ! command -v codex >/dev/null &&
    [[ ! -x "$HOME/.local/bin/codex" && ! -d /Applications/Codex.app &&
       ! -d "$HOME/Applications/Codex.app" && ! -d /Applications/ChatGPT.app/Contents/Resources/codex-cli &&
       ! -d "$HOME/Applications/ChatGPT.app/Contents/Resources/codex-cli" ]]; then
    echo "正在安装 Codex CLI（OpenAI）…"
    installer="$temporary/codex-install.sh"
    curl -fsSL --max-time 120 https://chatgpt.com/codex/install.sh -o "$installer"
    sh "$installer"
    echo "首次使用 Codex CLI 时，请先运行 ~/.local/bin/codex 登录。"
fi

"$python" deploy/setup.py "$@"

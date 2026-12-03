import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from uuid import uuid4
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg", ".webp": "image/webp"}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def edit_payload(fields, images, mask):
    boundary = "sub2api-" + uuid4().hex
    chunks = []
    for field, value in fields.items():
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"'
            f'\r\n\r\n{value}\r\n'.encode("utf-8")
        )
    files = [("image[]" if len(images) > 1 else "image", image) for image in images]
    if mask:
        files.append(("mask", mask))
    for index, (field, path) in enumerate(files):
        suffix = path.suffix.lower()
        if suffix not in IMAGE_TYPES or (field == "mask" and suffix != ".png"):
            raise ValueError("参考图支持 PNG、JPEG、WebP，遮罩必须是 PNG")
        data = path.read_bytes()
        if not data:
            raise ValueError(f"图片为空：{path}")
        filename = f"{field.split('[')[0]}-{index}{suffix}"
        chunks.extend((
            f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; '
            f'filename="{filename}"\r\nContent-Type: {IMAGE_TYPES[suffix]}\r\n\r\n'.encode("ascii"),
            data,
            b"\r\n",
        ))
    chunks.append(f"--{boundary}--\r\n".encode("ascii"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def read_key(ask_key, service):
    if ask_key:
        if not sys.stdin.isatty():
            raise ValueError("--ask-key 需要在交互式终端运行")
        return getpass.getpass("输入 Sub2API 客户端 Key（不会回显）: ").strip()

    key = os.environ.get("SUB2API_API_KEY", "").strip()
    if key or sys.platform != "darwin":
        return key

    try:
        result = subprocess.run(
            ["security", "find-generic-password", "-s", service,
             "-a", getpass.getuser(), "-w"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def save_image(data, output_dir):
    dimensions = ""
    if len(data) >= 24 and data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
        suffix = ".png"
        width, height = struct.unpack(">II", data[16:24])
        dimensions = f"{width}x{height}"
    elif data.startswith(b"\xff\xd8\xff"):
        suffix = ".jpg"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        suffix = ".webp"
    else:
        raise ValueError("接口返回了无法识别的图片格式")

    output_dir.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=output_dir, prefix="sub2api-", suffix=suffix, delete=False
    ) as file:
        path = Path(file.name)
        try:
            file.write(data)
            file.flush()
        except OSError:
            file.close()
            path.unlink(missing_ok=True)
            raise
    return path, dimensions


def main():
    parser = argparse.ArgumentParser(description="使用 Sub2API 生成或编辑图片")
    prompt = parser.add_mutually_exclusive_group(required=True)
    prompt.add_argument("--prompt")
    prompt.add_argument("--prompt-file", type=Path)
    parser.add_argument("--base-url", default=os.environ.get("SUB2API_BASE_URL", ""))
    parser.add_argument("--model", default=os.environ.get("SUB2API_IMAGE_MODEL") or "gpt-image-2.6-sunburst")
    parser.add_argument("--image", action="append", default=[], type=Path, help="编辑的输入图，可重复")
    parser.add_argument("--mask", type=Path, help="PNG 遮罩，对第一张参考图生效")
    parser.add_argument("--size", default="auto")
    parser.add_argument("--quality", default="low")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--ask-key", action="store_true")
    args = parser.parse_args()

    if args.size != "auto" and not re.fullmatch(r"[1-9]\d*x[1-9]\d*", args.size):
        parser.error("--size 应为 auto 或宽x高，例如 1024x1024")
    if args.mask and not args.image:
        parser.error("--mask 需要至少一张 --image")
    if len(args.image) > 16:
        parser.error("最多支持 16 张参考图")
    try:
        base = urlsplit(args.base_url.strip())
        if not (base.scheme == "https" and base.hostname and base.username is None
                and not base.query and not base.fragment and not base.netloc.endswith(":")):
            parser.error("请用 SUB2API_BASE_URL 或 --base-url 设置 HTTPS 网关地址")
        port = base.port
        authority = base.hostname.lower() + (f":{port}" if port and port != 443 else "")
        base_url = base.geturl().rstrip("/")
        api_root = base_url if base.path.rstrip("/").endswith("/v1") else base_url + "/v1"
        text = args.prompt if args.prompt is not None else args.prompt_file.read_text(encoding="utf-8")
        if not text.strip():
            parser.error("请输入非空提示词")
        key = read_key(args.ask_key, f"sub2api-imagegen:{authority}")
        if not key:
            parser.error("请配置 SUB2API_API_KEY，或在本机终端使用 --ask-key")
        output_dir = args.output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    payload = {
        "model": args.model,
        "prompt": text,
        "size": args.size,
        "quality": args.quality,
        "output_format": "png",
    }
    route = "/images/edits" if args.image else "/images/generations"
    try:
        if args.image:
            data, content_type = edit_payload(payload, args.image, args.mask)
        else:
            data, content_type = json.dumps(payload).encode(), "application/json"
    except (OSError, ValueError) as error:
        parser.error(str(error))
    request = Request(
        api_root + route,
        data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": content_type},
    )
    print(f"正在请求 {args.model}，请求尺寸 {args.size}。", file=sys.stderr, flush=True)
    try:
        with build_opener(NoRedirect()).open(request, timeout=180) as response:
            result = json.load(response)
    except HTTPError as error:
        detail = error.read(4096).decode(errors="replace").replace(key, "[Key]")
        raise SystemExit(f"请求失败（HTTP {error.code}）\n{detail}") from None
    except (URLError, TimeoutError, ValueError) as error:
        raise SystemExit(f"未收到有效的生图响应：{error}") from None

    images = result.get("data") if isinstance(result, dict) else None
    image = images[0] if isinstance(images, list) and images else None
    if not isinstance(image, dict):
        raise SystemExit("响应未包含图片数据，请查看 Sub2API 用量和错误日志。")
    if image.get("b64_json"):
        try:
            path, dimensions = save_image(
                base64.b64decode(image["b64_json"], validate=True), output_dir
            )
        except (ValueError, OSError) as error:
            raise SystemExit(f"接口返回了图片数据，但保存失败：{error}") from None
        print(f"生图成功，图片路径：{path}")
        print(f"请求尺寸：{args.size}，实际尺寸：{dimensions or '未读取'}")
    elif image.get("url"):
        print(f"生图成功，图片地址：{image['url']}")
    else:
        raise SystemExit("响应未包含图片文件或链接")


if __name__ == "__main__":
    main()

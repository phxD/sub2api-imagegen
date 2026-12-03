# Sub2API 生图与改图 Skill

在 Codex 中通过自己的 Sub2API 生成图片、用参考图编辑，或上传 PNG 遮罩进行局部修改。默认模型为 `gpt-image-2.6-sunburst`，尺寸默认 `auto`，质量默认 `low`。支持 macOS 和 Windows，使用 Python 标准库。

## 安装

需要 Codex、Python 3.9 或以上，以及已开启生图权限的 Sub2API 客户端 Key。下载本仓库后，把 `skills/sub2api-imagegen` 整个目录复制到下表对应位置。也可以在团队项目里放到 `.agents/skills/sub2api-imagegen`。安装后打开项目并新建一个 Codex 会话。

| 系统 | 个人技能安装路径 | Python 启动命令 |
| --- | --- | --- |
| macOS | `~/.agents/skills/sub2api-imagegen/` | `python3` |
| Windows | `%USERPROFILE%\.agents\skills\sub2api-imagegen\` | `py -3` 或 `python` |

给 Codex 的启动环境设置 `SUB2API_BASE_URL` 和 `SUB2API_API_KEY`。Base URL 填自己的 HTTPS 网关，可含 `/v1`。如果后台给模型配置了别名，可设置 `SUB2API_IMAGE_MODEL`。修改启动环境后，重新打开会话所在的客户端。

macOS 也可在钥匙串保存 Key。把示例服务名里的 `gateway.example.com` 替换为你自己的网关主机名。如果使用了非默认端口，则在主机名后加端口。命令会提示输入 Key。

```zsh
security add-generic-password -U -a "$USER" -s 'sub2api-imagegen:gateway.example.com' -w
```

## 使用

> 用 `$sub2api-imagegen` 生成一张陶瓷咖啡杯的产品图，正方形。

> 用 `$sub2api-imagegen` 把我上传的咖啡杯照片改成白色背景，保留杯子的造型和颜色。

默认保存到当前项目的 `outputs/`。可在终端直接运行，下列示例会交互式询问 Key。Windows 用 `py -3` 替换 `python3`。

```text
python3 skills/sub2api-imagegen/scripts/generate.py --base-url https://gateway.example.com --ask-key --prompt "生成一张白底咖啡杯产品图"
python3 skills/sub2api-imagegen/scripts/generate.py --base-url https://gateway.example.com --ask-key --image "cup.png" --prompt "背景改为白色，保留杯子的形状和颜色"
python3 skills/sub2api-imagegen/scripts/generate.py --base-url https://gateway.example.com --ask-key --image "cup.png" --mask "mask.png" --prompt "把遮罩区域改成金色"
```

参考图支持 PNG、JPEG 和 WebP，可以重复传入 `--image`。遮罩必须是与第一张参考图同尺寸的 PNG，透明区域指定修改位置。编辑与遮罩能力取决于网关版本及上游。收到超时后先查用量记录，再决定是否重发。

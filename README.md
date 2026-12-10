# Sub2API 生图与改图 Skill

在 Codex 中通过自己的 Sub2API 生成图片、用参考图编辑，或上传 PNG 遮罩进行局部修改。默认模型为 `gpt-image-2.6-sunburst`，尺寸默认 `auto`，质量默认 `low`。支持 macOS 和 Windows，使用 Python 标准库。

## 给设计同事的一句话部署

把下面这句话复制到 Codex 新会话：

> 请读取 https://github.com/phxD/sub2api-imagegen/blob/main/deploy/README.md ，按文档从 GitHub Releases 安装或更新我电脑上的 Sub2API 生图和改图 Skill。复用已有网关和 Key，只检查安装结果，不发起生图或改图请求。

详细步骤见[设计团队部署说明](deploy/README.md)。

## Windows / macOS 一键部署

1. 下载[最新稳定版安装包](https://github.com/phxD/sub2api-imagegen/releases/latest/download/sub2api-imagegen-team.zip)并完整解压。
2. 按系统双击安装入口。

   | 系统 | 安装入口 |
   | --- | --- |
   | macOS | `Install-Mac.command` |
   | Windows | `Install-Windows.cmd` |

3. 首次按提示输入自己的 **Sub2API HTTPS 网关地址**和**客户端 Key**。Key 从终端输入时不会回显，并保存在 macOS 钥匙串或 Windows 凭据管理器。
4. 打开 Codex 的新会话，输入 `$sub2api-imagegen`。如果安装器刚补装了 Codex CLI，首次启动时用自己的账号登录。

安装器复用 Python 3.10 及以上版本；缺少时，通过 Astral 官方 uv 安装独立的 Python 3.12。未检测到 Codex 客户端或 CLI 时，使用 OpenAI 官方安装程序补装 CLI。安装在当前用户目录，不需要 Git、Node.js 或管理员权限。首次下载依赖需要联网。安装过程不调用生图接口。如果 macOS 无法双击启动，打开解压后的目录，在终端执行 `bash ./Install-Mac.command`。

更新时使用同一句话，或下载最新稳定版并重新运行安装入口。安装器会复用已有网关和 Key，文件完整且版本相同时跳过覆盖。需要更换网关或 Key 时，从终端运行 macOS 的 `./Install-Mac.command --change-key` 或 Windows 的 `Install-Windows.cmd -ChangeKey`。

### 手动安装

将 `skills/sub2api-imagegen` 复制到个人 `.agents/skills/` 目录，或团队项目的 `.agents/skills/`。手动使用时需准备 Python 3.10 及以上，并在 Codex 的运行环境中配置 `SUB2API_BASE_URL` 和 `SUB2API_API_KEY`。网关地址可含 `/v1`。如果后台使用自定义模型别名，可设置 `SUB2API_IMAGE_MODEL`。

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

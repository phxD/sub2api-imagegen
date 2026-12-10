# Sub2API 设计团队部署

适用于已安装并登录 Codex 的 macOS 和 Windows 同事。

## 发给同事的这一句话

> 请读取 https://github.com/phxD/sub2api-imagegen/blob/main/deploy/README.md ，按文档从 GitHub Releases 安装或更新我电脑上的 Sub2API 生图和改图 Skill。复用已有网关和 Key，只检查安装结果，不发起生图或改图请求。

## 给执行安装的 Codex

1. 在同事电脑的本地执行环境下载[最新稳定版团队安装包](https://github.com/phxD/sub2api-imagegen/releases/latest/download/sub2api-imagegen-team.zip)，完整解压到新的临时目录。安装入口、`deploy/` 和 `skills/` 目录需来自同一份安装包。
2. 识别本机系统，从解压后的仓库根目录运行对应命令。首次运行可能需要联网和个人目录写入权限。等候用户完成本机弹窗。
   - macOS：`bash ./Install-Mac.command --gui`
   - Windows：`powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\deploy\install-windows.ps1 -Gui`
3. 缺少 Python 时由安装器从 Astral 官方渠道补装，在当前用户目录创建独立环境。Skill 安装到当前用户的 `.agents/skills/sub2api-imagegen/`。已配置的网关和可读取的 Key 会直接复用。首次安装或配置不完整时，在本机窗口输入所需信息。Key 保存到 macOS 钥匙串或 Windows 凭据管理器。
4. 以本次退出信息和当前用户目录下 `.sub2api-imagegen/install-status.json` 为准。文件记录安装版本与结果（新装、更新或已是同一版本）。只有本次成功运行并返回 `ready`，才报告配置完成。 `installed_configuration_pending` 表示 Skill 已装好，网关或 Key 仍待配置。若下载或写入受限，说明具体的权限问题。安装过程不检查上游账户额度，也不发送生成或编辑请求。
5. 完成后，告诉同事打开 Codex 新会话，输入 `$sub2api-imagegen` 和需求。更新时重复发送同一句话即可。

Key 全程在本机窗口输入，无需在聊天里提供。若本机弹窗不可用，按[手动运行入口](../README.md#windows--macos-一键部署)操作。

## 手动运行入口

解压[稳定版安装包](https://github.com/phxD/sub2api-imagegen/releases/latest/download/sub2api-imagegen-team.zip)后，macOS 双击 `Install-Mac.command`，Windows 双击 `Install-Windows.cmd`。

## 更新与回退

同一稳定版的文件完整时，重复运行会保留现有 Skill。升级或修复文件前，旧目录会备份到当前用户的 `.agents/sub2api-backups/`。替换失败时安装器会恢复旧版。需要手动回退时，从[历史发布](https://github.com/phxD/sub2api-imagegen/releases)下载指定版本的团队安装包，并运行相同入口。

## 维护者

每次要发布团队稳定版时，更新 `skills/sub2api-imagegen/VERSION`。推送到 `main` 后，GitHub Actions 在 macOS 和 Windows 上运行部署测试。通过后发布对应版本及团队安装包，已发布的版本不会被覆盖。可以用 `python -m unittest discover -s deploy/tests -v` 在本地运行测试。

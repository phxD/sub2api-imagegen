"""Show local gateway and masked credential prompts on desktop computers."""

import base64
import os
import subprocess
import sys


class PromptCancelled(Exception):
    pass


MAC_DIALOG = """
on run argv
    try
        if item 3 of argv is "yes" then
            set response to display dialog (item 1 of argv) default answer "" with title "Sub2API" with hidden answer
        else
            set response to display dialog (item 1 of argv) default answer (item 2 of argv) with title "Sub2API"
        end if
        return text returned of response
    on error number -128
        error number -128
    end try
end run
"""

WINDOWS_DIALOG = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$form = [Windows.Forms.Form]::new()
$form.Text = 'Sub2API'
$form.ClientSize = [Drawing.Size]::new(480, 120)
$form.StartPosition = 'CenterScreen'
$form.TopMost = $true
$label = [Windows.Forms.Label]::new()
$label.Text = $env:SUB2API_DIALOG_LABEL
$label.SetBounds(12, 10, 456, 24)
$field = [Windows.Forms.TextBox]::new()
$field.SetBounds(12, 38, 456, 24)
$field.Text = $env:SUB2API_DIALOG_DEFAULT
$field.UseSystemPasswordChar = $env:SUB2API_DIALOG_SECRET -eq 'yes'
$ok = [Windows.Forms.Button]::new()
$ok.Text = 'OK'
$ok.SetBounds(302, 76, 78, 28)
$ok.DialogResult = [Windows.Forms.DialogResult]::OK
$cancel = [Windows.Forms.Button]::new()
$cancel.Text = 'Cancel'
$cancel.SetBounds(390, 76, 78, 28)
$cancel.DialogResult = [Windows.Forms.DialogResult]::Cancel
$form.Controls.AddRange(@($label, $field, $ok, $cancel))
$form.AcceptButton = $ok
$form.CancelButton = $cancel
if ($form.ShowDialog() -ne [Windows.Forms.DialogResult]::OK) { exit 2 }
[Console]::Write($field.Text)
$form.Dispose()
"""


def prompt(label, default="", secret=False):
    masked = "yes" if secret else "no"
    if sys.platform == "darwin":
        result = subprocess.run(
            ["/usr/bin/osascript", "-", label, default, masked],
            input=MAC_DIALOG.encode("utf-8"),
            capture_output=True,
            check=False,
        )
        cancelled = result.returncode != 0 and b"(-128)" in result.stderr
    elif sys.platform == "win32":
        encoded = base64.b64encode(WINDOWS_DIALOG.encode("utf-16-le")).decode("ascii")
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Sta", "-EncodedCommand", encoded],
            env={**os.environ, "SUB2API_DIALOG_LABEL": label,
                 "SUB2API_DIALOG_DEFAULT": default, "SUB2API_DIALOG_SECRET": masked},
            capture_output=True,
            check=False,
        )
        cancelled = result.returncode == 2
    else:
        raise OSError("请在 Mac 或 Windows 的本机桌面会话中运行安装器")
    if cancelled:
        raise PromptCancelled
    if result.returncode:
        raise OSError("无法打开本机配置窗口，请使用手动安装入口")
    return result.stdout.decode("utf-8").rstrip("\r\n")

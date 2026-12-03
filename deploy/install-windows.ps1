param([switch]$InstallOnly, [switch]$ChangeKey, [switch]$Gui)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Root = Join-Path $HOME '.sub2api-imagegen'
$Venv = Join-Path $Root 'venv'
$Python = Join-Path $Venv 'Scripts\python.exe'
$Setup = Join-Path $PSScriptRoot 'setup.py'

function Run-OfficialInstaller([string]$Url) {
    $InstallScript = Join-Path ([IO.Path]::GetTempPath()) (([guid]::NewGuid().ToString()) + '.ps1')
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $InstallScript
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $InstallScript
        if ($LASTEXITCODE -ne 0) { throw "Installer failed ($LASTEXITCODE): $Url" }
    } finally {
        if (Test-Path -LiteralPath $InstallScript) { Remove-Item -LiteralPath $InstallScript }
    }
}

function Test-Python([string]$Command, [string[]]$Arguments) {
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) { return $false }
    try {
        & $Command @Arguments -c 'import sys, ssl, venv; assert sys.version_info >= (3, 10)' 2>$null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

$null = New-Item -ItemType Directory -Force -Path $Root
if (-not (Test-Python $Python @())) {
    $Created = $false
    if (Test-Python 'py.exe' @('-3')) {
        & py.exe -3 -m venv --without-pip $Venv
        $Created = $LASTEXITCODE -eq 0
    } elseif (Test-Python 'python.exe' @()) {
        & python.exe -m venv --without-pip $Venv
        $Created = $LASTEXITCODE -eq 0
    }
    if (-not $Created) {
        $env:UV_UNMANAGED_INSTALL = Join-Path $Root 'uv'
        $Uv = Join-Path $env:UV_UNMANAGED_INSTALL 'uv.exe'
        if (-not (Test-Path -LiteralPath $Uv)) {
            Write-Host 'Installing uv from Astral...'
            Run-OfficialInstaller 'https://astral.sh/uv/0.13.12/install.ps1'
        }
        $env:UV_PYTHON_INSTALL_DIR = Join-Path $Root 'python'
        & $Uv venv --clear --managed-python --python 3.12 $Venv
        if ($LASTEXITCODE -ne 0) { throw 'Could not provision Python.' }
    }
}

$CodexCli = Join-Path $env:LOCALAPPDATA 'Programs\OpenAI\Codex\bin\codex.exe'
$CodexApp = Get-AppxPackage -Name '*Codex*' -ErrorAction SilentlyContinue
if (-not (Get-Command codex -ErrorAction SilentlyContinue) -and
    -not (Test-Path -LiteralPath $CodexCli) -and -not $CodexApp) {
    Write-Host 'Installing Codex CLI from OpenAI...'
    Run-OfficialInstaller 'https://chatgpt.com/codex/install.ps1'
    Write-Host "Sign in on first launch: $CodexCli"
}

$Options = @()
if ($InstallOnly) { $Options += '--install-only' }
if ($ChangeKey) { $Options += '--change-key' }
if ($Gui) { $Options += '--gui' }
& $Python $Setup @Options
exit $LASTEXITCODE

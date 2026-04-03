param(
    [string]$RepoUrl = "",
    [string]$Branch = "main",
    [string]$InstallDir = "$env:LOCALAPPDATA\GitLabBranchTool",
    [switch]$SkipGit
)

$ErrorActionPreference = "Stop"

function Write-Step($msg) {
    Write-Host "[GitLabBranchTool] $msg" -ForegroundColor Cyan
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "未检测到 python，请先安装 Python 3.10+ 并勾选 Add Python to PATH。"
}

if (-not (Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir | Out-Null
}

if (-not $SkipGit) {
    if (-not $RepoUrl) {
        Write-Error "请传入 -RepoUrl，例如: .\\install_online.ps1 -RepoUrl https://gitlab.com/your-group/your-repo.git"
    }

    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        Write-Error "未检测到 git，请先安装 Git for Windows。"
    }

    if (Test-Path (Join-Path $InstallDir ".git")) {
        Write-Step "检测到已有安装，开始更新代码..."
        git -C $InstallDir fetch --all
        git -C $InstallDir checkout $Branch
        git -C $InstallDir pull --ff-only origin $Branch
    }
    else {
        Write-Step "开始克隆仓库..."
        git clone --branch $Branch $RepoUrl $InstallDir
    }
}
else {
    Write-Step "已跳过 Git 下载，使用现有目录内容。"
}

$venvDir = Join-Path $InstallDir ".venv"
$pythonExe = Join-Path $venvDir "Scripts\python.exe"
$pythonwExe = Join-Path $venvDir "Scripts\pythonw.exe"

if (-not (Test-Path $venvDir)) {
    Write-Step "创建虚拟环境..."
    python -m venv $venvDir
}

Write-Step "安装/更新依赖..."
& $pythonExe -m pip install --upgrade pip
& $pythonExe -m pip install -r (Join-Path $InstallDir "requirements.txt")

$launcher = Join-Path $InstallDir "run_tool.bat"
$launcherContent = @"
@echo off
cd /d "$InstallDir"
"$pythonwExe" app.py
"@
Set-Content -Path $launcher -Value $launcherContent -Encoding ASCII

$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "GitLab批量分支工具.lnk"
$ws = New-Object -ComObject WScript.Shell
$shortcut = $ws.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcher
$shortcut.WorkingDirectory = $InstallDir
$shortcut.IconLocation = "$env:SystemRoot\System32\SHELL32.dll,2"
$shortcut.Save()

Write-Step "安装完成。桌面快捷方式：$shortcutPath"

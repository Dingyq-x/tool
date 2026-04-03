$ErrorActionPreference = 'Stop'

# 在 Win11 PowerShell 中执行：
# powershell -ExecutionPolicy Bypass -File .\scripts\build_win11.ps1

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name GitLabBranchTool app.py

Write-Host "Build done: dist\GitLabBranchTool.exe" -ForegroundColor Green

@echo off
setlocal

REM 用法示例：
REM installer\install_online.bat https://gitlab.com/your-group/your-repo.git main

set REPO_URL=%1
set BRANCH=%2
if "%BRANCH%"=="" set BRANCH=main

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_online.ps1" -RepoUrl "%REPO_URL%" -Branch "%BRANCH%"

endlocal

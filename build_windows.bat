@echo off
setlocal

if not exist .venv (
  python -m venv .venv
)

call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

pyinstaller --noconfirm --clean --onefile --windowed --name GitLabBranchTool app.py

echo Build done. EXE is in dist\GitLabBranchTool.exe
endlocal

# GitLab 批量分支创建与保护工具（Windows 桌面版）

一个基于 Python Tkinter 的桌面工具，用于：

- 连接 GitLab（自建或 gitlab.com）
- 批量选择项目
- 一次性创建相同名称的迭代分支
- 同时设置分支保护策略

## 功能说明

- 支持按关键字搜索项目
- 支持多选项目批量执行
- 支持指定来源分支/Tag（例如 `main`、`develop`）
- 支持设置保护参数：
  - push_access_level（0/30/40/60）
  - merge_access_level（0/30/40/60）
  - allow_force_push
  - code_owner_approval_required
- 对“分支已存在 / 保护已存在”场景自动提示并继续

> GitLab API 依赖：
> - `POST /projects/:id/repository/branches`
> - `POST /projects/:id/protected_branches`

## 本地运行

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python app.py
```

## 打包为可执行文件

### Windows（推荐）

```bat
build_windows.bat
```

执行后会在 `dist/` 目录生成：

- `GitLabBranchTool.exe`

### Linux/macOS

```bash
bash build.sh
```



## Win11 直接生成 EXE 命令

在 **Windows 11 PowerShell** 中进入项目目录后，执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name GitLabBranchTool app.py
```

生成文件位置：

- `dist\GitLabBranchTool.exe`

你也可以直接执行脚本：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_win11.ps1
```

## 在线安装版（Windows）

如果你不想手动打包 exe，可以直接使用在线安装脚本：

```bat
installer\install_online.bat https://gitlab.com/your-group/your-repo.git main
```

脚本会自动：

- 克隆/更新仓库到 `%LOCALAPPDATA%\GitLabBranchTool`
- 创建 `.venv` 并安装依赖
- 生成 `run_tool.bat` 启动器
- 在桌面创建快捷方式（`GitLab批量分支工具`）

你也可以直接运行 PowerShell 脚本：

```powershell
.\installer\install_online.ps1 -RepoUrl "https://gitlab.com/your-group/your-repo.git" -Branch main
```

## GitLab Token 权限建议

建议使用 Personal Access Token，并至少包含：

- `api`

如果项目权限不足，会在日志里看到对应错误信息。

## 常见问题

1. **401/403**：Token 无效或权限不足。
2. **ref 不存在**：来源分支/Tag 拼写错误，或目标项目中不存在该 ref。
3. **分支保护已存在**：属于幂等场景，可忽略。

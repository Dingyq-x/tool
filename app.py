import json
import threading
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk
from typing import Dict, List, Optional
from urllib import error, parse, request


@dataclass
class Project:
    id: int
    path_with_namespace: str
    default_branch: Optional[str]


class GitLabAPIError(Exception):
    pass


class GitLabClient:
    def __init__(self, base_url: str, token: str, timeout: int = 20):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(self, method: str, path: str, params=None, data=None):
        query = ""
        if params:
            query = "?" + parse.urlencode(params)
        url = f"{self.base_url}/api/v4{path}{query}"

        payload = None
        headers = {"PRIVATE-TOKEN": self.token}
        if data is not None:
            payload = parse.urlencode(data).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"

        req = request.Request(url, method=method, headers=headers, data=payload)
        try:
            with request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                if not body:
                    return None
                return json.loads(body)
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise GitLabAPIError(f"{method} {path} 失败: {exc.code} {body[:300]}") from exc
        except error.URLError as exc:
            raise GitLabAPIError(f"{method} {path} 网络错误: {exc}") from exc

    def list_projects(self, membership: bool = True, search: str = "") -> List[Project]:
        page = 1
        projects: List[Project] = []
        while True:
            params = {
                "membership": str(membership).lower(),
                "simple": "true",
                "per_page": 100,
                "page": page,
                "order_by": "path",
                "sort": "asc",
            }
            if search:
                params["search"] = search
            data = self._request("GET", "/projects", params=params)
            if not data:
                break
            projects.extend(
                Project(
                    id=item["id"],
                    path_with_namespace=item["path_with_namespace"],
                    default_branch=item.get("default_branch"),
                )
                for item in data
            )
            if len(data) < 100:
                break
            page += 1
        return projects

    def create_branch(self, project_id: int, branch: str, ref: str):
        return self._request(
            "POST",
            f"/projects/{project_id}/repository/branches",
            params={"branch": branch, "ref": ref},
        )

    def protect_branch(
        self,
        project_id: int,
        branch: str,
        push_access_level: int,
        merge_access_level: int,
        allow_force_push: bool,
        code_owner_approval_required: bool,
    ):
        payload = {
            "name": branch,
            "push_access_level": push_access_level,
            "merge_access_level": merge_access_level,
            "allow_force_push": str(allow_force_push).lower(),
            "code_owner_approval_required": str(code_owner_approval_required).lower(),
        }
        return self._request("POST", f"/projects/{project_id}/protected_branches", data=payload)


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GitLab 批量分支创建与保护工具")
        self.root.geometry("980x680")

        self.projects: List[Project] = []
        self.project_map: Dict[int, Project] = {}

        self._build_ui()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        conn = ttk.LabelFrame(main, text="连接配置", padding=10)
        conn.pack(fill=tk.X)

        ttk.Label(conn, text="GitLab 地址").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.url_var = tk.StringVar(value="https://gitlab.com")
        ttk.Entry(conn, textvariable=self.url_var, width=60).grid(row=0, column=1, sticky=tk.EW, padx=8)

        ttk.Label(conn, text="Access Token").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.token_var = tk.StringVar()
        ttk.Entry(conn, textvariable=self.token_var, width=60, show="*").grid(row=1, column=1, sticky=tk.EW, padx=8)

        ttk.Label(conn, text="项目搜索").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.search_var = tk.StringVar()
        ttk.Entry(conn, textvariable=self.search_var, width=60).grid(row=2, column=1, sticky=tk.EW, padx=8)

        ttk.Button(conn, text="加载项目", command=self.load_projects).grid(row=0, column=2, rowspan=3, padx=10)
        conn.columnconfigure(1, weight=1)

        proj_frame = ttk.LabelFrame(main, text="项目选择（支持多选）", padding=10)
        proj_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        self.project_listbox = tk.Listbox(proj_frame, selectmode=tk.EXTENDED)
        self.project_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scroll = ttk.Scrollbar(proj_frame, orient=tk.VERTICAL, command=self.project_listbox.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.project_listbox.config(yscrollcommand=scroll.set)

        action = ttk.LabelFrame(main, text="分支与保护规则", padding=10)
        action.pack(fill=tk.X, pady=(10, 0))

        self.branch_var = tk.StringVar()
        self.ref_var = tk.StringVar(value="main")
        self.push_level_var = tk.StringVar(value="40")
        self.merge_level_var = tk.StringVar(value="40")
        self.force_push_var = tk.BooleanVar(value=False)
        self.code_owner_var = tk.BooleanVar(value=False)

        ttk.Label(action, text="新分支名称").grid(row=0, column=0, sticky=tk.W, pady=4)
        ttk.Entry(action, textvariable=self.branch_var, width=32).grid(row=0, column=1, padx=8, sticky=tk.W)

        ttk.Label(action, text="来源分支/Tag").grid(row=0, column=2, sticky=tk.W)
        ttk.Entry(action, textvariable=self.ref_var, width=18).grid(row=0, column=3, padx=8, sticky=tk.W)

        ttk.Label(action, text="Push权限").grid(row=1, column=0, sticky=tk.W, pady=4)
        ttk.Combobox(action, textvariable=self.push_level_var, values=["0", "30", "40", "60"], width=10, state="readonly").grid(row=1, column=1, sticky=tk.W)

        ttk.Label(action, text="Merge权限").grid(row=1, column=2, sticky=tk.W)
        ttk.Combobox(action, textvariable=self.merge_level_var, values=["0", "30", "40", "60"], width=10, state="readonly").grid(row=1, column=3, sticky=tk.W)

        ttk.Checkbutton(action, text="允许强推", variable=self.force_push_var).grid(row=2, column=0, sticky=tk.W, pady=6)
        ttk.Checkbutton(action, text="要求 Code Owner 审批", variable=self.code_owner_var).grid(row=2, column=1, columnspan=2, sticky=tk.W)

        ttk.Button(action, text="批量创建并保护", command=self.run_batch).grid(row=3, column=0, columnspan=4, sticky=tk.EW, pady=(6, 0))

        log_frame = ttk.LabelFrame(main, text="执行日志", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        self.log_text = tk.Text(log_frame, height=10)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def append_log(self, text: str):
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)

    def _build_client(self) -> GitLabClient:
        url = self.url_var.get().strip()
        token = self.token_var.get().strip()
        if not url or not token:
            raise ValueError("请填写 GitLab 地址和 Access Token")
        return GitLabClient(url, token)

    def load_projects(self):
        def _work():
            try:
                self.append_log("开始加载项目...")
                client = self._build_client()
                projects = client.list_projects(search=self.search_var.get().strip())
                self.projects = projects
                self.project_map = {p.id: p for p in projects}

                self.project_listbox.delete(0, tk.END)
                for p in projects:
                    self.project_listbox.insert(tk.END, f"[{p.id}] {p.path_with_namespace}")
                self.append_log(f"加载完成，共 {len(projects)} 个项目")
            except Exception as exc:  # noqa: BLE001
                self.append_log(f"加载失败: {exc}")
                messagebox.showerror("错误", str(exc))

        threading.Thread(target=_work, daemon=True).start()

    def run_batch(self):
        selected = self.project_listbox.curselection()
        if not selected:
            messagebox.showwarning("提示", "请先选择至少一个项目")
            return

        branch = self.branch_var.get().strip()
        ref = self.ref_var.get().strip()
        if not branch or not ref:
            messagebox.showwarning("提示", "请填写新分支名称和来源分支/Tag")
            return

        push_level = int(self.push_level_var.get())
        merge_level = int(self.merge_level_var.get())
        allow_force_push = self.force_push_var.get()
        code_owner = self.code_owner_var.get()

        project_ids = [self.projects[i].id for i in selected]

        def _work():
            ok = 0
            fail = 0
            try:
                client = self._build_client()
                for project_id in project_ids:
                    proj = self.project_map[project_id]
                    base_ref = ref if ref else (proj.default_branch or "main")
                    self.append_log(f"\n处理项目: {proj.path_with_namespace}")

                    try:
                        client.create_branch(project_id, branch, base_ref)
                        self.append_log(f"  ✅ 分支创建成功: {branch} (ref={base_ref})")
                    except GitLabAPIError as exc:
                        msg = str(exc)
                        if "Branch already exists" in msg:
                            self.append_log(f"  ℹ️ 分支已存在: {branch}")
                        else:
                            fail += 1
                            self.append_log(f"  ❌ 分支创建失败: {exc}")
                            continue

                    try:
                        client.protect_branch(
                            project_id=project_id,
                            branch=branch,
                            push_access_level=push_level,
                            merge_access_level=merge_level,
                            allow_force_push=allow_force_push,
                            code_owner_approval_required=code_owner,
                        )
                        self.append_log("  ✅ 分支保护设置成功")
                        ok += 1
                    except GitLabAPIError as exc:
                        if "Protected branch already exists" in str(exc):
                            self.append_log("  ℹ️ 分支保护已存在，跳过")
                            ok += 1
                        else:
                            fail += 1
                            self.append_log(f"  ❌ 分支保护失败: {exc}")
                self.append_log(f"\n执行完成：成功 {ok}，失败 {fail}")
                messagebox.showinfo("完成", f"执行完成：成功 {ok}，失败 {fail}")
            except Exception as exc:  # noqa: BLE001
                self.append_log(f"\n❌ 批处理失败: {exc}")
                messagebox.showerror("错误", str(exc))

        threading.Thread(target=_work, daemon=True).start()


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()

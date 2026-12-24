"""后台发布流水线：拉取 Git 分支、构建并打包后端、构建前端、发布产物，并实时输出日志。

任务在后台线程中执行，日志保存在内存（最多保留最近 20 个任务）并同步落盘到
``RELEASE_LOG_DIR/{task_id}.log``。前端通过轮询任务接口增量获取日志。
"""

import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import uuid
import zipfile
from collections import OrderedDict
from datetime import datetime

from django.conf import settings

_BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,100}$")

_LOCK = threading.Lock()
_TASKS: "OrderedDict[str, dict]" = OrderedDict()
_MAX_TASKS = 20


class ReleaseError(Exception):
    pass


def _now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _time_str():
    return datetime.now().strftime("%H:%M:%S")


def validate_branch(branch: str) -> str:
    value = (branch or "").strip()
    if not value:
        raise ReleaseError("请输入 Git 分支名")
    if ".." in value or value.startswith("-") or not _BRANCH_PATTERN.match(value):
        raise ReleaseError("分支名不合法，仅允许字母、数字及 . _ / -")
    return value


# ---------------------------------------------------------------------------
# 任务管理
# ---------------------------------------------------------------------------
def _new_task(branch: str, operator: str) -> dict:
    task_id = uuid.uuid4().hex[:12]
    now = _now_str()
    task = {
        "id": task_id,
        "branch": branch,
        "operator": operator,
        "status": "running",
        "stage": "prepare",
        "exitCode": None,
        "startedAt": now,
        "finishedAt": None,
        "lines": [],
        "logFile": str(_log_path(task_id)),
    }
    with _LOCK:
        running = next(
            (item for item in _TASKS.values() if item["status"] == "running"), None
        )
        if running is not None:
            raise ReleaseError(
                f"已有发布任务正在进行（分支：{running['branch']}），请等待其完成"
            )
        _TASKS[task_id] = task
        while len(_TASKS) > _MAX_TASKS:
            _TASKS.popitem(last=False)
    return task


def _log_path(task_id: str):
    log_dir = settings.RELEASE_LOG_DIR
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, f"{task_id}.log")


def _log(task: dict, message: str = ""):
    line = f"[{_time_str()}] {message}" if message else ""
    with _LOCK:
        task["lines"].append(line)
    try:
        with open(task["logFile"], "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        pass


def _set_stage(task: dict, stage: str):
    with _LOCK:
        task["stage"] = stage


def _finish(task: dict, success: bool, exit_code: int = 0):
    with _LOCK:
        task["status"] = "success" if success else "failed"
        task["exitCode"] = 0 if success else (exit_code or 1)
        task["finishedAt"] = _now_str()
        if success:
            task["stage"] = "done"


def snapshot(task: dict, offset: int = 0):
    with _LOCK:
        lines = list(task["lines"])
        meta = {key: task[key] for key in task if key != "lines"}
    offset = max(0, min(int(offset or 0), len(lines)))
    chunk = lines[offset:]
    return {
        "task": meta,
        "lines": chunk,
        "offset": offset,
        "nextOffset": len(lines),
    }


def current_snapshot():
    with _LOCK:
        if not _TASKS:
            return None
        task = next(reversed(_TASKS.values()))
    return snapshot(task, 0)


def task_snapshot(task_id: str, offset: int = 0):
    with _LOCK:
        task = _TASKS.get(task_id)
    if task is None:
        return None
    return snapshot(task, offset)


def start_task(branch: str, operator: str) -> dict:
    branch = validate_branch(branch)
    task = _new_task(branch, operator)
    try:
        with open(task["logFile"], "w", encoding="utf-8") as _:
            pass
    except OSError as exc:
        _log(task, f"初始化日志文件失败: {exc}")
    thread = threading.Thread(target=_run_pipeline, args=(task,), daemon=True)
    thread.start()
    return snapshot(task, 0)


# ---------------------------------------------------------------------------
# 仓库信息
# ---------------------------------------------------------------------------
def _git(args, cwd, check=True, timeout=15):
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=_git_env(),
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        message = f"git {' '.join(args)} 执行超时（{timeout}s）"
        if check:
            raise ReleaseError(message)
        return subprocess.CompletedProcess(["git", *args], 124, message)
    except FileNotFoundError:
        message = "未找到 git 命令，请确认部署环境已安装 Git"
        if check:
            raise ReleaseError(message)
        return subprocess.CompletedProcess(["git", *args], 127, message)
    if check and result.returncode != 0:
        raise ReleaseError(
            (result.stdout or "").strip() or f"git {' '.join(args)} 执行失败"
        )
    return result


def _git_env():
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.setdefault("LANG", "C.UTF-8")
    return env


def repo_info():
    repo_dir = settings.RELEASE_REPO_DIR
    info = {
        "repoReady": False,
        "repoDir": repo_dir,
        "remote": settings.RELEASE_REMOTE,
        "backendDir": settings.RELEASE_BACKEND_DIR,
        "backendDistDir": settings.RELEASE_BACKEND_DIST_DIR,
        "frontendDir": settings.RELEASE_FRONTEND_DIR,
        "publishDir": settings.RELEASE_PUBLISH_DIR,
        "hasDeployCommand": bool(settings.RELEASE_DEPLOY_COMMAND),
        "currentBranch": "",
        "branches": [],
        "message": "",
    }
    if not repo_dir or not os.path.isdir(repo_dir):
        info["message"] = f"仓库目录不存在：{repo_dir}"
        return info
    check = _git(["rev-parse", "--is-inside-work-tree"], repo_dir, check=False)
    if check.returncode != 0:
        info["message"] = (
            f"目录不是 Git 仓库：{repo_dir}（请通过 WEB_RELEASE_REPO_DIR 配置仓库路径）"
        )
        return info
    info["repoReady"] = True
    current = _git(["rev-parse", "--abbrev-ref", "HEAD"], repo_dir, check=False)
    if current.returncode == 0:
        info["currentBranch"] = current.stdout.strip()
    remote = settings.RELEASE_REMOTE
    ls = _git(["ls-remote", "--heads", remote], repo_dir, check=False)
    if ls.returncode == 0:
        branches = []
        for line in ls.stdout.splitlines():
            if "\trefs/heads/" in line:
                branches.append(line.split("\trefs/heads/", 1)[1].strip())
        info["branches"] = sorted(set(branches))
    else:
        info["message"] = "无法读取远端分支列表，请检查 git remote 配置或网络权限"
    return info


# ---------------------------------------------------------------------------
# 流水线
# ---------------------------------------------------------------------------
def _run_command(task: dict, args, cwd, env=None, shell: bool = False):
    if shell:
        display = str(args)
    else:
        display = " ".join(shlex.quote(str(item)) for item in args)
    _log(task, f"$ {display}")
    try:
        process = subprocess.Popen(
            args,
            cwd=str(cwd),
            shell=shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
    except FileNotFoundError:
        raise ReleaseError(
            f"命令不存在：{args[0] if isinstance(args, (list, tuple)) else args}"
        )
    assert process.stdout is not None
    for raw_line in process.stdout:
        line = raw_line.rstrip("\r\n")
        if line:
            _log(task, line)
    code = process.wait()
    if code != 0:
        raise ReleaseError(f"命令执行失败（退出码 {code}）：{display}")
    return code


def _npm_command(npm_args):
    if platform.system().lower().startswith("win"):
        return ["cmd", "/c", "npm", *npm_args]
    return ["npm", *npm_args]


def _python_env():
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-") or "branch"


def _build_backend(task: dict, branch: str):
    """构建并打包 Django 后端：manage.py check + 字节码编译 + 源码压缩包。"""
    _log(task, "━━━━━━ 步骤 2/4：构建后端 ━━━━━━")
    backend_dir = settings.RELEASE_BACKEND_DIR
    manage_py = os.path.join(backend_dir, "manage.py")
    if not os.path.isdir(backend_dir) or not os.path.isfile(manage_py):
        raise ReleaseError(f"后端工程目录不存在或缺少 manage.py：{backend_dir}")
    _log(task, f"后端目录：{backend_dir}")
    python = sys.executable
    _run_command(task, [python, "manage.py", "check"], backend_dir, env=_python_env())
    _log(task, "Django 系统检查通过")
    _run_command(
        task,
        [python, "-m", "compileall", "-q", "config", "apps"],
        backend_dir,
        env=_python_env(),
    )
    _log(task, "后端字节码编译检查通过")

    dist_dir = settings.RELEASE_BACKEND_DIST_DIR
    os.makedirs(dist_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    archive_name = f"backend-{_safe_name(branch)}-{stamp}.zip"
    archive_path = os.path.join(dist_dir, archive_name)
    include_files = ["manage.py", "requirements.txt", "README.md"]
    include_dirs = ["config", "apps"]
    skip_names = {"__pycache__", ".venv", "venv", "logs", "dist", ".git", ".idea"}
    skip_suffixes = (".pyc", ".pyo", ".log")
    file_count = 0
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in include_files:
            path = os.path.join(backend_dir, name)
            if os.path.isfile(path):
                archive.write(path, name)
                file_count += 1
        for folder in include_dirs:
            base = os.path.join(backend_dir, folder)
            if not os.path.isdir(base):
                continue
            for root, dirs, files in os.walk(base):
                dirs[:] = [item for item in dirs if item not in skip_names]
                for filename in files:
                    if filename.endswith(skip_suffixes):
                        continue
                    full_path = os.path.join(root, filename)
                    arcname = os.path.relpath(full_path, backend_dir).replace("\\", "/")
                    archive.write(full_path, arcname)
                    file_count += 1
    size_kb = os.path.getsize(archive_path) / 1024
    _log(task, f"后端打包完成：{archive_path}（{file_count} 个文件，{size_kb:.1f} KB）")
    return archive_path


def _run_pipeline(task: dict):
    try:
        repo_dir = settings.RELEASE_REPO_DIR
        remote = settings.RELEASE_REMOTE
        branch = task["branch"]

        _log(task, f"开始发布：分支 {branch}，操作人 {task['operator']}")
        _log(task, f"仓库目录：{repo_dir}，远端：{remote}")

        # ---------------- 1. 更新 Git 分支 ----------------
        _set_stage(task, "git")
        _log(task, "━━━━━━ 步骤 1/4：更新 Git 分支 ━━━━━━")
        if not repo_dir or not os.path.isdir(repo_dir):
            raise ReleaseError(f"仓库目录不存在：{repo_dir}")
        check = _git(["rev-parse", "--is-inside-work-tree"], repo_dir, check=False)
        if check.returncode != 0:
            raise ReleaseError(
                f"目录不是 Git 仓库：{repo_dir}，请通过环境变量 WEB_RELEASE_REPO_DIR 配置"
            )

        status = _git(["status", "--porcelain"], repo_dir)
        if status.stdout.strip() and not settings.RELEASE_ALLOW_DIRTY:
            changed = "\n".join(status.stdout.strip().splitlines()[:10])
            _log(task, changed)
            raise ReleaseError(
                "工作区存在未提交修改，已中止发布；请先提交或清理本地改动"
            )

        _run_command(
            task, ["git", "fetch", remote, "--prune"], repo_dir, env=_git_env()
        )
        remote_ref = f"{remote}/{branch}"
        verify = _git(
            ["rev-parse", "--verify", "--quiet", f"refs/remotes/{remote_ref}"],
            repo_dir,
            check=False,
        )
        if verify.returncode != 0:
            raise ReleaseError(f"远端分支不存在：{remote_ref}")
        _run_command(
            task,
            ["git", "checkout", "-B", branch, remote_ref],
            repo_dir,
            env=_git_env(),
        )
        commit = _git(["log", "-1", "--pretty=format:%h %s"], repo_dir, check=False)
        if commit.returncode == 0 and commit.stdout.strip():
            _log(task, f"当前提交：{commit.stdout.strip()}")
        _log(task, f"分支 {branch} 更新完成")

        # ---------------- 2. 构建后端 ----------------
        _set_stage(task, "backend")
        backend_archive = _build_backend(task, branch)

        # ---------------- 3. 构建前端 ----------------
        _set_stage(task, "frontend")
        _log(task, "━━━━━━ 步骤 3/4：构建前端 ━━━━━━")
        frontend_dir = settings.RELEASE_FRONTEND_DIR
        package_json = os.path.join(frontend_dir, "package.json")
        if not os.path.isdir(frontend_dir) or not os.path.isfile(package_json):
            raise ReleaseError(f"前端工程不存在或缺少 package.json：{frontend_dir}")
        _log(task, f"前端目录：{frontend_dir}")
        if not os.path.isdir(os.path.join(frontend_dir, "node_modules")):
            _log(task, "未检测到 node_modules，先执行 npm install ...")
            _run_command(task, _npm_command(["install"]), frontend_dir)
        _run_command(task, _npm_command(["run", "build"]), frontend_dir)
        dist_dir = os.path.join(frontend_dir, "dist")
        if not os.path.isdir(dist_dir):
            raise ReleaseError(f"构建完成但未找到产物目录：{dist_dir}")
        _log(task, f"前端构建完成，产物目录：{dist_dir}")

        # ---------------- 4. 发布产物 ----------------
        _set_stage(task, "publish")
        _log(task, "━━━━━━ 步骤 4/4：发布产物 ━━━━━━")
        publish_dir = (settings.RELEASE_PUBLISH_DIR or "").strip()
        if publish_dir:
            os.makedirs(publish_dir, exist_ok=True)
            shutil.copytree(dist_dir, publish_dir, dirs_exist_ok=True)
            _log(task, f"已复制前端产物到发布目录：{publish_dir}")
            backend_publish_dir = os.path.join(publish_dir, "backend")
            os.makedirs(backend_publish_dir, exist_ok=True)
            published_backend = os.path.join(
                backend_publish_dir, os.path.basename(backend_archive)
            )
            shutil.copy2(backend_archive, published_backend)
            _log(task, f"已复制后端打包产物到：{published_backend}")
        else:
            _log(
                task,
                "未配置 WEB_RELEASE_PUBLISH_DIR，跳过产物复制（前端 dist 与后端压缩包保留在原目录）",
            )

        deploy_command = (settings.RELEASE_DEPLOY_COMMAND or "").strip()
        if deploy_command:
            _log(task, f"执行附加发布命令：{deploy_command}")
            _run_command(task, deploy_command, repo_dir, env=None, shell=True)
        else:
            _log(task, "未配置 WEB_RELEASE_DEPLOY_COMMAND，跳过附加发布命令")

        _finish(task, True)
        _log(task, f"✔ 发布完成：分支 {branch}")
    except ReleaseError as exc:
        _log(task, f"✘ 发布失败：{exc}")
        _finish(task, False, 1)
    except Exception as exc:  # noqa: BLE001
        _log(task, f"✘ 发布异常：{exc}")
        _finish(task, False, 1)

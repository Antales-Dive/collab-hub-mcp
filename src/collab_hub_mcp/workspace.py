from __future__ import annotations

import fnmatch
import os
import re
import subprocess
from pathlib import Path
from typing import Any


IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "target",
    ".idea",
    ".vs",
    "coverage",
    ".gradle",
}

SENSITIVE_PATTERNS = [
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa*",
    "id_ed25519*",
    "*credentials*.json",
    "*secret*.json",
    "*token*.json",
    "*.keystore",
]

SAFE_DOC_NAME_RE = re.compile(r"^[a-zA-Z0-9_\-\u4e00-\u9fff]+(\.(md|txt))?$")


def _is_sensitive_file(rel_path: Path) -> bool:
    name_lower = rel_path.name.lower()
    rel_lower = rel_path.as_posix().lower()
    if rel_lower.startswith(".git/") or "/.git/" in rel_lower:
        return True
    for pat in SENSITIVE_PATTERNS:
        if fnmatch.fnmatch(name_lower, pat):
            return True
    return False


def _resolve_within(root: Path, rel_path: str) -> Path:
    root_resolved = root.resolve()
    candidate = (root_resolved / rel_path).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError(f"拒绝访问工作区外路径: {rel_path}") from exc
    return candidate


def list_project_files(
    workspace: Path,
    subdir: str = "",
    max_depth: int = 3,
    pattern: str = "",
    max_entries: int = 200,
) -> dict[str, Any]:
    root = workspace.resolve()
    base = _resolve_within(root, subdir) if subdir.strip() else root
    if not base.exists() or not base.is_dir():
        raise ValueError(f"目录不存在: {subdir or '.'}")

    max_depth = max(1, min(max_depth, 6))
    entries: list[str] = []
    truncated = False

    def walk(curr: Path, depth: int) -> None:
        nonlocal truncated
        if depth > max_depth or truncated:
            return
        try:
            children = sorted(curr.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return
        for child in children:
            if child.name in IGNORED_DIRS:
                continue
            rel = child.relative_to(root)
            if child.is_file() and _is_sensitive_file(rel):
                continue
            rel_str = rel.as_posix() + ("/" if child.is_dir() else "")
            if not pattern or fnmatch.fnmatch(child.name.lower(), pattern.lower()) or fnmatch.fnmatch(rel_str.lower(), pattern.lower()):
                entries.append(rel_str)
                if len(entries) >= max_entries:
                    truncated = True
                    return
            if child.is_dir() and depth < max_depth:
                walk(child, depth + 1)

    walk(base, 1)
    return {
        "workspace": str(root),
        "subdir": subdir or ".",
        "count": len(entries),
        "truncated": truncated,
        "files": entries,
    }


def read_project_file(
    workspace: Path,
    path: str,
    start_line: int = 1,
    end_line: int = 200,
) -> dict[str, Any]:
    root = workspace.resolve()
    target = _resolve_within(root, path)
    if not target.exists() or not target.is_file():
        raise ValueError(f"文件不存在: {path}")
    rel = target.relative_to(root)
    if _is_sensitive_file(rel):
        raise ValueError(f"出于安全策略，拒绝远程读取敏感文件: {rel.as_posix()}")

    size = target.stat().st_size
    if size > 2 * 1024 * 1024:
        raise ValueError(f"文件过大 ({size} bytes)，请使用 search_project 定位后再分段查看")

    start_line = max(1, start_line)
    end_line = max(start_line, min(end_line, start_line + 299))

    try:
        text = target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            text = target.read_text(encoding="gb18030")
        except Exception as exc:
            raise ValueError(f"无法作为文本解码该文件（可能是二进制文件）: {rel.as_posix()}") from exc

    lines = text.splitlines()
    total_lines = len(lines)
    slice_lines = lines[start_line - 1 : end_line]
    numbered = "\n".join(f"{start_line + i:>4d} | {line}" for i, line in enumerate(slice_lines))
    return {
        "path": rel.as_posix(),
        "total_lines": total_lines,
        "start_line": start_line,
        "end_line": min(end_line, total_lines),
        "has_more": end_line < total_lines,
        "content": numbered,
    }


def search_project(
    workspace: Path,
    query: str,
    glob: str = "",
    max_results: int = 30,
) -> dict[str, Any]:
    if not query.strip():
        raise ValueError("搜索关键词不能为空")
    root = workspace.resolve()
    max_results = max(1, min(max_results, 80))
    q_lower = query.lower()
    matches: list[dict[str, Any]] = []
    truncated = False

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
        for fname in filenames:
            if glob and not fnmatch.fnmatch(fname.lower(), glob.lower()):
                continue
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(root)
            if _is_sensitive_file(rel):
                continue
            try:
                if fpath.stat().st_size > 512 * 1024:
                    continue
                content = fpath.read_text(encoding="utf-8")
            except Exception:
                continue
            for idx, line in enumerate(content.splitlines(), start=1):
                if q_lower in line.lower():
                    matches.append(
                        {
                            "path": rel.as_posix(),
                            "line": idx,
                            "text": line.strip()[:200],
                        }
                    )
                    if len(matches) >= max_results:
                        truncated = True
                        break
            if truncated:
                break
        if truncated:
            break

    return {
        "query": query,
        "count": len(matches),
        "truncated": truncated,
        "matches": matches,
    }


def _run_git(workspace: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(workspace),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        out = (proc.stdout or "") + (f"\n[stderr] {proc.stderr}" if proc.stderr and proc.returncode != 0 else "")
        return proc.returncode, out.strip()
    except FileNotFoundError:
        return 1, "未找到 git 命令"
    except subprocess.TimeoutExpired:
        return 1, "git 命令执行超时"


def get_git_context(workspace: Path, mode: str = "summary", path: str = "") -> dict[str, Any]:
    root = workspace.resolve()
    mode = (mode or "summary").strip().lower()
    max_chars = 16000

    code, _ = _run_git(root, ["rev-parse", "--is-inside-work-tree"])
    if code != 0:
        return {"is_git_repo": False, "workspace": str(root), "message": "当前工作区不是 Git 仓库"}

    if mode == "summary":
        _, branch = _run_git(root, ["branch", "--show-current"])
        _, status = _run_git(root, ["status", "--short"])
        _, stat = _run_git(root, ["diff", "--stat"])
        _, staged_stat = _run_git(root, ["diff", "--cached", "--stat"])
        _, log = _run_git(root, ["log", "-n", "5", "--oneline"])
        return {
            "is_git_repo": True,
            "workspace": str(root),
            "branch": branch,
            "status_short": status or "(工作区干净)",
            "diff_stat": stat or "(无未暂存修改)",
            "staged_stat": staged_stat or "(无已暂存修改)",
            "recent_commits": log,
        }

    args = ["diff"]
    if mode == "staged":
        args.append("--cached")
    if path.strip():
        target = _resolve_within(root, path)
        args.extend(["--", target.relative_to(root).as_posix()])
    _, diff_out = _run_git(root, args)
    truncated = len(diff_out) > max_chars
    return {
        "is_git_repo": True,
        "mode": mode,
        "path": path or "(all)",
        "truncated": truncated,
        "diff": diff_out[:max_chars] + ("\n...[内容过长已截断，可传 path 参数查看单文件 diff]" if truncated else ""),
    }


def _collab_dir(workspace: Path) -> Path:
    d = workspace.resolve() / ".collab"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _normalize_doc_name(name: str) -> str:
    clean = name.strip().replace("\\", "/").split("/")[-1]
    if not clean:
        raise ValueError("文档名不能为空（例如 plan.md / handoff.md / review.md）")
    if not SAFE_DOC_NAME_RE.match(clean):
        raise ValueError("文档名仅允许字母、数字、中文、下划线、连字符，扩展名为 .md 或 .txt")
    if not (clean.endswith(".md") or clean.endswith(".txt")):
        clean += ".md"
    return clean


def list_collab_docs(workspace: Path) -> list[dict[str, Any]]:
    d = workspace.resolve() / ".collab"
    if not d.exists():
        return []
    docs = []
    for p in sorted(d.iterdir(), key=lambda x: x.name.lower()):
        if p.is_file() and (p.suffix.lower() in {".md", ".txt"}):
            st = p.stat()
            docs.append(
                {
                    "name": p.name,
                    "rel_path": f".collab/{p.name}",
                    "size": st.st_size,
                }
            )
    return docs


def read_collab_doc(workspace: Path, name: str = "") -> dict[str, Any]:
    if not name.strip():
        return {
            "workspace": str(workspace.resolve()),
            "docs": list_collab_docs(workspace),
        }
    fname = _normalize_doc_name(name)
    target = _collab_dir(workspace) / fname
    if not target.exists():
        return {
            "exists": False,
            "name": fname,
            "rel_path": f".collab/{fname}",
            "content": "",
            "available_docs": [d["name"] for d in list_collab_docs(workspace)],
        }
    return {
        "exists": True,
        "name": fname,
        "rel_path": f".collab/{fname}",
        "content": target.read_text(encoding="utf-8"),
    }


def write_collab_doc(
    workspace: Path,
    name: str,
    content: str,
    author: str = "agent",
    append: bool = False,
) -> dict[str, Any]:
    fname = _normalize_doc_name(name)
    target = _collab_dir(workspace) / fname
    if append and target.exists():
        existing = target.read_text(encoding="utf-8")
        new_content = existing.rstrip() + "\n\n" + content.strip() + "\n"
    else:
        new_content = content.rstrip() + "\n"
    target.write_text(new_content, encoding="utf-8")
    return {
        "ok": True,
        "name": fname,
        "rel_path": f".collab/{fname}",
        "full_path": str(target),
        "author": author,
        "bytes": len(new_content.encode("utf-8")),
    }

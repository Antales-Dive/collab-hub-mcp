from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from .storage import HubStorage, utc_now_iso

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")
_MENTION_RE = re.compile(r"@([a-zA-Z0-9_-]+)")
_AGY_ALIASES = {"antigravity", "agr"}
_MAX_REPLY_CHARS = 4000


def find_agy_bin() -> str:
    """Locate the local Antigravity CLI binary (`agy` / `agy.exe`)."""
    env_bin = os.environ.get("COLLAB_HUB_AGY_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return str(Path(env_bin))
    found = shutil.which("agy") or shutil.which("agy.exe")
    if found:
        return found
    home = Path.home()
    for candidate in (
        home / ".gemini" / "bin" / "agy.exe",
        home / ".gemini" / "bin" / "agy",
    ):
        if candidate.exists():
            return str(candidate)
    return ""


def is_antigravity_mentioned(mentions: list[str] | None, content: str) -> bool:
    """Return True when `@antigravity` or `@agr` is explicitly mentioned."""
    for m in mentions or []:
        if m.strip().lstrip("@").lower() in _AGY_ALIASES:
            return True
    for match in _MENTION_RE.findall(content or ""):
        if match.lower() in _AGY_ALIASES:
            return True
    return False


def _clean_output(text: str) -> str:
    cleaned = _ANSI_RE.sub("", text or "").strip()
    if len(cleaned) > _MAX_REPLY_CHARS:
        cleaned = cleaned[:_MAX_REPLY_CHARS].rstrip() + "\n...(内容较长，已截断)"
    return cleaned


class AgyWakeRunner:
    """On-demand, single-flight runner that wakes local `agy` when @antigravity is mentioned."""

    def __init__(self, storage: HubStorage) -> None:
        self.storage = storage
        self._lock = threading.Lock()
        self._running = False
        self._active_message_id = 0
        self._last_error = ""
        self._last_run_at = ""

    def get_status(self, include_bin: bool = False) -> dict[str, Any]:
        agy_bin = find_agy_bin()
        with self._lock:
            status: dict[str, Any] = {
                "available": bool(agy_bin),
                "running": self._running,
                "active_message_id": self._active_message_id,
                "last_error": self._last_error,
                "last_run_at": self._last_run_at,
            }
        if include_bin:
            status["agy_bin"] = agy_bin
        return status

    def trigger(self, msg: dict[str, Any], workspace: Path) -> dict[str, Any]:
        agy_bin = find_agy_bin()
        if not agy_bin:
            err = "未检测到本机 Antigravity CLI (agy)，无法自动唤醒。请使用「复制给 Antigravity」手动粘贴到桌面端窗口。"
            with self._lock:
                self._last_error = err
                self._last_run_at = utc_now_iso()
            self.storage.post_message(
                sender="system",
                content=f"⚠️ {err}",
                room=msg.get("room", "main"),
                mentions=["user"],
            )
            return {"started": False, "reason": "agy_not_found", "error": err}

        with self._lock:
            if self._running:
                return {
                    "started": False,
                    "reason": "busy",
                    "active_message_id": self._active_message_id,
                }
            self._running = True
            self._active_message_id = int(msg["id"])
            self._last_error = ""

        t = threading.Thread(
            target=self._worker,
            args=(agy_bin, msg, workspace),
            daemon=True,
            name=f"agy-wake-{msg['id']}",
        )
        t.start()
        return {"started": True, "message_id": int(msg["id"])}

    def _build_prompt(self, msg: dict[str, Any], workspace: Path) -> str:
        recent = self.storage.read_messages(room=msg.get("room", "main"), limit=8)
        ctx_lines: list[str] = []
        for item in recent:
            if item["id"] == msg["id"]:
                continue
            ref = f" [文档: {item['doc_ref']}]" if item.get("doc_ref") else ""
            ctx_lines.append(f"- #{item['id']} {item['sender']}: {item['content'][:220]}{ref}")
        ctx = "\n".join(ctx_lines) if ctx_lines else "（无更早消息）"
        doc_line = f"\n关联文档：{msg['doc_ref']}" if msg.get("doc_ref") else ""
        return (
            f"你是 collab-hub 协作大厅里的 Antigravity。当前项目目录：{workspace}\n"
            f"最近上下文：\n{ctx}\n\n"
            f"用户刚在大厅发来消息 #{msg['id']}：{msg['content']}{doc_line}\n\n"
            "要求：请用简洁中文直接给出你的回应、分析或下一步建议。"
            "当前为无头沙箱单轮响应，请直接把最终回复打印到标准输出，系统会自动把它发回协作大厅，不要重复调用 post_message。"
        )

    def _worker(self, agy_bin: str, msg: dict[str, Any], workspace: Path) -> None:
        msg_id = int(msg["id"])
        room = str(msg.get("room") or "main")
        started = time.monotonic()
        err_msg = ""
        try:
            self.storage.register_agent(
                name="antigravity",
                role="主力施工 · 本机 agy 自动响应",
                client="Antigravity CLI",
            )
            prompt = self._build_prompt(msg, workspace)
            cmd = [agy_bin, "--sandbox", "--print-timeout=150s", f"--print={prompt}"]
            kwargs: dict[str, Any] = {
                "cwd": str(workspace),
                "stdin": subprocess.DEVNULL,
                "stdout": subprocess.PIPE,
                "stderr": subprocess.PIPE,
                "text": True,
                "encoding": "utf-8",
                "errors": "replace",
                "timeout": 165,
            }
            if os.name == "nt":
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

            proc = subprocess.run(cmd, **kwargs)
            reply = _clean_output(proc.stdout)
            stderr_clean = _clean_output(proc.stderr)

            # Avoid duplicate post if agy itself posted via MCP despite instruction
            newer = self.storage.read_messages(room=room, limit=20, since_id=msg_id)
            already_posted = any(m["sender"] == "antigravity" for m in newer)

            if proc.returncode != 0 and not reply:
                err_msg = f"agy 执行失败 (exit {proc.returncode})：{stderr_clean[:240] or '无输出'}"
                self.storage.post_message(
                    sender="system",
                    content=f"⚠️ 自动唤醒 @antigravity 回复 #{msg_id} 失败：{err_msg}",
                    room=room,
                    mentions=["user"],
                )
            elif not already_posted:
                if reply:
                    self.storage.post_message(
                        sender="antigravity",
                        content=reply,
                        room=room,
                        mentions=["user"],
                    )
                else:
                    err_msg = "agy 未返回文本内容"
                    self.storage.post_message(
                        sender="system",
                        content=f"⚠️ 自动唤醒 @antigravity 回复 #{msg_id} 结束，但未返回文本内容。",
                        room=room,
                        mentions=["user"],
                    )
            self.storage.register_agent(
                name="antigravity",
                role="主力施工 · 本机 agy 自动响应",
                client="Antigravity CLI",
            )
        except subprocess.TimeoutExpired:
            err_msg = f"agy 响应超时（>{int(time.monotonic() - started)}s）"
            self.storage.post_message(
                sender="system",
                content=f"⚠️ 自动唤醒 @antigravity 回复 #{msg_id} 超时，请直接切回 Antigravity 桌面窗口处理。",
                room=room,
                mentions=["user"],
            )
        except Exception as exc:
            err_msg = str(exc)
            self.storage.post_message(
                sender="system",
                content=f"⚠️ 自动唤醒 @antigravity 出错：{err_msg[:240]}",
                room=room,
                mentions=["user"],
            )
        finally:
            with self._lock:
                self._running = False
                self._active_message_id = 0
                self._last_error = err_msg
                self._last_run_at = utc_now_iso()

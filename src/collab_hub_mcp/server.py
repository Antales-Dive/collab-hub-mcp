from __future__ import annotations

import argparse
import importlib
import os
from typing import Any

import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

from . import dashboard as dashboard_mod
from .agy_wake import AgyWakeRunner, is_antigravity_mentioned
from .auth_middleware import CollabAuthMiddleware, _is_local_request
from .storage import HubStorage
from .workspace import (
    get_git_context,
    list_collab_docs,
    list_project_files,
    read_collab_doc,
    read_project_file,
    search_project,
    write_collab_doc,
)

INSTRUCTIONS = """你是连接到用户本机多 Agent 协作中枢 (collab-hub-mcp) 的成员。
协作约定：
1. 默认常驻双核为：Gemini（架构规划、大文档/日志分析、独立 Code Review）与 Antigravity（本地改代码、跑终端与测试验收）。
2. Claude Code / Codex 为用户按需通过 Orca 召唤的外部专家，未点名时无需调度它们。
3. 传指针不传全文：优先通过 read_project_file / search_project / get_git_context 按需读取源码，把详细方案或评审写入 .collab/plan.md、.collab/handoff.md、.collab/review.md，在大厅 post_message 只发精简摘要并填 doc_ref。
4. 防死循环：同一任务自动 Review 最多 2 轮（查看 manage_task 的 review_round），若第 2 轮仍有分歧请暂停并提示用户裁决。
5. 源码保护：远程 Agent 仅拥有源码只读权限和 .collab/ 写入权限，不要尝试绕过限制。
"""


def build_app(port: int = 8787) -> tuple[CollabAuthMiddleware, HubStorage]:
    storage = HubStorage()
    agy_runner = AgyWakeRunner(storage)
    mcp = MCPServer(
        name="collab-hub-mcp",
        title="反重力 × Gemini 多 Agent 协作中枢",
        description="融合多 Agent 协作大厅与本地共享代码工作台（源码只读 + .collab 白板 + Git Diff）",
        instructions=INSTRUCTIONS,
        version="0.1.0",
    )

    # =========================================================================
    # A. 多 Agent 协作大厅工具（继承骨架一）
    # =========================================================================
    @mcp.tool()
    def hub_status() -> dict[str, Any]:
        """查看协作中枢总览：当前活跃项目路径、已注册 Agent、未完成任务、.collab 共享文档列表及最近 5 条大厅消息。"""
        ws = storage.get_active_workspace()
        tasks = storage.list_tasks()
        open_tasks = [t for t in tasks if t["status"] != "done"]
        return {
            "active_workspace": str(ws),
            "agents": storage.list_agents(),
            "open_tasks_count": len(open_tasks),
            "open_tasks": open_tasks[:10],
            "collab_docs": list_collab_docs(ws),
            "recent_messages": storage.read_messages(limit=5),
            "rules": {
                "max_review_rounds": storage.get_config().get("max_review_rounds", 2),
                "source_code_write_policy": "仅 Antigravity 或用户按需用 Orca 召唤的本地 Worker 修改源码；Gemini 写 .collab/ 文档与评审。",
            },
        }

    @mcp.tool()
    def register_agent(name: str, role: str = "", client: str = "") -> dict[str, Any]:
        """在协作大厅登记自己的身份，例如 name='gemini', role='architect/reviewer', client='Gemini Desktop'。"""
        return storage.register_agent(name=name, role=role, client=client)

    @mcp.tool()
    def post_message(
        sender: str,
        content: str,
        room: str = "main",
        mentions: list[str] | None = None,
        doc_ref: str = "",
    ) -> dict[str, Any]:
        """在协作大厅发布精简交接消息。长方案/评审请先写入 .collab/ 文档，再在 doc_ref 填路径（如 .collab/plan.md）。"""
        return storage.post_message(
            sender=sender,
            content=content,
            room=room,
            mentions=mentions,
            doc_ref=doc_ref,
        )

    @mcp.tool()
    def read_messages(
        room: str = "main",
        limit: int = 20,
        since_id: int = 0,
        mention_only: str = "",
    ) -> dict[str, Any]:
        """读取协作大厅消息。可传 mention_only='antigravity' 或 'gemini' 只看点名自己的交接消息。"""
        msgs = storage.read_messages(room=room, limit=limit, since_id=since_id, mention_only=mention_only)
        return {"room": room, "count": len(msgs), "messages": msgs}

    @mcp.tool()
    def manage_task(
        action: str,
        title: str = "",
        task_id: int = 0,
        status: str = "",
        assignee: str = "",
        owner: str = "gemini",
        summary: str = "",
        review_round: int | None = None,
    ) -> dict[str, Any]:
        """管理协作任务板。action 支持: list / create / claim / update / complete。"""
        act = action.strip().lower()
        max_rounds = int(storage.get_config().get("max_review_rounds", 2))
        if act == "list":
            tasks = storage.list_tasks(status=status)
            return {"count": len(tasks), "tasks": tasks, "max_review_rounds": max_rounds}
        if act == "create":
            t = storage.create_task(
                title=title,
                owner=owner,
                assignee=assignee,
                summary=summary,
                status=status or "todo",
            )
            return {"ok": True, "task": t}
        if task_id <= 0:
            raise ValueError(f"action='{act}' 需要提供有效的 task_id")
        if act == "claim":
            t = storage.update_task(task_id, status="in_progress", assignee=assignee or owner, summary=summary or None)
            return {"ok": True, "task": t}
        if act == "complete":
            t = storage.update_task(task_id, status="done", summary=summary or None, review_round=review_round)
            return {"ok": True, "task": t}
        if act == "update":
            t = storage.update_task(
                task_id,
                status=status or None,
                assignee=assignee or None,
                summary=summary or None,
                review_round=review_round,
            )
            warning = ""
            if t["review_round"] >= max_rounds and t["status"] != "done":
                warning = f"已达到最大自动 Review 轮次 ({max_rounds})，如仍有分歧请暂停并交由用户裁决。"
            return {"ok": True, "task": t, **({"warning": warning} if warning else {})}
        raise ValueError("不支持的 action，请使用 list / create / claim / update / complete")

    # =========================================================================
    # B. 本地共享代码工作台工具（继承骨架三：源码只读 + .collab 隔离写入）
    # =========================================================================
    @mcp.tool(name="list_project_files")
    def list_project_files_tool(subdir: str = "", max_depth: int = 3, pattern: str = "") -> dict[str, Any]:
        """只读浏览当前活跃项目的目录树（自动忽略 .git / node_modules / .venv 及敏感密钥文件）。"""
        try:
            return list_project_files(storage.get_active_workspace(), subdir=subdir, max_depth=max_depth, pattern=pattern)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

    @mcp.tool(name="read_project_file")
    def read_project_file_tool(path: str, start_line: int = 1, end_line: int = 200) -> dict[str, Any]:
        """只读读取项目源码文件（带行号，单次最多 300 行，严格禁止读取 .env 和私钥文件）。"""
        try:
            return read_project_file(storage.get_active_workspace(), path=path, start_line=start_line, end_line=end_line)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

    @mcp.tool(name="search_project")
    def search_project_tool(query: str, glob: str = "", max_results: int = 30) -> dict[str, Any]:
        """在当前项目源码中搜索关键词，返回 文件:行号:内容 指针，避免盲目读取大文件。"""
        try:
            return search_project(storage.get_active_workspace(), query=query, glob=glob, max_results=max_results)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

    @mcp.tool(name="get_git_context")
    def get_git_context_tool(mode: str = "summary", path: str = "") -> dict[str, Any]:
        """获取当前项目的 Git 状态与改动 Diff。mode 支持: summary（推荐先查） / diff / staged。"""
        try:
            return get_git_context(storage.get_active_workspace(), mode=mode, path=path)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

    @mcp.tool(name="read_collab_doc")
    def read_collab_doc_tool(name: str = "") -> dict[str, Any]:
        """读取项目 .collab/ 下的共享文档（如 plan.md / handoff.md / review.md）。不传 name 则列出全部文档。"""
        try:
            return read_collab_doc(storage.get_active_workspace(), name=name)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

    @mcp.tool(name="write_collab_doc")
    def write_collab_doc_tool(name: str, content: str, author: str = "gemini", append: bool = False) -> dict[str, Any]:
        """向当前项目 .collab/ 目录写入共享协作文档（仅限 .md/.txt，如 plan.md / review.md / handoff.md，无法修改源码）。"""
        try:
            return write_collab_doc(
                storage.get_active_workspace(),
                name=name,
                content=content,
                author=author,
                append=append,
            )
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

    # =========================================================================
    # C. 本机看板页面 & 本地控制 API（中间件确保仅 127.0.0.1 可访问）
    # =========================================================================
    @mcp.custom_route("/", methods=["GET"])
    async def dashboard_index(_: Request) -> HTMLResponse:
        if os.environ.get("COLLAB_HUB_NO_RELOAD") != "1":
            try:
                importlib.reload(dashboard_mod)
            except Exception:
                pass
        return HTMLResponse(dashboard_mod.DASHBOARD_HTML)

    @mcp.custom_route("/health", methods=["GET"])
    async def health(_: Request) -> JSONResponse:
        return JSONResponse({"ok": True, "workspace": str(storage.get_active_workspace())})

    @mcp.custom_route("/api/state", methods=["GET"])
    async def api_state(request: Request) -> JSONResponse:
        cfg = storage.get_config()
        rt = storage.get_runtime_info()
        ws = storage.get_active_workspace()
        local = _is_local_request(request.scope)
        sessions = storage.list_web_sessions() if local else []
        active_devices = sum(1 for s in sessions if s["state"] == "active")
        return JSONResponse(
            {
                "is_local": local,
                "active_workspace": str(ws),
                "recent_workspaces": cfg.get("recent_workspaces", []),
                "secret_token": cfg["secret_token"] if local else "",
                "local_mcp_url": f"http://127.0.0.1:{port}/mcp",
                "tunnel_url": rt.get("tunnel_url", ""),
                "tunnel_updated_at": rt.get("updated_at", ""),
                "has_custom_web_password": storage.has_custom_web_password(),
                "auto_wake_antigravity": storage.is_auto_wake_antigravity(),
                "agy_wake": agy_runner.get_status(include_bin=local),
                "active_devices_count": active_devices,
                "total_devices_count": len(sessions),
                "agents": storage.list_agents(),
                "tasks": storage.list_tasks(),
                "messages": storage.read_messages(limit=60),
                "docs": list_collab_docs(ws),
            }
        )

    @mcp.custom_route("/api/workspace", methods=["POST"])
    async def api_workspace(request: Request) -> JSONResponse:
        body = await request.json()
        path = str(body.get("path", "")).strip()
        try:
            cfg = storage.set_active_workspace(path)
            return JSONResponse({"ok": True, "active_workspace": cfg["active_workspace"]})
        except Exception as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    @mcp.custom_route("/api/tunnel", methods=["POST"])
    async def api_tunnel(request: Request) -> JSONResponse:
        body = await request.json()
        url = str(body.get("tunnel_url", "")).strip()
        return JSONResponse({"ok": True, **storage.set_tunnel_url(url)})

    @mcp.custom_route("/api/web-password", methods=["POST"])
    async def api_web_password(request: Request) -> JSONResponse:
        body = await request.json()
        pwd = str(body.get("password", ""))
        try:
            enabled = storage.set_web_password(pwd)
            return JSONResponse({"ok": True, "has_custom_web_password": enabled})
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    @mcp.custom_route("/api/auto-wake", methods=["POST"])
    async def api_auto_wake(request: Request) -> JSONResponse:
        body = await request.json()
        enabled = bool(body.get("enabled", False))
        val = storage.set_auto_wake_antigravity(enabled)
        return JSONResponse(
            {
                "ok": True,
                "auto_wake_antigravity": val,
                "agy_wake": agy_runner.get_status(include_bin=True),
            }
        )

    @mcp.custom_route("/api/devices", methods=["GET"])
    async def api_devices(_: Request) -> JSONResponse:
        return JSONResponse({"devices": storage.list_web_sessions()})

    @mcp.custom_route("/api/devices/revoke-all", methods=["POST"])
    async def api_devices_revoke_all(_: Request) -> JSONResponse:
        count = storage.revoke_all_web_sessions()
        return JSONResponse({"ok": True, "revoked_count": count})

    @mcp.custom_route("/api/devices/{session_id}/revoke", methods=["POST"])
    async def api_device_revoke(request: Request) -> JSONResponse:
        sid = str(request.path_params["session_id"])
        return JSONResponse({"ok": storage.revoke_web_session(sid)})

    @mcp.custom_route("/api/devices/{session_id}/rename", methods=["POST"])
    async def api_device_rename(request: Request) -> JSONResponse:
        sid = str(request.path_params["session_id"])
        body = await request.json()
        nick = str(body.get("nickname", ""))
        return JSONResponse({"ok": storage.rename_web_session(sid, nick)})

    @mcp.custom_route("/api/devices/{session_id}", methods=["DELETE"])
    async def api_device_delete(request: Request) -> JSONResponse:
        sid = str(request.path_params["session_id"])
        return JSONResponse({"ok": storage.delete_web_session(sid)})

    @mcp.custom_route("/api/messages", methods=["POST", "DELETE"])
    async def api_messages(request: Request) -> JSONResponse:
        if request.method == "DELETE":
            n = storage.clear_messages()
            return JSONResponse({"ok": True, "deleted": n})
        body = await request.json()
        msg = storage.post_message(
            sender=str(body.get("sender", "user")),
            content=str(body.get("content", "")),
            room=str(body.get("room", "main")),
            mentions=body.get("mentions") or [],
            doc_ref=str(body.get("doc_ref", "")),
        )
        auto_wake: dict[str, Any] = {"started": False}
        if (
            msg["sender"] == "user"
            and storage.is_auto_wake_antigravity()
            and is_antigravity_mentioned(msg.get("mentions"), msg.get("content", ""))
        ):
            auto_wake = agy_runner.trigger(msg, storage.get_active_workspace())
        return JSONResponse({"ok": True, "message": msg, "auto_wake": auto_wake})

    @mcp.custom_route("/api/tasks", methods=["POST"])
    async def api_tasks(request: Request) -> JSONResponse:
        body = await request.json()
        t = storage.create_task(
            title=str(body.get("title", "")),
            owner=str(body.get("owner", "user")),
            assignee=str(body.get("assignee", "")),
            summary=str(body.get("summary", "")),
        )
        return JSONResponse({"ok": True, "task": t})

    @mcp.custom_route("/api/tasks/{task_id:int}", methods=["PATCH", "DELETE"])
    async def api_task_item(request: Request) -> JSONResponse:
        task_id = int(request.path_params["task_id"])
        if request.method == "DELETE":
            return JSONResponse({"ok": storage.delete_task(task_id)})
        body = await request.json()
        t = storage.update_task(
            task_id,
            status=body.get("status"),
            assignee=body.get("assignee"),
            summary=body.get("summary"),
            review_round=body.get("review_round"),
        )
        return JSONResponse({"ok": True, "task": t})

    @mcp.custom_route("/api/doc", methods=["GET", "POST"])
    async def api_doc(request: Request) -> JSONResponse:
        ws = storage.get_active_workspace()
        if request.method == "GET":
            name = request.query_params.get("name", "")
            try:
                return JSONResponse(read_collab_doc(ws, name=name))
            except Exception as exc:
                return JSONResponse({"error": str(exc)}, status_code=400)
        body = await request.json()
        try:
            res = write_collab_doc(
                ws,
                name=str(body.get("name", "")),
                content=str(body.get("content", "")),
                author="user",
            )
            return JSONResponse(res)
        except Exception as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    inner_app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
        host="127.0.0.1",
    )
    wrapped_app = CollabAuthMiddleware(inner_app, storage)
    return wrapped_app, storage


def main() -> None:
    parser = argparse.ArgumentParser(description="反重力 × Gemini 多 Agent 协作中枢 (collab-hub-mcp)")
    parser.add_argument("--host", default=os.environ.get("COLLAB_HUB_HOST", "127.0.0.1"), help="监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=int(os.environ.get("COLLAB_HUB_PORT", "8787")), help="监听端口")
    args = parser.parse_args()

    app, storage = build_app(port=args.port)
    print(f"[collab-hub-mcp] 本地看板: http://{args.host}:{args.port}/")
    print(f"[collab-hub-mcp] 本机 MCP: http://{args.host}:{args.port}/mcp")
    print(f"[collab-hub-mcp] 当前项目: {storage.get_active_workspace()}")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")

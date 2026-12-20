from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("COLLAB_HUB_DATA_DIR") or (PROJECT_ROOT / "data")).resolve()
CONFIG_PATH = DATA_DIR / "config.json"
DB_PATH = DATA_DIR / "hub.db"
RUNTIME_PATH = DATA_DIR / "runtime.json"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


class HubStorage:
    """Local SQLite + JSON config storage for collab-hub-mcp."""

    def __init__(self, data_dir: Path | None = None) -> None:
        env_dir = os.environ.get("COLLAB_HUB_DATA_DIR", "").strip()
        self.data_dir = (data_dir or (Path(env_dir) if env_dir else PROJECT_ROOT / "data")).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.data_dir / "config.json"
        self.db_path = self.data_dir / "hub.db"
        self.runtime_path = self.data_dir / "runtime.json"
        self._init_config()
        self._init_db()
        self.prune_expired_auth()

    def _init_config(self) -> None:
        if not self.config_path.exists():
            default_ws = str(PROJECT_ROOT)
            cfg = {
                "secret_token": secrets.token_urlsafe(24),
                "session_secret": secrets.token_hex(32),
                "web_password_hash": "",
                "active_workspace": default_ws,
                "recent_workspaces": [default_ws],
                "port": 8787,
                "max_review_rounds": 2,
                "auto_wake_antigravity": False,
            }
            self._save_config(cfg)
        else:
            cfg = self.get_config()
            changed = False
            if not cfg.get("secret_token"):
                cfg["secret_token"] = secrets.token_urlsafe(24)
                changed = True
            if not cfg.get("session_secret"):
                cfg["session_secret"] = secrets.token_hex(32)
                changed = True
            if "web_password_hash" not in cfg:
                cfg["web_password_hash"] = ""
                changed = True
            if "recent_workspaces" not in cfg:
                ws = cfg.get("active_workspace") or str(PROJECT_ROOT)
                cfg["recent_workspaces"] = [ws]
                changed = True
            if "max_review_rounds" not in cfg:
                cfg["max_review_rounds"] = 2
                changed = True
            if "auto_wake_antigravity" not in cfg:
                cfg["auto_wake_antigravity"] = False
                changed = True
            if changed:
                self._save_config(cfg)

    def get_config(self) -> dict[str, Any]:
        with self.config_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _save_config(self, cfg: dict[str, Any]) -> None:
        tmp = self.config_path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.config_path)

    def get_secret_token(self) -> str:
        return str(self.get_config()["secret_token"])

    def get_session_secret(self) -> str:
        return str(self.get_config()["session_secret"])

    def has_custom_web_password(self) -> bool:
        return bool(self.get_config().get("web_password_hash"))

    def is_auto_wake_antigravity(self) -> bool:
        return bool(self.get_config().get("auto_wake_antigravity", False))

    def set_auto_wake_antigravity(self, enabled: bool) -> bool:
        cfg = self.get_config()
        val = bool(enabled)
        cfg["auto_wake_antigravity"] = val
        self._save_config(cfg)
        return val

    def set_web_password(self, password: str) -> bool:
        cfg = self.get_config()
        pwd = password.strip()
        if not pwd:
            cfg["web_password_hash"] = ""
            self._save_config(cfg)
            return False
        if len(pwd) < 4:
            raise ValueError("密码至少需要 4 位字符")
        salt = secrets.token_hex(16)
        dk = hashlib.pbkdf2_hmac("sha256", pwd.encode("utf-8"), salt.encode("ascii"), 120000).hex()
        cfg["web_password_hash"] = f"pbkdf2_sha256${salt}${dk}"
        self._save_config(cfg)
        return True

    def verify_web_passphrase(self, passphrase: str) -> str:
        """Returns login method ('secret_token' or 'password') if valid, else ''."""
        cand = passphrase.strip()
        if not cand:
            return ""
        if hmac.compare_digest(cand, self.get_secret_token()):
            return "secret_token"
        stored = str(self.get_config().get("web_password_hash") or "")
        if stored.startswith("pbkdf2_sha256$"):
            parts = stored.split("$")
            if len(parts) == 3:
                _, salt, expected = parts
                dk = hashlib.pbkdf2_hmac("sha256", cand.encode("utf-8"), salt.encode("ascii"), 120000).hex()
                if hmac.compare_digest(dk, expected):
                    return "password"
        return ""

    def rotate_secret_token(self) -> str:
        cfg = self.get_config()
        token = secrets.token_urlsafe(24)
        cfg["secret_token"] = token
        self._save_config(cfg)
        return token

    def get_active_workspace(self) -> Path:
        ws = self.get_config().get("active_workspace") or str(PROJECT_ROOT)
        return Path(ws).resolve()

    def set_active_workspace(self, workspace_path: str) -> dict[str, Any]:
        p = Path(workspace_path).expanduser().resolve()
        if not p.exists() or not p.is_dir():
            raise ValueError(f"目录不存在或不是文件夹: {workspace_path}")
        cfg = self.get_config()
        ws_str = str(p)
        cfg["active_workspace"] = ws_str
        recents = [r for r in cfg.get("recent_workspaces", []) if r.lower() != ws_str.lower()]
        recents.insert(0, ws_str)
        cfg["recent_workspaces"] = recents[:12]
        self._save_config(cfg)
        return cfg

    def get_runtime_info(self) -> dict[str, Any]:
        if not self.runtime_path.exists():
            return {"tunnel_url": "", "updated_at": ""}
        try:
            with self.runtime_path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"tunnel_url": "", "updated_at": ""}

    def set_tunnel_url(self, tunnel_url: str) -> dict[str, Any]:
        data = {
            "tunnel_url": tunnel_url.rstrip("/"),
            "updated_at": utc_now_iso(),
        }
        tmp = self.runtime_path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.runtime_path)
        return data

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS agents (
                    name TEXT PRIMARY KEY,
                    role TEXT NOT NULL DEFAULT '',
                    client TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'online',
                    last_seen TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room TEXT NOT NULL DEFAULT 'main',
                    sender TEXT NOT NULL,
                    mentions_json TEXT NOT NULL DEFAULT '[]',
                    content TEXT NOT NULL,
                    doc_ref TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'todo',
                    owner TEXT NOT NULL DEFAULT '',
                    assignee TEXT NOT NULL DEFAULT '',
                    summary TEXT NOT NULL DEFAULT '',
                    review_round INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oauth_clients (
                    client_id TEXT PRIMARY KEY,
                    client_name TEXT NOT NULL DEFAULT '',
                    redirect_uris_json TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oauth_codes (
                    code TEXT PRIMARY KEY,
                    client_id TEXT NOT NULL,
                    redirect_uri TEXT NOT NULL,
                    code_challenge TEXT NOT NULL DEFAULT '',
                    code_challenge_method TEXT NOT NULL DEFAULT '',
                    expires_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oauth_tokens (
                    token TEXT PRIMARY KEY,
                    client_id TEXT NOT NULL,
                    expires_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS web_sessions (
                    session_id TEXT PRIMARY KEY,
                    device_name TEXT NOT NULL DEFAULT '',
                    nickname TEXT NOT NULL DEFAULT '',
                    user_agent TEXT NOT NULL DEFAULT '',
                    ip TEXT NOT NULL DEFAULT '',
                    login_method TEXT NOT NULL DEFAULT 'password',
                    created_at TEXT NOT NULL,
                    last_seen TEXT NOT NULL,
                    last_seen_ts REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    revoked INTEGER NOT NULL DEFAULT 0
                );
                """
            )

    # ---- Agents ----
    def register_agent(self, name: str, role: str = "", client: str = "", status: str = "online") -> dict[str, Any]:
        clean_name = name.strip().lower()
        if not clean_name:
            raise ValueError("Agent 名称不能为空")
        now = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO agents (name, role, client, status, last_seen)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    role = CASE WHEN excluded.role != '' THEN excluded.role ELSE agents.role END,
                    client = CASE WHEN excluded.client != '' THEN excluded.client ELSE agents.client END,
                    status = excluded.status,
                    last_seen = excluded.last_seen
                """,
                (clean_name, role.strip(), client.strip(), status.strip() or "online", now),
            )
            row = conn.execute("SELECT * FROM agents WHERE name = ?", (clean_name,)).fetchone()
        return dict(row)

    def list_agents(self) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM agents ORDER BY last_seen DESC").fetchall()
        return [dict(r) for r in rows]

    # ---- Messages ----
    def post_message(
        self,
        sender: str,
        content: str,
        room: str = "main",
        mentions: list[str] | None = None,
        doc_ref: str = "",
    ) -> dict[str, Any]:
        clean_sender = sender.strip().lower() or "unknown"
        clean_room = room.strip().lower() or "main"
        clean_mentions = [m.strip().lstrip("@").lower() for m in (mentions or []) if m.strip()]
        now = utc_now_iso()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO messages (room, sender, mentions_json, content, doc_ref, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_room,
                    clean_sender,
                    json.dumps(clean_mentions, ensure_ascii=False),
                    content.strip(),
                    doc_ref.strip(),
                    now,
                ),
            )
            msg_id = cur.lastrowid
            # Also touch agent last_seen for real agent senders (exclude user/system notices)
            if clean_sender not in {"user", "system"}:
                conn.execute(
                    """
                    INSERT INTO agents (name, role, client, status, last_seen)
                    VALUES (?, '', '', 'online', ?)
                    ON CONFLICT(name) DO UPDATE SET last_seen = excluded.last_seen, status = 'online'
                    """,
                    (clean_sender, now),
                )
            row = conn.execute("SELECT * FROM messages WHERE id = ?", (msg_id,)).fetchone()
        return self._row_to_message(row)

    def read_messages(
        self,
        room: str = "main",
        limit: int = 25,
        since_id: int = 0,
        mention_only: str = "",
    ) -> list[dict[str, Any]]:
        clean_room = room.strip().lower() or "main"
        limit = max(1, min(limit, 100))
        with self._conn() as conn:
            if since_id > 0:
                rows = conn.execute(
                    "SELECT * FROM messages WHERE room = ? AND id > ? ORDER BY id ASC LIMIT ?",
                    (clean_room, since_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM messages WHERE room = ? ORDER BY id DESC LIMIT ?",
                    (clean_room, limit),
                ).fetchall()
                rows = list(reversed(rows))
        msgs = [self._row_to_message(r) for r in rows]
        if mention_only.strip():
            target = mention_only.strip().lstrip("@").lower()
            msgs = [
                m
                for m in msgs
                if target in m["mentions"] or f"@{target}" in m["content"].lower()
            ]
        return msgs

    def clear_messages(self, room: str = "main") -> int:
        clean_room = room.strip().lower() or "main"
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM messages WHERE room = ?", (clean_room,))
            return cur.rowcount

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "room": row["room"],
            "sender": row["sender"],
            "mentions": json.loads(row["mentions_json"] or "[]"),
            "content": row["content"],
            "doc_ref": row["doc_ref"],
            "created_at": row["created_at"],
        }

    # ---- Tasks ----
    def list_tasks(self, status: str = "") -> list[dict[str, Any]]:
        with self._conn() as conn:
            if status.strip():
                rows = conn.execute(
                    "SELECT * FROM tasks WHERE status = ? ORDER BY id DESC LIMIT 50",
                    (status.strip().lower(),),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT 50").fetchall()
        return [dict(r) for r in rows]

    def create_task(
        self,
        title: str,
        owner: str = "user",
        assignee: str = "",
        summary: str = "",
        status: str = "todo",
    ) -> dict[str, Any]:
        if not title.strip():
            raise ValueError("任务标题不能为空")
        now = utc_now_iso()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO tasks (title, status, owner, assignee, summary, review_round, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    title.strip(),
                    status.strip().lower() or "todo",
                    owner.strip().lower(),
                    assignee.strip().lower(),
                    summary.strip(),
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)

    def update_task(
        self,
        task_id: int,
        *,
        status: str | None = None,
        assignee: str | None = None,
        summary: str | None = None,
        review_round: int | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self._conn() as conn:
            existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not existing:
                raise ValueError(f"任务 #{task_id} 不存在")
            new_status = status.strip().lower() if status else existing["status"]
            new_assignee = assignee.strip().lower() if assignee is not None and assignee != "" else existing["assignee"]
            new_summary = summary.strip() if summary is not None and summary != "" else existing["summary"]
            new_round = review_round if review_round is not None else existing["review_round"]
            conn.execute(
                """
                UPDATE tasks
                SET status = ?, assignee = ?, summary = ?, review_round = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_status, new_assignee, new_summary, new_round, now, task_id),
            )
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)

    def delete_task(self, task_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0

    # ---- OAuth 2.1 + DCR ----
    def register_oauth_client(self, client_name: str, redirect_uris: list[str]) -> dict[str, Any]:
        client_id = f"ch_{secrets.token_urlsafe(16)}"
        now = time.time()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO oauth_clients (client_id, client_name, redirect_uris_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (client_id, client_name, json.dumps(redirect_uris), now),
            )
        return {
            "client_id": client_id,
            "client_name": client_name,
            "redirect_uris": redirect_uris,
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
        }

    def get_oauth_client(self, client_id: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM oauth_clients WHERE client_id = ?", (client_id,)).fetchone()
        if not row:
            return None
        return {
            "client_id": row["client_id"],
            "client_name": row["client_name"],
            "redirect_uris": json.loads(row["redirect_uris_json"] or "[]"),
        }

    def create_oauth_code(
        self,
        client_id: str,
        redirect_uri: str,
        code_challenge: str,
        code_challenge_method: str,
    ) -> str:
        code = secrets.token_urlsafe(32)
        expires_at = time.time() + 300
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO oauth_codes (code, client_id, redirect_uri, code_challenge, code_challenge_method, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (code, client_id, redirect_uri, code_challenge, code_challenge_method, expires_at),
            )
        return code

    def consume_oauth_code(self, code: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM oauth_codes WHERE code = ?", (code,)).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM oauth_codes WHERE code = ?", (code,))
        if float(row["expires_at"]) < time.time():
            return None
        return dict(row)

    def create_oauth_token(self, client_id: str, ttl_seconds: int = 86400 * 30) -> str:
        token = f"cht_{secrets.token_urlsafe(32)}"
        expires_at = time.time() + ttl_seconds
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO oauth_tokens (token, client_id, expires_at) VALUES (?, ?, ?)",
                (token, client_id, expires_at),
            )
        return token

    def validate_oauth_token(self, token: str) -> bool:
        with self._conn() as conn:
            row = conn.execute("SELECT expires_at FROM oauth_tokens WHERE token = ?", (token,)).fetchone()
        if not row:
            return False
        return float(row["expires_at"]) >= time.time()

    # ---- Remote Web Device Sessions ----
    @staticmethod
    def parse_device_name(user_agent: str) -> str:
        ua = user_agent or ""
        ul = ua.lower()
        if "iphone" in ul:
            os_name = "iPhone"
        elif "ipad" in ul:
            os_name = "iPad"
        elif "android" in ul:
            os_name = "Android"
        elif "windows" in ul:
            os_name = "Windows"
        elif "macintosh" in ul or "mac os" in ul:
            os_name = "macOS"
        elif "linux" in ul:
            os_name = "Linux"
        else:
            os_name = "未知设备"

        if "edg/" in ul or "edga/" in ul or "edgios/" in ul:
            br = "Edge"
        elif "micromessenger" in ul:
            br = "微信内置浏览器"
        elif "crios" in ul or ("chrome" in ul and "safari" in ul):
            br = "Chrome"
        elif "firefox" in ul or "fxios" in ul:
            br = "Firefox"
        elif "safari" in ul:
            br = "Safari"
        elif "python" in ul or "curl" in ul:
            br = "脚本客户端"
        else:
            br = "浏览器"
        return f"{os_name} · {br}"

    def create_web_session(self, ip: str, user_agent: str, login_method: str, ttl_seconds: int) -> str:
        session_id = secrets.token_urlsafe(18)
        now_iso = utc_now_iso()
        now_ts = time.time()
        device_name = self.parse_device_name(user_agent)
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO web_sessions (
                    session_id, device_name, nickname, user_agent, ip,
                    login_method, created_at, last_seen, last_seen_ts, expires_at, revoked
                ) VALUES (?, ?, '', ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    session_id,
                    device_name,
                    (user_agent or "")[:240],
                    (ip or "")[:64],
                    login_method,
                    now_iso,
                    now_iso,
                    now_ts,
                    now_ts + ttl_seconds,
                ),
            )
        return session_id

    def validate_and_touch_web_session(self, session_id: str, ip: str = "") -> bool:
        now_ts = time.time()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT revoked, expires_at, last_seen_ts, ip FROM web_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if not row:
                return False
            if int(row["revoked"]) != 0 or float(row["expires_at"]) < now_ts:
                return False
            # Update last_seen at most once per 30 seconds or when IP changes
            if now_ts - float(row["last_seen_ts"]) > 30 or (ip and ip != row["ip"]):
                conn.execute(
                    "UPDATE web_sessions SET last_seen = ?, last_seen_ts = ?, ip = COALESCE(NULLIF(?, ''), ip) WHERE session_id = ?",
                    (utc_now_iso(), now_ts, ip, session_id),
                )
        return True

    def list_web_sessions(self) -> list[dict[str, Any]]:
        now_ts = time.time()
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM web_sessions ORDER BY revoked ASC, last_seen_ts DESC LIMIT 100"
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            if int(d["revoked"]) != 0:
                d["state"] = "revoked"
            elif float(d["expires_at"]) < now_ts:
                d["state"] = "expired"
            else:
                d["state"] = "active"
            out.append(d)
        return out

    def rename_web_session(self, session_id: str, nickname: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE web_sessions SET nickname = ? WHERE session_id = ?",
                (nickname.strip()[:40], session_id),
            )
            return cur.rowcount > 0

    def revoke_web_session(self, session_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE web_sessions SET revoked = 1 WHERE session_id = ?",
                (session_id,),
            )
            return cur.rowcount > 0

    def revoke_all_web_sessions(self) -> int:
        with self._conn() as conn:
            cur = conn.execute("UPDATE web_sessions SET revoked = 1 WHERE revoked = 0")
            return cur.rowcount

    def delete_web_session(self, session_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM web_sessions WHERE session_id = ?", (session_id,))
            return cur.rowcount > 0

    def prune_expired_auth(self) -> None:
        """Remove expired one-time OAuth codes and expired tokens on startup."""
        now_ts = time.time()
        with self._conn() as conn:
            conn.execute("DELETE FROM oauth_codes WHERE expires_at < ?", (now_ts,))
            conn.execute("DELETE FROM oauth_tokens WHERE expires_at < ?", (now_ts,))

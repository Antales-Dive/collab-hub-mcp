from __future__ import annotations

import base64
import hashlib
import hmac
import html
import os
import time
from collections import defaultdict
from datetime import datetime
from http.cookies import SimpleCookie
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .storage import HubStorage

SESSION_COOKIE_NAME = "collab_hub_session"
SESSION_TTL_SECONDS = 86400 * 30  # 30 days


def _is_local_request(scope: Scope) -> bool:
    client = scope.get("client")
    client_host = client[0] if client else ""
    if client_host not in {"127.0.0.1", "::1", "localhost"}:
        return False
    headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
    for proxy_hdr in ("cf-connecting-ip", "cf-ray", "x-forwarded-for", "x-real-ip", "tailscale-funnel-request"):
        if proxy_hdr in headers:
            return False
    host = headers.get("host", "").lower()
    if host and not (
        host.startswith("127.0.0.1")
        or host.startswith("localhost")
        or host.startswith("[::1]")
    ):
        return False
    return True


def _remote_client_ip(scope: Scope, headers: dict[str, str]) -> str:
    for h in ("cf-connecting-ip", "x-forwarded-for", "x-real-ip"):
        if headers.get(h):
            return headers[h].split(",")[0].strip()
    client = scope.get("client")
    return client[0] if client else "unknown"


def _public_base_url(scope: Scope) -> str:
    headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
    proto = headers.get("x-forwarded-proto") or scope.get("scheme") or "https"
    host = headers.get("x-forwarded-host") or headers.get("host") or "127.0.0.1:8787"
    if host.endswith(".trycloudflare.com") or host.endswith(".lhr.life") or host.endswith(".ts.net") or "cf-ray" in headers or "tailscale-funnel-request" in headers:
        proto = "https"
    return f"{proto}://{host}".rstrip("/")


def _verify_pkce_s256(code_verifier: str, code_challenge: str) -> bool:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    computed = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return hmac.compare_digest(computed, code_challenge)


def _append_query(url: str, params: dict[str, str]) -> str:
    parsed = urlparse(url)
    existing = parse_qs(parsed.query, keep_blank_values=True)
    merged: list[tuple[str, str]] = []
    for k, vals in existing.items():
        for v in vals:
            merged.append((k, v))
    for k, v in params.items():
        if v is not None:
            merged.append((k, v))
    return urlunparse(parsed._replace(query=urlencode(merged)))


def _normalize_mcp_scope(scope: Scope) -> Scope:
    """Ensure path='/mcp' and Accept header satisfies MCP Streamable HTTP strict check."""
    new_scope = dict(scope)
    new_scope["path"] = "/mcp"
    new_scope["raw_path"] = b"/mcp"
    orig_headers = list(scope.get("headers", []))
    new_headers: list[tuple[bytes, bytes]] = []
    saw_accept = False
    for k, v in orig_headers:
        if k.lower() == b"accept":
            saw_accept = True
            val = v.decode("latin1").lower()
            if "application/json" in val and "text/event-stream" in val:
                new_headers.append((k, v))
            else:
                new_headers.append((b"accept", b"application/json, text/event-stream"))
        else:
            new_headers.append((k, v))
    if not saw_accept:
        new_headers.append((b"accept", b"application/json, text/event-stream"))
    new_scope["headers"] = new_headers
    return new_scope


def _security_headers() -> dict[str, str]:
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
    }


def _cors_headers(origin: str = "*") -> dict[str, str]:
    return {
        "Access-Control-Allow-Origin": origin or "*",
        "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
        "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept, X-API-Key, Mcp-Session-Id, MCP-Protocol-Version",
        "Access-Control-Expose-Headers": "Mcp-Session-Id, WWW-Authenticate",
    }


def _sign_session(secret: str, session_id: str) -> str:
    payload = f"v2.{session_id}"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _extract_verified_session_id(secret: str, cookie_val: str) -> str:
    if not cookie_val:
        return ""
    parts = cookie_val.split(".")
    if len(parts) != 3 or parts[0] != "v2":
        return ""
    session_id = parts[1]
    expected = _sign_session(secret, session_id)
    if hmac.compare_digest(cookie_val, expected):
        return session_id
    return ""


def _extract_cookie(cookie_header: str, name: str) -> str:
    if not cookie_header:
        return ""
    c = SimpleCookie()
    try:
        c.load(cookie_header)
    except Exception:
        return ""
    morsel = c.get(name)
    return morsel.value if morsel else ""


def _dashboard_login_html(error: str = "", has_custom_pwd: bool = False) -> str:
    err_block = f'<div class="err">{html.escape(error)}</div>' if error else ""
    hint = "请输入你设置的「远程访问密码」或本机安全口令 (Secret Token)：" if has_custom_pwd else "请输入本机协作台「接入配置」中的安全口令 (Secret Token)："
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>登录 · 反重力 × Gemini 协作中枢</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px;
      font-family: "Inter", "Segoe UI", "PingFang SC", "Microsoft YaHei UI", system-ui, sans-serif;
      background-color: #f4f6fb;
      background-image:
        radial-gradient(ellipse 65% 45% at 10% 0%, rgba(99, 102, 241, 0.12), transparent 60%),
        radial-gradient(ellipse 55% 45% at 90% 100%, rgba(14, 165, 233, 0.10), transparent 60%);
      color: #0f172a;
    }}
    .card {{
      width: min(400px, 100%); background: rgba(255,255,255,0.92); backdrop-filter: blur(18px);
      border: 1px solid rgba(15, 23, 42, 0.08); border-radius: 18px; padding: 30px 26px;
      box-shadow: 0 2px 6px rgba(15,23,42,.04), 0 20px 50px rgba(15,23,42,.10);
    }}
    .logo {{
      width: 42px; height: 42px; border-radius: 12px; margin-bottom: 14px;
      background: linear-gradient(135deg, #4f46e5 0%, #8b5cf6 55%, #06b6d4 100%);
      display: grid; place-items: center;
      box-shadow: 0 6px 18px rgba(79, 70, 229, 0.28);
    }}
    h1 {{ font-size: 19px; margin: 0 0 6px; font-weight: 700; letter-spacing: -.2px; }}
    p {{ font-size: 13px; color: #64748b; line-height: 1.6; margin: 0 0 20px; }}
    label {{ display: block; font-size: 12.5px; font-weight: 600; color: #334155; margin-bottom: 7px; }}
    input[type=password] {{
      width: 100%; padding: 11px 13px; border-radius: 10px;
      border: 1px solid rgba(15, 23, 42, 0.16); background: #fff; color: #0f172a;
      font-size: 14px; outline: none; transition: border-color .15s, box-shadow .15s;
    }}
    input[type=password]:focus {{ border-color: #4f46e5; box-shadow: 0 0 0 3px rgba(79,70,229,.12); }}
    .remember {{
      display: flex; align-items: center; gap: 7px; margin-top: 12px;
      font-size: 12.5px; color: #475569; cursor: pointer; user-select: none;
    }}
    button {{
      margin-top: 18px; width: 100%; padding: 11px; border: 0; border-radius: 10px;
      background: linear-gradient(135deg, #4f46e5, #6366f1); color: #fff;
      font-weight: 650; font-size: 14px; cursor: pointer;
      box-shadow: 0 4px 14px rgba(79, 70, 229, 0.28);
    }}
    button:hover {{ filter: brightness(1.06); }}
    .err {{
      background: #fff1f2; border: 1px solid #fecdd3; color: #be123c;
      padding: 10px 12px; border-radius: 10px; font-size: 12.5px; margin-bottom: 14px;
    }}
    .foot {{ margin-top: 16px; font-size: 11.5px; color: #94a3b8; text-align: center; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>
      </svg>
    </div>
    <h1>反重力 × Gemini 协作中枢</h1>
    <p>检测到你正从其他设备远程访问，验证口令后即可实时查看协作大厅、任务板与 <code>.collab/</code> 白板。</p>
    {err_block}
    <form method="post" action="/login">
      <label for="passphrase">{html.escape(hint)}</label>
      <input id="passphrase" name="passphrase" type="password" required autofocus placeholder="输入安全口令或远程密码" />
      <label class="remember">
        <input type="checkbox" name="remember" value="1" checked />
        在此设备保持登录 30 天（HttpOnly 加密 Cookie）
      </label>
      <button type="submit">进入协作台</button>
    </form>
    <div class="foot">已启用防爆破保护 · 源码仅支持本机修改</div>
  </div>
</body>
</html>"""


def _oauth_authorize_html(
    *,
    client_name: str,
    client_id: str,
    redirect_uri: str,
    state: str,
    code_challenge: str,
    code_challenge_method: str,
    error: str = "",
) -> str:
    err_block = f'<div class="err">{html.escape(error)}</div>' if error else ""
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>授权接入本地协作中枢 (Collab Hub MCP)</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #f4f6fb; color: #0f172a; display:flex; align-items:center; justify-content:center; min-height:100vh; margin:0; }}
    .card {{ background:#fff; border:1px solid #e2e8f0; border-radius:16px; padding:28px; width:min(420px, 92vw); box-shadow:0 16px 40px rgba(15,23,42,.1); }}
    h1 {{ font-size:19px; margin:0 0 8px; color:#0f172a; }}
    p {{ font-size:13px; color:#475569; line-height:1.6; margin:0 0 18px; }}
    label {{ display:block; font-size:13px; font-weight:600; margin-bottom:6px; color:#334155; }}
    input[type=password] {{ width:100%; box-sizing:border-box; padding:11px 12px; border-radius:10px; border:1px solid #cbd5e1; background:#fff; color:#0f172a; font-size:14px; }}
    button {{ margin-top:16px; width:100%; padding:11px; border:0; border-radius:10px; background:#4f46e5; color:#fff; font-weight:600; font-size:14px; cursor:pointer; }}
    button:hover {{ background:#4338ca; }}
    .meta {{ background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:10px 12px; font-size:12px; color:#64748b; margin-bottom:16px; word-break:break-all; }}
    .err {{ background:#fff1f2; border:1px solid #fda4af; color:#be123c; padding:10px 12px; border-radius:10px; font-size:13px; margin-bottom:14px; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>授权连接到本机协作中枢</h1>
    <p>客户端 <b>{html.escape(client_name or client_id)}</b> 请求访问你的 <code>collab-hub-mcp</code>（源码只读 + .collab 共享白板 + 多 Agent 大厅）。</p>
    <div class="meta">回调地址：{html.escape(redirect_uri)}</div>
    {err_block}
    <form method="post" action="/oauth/authorize">
      <input type="hidden" name="client_id" value="{html.escape(client_id)}" />
      <input type="hidden" name="redirect_uri" value="{html.escape(redirect_uri)}" />
      <input type="hidden" name="state" value="{html.escape(state)}" />
      <input type="hidden" name="code_challenge" value="{html.escape(code_challenge)}" />
      <input type="hidden" name="code_challenge_method" value="{html.escape(code_challenge_method)}" />
      <label for="passphrase">请输入本机协作台「接入配置」中的安全口令 (Secret Token)：</label>
      <input id="passphrase" name="passphrase" type="password" required autofocus placeholder="粘贴本机 Secret Token" />
      <button type="submit">确认授权接入</button>
    </form>
  </div>
</body>
</html>"""


class CollabAuthMiddleware:
    """
    Universal compatibility middleware:
    - Localhost (127.0.0.1 / ::1 without proxy headers): passwordless access to Dashboard + /mcp.
    - Remote (via Tailscale Funnel / tunnel):
      * Dashboard `/` & `/api/*` protected by signed 30-day HttpOnly session cookie (Login at `/login`).
      * Unknown scanner paths (`/.env`, `/.git/config`, etc.) strictly return 403 Forbidden.
      * Supports No-Auth Secret Path `/s/<SECRET_TOKEN>/mcp`, Bearer/X-API-Key, and full OAuth 2.1 + PKCE + DCR.
    """

    def __init__(self, app: ASGIApp, storage: HubStorage) -> None:
        self.app = app
        self.storage = storage
        self.access_log_path = self.storage.data_dir / "remote_access.log"
        self._login_failures: dict[str, list[float]] = defaultdict(list)

    def _is_valid_token(self, token: str) -> bool:
        if not token:
            return False
        if hmac.compare_digest(token, self.storage.get_secret_token()):
            return True
        return self.storage.validate_oauth_token(token)

    def _has_valid_web_session(self, req_headers: dict[str, str], client_ip: str = "") -> bool:
        cookie_val = _extract_cookie(req_headers.get("cookie", ""), SESSION_COOKIE_NAME)
        sid = _extract_verified_session_id(self.storage.get_session_secret(), cookie_val)
        if not sid:
            return False
        return self.storage.validate_and_touch_web_session(sid, ip=client_ip)

    def _is_rate_limited(self, ip: str) -> bool:
        now = time.time()
        recent = [t for t in self._login_failures[ip] if now - t < 900]
        self._login_failures[ip] = recent
        return len(recent) >= 5

    def _record_login_failure(self, ip: str) -> None:
        self._login_failures[ip].append(time.time())

    def _log_remote(self, method: str, path: str, status: int, headers: dict[str, str]) -> None:
        if os.environ.get("COLLAB_HUB_LOG_REMOTE", "1") == "0":
            return
        try:
            # Simple size cap rotation at 5MB to prevent unbounded growth
            if self.access_log_path.exists() and self.access_log_path.stat().st_size > 5 * 1024 * 1024:
                backup = self.access_log_path.with_suffix(".log.1")
                os.replace(self.access_log_path, backup)
            secret = self.storage.get_secret_token()
            safe_path = path.replace(secret, "<SECRET>") if secret else path
            ua = headers.get("user-agent", "")[:80]
            acc = headers.get("accept", "")[:60]
            ts = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{ts}] {method} {safe_path} -> {status} | accept={acc} | ua={ua}\n"
            with self.access_log_path.open("a", encoding="utf-8") as f:
                f.write(line)
        except Exception:
            pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path: str = scope.get("path", "")
        method: str = scope.get("method", "GET").upper()
        req_headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
        origin = req_headers.get("origin", "*")
        is_local = _is_local_request(scope)
        base_url = _public_base_url(scope)
        client_ip = _remote_client_ip(scope, req_headers)

        captured_status = 200

        async def send_with_cors_and_log(message: Message) -> None:
            nonlocal captured_status
            if message["type"] == "http.response.start":
                captured_status = int(message.get("status", 200))
                hdrs = list(message.get("headers", []))
                existing = {k.lower() for k, _ in hdrs}
                for sk, sv in _security_headers().items():
                    if sk.lower().encode("latin1") not in existing:
                        hdrs.append((sk.lower().encode("latin1"), sv.encode("latin1")))
                        existing.add(sk.lower().encode("latin1"))
                if not is_local and (
                    path.startswith("/mcp")
                    or path.startswith("/s/")
                    or path.startswith("/oauth/")
                    or path.startswith("/.well-known/")
                    or path == "/health"
                ):
                    for ck, cv in _cors_headers(origin).items():
                        if ck.lower().encode("latin1") not in existing:
                            hdrs.append((ck.lower().encode("latin1"), cv.encode("latin1")))
                message = {**message, "headers": hdrs}
            await send(message)

        try:
            # ---- CORS preflight ----
            if method == "OPTIONS" and (
                path.startswith("/mcp")
                or path.startswith("/s/")
                or path.startswith("/oauth/")
                or path.startswith("/.well-known/")
            ):
                resp = Response(status_code=204, headers=_cors_headers(origin))
                await resp(scope, receive, send_with_cors_and_log)
                return

            # ---- Remote Dashboard Login / Logout ----
            if path == "/login":
                if is_local or self._has_valid_web_session(req_headers, client_ip):
                    resp = RedirectResponse(url="/", status_code=302)
                    await resp(scope, receive, send_with_cors_and_log)
                    return
                if method == "GET":
                    resp = HTMLResponse(_dashboard_login_html(has_custom_pwd=self.storage.has_custom_web_password()))
                    await resp(scope, receive, send_with_cors_and_log)
                    return
                if method == "POST":
                    if self._is_rate_limited(client_ip):
                        resp = HTMLResponse(
                            _dashboard_login_html(
                                error="输错次数过多，已触发安全锁定，请 15 分钟后再试。",
                                has_custom_pwd=self.storage.has_custom_web_password(),
                            ),
                            status_code=429,
                        )
                        await resp(scope, receive, send_with_cors_and_log)
                        return
                    request = Request(scope, receive)
                    form = await request.form()
                    passphrase = str(form.get("passphrase", "")).strip()
                    remember = str(form.get("remember", "")) == "1"
                    login_method = self.storage.verify_web_passphrase(passphrase)
                    if not login_method:
                        self._record_login_failure(client_ip)
                        resp = HTMLResponse(
                            _dashboard_login_html(
                                error="密码或口令不正确，请重试。",
                                has_custom_pwd=self.storage.has_custom_web_password(),
                            ),
                            status_code=401,
                        )
                        await resp(scope, receive, send_with_cors_and_log)
                        return
                    ttl = SESSION_TTL_SECONDS if remember else 86400
                    session_id = self.storage.create_web_session(
                        ip=client_ip,
                        user_agent=req_headers.get("user-agent", ""),
                        login_method=login_method,
                        ttl_seconds=ttl,
                    )
                    token = _sign_session(self.storage.get_session_secret(), session_id)
                    resp = RedirectResponse(url="/", status_code=302)
                    resp.set_cookie(
                        key=SESSION_COOKIE_NAME,
                        value=token,
                        max_age=ttl if remember else None,
                        httponly=True,
                        secure=True,
                        samesite="lax",
                        path="/",
                    )
                    await resp(scope, receive, send_with_cors_and_log)
                    return

            if path == "/logout" and method in {"GET", "POST"}:
                cookie_val = _extract_cookie(req_headers.get("cookie", ""), SESSION_COOKIE_NAME)
                sid = _extract_verified_session_id(self.storage.get_session_secret(), cookie_val)
                if sid:
                    self.storage.revoke_web_session(sid)
                resp = RedirectResponse(url="/login" if not is_local else "/", status_code=302)
                resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
                await resp(scope, receive, send_with_cors_and_log)
                return

            # ---- OAuth discovery & endpoints ----
            if path.startswith("/.well-known/oauth-protected-resource/s/"):
                resp = JSONResponse({"error": "not_oauth_protected"}, status_code=404)
                await resp(scope, receive, send_with_cors_and_log)
                return

            if path in {"/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/mcp"}:
                resp = JSONResponse(
                    {
                        "resource": f"{base_url}/mcp",
                        "authorization_servers": [base_url],
                        "bearer_methods_supported": ["header"],
                        "scopes_supported": ["mcp"],
                    }
                )
                await resp(scope, receive, send_with_cors_and_log)
                return

            if path == "/.well-known/oauth-authorization-server":
                resp = JSONResponse(
                    {
                        "issuer": base_url,
                        "authorization_endpoint": f"{base_url}/oauth/authorize",
                        "token_endpoint": f"{base_url}/oauth/token",
                        "registration_endpoint": f"{base_url}/oauth/register",
                        "response_types_supported": ["code"],
                        "grant_types_supported": ["authorization_code", "refresh_token"],
                        "code_challenge_methods_supported": ["S256"],
                        "token_endpoint_auth_methods_supported": ["none", "client_secret_post", "client_secret_basic"],
                        "scopes_supported": ["mcp"],
                    }
                )
                await resp(scope, receive, send_with_cors_and_log)
                return

            if path == "/oauth/register" and method == "POST":
                request = Request(scope, receive)
                try:
                    body = await request.json()
                except Exception:
                    body = {}
                client_name = str(body.get("client_name") or "MCP Client")
                redirect_uris = body.get("redirect_uris") or []
                if not isinstance(redirect_uris, list) or not redirect_uris:
                    resp = JSONResponse({"error": "invalid_client_metadata", "error_description": "redirect_uris required"}, status_code=400)
                    await resp(scope, receive, send_with_cors_and_log)
                    return
                reg = self.storage.register_oauth_client(client_name, [str(u) for u in redirect_uris])
                reg["grant_types"] = ["authorization_code", "refresh_token"]
                resp = JSONResponse(reg, status_code=201)
                await resp(scope, receive, send_with_cors_and_log)
                return

            if path == "/oauth/authorize":
                request = Request(scope, receive)
                if method == "GET":
                    qp = request.query_params
                    client_id = qp.get("client_id", "")
                    redirect_uri = qp.get("redirect_uri", "")
                    state = qp.get("state", "")
                    code_challenge = qp.get("code_challenge", "")
                    code_challenge_method = qp.get("code_challenge_method", "S256")
                    client = self.storage.get_oauth_client(client_id)
                    client_name = client["client_name"] if client else client_id
                    resp = HTMLResponse(
                        _oauth_authorize_html(
                            client_name=client_name,
                            client_id=client_id,
                            redirect_uri=redirect_uri,
                            state=state,
                            code_challenge=code_challenge,
                            code_challenge_method=code_challenge_method,
                        )
                    )
                    await resp(scope, receive, send_with_cors_and_log)
                    return
                if method == "POST":
                    form = await request.form()
                    client_id = str(form.get("client_id", ""))
                    redirect_uri = str(form.get("redirect_uri", ""))
                    state = str(form.get("state", ""))
                    code_challenge = str(form.get("code_challenge", ""))
                    code_challenge_method = str(form.get("code_challenge_method", "S256"))
                    passphrase = str(form.get("passphrase", "")).strip()
                    if not self.storage.verify_web_passphrase(passphrase):
                        client = self.storage.get_oauth_client(client_id)
                        client_name = client["client_name"] if client else client_id
                        resp = HTMLResponse(
                            _oauth_authorize_html(
                                client_name=client_name,
                                client_id=client_id,
                                redirect_uri=redirect_uri,
                                state=state,
                                code_challenge=code_challenge,
                                code_challenge_method=code_challenge_method,
                                error="口令不正确，请从本机 http://127.0.0.1:8787 看板复制安全口令。",
                            ),
                            status_code=401,
                        )
                        await resp(scope, receive, send_with_cors_and_log)
                        return
                    code = self.storage.create_oauth_code(
                        client_id=client_id,
                        redirect_uri=redirect_uri,
                        code_challenge=code_challenge,
                        code_challenge_method=code_challenge_method,
                    )
                    target = _append_query(redirect_uri, {"code": code, **({"state": state} if state else {})})
                    resp = RedirectResponse(url=target, status_code=302)
                    await resp(scope, receive, send_with_cors_and_log)
                    return

            if path == "/oauth/token" and method == "POST":
                request = Request(scope, receive)
                ctype = (request.headers.get("content-type") or "").lower()
                data: dict[str, Any]
                if "application/json" in ctype:
                    data = await request.json()
                else:
                    form = await request.form()
                    data = dict(form)
                grant_type = str(data.get("grant_type", "authorization_code"))
                if grant_type == "refresh_token":
                    rt = str(data.get("refresh_token", ""))
                    if not self.storage.validate_oauth_token(rt):
                        resp = JSONResponse({"error": "invalid_grant"}, status_code=400)
                        await resp(scope, receive, send_with_cors_and_log)
                        return
                    new_access = self.storage.create_oauth_token("refreshed")
                    resp = JSONResponse(
                        {
                            "access_token": new_access,
                            "refresh_token": rt,
                            "token_type": "Bearer",
                            "expires_in": 86400 * 30,
                            "scope": "mcp",
                        }
                    )
                    await resp(scope, receive, send_with_cors_and_log)
                    return

                code = str(data.get("code", ""))
                code_verifier = str(data.get("code_verifier", ""))
                redirect_uri = str(data.get("redirect_uri", ""))
                record = self.storage.consume_oauth_code(code)
                if not record:
                    resp = JSONResponse({"error": "invalid_grant"}, status_code=400)
                    await resp(scope, receive, send_with_cors_and_log)
                    return
                if redirect_uri and record["redirect_uri"] and redirect_uri != record["redirect_uri"]:
                    resp = JSONResponse({"error": "invalid_grant", "error_description": "redirect_uri mismatch"}, status_code=400)
                    await resp(scope, receive, send_with_cors_and_log)
                    return
                if record["code_challenge"]:
                    if not code_verifier or not _verify_pkce_s256(code_verifier, record["code_challenge"]):
                        resp = JSONResponse({"error": "invalid_grant", "error_description": "PKCE verification failed"}, status_code=400)
                        await resp(scope, receive, send_with_cors_and_log)
                        return
                access_token = self.storage.create_oauth_token(record["client_id"])
                refresh_token = self.storage.create_oauth_token(record["client_id"], ttl_seconds=86400 * 180)
                resp = JSONResponse(
                    {
                        "access_token": access_token,
                        "refresh_token": refresh_token,
                        "token_type": "Bearer",
                        "expires_in": 86400 * 30,
                        "scope": "mcp",
                    }
                )
                await resp(scope, receive, send_with_cors_and_log)
                return

            # ---- Secret-path No-Auth MCP endpoint: /s/<token>/mcp ----
            if path.startswith("/s/"):
                parts = path.strip("/").split("/")
                if len(parts) >= 3 and parts[0] == "s" and parts[2] == "mcp":
                    provided_token = parts[1]
                    if hmac.compare_digest(provided_token, self.storage.get_secret_token()):
                        if method in {"GET", "HEAD"}:
                            resp = Response(status_code=405, headers={"Allow": "POST, DELETE, OPTIONS"})
                            await resp(scope, receive, send_with_cors_and_log)
                            return
                        new_scope = _normalize_mcp_scope(scope)
                        await self.app(new_scope, receive, send_with_cors_and_log)
                        return
                resp = JSONResponse({"error": "forbidden", "detail": "Invalid secret path"}, status_code=403)
                await resp(scope, receive, send_with_cors_and_log)
                return

            # ---- Local loopback requests ----
            if is_local:
                if (path == "/mcp" or path == "/mcp/") and method == "GET":
                    resp = Response(status_code=405, headers={"Allow": "POST, DELETE, OPTIONS"})
                    await resp(scope, receive, send)
                    return
                if path == "/mcp" or path == "/mcp/":
                    await self.app(_normalize_mcp_scope(scope), receive, send)
                    return
                await self.app(scope, receive, send)
                return

            # ---- Remote requests ----
            if path == "/health":
                resp = JSONResponse({"ok": True})
                await resp(scope, receive, send_with_cors_and_log)
                return

            # Remote Dashboard `/` (Passphrase login gated!)
            if path == "/" and method == "GET":
                if self._has_valid_web_session(req_headers, client_ip):
                    await self.app(scope, receive, send_with_cors_and_log)
                    return
                resp = HTMLResponse(_dashboard_login_html(has_custom_pwd=self.storage.has_custom_web_password()))
                await resp(scope, receive, send_with_cors_and_log)
                return

            # Admin-only endpoints: device management, password changes & local auto-wake are strictly localhost-only
            if path.startswith("/api/devices") or path in {"/api/web-password", "/api/auto-wake"}:
                resp = JSONResponse({"error": "forbidden", "detail": "设备管理、密码修改与自动唤醒开关仅允许在本机电脑操作"}, status_code=403)
                await resp(scope, receive, send_with_cors_and_log)
                return

            # Remote Dashboard API `/api/*` (requires valid signed session cookie!)
            if path.startswith("/api/"):
                if self._has_valid_web_session(req_headers, client_ip):
                    await self.app(scope, receive, send_with_cors_and_log)
                    return
                resp = JSONResponse({"error": "unauthorized", "detail": "请先登录协作台"}, status_code=401)
                await resp(scope, receive, send_with_cors_and_log)
                return

            if path == "/mcp" or path == "/mcp/":
                token = ""
                auth_hdr = req_headers.get("authorization", "")
                if auth_hdr.lower().startswith("bearer "):
                    token = auth_hdr[7:].strip()
                elif req_headers.get("x-api-key"):
                    token = req_headers["x-api-key"].strip()
                else:
                    qs = parse_qs(scope.get("query_string", b"").decode("latin1"))
                    if qs.get("token"):
                        token = qs["token"][0].strip()

                if self._is_valid_token(token):
                    if method in {"GET", "HEAD"}:
                        resp = Response(status_code=405, headers={"Allow": "POST, DELETE, OPTIONS"})
                        await resp(scope, receive, send_with_cors_and_log)
                        return
                    await self.app(_normalize_mcp_scope(scope), receive, send_with_cors_and_log)
                    return

                resp = JSONResponse(
                    {"error": "unauthorized", "detail": "Provide Bearer token, X-API-Key, secret path /s/<token>/mcp, or OAuth 2.1"},
                    status_code=401,
                    headers={
                        "WWW-Authenticate": f'Bearer resource_metadata="{base_url}/.well-known/oauth-protected-resource"'
                    },
                )
                await resp(scope, receive, send_with_cors_and_log)
                return

            # Block all unknown/scanner paths (`/.env`, `/.git/config`, `/config.js`, etc.) with 403
            resp = JSONResponse({"error": "forbidden"}, status_code=403)
            await resp(scope, receive, send_with_cors_and_log)
        finally:
            if not is_local:
                self._log_remote(method, path, captured_status, req_headers)

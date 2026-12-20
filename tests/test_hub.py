from __future__ import annotations

import base64
import hashlib
import http.cookiejar
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CollabHubE2ETest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.data_dir = Path(cls.tmpdir.name) / "data"
        cls.ws_dir = Path(cls.tmpdir.name) / "sample_repo"
        cls.ws_dir.mkdir(parents=True, exist_ok=True)
        (cls.ws_dir / "hello.py").write_text("def greet():\n    return 'hello collab'\n", encoding="utf-8")
        (cls.ws_dir / ".env").write_text("SECRET_KEY=top_secret_never_leak\n", encoding="utf-8")

        cls.port = _free_port()
        env = os.environ.copy()
        env["COLLAB_HUB_DATA_DIR"] = str(cls.data_dir)
        env["COLLAB_HUB_NO_RELOAD"] = "1"
        env["COLLAB_HUB_LOG_REMOTE"] = "0"

        cls.proc = subprocess.Popen(
            [sys.executable, "-m", "collab_hub_mcp", "--host", "127.0.0.1", "--port", str(cls.port)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        cls.base = f"http://127.0.0.1:{cls.port}"
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"{cls.base}/health", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.25)
        else:
            err = cls.proc.stderr.read().decode("utf-8", "replace") if cls.proc.stderr else ""
            raise RuntimeError(f"Server failed to start: {err}")

        # Switch active workspace to isolated temp sample_repo
        cls._req("POST", "/api/workspace", json_data={"path": str(cls.ws_dir)})
        _, _, st_body = cls._req("GET", "/api/state")
        cls.secret = json.loads(st_body)["secret_token"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.proc.terminate()
        try:
            cls.proc.wait(timeout=5)
        except Exception:
            cls.proc.kill()
        cls.tmpdir.cleanup()

    @classmethod
    def _req(
        cls,
        method: str,
        path: str,
        *,
        json_data: dict | None = None,
        form_data: dict | None = None,
        headers: dict[str, str] | None = None,
        opener: urllib.request.OpenerDirector | None = None,
    ) -> tuple[int, dict[str, str], str]:
        hdrs = dict(headers or {})
        if json_data is not None:
            data = json.dumps(json_data).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        elif form_data is not None:
            data = urllib.parse.urlencode(form_data).encode("utf-8")
            hdrs["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = None
        req = urllib.request.Request(cls.base + path, data=data, headers=hdrs, method=method)
        op = opener or urllib.request.build_opener(NoRedirect)
        try:
            with op.open(req, timeout=8) as r:
                return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read().decode("utf-8", "replace")

    def test_01_local_mcp_tools_and_sandbox(self) -> None:
        mcp_hdrs = {"Accept": "application/json"}
        st, _, body = self._req(
            "POST",
            "/mcp",
            json_data={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "ci", "version": "1.0"}},
            },
            headers=mcp_hdrs,
        )
        self.assertEqual(st, 200)
        self.assertIn("collab-hub-mcp", body)

        # GET /mcp must return 405 cleanly
        st, _, _ = self._req("GET", "/mcp", headers={"Accept": "text/event-stream"})
        self.assertEqual(st, 405)

        # All 11 tools present
        st, _, list_body = self._req("POST", "/mcp", json_data={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, headers=mcp_hdrs)
        self.assertEqual(st, 200)
        for tool_name in (
            "hub_status",
            "register_agent",
            "post_message",
            "read_messages",
            "manage_task",
            "list_project_files",
            "read_project_file",
            "search_project",
            "get_git_context",
            "read_collab_doc",
            "write_collab_doc",
        ):
            self.assertIn(tool_name, list_body)

        # Read allowed file works
        st, _, r_body = self._req(
            "POST",
            "/mcp",
            json_data={"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "read_project_file", "arguments": {"path": "hello.py"}}},
            headers=mcp_hdrs,
        )
        self.assertEqual(st, 200)
        self.assertIn("hello collab", r_body)

        # Sensitive .env and path traversal are blocked
        st, _, env_body = self._req(
            "POST",
            "/mcp",
            json_data={"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "read_project_file", "arguments": {"path": ".env"}}},
            headers=mcp_hdrs,
        )
        self.assertEqual(st, 200)
        self.assertNotIn("top_secret_never_leak", env_body)
        self.assertIn("安全策略", env_body)

        st, _, trav_body = self._req(
            "POST",
            "/mcp",
            json_data={"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "read_project_file", "arguments": {"path": "../outside.txt"}}},
            headers=mcp_hdrs,
        )
        self.assertEqual(st, 200)
        self.assertIn("拒绝访问", trav_body)

        # .collab write/read works
        st, _, w_body = self._req(
            "POST",
            "/mcp",
            json_data={"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "write_collab_doc", "arguments": {"name": "plan.md", "content": "# Plan\nOK", "author": "gemini"}}},
            headers=mcp_hdrs,
        )
        self.assertEqual(st, 200)
        self.assertIn("plan.md", w_body)

    def test_02_remote_auth_and_oauth21_pkce(self) -> None:
        remote_hdrs = {"Tailscale-Funnel-Request": "?1", "Host": "demo.tail1234.ts.net", "X-Forwarded-For": "203.0.113.50"}

        # Scanner paths blocked with 403 + security headers
        st, hdrs, _ = self._req("GET", "/.env", headers=remote_hdrs)
        self.assertEqual(st, 403)
        self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs.get("x-frame-options"), "DENY")

        # Unauth /mcp returns 401 with RFC 9728 WWW-Authenticate
        st, hdrs, _ = self._req("POST", "/mcp", json_data={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}, headers={**remote_hdrs, "Accept": "application/json"})
        self.assertEqual(st, 401)
        self.assertIn("resource_metadata", hdrs.get("www-authenticate", ""))

        # Secret-path MCP works
        st, _, body = self._req("POST", f"/s/{self.secret}/mcp", json_data={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, headers={**remote_hdrs, "Accept": "application/json"})
        self.assertEqual(st, 200)
        self.assertIn("hub_status", body)

        # Full OAuth 2.1 + PKCE + DCR + refresh_token flow
        st, _, prm = self._req("GET", "/.well-known/oauth-protected-resource", headers=remote_hdrs)
        self.assertEqual(st, 200)
        self.assertIn("https://demo.tail1234.ts.net/mcp", prm)

        st, _, reg = self._req(
            "POST",
            "/oauth/register",
            json_data={"client_name": "Gemini", "redirect_uris": ["https://vertexaisearch.cloud.google.com/oauth-redirect"]},
            headers=remote_hdrs,
        )
        self.assertEqual(st, 201)
        client_id = json.loads(reg)["client_id"]

        verifier = "ci_pkce_verifier_1234567890_abcdefghijklmnopqrstuvwxyz"
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        st, hdrs, _ = self._req(
            "POST",
            "/oauth/authorize",
            form_data={
                "client_id": client_id,
                "redirect_uri": "https://vertexaisearch.cloud.google.com/oauth-redirect",
                "state": "st123",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "passphrase": self.secret,
            },
            headers=remote_hdrs,
        )
        self.assertEqual(st, 302)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(hdrs["location"]).query)["code"][0]

        st, _, tok_body = self._req(
            "POST",
            "/oauth/token",
            form_data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": "https://vertexaisearch.cloud.google.com/oauth-redirect",
                "code_verifier": verifier,
            },
            headers=remote_hdrs,
        )
        self.assertEqual(st, 200)
        tok = json.loads(tok_body)
        self.assertIn("access_token", tok)
        self.assertIn("refresh_token", tok)

        st, _, mcp_body = self._req(
            "POST",
            "/mcp",
            json_data={"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}},
            headers={**remote_hdrs, "Accept": "application/json", "Authorization": f"Bearer {tok['access_token']}"},
        )
        self.assertEqual(st, 200)
        self.assertIn("hub_status", mcp_body)

    def test_03_remote_dashboard_login_device_management_and_revoke(self) -> None:
        # Set custom 4-char password on localhost
        st, _, _ = self._req("POST", "/api/web-password", json_data={"password": "4321"})
        self.assertEqual(st, 200)

        remote_hdrs = {
            "Tailscale-Funnel-Request": "?1",
            "Host": "demo.tail1234.ts.net",
            "X-Forwarded-For": "198.51.100.22",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/604.1",
        }

        # Unauth /api/state -> 401, / -> login page
        self.assertEqual(self._req("GET", "/api/state", headers=remote_hdrs)[0], 401)
        st, _, login_html = self._req("GET", "/", headers=remote_hdrs)
        self.assertEqual(st, 200)
        self.assertIn('action="/login"', login_html)

        # Login with custom password
        st, hdrs, _ = self._req("POST", "/login", form_data={"passphrase": "4321", "remember": "1"}, headers=remote_hdrs)
        self.assertEqual(st, 302)
        cookie_val = hdrs["set-cookie"].split(";")[0]

        authed_hdrs = {**remote_hdrs, "Cookie": cookie_val}
        st, _, st_body = self._req("GET", "/api/state", headers=authed_hdrs)
        self.assertEqual(st, 200)
        st_obj = json.loads(st_body)
        self.assertFalse(st_obj["is_local"])
        self.assertEqual(st_obj["secret_token"], "")

        # Remote device cannot manage devices or change password
        self.assertEqual(self._req("GET", "/api/devices", headers=authed_hdrs)[0], 403)
        self.assertEqual(self._req("POST", "/api/web-password", json_data={"password": "9999"}, headers=authed_hdrs)[0], 403)

        # Localhost sees & revokes device
        st, _, dev_body = self._req("GET", "/api/devices")
        self.assertEqual(st, 200)
        devs = json.loads(dev_body)["devices"]
        self.assertEqual(len(devs), 1)
        sid = devs[0]["session_id"]
        self.assertIn("iPhone", devs[0]["device_name"])

        self.assertEqual(self._req("POST", f"/api/devices/{sid}/revoke")[0], 200)
        # Immediately kicked offline!
        self.assertEqual(self._req("GET", "/api/state", headers=authed_hdrs)[0], 401)

    def test_04_auto_wake_toggle_and_agy_runner(self) -> None:
        # Remote traffic cannot toggle local auto-wake
        remote_hdrs = {
            "Tailscale-Funnel-Request": "?1",
            "Host": "demo.tail1234.ts.net",
            "X-Forwarded-For": "198.51.100.33",
        }
        self.assertEqual(self._req("POST", "/api/auto-wake", json_data={"enabled": True}, headers=remote_hdrs)[0], 403)

        # Disabled by default; posting @antigravity must not auto-reply
        st, _, st_body = self._req("GET", "/api/state")
        self.assertEqual(st, 200)
        self.assertFalse(json.loads(st_body)["auto_wake_antigravity"])
        st, _, post_body = self._req(
            "POST",
            "/api/messages",
            json_data={"sender": "user", "content": "@antigravity test off", "mentions": ["antigravity"]},
        )
        self.assertEqual(st, 200)
        self.assertFalse(json.loads(post_body)["auto_wake"]["started"])

        # Enable with a fake stub agy script and verify reply is posted without looping
        fake_bin = Path(self.tmpdir.name) / ("fake_agy.cmd" if os.name == "nt" else "fake_agy.sh")
        if os.name == "nt":
            fake_bin.write_text("@echo off\r\necho mock_agy_reply_ok\r\n", encoding="utf-8")
        else:
            fake_bin.write_text("#!/bin/sh\necho mock_agy_reply_ok\n", encoding="utf-8")
            fake_bin.chmod(0o755)

        port2 = _free_port()
        env = os.environ.copy()
        env["COLLAB_HUB_DATA_DIR"] = str(Path(self.tmpdir.name) / "data_wake")
        env["COLLAB_HUB_NO_RELOAD"] = "1"
        env["COLLAB_HUB_LOG_REMOTE"] = "0"
        env["COLLAB_HUB_AGY_BIN"] = str(fake_bin)
        proc2 = subprocess.Popen(
            [sys.executable, "-m", "collab_hub_mcp", "--host", "127.0.0.1", "--port", str(port2)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            base2 = f"http://127.0.0.1:{port2}"
            for _ in range(40):
                try:
                    with urllib.request.urlopen(f"{base2}/health", timeout=2) as r:
                        if r.status == 200:
                            break
                except Exception:
                    time.sleep(0.25)
            def req2(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
                data = json.dumps(body).encode("utf-8") if body is not None else None
                hdrs = {"Content-Type": "application/json"} if data else {}
                req = urllib.request.Request(base2 + path, data=data, headers=hdrs, method=method)
                with urllib.request.urlopen(req, timeout=8) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))

            st, res = req2("POST", "/api/auto-wake", {"enabled": True})
            self.assertEqual(st, 200)
            self.assertTrue(res["auto_wake_antigravity"])

            st, res = req2(
                "POST",
                "/api/messages",
                {"sender": "user", "content": "@agr ping", "mentions": ["agr"]},
            )
            self.assertEqual(st, 200)
            self.assertTrue(res["auto_wake"]["started"])

            replied = False
            for _ in range(30):
                _, state_obj = req2("GET", "/api/state")
                msgs = state_obj["messages"]
                if any(m["sender"] == "antigravity" and "mock_agy_reply_ok" in m["content"] for m in msgs):
                    replied = True
                    # Ensure system/agent wasn't polluted or looped
                    self.assertEqual(len([m for m in msgs if m["sender"] == "antigravity"]), 1)
                    break
                time.sleep(0.2)
            self.assertTrue(replied, "Expected fake agy reply to appear in hub messages")
        finally:
            proc2.terminate()
            try:
                proc2.wait(timeout=5)
            except Exception:
                proc2.kill()


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request


def _post_tunnel_url(port: int, tunnel_url: str) -> None:
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/tunnel",
        data=json.dumps({"tunnel_url": tunnel_url}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        resp.read()


def _get_secret(port: int) -> str:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=5) as resp:
        return str(json.loads(resp.read().decode("utf-8"))["secret_token"])


def _copy_clipboard(text: str) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", "Set-Clipboard -Value $input"],
                input=text,
                text=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        elif sys.platform == "darwin" and shutil.which("pbcopy"):
            subprocess.run(["pbcopy"], input=text, text=True, timeout=5)
        elif shutil.which("wl-copy"):
            subprocess.run(["wl-copy"], input=text, text=True, timeout=5)
        elif shutil.which("xclip"):
            subprocess.run(["xclip", "-selection", "clipboard"], input=text, text=True, timeout=5)
    except Exception:
        pass


def _find_tailscale() -> str | None:
    found = shutil.which("tailscale")
    if found:
        return found
    for c in (
        r"C:\Program Files\Tailscale\tailscale.exe",
        r"C:\Program Files (x86)\Tailscale\tailscale.exe",
    ):
        if os.path.exists(c):
            return c
    return None


def _find_cloudflared() -> str | None:
    found = shutil.which("cloudflared")
    if found:
        return found
    for c in (
        r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
        r"C:\Program Files\cloudflared\cloudflared.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\cloudflared.exe"),
    ):
        if os.path.exists(c):
            return c
    return None


def _try_tailscale_funnel(port: int) -> tuple[bool, str, str]:
    """
    Returns (ok, url_or_empty, status_message).
    """
    ts = _find_tailscale()
    if not ts:
        return False, "", "未安装 Tailscale"
    try:
        st_proc = subprocess.run(
            [ts, "status", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        if st_proc.returncode != 0 or not st_proc.stdout.strip():
            return False, "", "Tailscale 尚未登录或服务未启动，请先在右下角托盘登录 Tailscale"
        data = json.loads(st_proc.stdout)
        backend_state = data.get("BackendState", "")
        if backend_state != "Running":
            return False, "", f"Tailscale 当前状态为 {backend_state}，请先登录 Tailscale"
        dns_name = (data.get("Self", {}).get("DNSName") or "").rstrip(".")
        if not dns_name or not dns_name.endswith(".ts.net"):
            return False, "", "尚未获取到 .ts.net 域名，请在 Tailscale 控制台开启 MagicDNS 与 HTTPS Certificates"

        f_proc = subprocess.Popen(
            [ts, "funnel", "--bg", str(port)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        lines: list[str] = []
        deadline = time.time() + 12
        assert f_proc.stdout is not None
        while time.time() < deadline:
            line = f_proc.stdout.readline()
            if line:
                lines.append(line.strip())
                if "login.tailscale.com" in line:
                    f_proc.terminate()
                    m = re.search(r"https://login\.tailscale\.com/\S+", line)
                    if m:
                        return False, "", f"请在浏览器打开此链接一键启用 Funnel：{m.group(0)}"
                if "Available on the internet" in line or "Funnel started" in line:
                    break
            elif f_proc.poll() is not None:
                break
            else:
                time.sleep(0.1)
        try:
            f_proc.wait(timeout=3)
        except Exception:
            f_proc.terminate()
        combined = "\n".join(lines).strip()
        if f_proc.returncode not in (0, None):
            m = re.search(r"https://login\.tailscale\.com/\S+", combined)
            if m:
                return False, "", f"请在浏览器打开此链接一键启用 Funnel：{m.group(0)}"
            return False, "", f"Tailscale Funnel 启动失败：{combined[:240]}"
        return True, f"https://{dns_name}", "Tailscale Funnel (永久固定 HTTPS · 永不过期)"
    except Exception as exc:
        return False, "", f"Tailscale 检测异常: {exc}"


def _print_banner(port: int, tunnel_url: str, secret: str, provider: str, permanent: bool = False) -> None:
    secret_url = f"{tunnel_url}/s/{secret}/mcp"
    oauth_url = f"{tunnel_url}/mcp"
    _copy_clipboard(secret_url)
    tag = "永久固定 · 只需在 Gemini 粘贴一次" if permanent else "临时通道"
    print("", flush=True)
    print(f"=================== 接入信息（{tag}） ===================", flush=True)
    print(f"隧道通道         : {provider}", flush=True)
    print(f"本机可视化看板   : http://127.0.0.1:{port}/", flush=True)
    print(f"本机 MCP 地址    : http://127.0.0.1:{port}/mcp  (反重力 / Claude / Codex)", flush=True)
    print("", flush=True)
    print("★ 请把下面这条 https:// 链接粘贴到 Gemini 的 MCP Server URL 框（已自动复制到剪贴板）：", flush=True)
    print(f"  {secret_url}", flush=True)
    print("", flush=True)
    print("★ 若 Gemini 弹窗强制要求 OAuth 登录，改填下面链接，并在弹出页粘贴安全口令：", flush=True)
    print(f"  OAuth MCP URL  : {oauth_url}", flush=True)
    print(f"  安全口令 Token  : {secret}", flush=True)
    print("======================================================================", flush=True)


def run_tunnel(port: int = 8787, prefer: str = "auto") -> None:
    secret = _get_secret(port)
    cf_token = os.environ.get("CLOUDFLARED_TUNNEL_TOKEN", "").strip()

    # 1. Preferred: Tailscale Funnel (Permanent free *.ts.net HTTPS domain!)
    if prefer in {"auto", "tailscale"} and not cf_token:
        print("[2/2] 正在检测 Tailscale Funnel 永久 HTTPS 通道...", flush=True)
        ok, ts_url, msg = _try_tailscale_funnel(port)
        if ok and ts_url:
            try:
                _post_tunnel_url(port, ts_url)
            except Exception:
                pass
            _print_banner(port, ts_url, secret, msg, permanent=True)
            print("提示：Tailscale Funnel 已常驻后台；保持此窗口开启以维持本机协作中枢运行（按 Ctrl+C 停止）。", flush=True)
            try:
                while True:
                    time.sleep(5)
            except KeyboardInterrupt:
                return
        else:
            print(f"      Tailscale 暂未就绪：{msg}", flush=True)
            if _find_tailscale() and prefer == "auto":
                print("      （如需使用永久链接，请先完成 Tailscale 登录/启用 Funnel 后重启脚本；当前先尝试临时通道）", flush=True)

    # 2. Fixed Cloudflare named tunnel (if user configures a custom domain token)
    if cf_token:
        cf = _find_cloudflared()
        if not cf:
            print("[错误] 设置了 CLOUDFLARED_TUNNEL_TOKEN 但未找到 cloudflared.exe", flush=True)
            sys.exit(1)
        print("[隧道] 检测到 CLOUDFLARED_TUNNEL_TOKEN，启动 Cloudflare 固定隧道...", flush=True)
        proc = subprocess.Popen([cf, "tunnel", "run", "--token", cf_token])
        proc.wait()
        return

    # 3. Fallback quick tunnels (temporary)
    def start_lhr() -> tuple[subprocess.Popen[str], str] | tuple[None, str]:
        ssh = shutil.which("ssh") or r"C:\WINDOWS\System32\OpenSSH\ssh.exe"
        if not os.path.exists(ssh):
            return None, "未找到 ssh.exe"
        cmd = [
            ssh,
            "-T",
            "-o",
            "StrictHostKeyChecking=no",
            "-o",
            "BatchMode=yes",
            "-o",
            "ServerAliveInterval=30",
            "-o",
            "ServerAliveCountMax=3",
            "-R",
            f"80:127.0.0.1:{port}",
            "nokey@localhost.run",
        ]
        p = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        deadline = time.time() + 15
        last_lines: list[str] = []
        assert p.stdout is not None
        while time.time() < deadline:
            line = p.stdout.readline()
            if not line:
                if p.poll() is not None:
                    break
                time.sleep(0.1)
                continue
            last_lines.append(line.strip())
            m = re.search(r"https://[a-zA-Z0-9.-]+\.lhr\.life", line)
            if m:
                return p, m.group(0)
        p.terminate()
        return None, " | ".join(last_lines[-3:]) or "连接超时"

    def start_cf_quick() -> tuple[subprocess.Popen[str], str] | tuple[None, str]:
        cf = _find_cloudflared()
        if not cf:
            return None, "未找到 cloudflared.exe"
        cmd = [cf, "tunnel", "--protocol", "http2", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"]
        p = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        deadline = time.time() + 10
        last_lines: list[str] = []
        assert p.stdout is not None
        while time.time() < deadline:
            line = p.stdout.readline()
            if not line:
                if p.poll() is not None:
                    break
                time.sleep(0.1)
                continue
            last_lines.append(line.strip())
            if "429" in line:
                p.terminate()
                return None, "Cloudflare 临时隧道当前触发 429 限流"
            m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
            if m:
                return p, m.group(0)
        p.terminate()
        return None, " | ".join(last_lines[-3:]) or "连接超时"

    providers = [("localhost.run (临时 SSH HTTPS，约 10 分钟过期)", start_lhr), ("Cloudflare Quick Tunnel", start_cf_quick)]
    while True:
        proc = None
        url = ""
        used = ""
        for name, fn in providers:
            print(f"[2/2] 正在尝试建立临时隧道：{name} ...", flush=True)
            proc, result = fn()
            if proc is not None:
                url = result
                used = name
                break
            print(f"      {name} 未就绪（{result}），自动切换备用通道...", flush=True)

        if not proc or not url:
            print("[警告] 暂时未能建立公网隧道，5 秒后自动重试...", flush=True)
            time.sleep(5)
            continue

        try:
            _post_tunnel_url(port, url)
        except Exception:
            pass
        _print_banner(port, url, secret, used, permanent=False)

        assert proc.stdout is not None
        try:
            for _ in proc.stdout:
                pass
            proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
            break

        print("[提示] 临时隧道已断开，3 秒后自动重连...", flush=True)
        time.sleep(3)


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    run_tunnel(port=p)

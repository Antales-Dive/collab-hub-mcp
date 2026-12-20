# Security & Compliance Policy / 安全与合规说明

## 1. Platform Terms Compliance（平台合规声明）

`collab-hub-mcp` is a **100% standard, local-first Model Context Protocol (MCP) server**.

- **Zero Reverse Proxying**: Never proxies, spoofs, or intercepts private Google/Anthropic/OpenAI endpoints.
- **Zero Cookie / Session Scraping**: Never reads browser cookies, automates DOM clicks, or extracts OAuth tokens from any AI client.
- **Zero Account Sharing / Quota Bypass**: Every connected AI client (Antigravity, Gemini Web/Desktop, Claude Code, Codex, Cursor) authenticates via its own official login and consumes its own official entitlement.
- **Standard Protocols Only**: Implements MCP **Streamable HTTP** (`2025-03-26`), **OAuth 2.1 + PKCE**, **RFC 9728** Protected Resource Metadata, **RFC 8414** Authorization Server Metadata, and **RFC 7591** Dynamic Client Registration.

## 2. Built-In Security Boundaries（内建安全防线）

| Layer | Protection |
| :--- | :--- |
| **Data Locality** | All chat messages, tasks, OAuth tokens, and device sessions are stored strictly in your local `data/hub.db` (SQLite) and project `.collab/` folder. Zero third-party cloud storage. |
| **Source Code Read-Only** | Remote MCP tools (`read_project_file`, `list_project_files`, `search_project`, `get_git_context`) are **read-only**. Only `.collab/*.md` / `.collab/*.txt` can be written via `write_collab_doc`. |
| **Path & Secret Filtering** | Strict `Path.resolve()` boundary checks block `../` traversal. Sensitive files (`.env`, `.env.*`, `*.pem`, `*.key`, `id_rsa*`, `*credentials*.json`, `*secret*.json`, `.git/*`) are denied automatically. |
| **Remote Web Auth** | Public tunnel traffic to `/` and `/api/*` requires authentication via PBKDF2-SHA256 password or high-entropy `secret_token`, protected by `HttpOnly; Secure; SameSite=Lax` HMAC-signed cookies and brute-force rate limiting (5 failures / 15 min per IP -> HTTP 429). |
| **Localhost-Only Admin** | Device management (`/api/devices*`), password updates (`/api/web-password`), and `secret_token` visibility are strictly restricted to `127.0.0.1` loopback requests (`403` remotely). |
| **Scanner Defense** | Unknown/scanner paths (`/.env`, `/.git/config`, `/actuator/env`, etc.) return `403` immediately with `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`. |

## 3. Recommended User Practices（使用者安全建议）

1. **Never commit `data/` or `.collab/`** to public repositories (already ignored in `.gitignore`).
2. If you enable remote web access on public tunnels, use a strong password or keep the default 32-char random `secret_token`, and regularly review active sessions in **设备管理 (Device Management)** on `127.0.0.1`.
3. Treat `.collab/` as a collaboration scratchpad—never paste production API keys or database passwords into shared docs or chat messages.

## 4. Reporting a Vulnerability

If you discover a security issue, please open a private security advisory on GitHub rather than posting exploit details publicly.

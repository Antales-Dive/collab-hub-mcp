# 项目上下文与设计决策 (`PROJECT_CONTEXT.md`)

> 本文档提炼自 `collab-hub-mcp` 从零选型、搭建、联调排障到开源发布的完整决策历史，旨在帮助新接入的 AI（Antigravity、Gemini、Claude Code、Codex 等）快速理解**为什么这样设计、哪些坑已踩过、有哪些不可违背的约束**。  
> 注：出于公开仓库安全考虑，本文档**不包含**任何本机私钥、口令、真实 Tailscale 域名、IP 或账号信息。

---

## 1. 项目基本信息

- **项目名**：`collab-hub-mcp`（当前版本 `0.2.0`，MIT 开源协议）
- **仓库**：https://github.com/Antales-Dive/collab-hub-mcp （Public，初始提交 `e924a51`）
- **技术栈**：Python 3.12+、`uv`、`mcp>=2.3.0`、`starlette>=1.10.0`、`uvicorn>=0.58.0`、本地 SQLite、零构建原生 HTML/CSS/JS 看板
- **运行入口**：`127.0.0.1:8787`（本机直连 `/mcp`；通过隧道对外暴露 HTTPS MCP 与受口令保护的 Web 看板）

---

## 2. 项目起源与硬性约束

本项目源于对 **Google Antigravity（反重力）与 Gemini 额度共用** 的两类社区方案对比：

| 方案 | 结论 |
| :--- | :--- |
| **方案一：双端都接标准 MCP 协同（已采用）** | 双方各走官方登录通道、各自消耗订阅额度，零风控、可迁移到 Claude Code / Codex / Cursor，适合通过任务分流避免二次 Token 损耗。 |
| **方案二：把 Gemini 作为插件接入 Antigravity** | 仅在底层走官方 API Key 或标准 MCP 时可靠；若靠网页 DOM/Cookie 劫持蹭网页额度，存在封号风控、易失效、隐私泄露风险，且主控编排仍有二次 Token 消耗。 |

**后续所有开发与协作必须遵守的硬性约束**：

1. **零 API 费用**：不使用付费 Gemini API Key，复用用户已有的 Antigravity 与 Gemini 官方订阅额度。
2. **100% 合规**：绝不做逆向、抓 Cookie、网页自动化模拟或第三方反代。
3. **数据留本机**：对话、任务、OAuth 令牌、设备会话均存储在本地 `data/hub.db` 与项目 `.collab/`，不经第三方云端中继。
4. **双核常驻 + 按需召唤**：
   - 默认常驻：**Antigravity**（本地改代码、跑终端、测单测）+ **Gemini 官方桌面端/网页版**（加载同一套 `https://gemini.google.com/app` 订阅额度，负责需求分析、架构规划、大文档阅读、独立 Code Review）。
   - **旧版 `gemini-cli` 不适用**：已停止个人账号登录（仅支持 API Key），因此本项目对接的是 Gemini 网页版/官方桌面端的 **Connected Apps（远程 Streamable HTTP MCP）**。
   - **Claude Code / Codex / Cursor**：平时处于休眠状态、零额度消耗；**仅在用户明确点名时按需接入/通过 Orca 召唤**（可利用 Orca 的独立 Git Worktree 隔离改动）。

---

## 3. 核心架构决策（三方案融合）

融合了社区三类代表方案的优点：

1. **取自 `agentschat-mcp`（实时群聊室）**：持久化多 Agent 协作大厅、频道消息、`@点名`、任务板，方便随时拉其他 Agent 入群。
2. **取自 `mcp_agent_mail`（本地邮箱与防改乱）**：全本地 SQLite 存储 + 严格的写权限边界，杜绝双端并发改坏代码。
3. **取自共享工作台 MCP**：远程 Gemini 直读本机源码与 `git diff`、写 `.collab/` 白板文档，**传指针不传全文**，告别手动复制粘贴。
4. **互补 `Orca`**：Orca 擅长按需调度本地 CLI Agent（Claude Code / Codex）并隔离 Git Worktree，但管不到云端 Gemini 网页/桌面端；`collab-hub-mcp` 正好补齐这一环，成为所有端共用的共享工作台与大厅。

---

## 4. 模块职责与关键实现

位于 `src/collab_hub_mcp/`：

| 模块 | 核心职责与设计要点 |
| :--- | :--- |
| `server.py` | FastMCP `Streamable HTTP (json_response=True)` 服务入口，暴露 **11 个精简 MCP 工具**（避免过多 Tool Schema 占用上下文）；支持看板前端热更新（刷新网页即可生效）。 |
| `auth_middleware.py` | 完整实现 **OAuth 2.1 + PKCE + RFC 9728 / RFC 8414 / RFC 7591 DCR + `refresh_token`**；同时兼容 `/s/<secret_token>/mcp` 密钥路径与 Bearer；`Accept` 头归一化；显式 `GET/HEAD /mcp -> 405`；全链路 CORS；安全响应头（`nosniff` / `DENY` / `no-referrer`）；公网扫描器路径（`/.env`、`/.git/config` 等）一律 `403`；PBKDF2 远程登录密码 + 30 天 HMAC 签名 `HttpOnly; Secure; SameSite=Lax` Cookie；防爆破限流（同 IP 15 分钟 5 次失败 -> `429`）；远端访问日志 5MB 自动轮转（`COLLAB_HUB_LOG_REMOTE=0` 可关闭）。 |
| `agy_wake.py` | 按需、单并发的本机 `@antigravity` / `@agr` 自动唤醒执行器：仅在 `sender == "user"` 且本机开启开关时调用 `agy --sandbox --print=...`（默认关闭，不后台轮询、不传 `--dangerously-skip-permissions`），将 stdout 自动回写大厅（避免重复发帖与死循环）。 |
| `storage.py` | 本地 SQLite 持久化（支持 `COLLAB_HUB_DATA_DIR` 环境变量隔离）；存储消息、任务（含 `review_round` 计数）、Agent 注册信息、OAuth 授权码/令牌（启动时自动清理过期项）、外部设备会话（备注/踢下线/删记录）；`auto_wake_antigravity` 默认 `False`。 |
| `workspace.py` | `Path.resolve()` 边界校验防 `../` 穿越；源码**严格只读**（自动屏蔽 `.env`、`*.pem`、`*.key`、`*secret*.json`、`*credentials*.json`、`.git/*` 等敏感文件）；仅 `write_collab_doc` 允许向当前项目 `.collab/` 写入 `.md`/`.txt`。 |
| `tunnel_runner.py` | HTTPS 隧道优先级：**Tailscale Funnel**（个人免费、永久固定 `https://<host>.ts.net`、Let's Encrypt 证书，非阻塞流式检测）→ `localhost.run`（SSH 免费临时隧道）→ Cloudflare 隧道（命名/临时回退）；支持跨平台剪贴板自动复制。 |
| `dashboard.py` | 零构建 **浅色磨砂白** Web 工作台（默认浅色，右上角支持深/浅色一键切换并记住偏好）；三栏 Bento 布局（左：团队与任务过滤；中：气泡大厅与空态快捷引导；右：零依赖 `.collab` Markdown 实时预览 + 编辑 `Ctrl+S`）；所有弹窗统一为磨砂模态框（无原生 `alert/prompt`）；适配手机竖屏。 |
| `start-hub.ps1` / `start-hub.sh` / `*.bat` | 一键启动脚本；Windows 端启动前自动清理残留的旧 `8787` 端口进程，避免重开后仍访问旧版本页面。 |

### 权限分层（重要安全边界）

- **本机回环 (`127.0.0.1`)**：免密进入看板，独享 **「设备管理」**（查看外部设备类型/IP/登录方式/活跃时间、改备注、单踢/全踢、删记录）、安全口令查看、远程密码修改、**`@antigravity` 自动唤醒开关**（`/api/auto-wake`）。
- **远程设备（经公网隧道）**：必须通过口令/密码登录，登录后自动隐藏「安全口令」「密码修改」「设备管理」等管理员敏感项，防止外部设备越权修改配置。
- **远端 MCP（Gemini 等）**：只读源码与 `git diff`，仅可写 `.collab/*.md` / `.txt`。

---

## 5. 协作约定与工作流

1. **项目切换零重配**：换项目时只需在看板顶部切换目标目录，无需重启服务或修改 Gemini 中的永久 MCP URL。
2. **传指针不传全文**：
   - Gemini 把方案/评审写入 `.collab/plan.md` / `.collab/review.md`；
   - Antigravity 把交接摘要/验证结果写入 `.collab/handoff.md`；
   - 大厅 `post_message` 只发极简摘要并附 `doc_ref` 指针。
3. **防死循环安全阀**：同一任务自动 Review **最多 2 轮**（检查 `review_round`），第 2 轮仍有分歧则暂停交由用户裁决。
4. **配套 Antigravity Skill 模板**：`examples/antigravity-skill/SKILL.md`（渐进式按需加载，不占平时上下文）。

---

## 6. 已踩过的坑与已验证解法（排障速查）

1. **Gemini 报 `Verify the URL and try again.`（`406` / 超时）**
   - 原因：客户端仅带 `Accept: application/json` 导致 `406`，或 `GET /mcp` 探针挂起超时。
   - 解法：已在 `auth_middleware.py` 归一化 `Accept` 头，并显式返回 `GET/HEAD /mcp -> 405`。
2. **Gemini 只能填 `https://` 远程 MCP URL**
   - 填 `http://127.0.0.1:8787/mcp` 会直接被 Gemini 拒绝。必须经 HTTPS 隧道暴露给 Gemini，本机工具（Antigravity / Claude Code / Codex）仍直连 `http://127.0.0.1:8787/mcp`。
3. **`cloudflared` 免费临时隧道返回 `429`**
   - 原因：直连网络下可能触发 Cloudflare 限流，且 `cloudflared` 不会自动走系统代理。
4. **`localhost.run` 匿名隧道约 10 分钟失效**
   - 现象：公网返回 `There is no localhost.run tunnel at this address.`。长期使用已升级为 **Tailscale Funnel**。
5. **Tailscale Funnel 刚开启时 Gemini 仍报无法访问**
   - 原因：新生成的 `.ts.net` 域名在前几分钟可能尚未在 Google 内部 DNS 缓存刷新（特征是海外节点已 `200 OK`，但 `data/remote_access.log` 无任何 Google 请求）。等待几分钟重试即可完整跑通 OAuth 2.1。
6. **Windows 关掉启动黑框后仍显示旧界面**
   - 原因：后台残留旧 `python.exe` 占用 `8787` 端口。已在 `start-hub.ps1` 增加启动前自动清理残留进程逻辑。
7. **在网页看板里 `@gemini` / `@antigravity` 不会自动弹出回复**
   - 原因：**MCP 是按需拉取的工具协议，不是 24 小时挂机轮询的聊天机器人**（避免空转烧光订阅额度）。此外，旧版 `POST /api/messages` 仅写 SQLite，没有任何唤醒逻辑，输入框占位符也容易产生误导。
   - 解法：
     - **`@antigravity` / `@agr`**：已新增 `agy_wake.py` + 本机独享「自动唤醒 `@antigravity`」开关（代码默认关闭，可在本机按需开启）；开启后仅在用户发消息 `@antigravity` / `@agr` 时单轮调用本机 `agy --sandbox --print=...` 并把回复写回大厅。
     - **`@gemini`**：因 Gemini 网页/官方桌面端无官方推送/Webhook API，为保持零 API 费用与 100% 合规，看板在消息气泡上新增 **「复制给 Gemini 触发」**（以及「复制给 Antigravity 触发」）一键按钮，并修正输入框引导提示。
8. **GitHub Actions CI 暂未启用**
   - 原因：发布时本机 `gh` 令牌缺少 `workflow` scope，已暂时移除 `.github/workflows/ci.yml`。如需恢复，执行 `gh auth refresh -s workflow` 后补充即可。
9. **终端拉起的子进程可能随命令结束被回收**
   - 需要长期在线时，请使用 `启动协作台.bat` / `start-hub.ps1` 或后台常驻方式启动，而不是依赖临时命令会话。

---

## 7. 验证方式与安全基线

- **端到端测试**：
  ```bash
  uv run python -m unittest discover -s tests -v
  ```
  覆盖 11 个 MCP 工具、`.env` 与路径穿越拦截、OAuth 2.1 + PKCE + DCR、远程登录与设备踢下线。
- **提交前必须确保**：
  - `data/`、`.collab/`、`*.db`、`*.log`、`.env` 永不入库（已在 `.gitignore` 排除）；
  - 不在代码、注释、UI 占位符或文档中硬编码任何个人密码、Token、邮箱或本机域名。

---

## 8. 后续可选增强方向（尚未开启）

- Windows 开机静默自启（省去重启后手动双击 `启动协作台.bat`）
- ~~手机/网页看板发 `@antigravity` 时按需自动唤醒本机 `agy` CLI~~（已实现为本机可控开关 `agy_wake.py`；Gemini 网页/桌面端仍无官方外部推送 API）
- 仅限 Tailnet 私人内网访问模式（替代公网口令登录）
- 恢复 GitHub Actions CI 自动测试工作流

# Collab Hub MCP (`collab-hub-mcp`)

> **本地优先、零 API 费用、100% 合规的多 Agent 协作中枢 & 共享代码工作台**  
> 用标准 **MCP (Streamable HTTP + OAuth 2.1 PKCE)** 把 **Google Antigravity（反重力）**、**Gemini（网页版 / 官方桌面端）** 与按需召唤的 **Claude Code / Codex / Cursor** 丝滑连成一个团队——**各花各的官方订阅额度，源码数据 100% 留在本机**。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg)](https://www.python.org/)
[![MCP Streamable HTTP](https://img.shields.io/badge/MCP-Streamable%20HTTP-6366f1.svg)](https://modelcontextprotocol.io/)
[![OAuth 2.1 + PKCE](https://img.shields.io/badge/Auth-OAuth%202.1%20%2B%20PKCE%20%2B%20DCR-10b981.svg)](./SECURITY.md)

---

## 为什么做这个项目？

很多开发者同时拥有 **Antigravity（反重力）** 和 **Gemini 网页版 / 官方桌面端**（以及 Claude Code、Codex 等）订阅，却经常遇到两个痛点：

1. **额度割裂**：Antigravity 本地写代码、跑终端烧额度飞快，而 Gemini 网页端/桌面端的订阅额度经常闲置；
2. **协作割裂**：想让 Gemini 帮忙读大文档、做架构设计或独立 Code Review，只能不断手动复制粘贴代码、报错和 `git diff`，极度打断心流。

市面上的社区方案要么走**逆向网页/Cookie 劫持（风控高、易失效）**，要么依赖**第三方云端聊天室（涉密源码出境）**，要么**强制绑付费 API Key**。

**`collab-hub-mcp`** 采用完全合规的标准 **Model Context Protocol** 架构，把 **「多 Agent 协作大厅」+「只读源码工作台」+「可视化浅/深色看板」** 打包成一个轻量本地服务，一次打通全链路。

---

## 对比同类项目的核心优势

| 对比维度 | **Collab Hub MCP（本项目）** | 网页桥接 / Cookie 反代插件 | 云端多 Agent 群聊 MCP<br>（如 `agentschat-mcp` 类） | 单向多模型代理 MCP<br>（如 `PAL / Zen MCP` 类） | 本地文件锁邮箱框架<br>（如 `mcp_agent_mail` 类） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **是否需要付费 API Key** | **不需要（\$0 API 费）**<br>各端直接消耗官方订阅额度 | 不需要 | 不需要 | **需要**（强制配 API Key 按 Token 计费） | 不需要 |
| **账号合规与风控安全** | **极高（100% 合规）**<br>标准 MCP + 官方登录，无逆向无抓包 | **低（风险高）**<br>模拟 DOM / 抓 Cookie 易失效且有封号风险 | 高 | 高 | 极高 |
| **支持 Gemini 网页版 / 官方桌面端** | **开箱即用**<br>内置 OAuth 2.1 + PKCE + RFC 7591 DCR + Tailscale Funnel 永久域名 | 易因页面改版挂掉 | 需手动对接远程端点 | 不支持消费级网页端订阅 | 需手动搭公网隧道与 OAuth |
| **数据隐私与源码安全** | **100% 留在本机 SQLite**<br>远程只读源码 + 自动屏蔽 `.env`/私钥 | 对话与源码流经非官方桥接层 | 聊天记录经第三方云端中继 | 代码发送至第三方 API 网关 | 100% 留在本机 |
| **上下文与额度效率** | **传指针不传全文**<br>Gemini 直读本机源码与 `git diff`，写 `.collab/` 白板，拒绝重复粘贴 | 主控需反复转发全文，存在二次 Token 损耗 | 仅“传话筒”，不直接读写项目代码 | 主控编排 + API 双边同时扣费 | 适合多 CLI 并行，偏重型 |
| **按需扩展其他 Agent** | **默认双核 + 按需拉人**<br>随时接入 Claude Code / Codex / Cursor（可配合 Orca 隔离 Worktree） | 绑定单一客户端 | 支持多 Agent 入群 | 仅限 API 模型 | 偏 CLI 集群，上手门槛较高 |
| **可视化控制与手机端管理** | **内置现代浅/深色 Web 看板**<br>支持手机口令登录 + **本机设备管理与一键踢下线** | 无 | 依赖第三方网页端 | 无 | 偏 CLI / 简单视图 |

### 六大核心亮点总结

1. **零 API 费用 & 100% 合规**：绝不做逆向、绝不抓 Cookie、绝不做第三方反代。每个 AI 客户端走自己的官方登录与官方订阅配额，长久稳定无风控。
2. **「协作大厅 + 共享代码工作台」双核融合**：既保留多 Agent 群聊大厅（`@点名`、任务板、随时拉 Claude Code / Codex / Cursor 入群），又内建源码只读沙箱与 `.collab/` 共享白板，彻底告别复制粘贴。
3. **专为 Gemini 网页版 / 官方桌面端打磨的协议栈**：原生实现 `Streamable HTTP (json_response=True)`、自动 `Accept` 头归一化、规范 `GET -> 405` 探针防超时，以及完整的 **OAuth 2.1 + PKCE + RFC 9728 / RFC 8414 / RFC 7591 动态客户端注册 + `refresh_token`**。
4. **免买域名，免费永久 HTTPS**：原生优先集成 **Tailscale Funnel（个人免费版 \$0）**，自动映射永久不变的 `https://<host>.ts.net` 域名（自带 Let's Encrypt 证书），在 Gemini 里**粘贴一次永久生效**；同时也兼容 Cloudflare Named Tunnel 与临时隧道回退。
5. **企业级防线保护个人电脑**：
   * 远程 Agent **只能只读源码**（严格路径越权校验 + 自动拦截 `.env`、`*.key`、`*.pem`、`*secret*.json`、`.git/*`），**只能写 `.collab/*.md` / `.txt`**，绝不改乱代码；
   * 外网扫描器（`/.env`、`/.git/config` 等）全部 `403` 拦截 + 防爆破限流（15 分钟 5 次错误锁定）；
   * 手机/其他设备可通过口令安全访问看板（30 天加密 `HttpOnly + Secure` Cookie），**本机独享「设备管理」面板**，实时查看登录设备、改备注、一键踢下线。
6. **高颜值零构建 Web 看板**：默认清透浅色磨砂卡片风格（支持一键切深色），内置零依赖 Markdown 实时预览、最近项目一键切换、手机竖屏自适应。

---

## 系统架构

```mermaid
flowchart TB
    subgraph Local["你的电脑 (100% 数据留在本地)"]
        Hub["collab-hub-mcp (127.0.0.1:8787)<br/>Streamable HTTP + OAuth 2.1 + Web 看板"]
        Store[("SQLite hub.db + 项目 .collab/")]
        Repo["项目源码 (远程仅只读 · 屏蔽 .env/私钥)"]
        AGY["Antigravity (反重力)<br/>默认常驻 · 主力施工与测试"]
        Opt["按需召唤队友 (未点名不耗额度)<br/>Claude Code / Codex / Cursor / Orca"]

        Hub --- Store
        Hub -. 只读 / git diff .-> Repo
        AGY <-->|本机直连 /mcp| Hub
        Opt <-. 按需直连 /mcp .-> Hub
    end

    Tunnel["Tailscale Funnel (免费永久 .ts.net HTTPS)<br/>或 Cloudflare Tunnel"]
    Gemini["Gemini 官方桌面端 / 网页版<br/>默认常驻 · 架构规划与独立 Code Review"]
    Phone["手机 / 平板浏览器<br/>口令登录查看进度 · 本机可随时踢下线"]

    Hub <--> Tunnel
    Tunnel <-->|OAuth 2.1 / 密钥路径| Gemini
    Tunnel <-->|口令 + 30天加密 Cookie| Phone
```

---

## 快速开始（3 分钟跑通）

### 前置要求
* Python **3.12+** 与 [`uv`](https://docs.astral.sh/uv/)（推荐）
* 如需连接 **Gemini 网页版 / 官方桌面端**：建议安装免费的 [Tailscale](https://tailscale.com/) 并启用 **Funnel**（\$0 免费，获永久固定 HTTPS 域名，无需买域名）。

### 1. 克隆并安装依赖

```bash
git clone https://github.com/Antales-Dive/collab-hub-mcp.git
cd collab-hub-mcp
uv sync
```

### 2. 一键启动

* **Windows**：直接双击 **`启动协作台.bat`**（或终端运行 `.\start-hub.ps1`；纯本地无隧道双击 `仅本地启动(无隧道).bat`）
* **macOS / Linux**：
  ```bash
  chmod +x start-hub.sh
  ./start-hub.sh          # 自动启用 Tailscale Funnel / 隧道
  ./start-hub.sh --no-tunnel  # 纯本地模式
  ```

启动后会自动打开本机看板 **`http://127.0.0.1:8787/`**，并在检测到 Tailscale Funnel 后自动复制你的永久 Gemini 接入链接。

---

## 接入各端 AI 客户端

### 1. 接入 Google Antigravity（反重力）

将 [`examples/antigravity-mcp_config.json`](./examples/antigravity-mcp_config.json) 合并到 `~/.gemini/config/mcp_config.json`：

```json
{
  "mcpServers": {
    "collab-hub": {
      "url": "http://127.0.0.1:8787/mcp"
    }
  }
}
```

可选：将 [`examples/antigravity-skill/SKILL.md`](./examples/antigravity-skill/SKILL.md) 复制到 `~/.gemini/config/skills/gemini-collab/SKILL.md`，即可固化“默认双核 + 传指针不传全文 + Review 最多 2 轮防死循环 + 按需召唤外部 Agent”协作规范。

### 2. 接入 Gemini 网页版 / 官方桌面端（Connected Apps）

1. 确保已登录 Tailscale 且开启 Funnel（`tailscale funnel --bg 8787`）；
2. 在本机看板 `http://127.0.0.1:8787/` 点击右上角 **「复制 Gemini 链接」**；
3. 打开 Gemini → **设置 → Connected Apps（已关联的应用）→ Connect to an MCP server**，粘贴链接并点击 **Next**；
4. 若弹出本机 OAuth 授权页，粘贴看板「接入配置」中的 **安全口令（Secret Token）** 点击确认即完成绑定——**配好一次，以后换项目、重启电脑都无需再改！**

### 3. 按需接入 Claude Code / Codex / Cursor（平时 0 额度消耗）

这些本机工具直连 `http://127.0.0.1:8787/mcp`，只有当你主动启动或点名召唤它们时才会使用：

```bash
# Claude Code 一行接入
claude mcp add --transport http collab-hub http://127.0.0.1:8787/mcp
```

---

## 推荐日常协作工作流

> **分工口诀：Gemini 出图纸和质检，Antigravity 施工和验收；攻坚时按需叫 Claude / Codex。**

1. **在看板顶部切换到目标项目目录**（无需重启服务、无需改任何链接）；
2. **Gemini 端（消耗 Gemini 订阅额度）**：
   > “调用 `collab-hub` 的 `list_project_files` 和 `read_project_file` 看一下项目结构，把实现方案写进 `.collab/plan.md`，并在大厅 `@antigravity`。”
3. **Antigravity 端（消耗反重力额度）**：
   > “按协作大厅里 Gemini 写的 `.collab/plan.md` 施工，改完跑测试，把改动摘要写进 `.collab/handoff.md` 并 `@gemini`。”
4. **Gemini 端独立 Code Review**：
   > “调用 `get_git_context` 审查刚才的改动，把问题写进 `.collab/review.md`。”（同一任务默认最多 2 轮自动 Review，防止死循环）

---

## 内置 11 个精简 MCP 工具

### 多 Agent 协作大厅
| 工具名 | 作用 |
| :--- | :--- |
| `hub_status` | 查看当前活跃项目、已登记 Agent、未完成任务、`.collab` 文档与最近动态 |
| `register_agent` | 登记/更新 Agent 身份（`gemini` / `antigravity` / `claude` / `codex`） |
| `post_message` | 在频道发送精简交接消息，支持 `@mentions` 与 `doc_ref` 文档指针 |
| `read_messages` | 读取最新大厅消息，支持 `mention_only` 只看点名自己的消息 |
| `manage_task` | 任务看板（`list` / `create` / `claim` / `update` / `complete`），带 `review_round` 计数 |

### 本地共享代码工作台（源码只读 + 白板隔离写）
| 工具名 | 作用 |
| :--- | :--- |
| `list_project_files` | 只读浏览目录树（自动过滤 `.git`、`node_modules`、`.venv` 及敏感文件） |
| `read_project_file` | 只读按行查看源码（带行号，单次上限 300 行防爆上下文，拦截 `.env`/私钥） |
| `search_project` | 项目内全文检索关键词，返回 `文件:行号:内容` 指针 |
| `get_git_context` | 一键获取 `summary`（分支/状态/diff 统计/最近提交）、`diff` 或 `staged` |
| `read_collab_doc` | 读取 `.collab/` 下的共享文档（`plan.md` / `handoff.md` / `review.md` 等） |
| `write_collab_doc` | 仅允许向当前项目 `.collab/` 写入 `.md`/`.txt`，绝不触碰源码 |

---

## 环境变量配置（可选）

| 变量名 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `COLLAB_HUB_HOST` | `127.0.0.1` | 服务端监听地址（建议保持本机回环，通过隧道对外暴露） |
| `COLLAB_HUB_PORT` | `8787` | 服务端监听端口 |
| `COLLAB_HUB_DATA_DIR` | `./data` | 运行数据目录（存放 `config.json`、`hub.db`、日志） |
| `COLLAB_HUB_LOG_REMOTE` | `1` | 设为 `0` 可关闭 `remote_access.log` 远端访问日志 |
| `CLOUDFLARED_TUNNEL_TOKEN` | 空 | 若使用 Cloudflare 固定命名隧道，可传入此 Token |

---

## 安全与测试

详细安全边界与合规说明请见 [`SECURITY.md`](./SECURITY.md)。本地运行完整端到端测试（包含 MCP 沙箱隔离、OAuth 2.1 + PKCE + DCR、远程设备登录与踢下线）：

```bash
uv run python -m unittest discover -s tests -v
```

## License

本项目采用 [MIT License](./LICENSE) 开源。

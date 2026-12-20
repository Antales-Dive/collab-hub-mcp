---
name: gemini-collab
description: >-
  通过本机 collab-hub MCP 与 Gemini 桌面端/网页版丝滑协作（共享 .collab/ 白板、任务板、大厅留言），
  并在用户明确点名时按需通过 Orca 或本地 CLI 召唤 Claude Code / Codex 协助。
---

# 反重力 × Gemini 协作协议 (`collab-hub`)

## 1. 默认分工（90% 日常任务）

- **默认常驻双核**：**Antigravity（本地改代码、跑终端、单测验证）** + **Gemini 桌面端/网页版（需求拆解、架构规划、大文档分析、独立 Code Review）**。
- **按需召唤原则**：除非用户明确点名要求（例如“叫 Claude Code 审一下”、“让 Codex 补单测”），不要自动调用外部 Agent，避免额外额度消耗。

## 2. 传指针不传全文（省 Token 交接法）

1. **接单施工**：调用 `read_messages(mention_only="antigravity")` 和 `read_collab_doc(name="plan.md")` 读取方案，认领任务后直接改代码验证。
2. **完工回写**：将精简交接记录写入 `.collab/handoff.md`（现状 / 改动文件 / 验证结果 / 待审重点），调用 `post_message` 只发精简摘要并填 `doc_ref=".collab/handoff.md"`，同时 `@gemini`。
3. **防死循环安全阀**：同一任务自动 Review **最多 2 轮**（检查 `review_round`）。第 2 轮仍有分歧时暂停并交由用户裁决。

from __future__ import annotations

DASHBOARD_HTML = r"""<!doctype html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>反重力 × Gemini 协作中枢</title>
  <style>
    /* ================= Light Theme (Default) ================= */
    :root, html[data-theme="light"] {
      --bg: #f4f6fb;
      --bg-glow-1: rgba(99, 102, 241, 0.10);
      --bg-glow-2: rgba(14, 165, 233, 0.08);
      --bg-glow-3: rgba(168, 85, 247, 0.06);
      --header-bg: rgba(255, 255, 255, 0.86);
      --surface: rgba(255, 255, 255, 0.90);
      --surface-solid: #ffffff;
      --surface-2: #f8fafc;
      --surface-hover: #f1f5f9;
      --input-bg: #ffffff;
      --code-bg: #f8fafc;
      --code-text: #1e293b;
      --inline-code-bg: #eef2ff;
      --inline-code-text: #4338ca;
      --border: rgba(15, 23, 42, 0.08);
      --border-strong: rgba(15, 23, 42, 0.15);
      --text: #0f172a;
      --text-2: #334155;
      --muted: #94a3b8;
      --muted-2: #64748b;
      --primary: #4f46e5;
      --primary-hover: #4338ca;
      --primary-soft: #eef2ff;
      --primary-soft-text: #4338ca;
      --green: #10b981;
      --green-soft: #ecfdf5;
      --green-text: #047857;
      --amber: #f59e0b;
      --amber-soft: #fffbeb;
      --amber-text: #b45309;
      --rose: #f43f5e;
      --rose-soft: #fff1f2;
      --rose-text: #be123c;
      --purple: #9333ea;
      --purple-soft: #faf5ff;
      --purple-text: #7e22ce;
      --blue: #2563eb;
      --blue-soft: #eff6ff;
      --blue-text: #1d4ed8;
      --orange: #ea580c;
      --orange-soft: #fff7ed;
      --orange-text: #c2410c;
      --shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 10px 28px rgba(15, 23, 42, 0.06);
      --shadow-pop: 0 20px 50px rgba(15, 23, 42, 0.16);
      --user-bubble-bg: #eef2ff;
      --user-bubble-border: rgba(79, 70, 229, 0.22);
      --composer-bg: rgba(248, 250, 252, 0.92);
      --backdrop: rgba(15, 23, 42, 0.36);
      --radius: 15px;
      --mono: "JetBrains Mono", "Cascadia Code", Consolas, "Courier New", monospace;
    }

    /* ================= Dark Theme (Optional Toggle) ================= */
    html[data-theme="dark"] {
      --bg: #070a12;
      --bg-glow-1: rgba(99, 102, 241, 0.16);
      --bg-glow-2: rgba(14, 165, 233, 0.12);
      --bg-glow-3: rgba(168, 85, 247, 0.08);
      --header-bg: rgba(10, 15, 28, 0.84);
      --surface: rgba(15, 22, 38, 0.80);
      --surface-solid: #0f172a;
      --surface-2: rgba(23, 33, 56, 0.72);
      --surface-hover: rgba(36, 49, 80, 0.72);
      --input-bg: #0a1020;
      --code-bg: #090e1a;
      --code-text: #cbd5e1;
      --inline-code-bg: rgba(99, 102, 241, 0.18);
      --inline-code-text: #c7d2fe;
      --border: rgba(148, 163, 184, 0.12);
      --border-strong: rgba(148, 163, 184, 0.22);
      --text: #f1f5f9;
      --text-2: #cbd5e1;
      --muted: #64748b;
      --muted-2: #94a3b8;
      --primary: #6366f1;
      --primary-hover: #818cf8;
      --primary-soft: rgba(99, 102, 241, 0.18);
      --primary-soft-text: #c7d2fe;
      --green: #10b981;
      --green-soft: rgba(16, 185, 129, 0.16);
      --green-text: #6ee7b7;
      --amber: #f59e0b;
      --amber-soft: rgba(245, 158, 11, 0.16);
      --amber-text: #fcd34d;
      --rose: #f43f5e;
      --rose-soft: rgba(244, 63, 94, 0.16);
      --rose-text: #fda4af;
      --purple: #a855f7;
      --purple-soft: rgba(168, 85, 247, 0.18);
      --purple-text: #e9d5ff;
      --blue: #3b82f6;
      --blue-soft: rgba(59, 130, 246, 0.18);
      --blue-text: #93c5fd;
      --orange: #f97316;
      --orange-soft: rgba(249, 115, 22, 0.18);
      --orange-text: #fdba74;
      --shadow: 0 12px 32px rgba(0, 0, 0, 0.42);
      --shadow-pop: 0 24px 64px rgba(0, 0, 0, 0.65);
      --user-bubble-bg: rgba(99, 102, 241, 0.15);
      --user-bubble-border: rgba(99, 102, 241, 0.34);
      --composer-bg: rgba(9, 13, 24, 0.72);
      --backdrop: rgba(2, 6, 23, 0.72);
    }

    * { box-sizing: border-box; }
    html, body { height: 100%; margin: 0; }
    body {
      font-family: "Inter", "Segoe UI", "PingFang SC", "Microsoft YaHei UI", system-ui, -apple-system, sans-serif;
      background-color: var(--bg);
      background-image:
        radial-gradient(ellipse 65% 45% at 8% -5%, var(--bg-glow-1), transparent 60%),
        radial-gradient(ellipse 55% 40% at 92% 105%, var(--bg-glow-2), transparent 60%),
        radial-gradient(ellipse 45% 35% at 55% 0%, var(--bg-glow-3), transparent 55%);
      color: var(--text);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
      transition: background-color .2s ease, color .2s ease;
    }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(100, 116, 139, 0.24); border-radius: 999px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(100, 116, 139, 0.42); }

    /* Top Navbar */
    header {
      height: 60px;
      padding: 0 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      background: var(--header-bg);
      backdrop-filter: blur(18px);
      border-bottom: 1px solid var(--border);
      flex-shrink: 0;
      z-index: 20;
    }

    .brand { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
    .logo {
      width: 34px; height: 34px;
      border-radius: 10px;
      background: linear-gradient(135deg, #4f46e5 0%, #8b5cf6 55%, #06b6d4 100%);
      display: grid; place-items: center;
      box-shadow: 0 4px 14px rgba(79, 70, 229, 0.28), inset 0 1px 1px rgba(255,255,255,.35);
    }
    .brand-text { display: flex; flex-direction: column; line-height: 1.2; }
    .brand-title { font-size: 14.5px; font-weight: 700; letter-spacing: -.1px; color: var(--text); }
    .brand-sub { font-size: 11px; color: var(--muted-2); display: flex; align-items: center; gap: 6px; margin-top: 1px; }

    .status-dot {
      width: 7px; height: 7px; border-radius: 50%; background: var(--green);
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.22);
      animation: pulse 2.2s infinite;
    }
    .status-dot.warn { background: var(--amber); box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.24); }
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: .65; transform: scale(.88); }
    }

    /* Workspace Switcher Pill */
    .ws-wrap { position: relative; flex: 1; max-width: 560px; min-width: 220px; }
    .ws-pill {
      display: flex; align-items: center; gap: 8px;
      background: var(--surface-2);
      border: 1px solid var(--border-strong);
      border-radius: 10px;
      padding: 4px 5px 4px 11px;
      transition: border-color .15s, box-shadow .15s, background .15s;
    }
    .ws-pill:focus-within {
      background: var(--input-bg);
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12);
    }
    .ws-pill svg { color: var(--muted-2); flex-shrink: 0; }
    .ws-pill input {
      flex: 1; min-width: 0;
      border: 0; background: transparent; color: var(--text);
      font-family: var(--mono); font-size: 12px; padding: 5px 2px;
      outline: none;
    }
    .ws-dropdown {
      position: absolute; top: calc(100% + 6px); left: 0; right: 0;
      background: var(--surface-solid); border: 1px solid var(--border-strong);
      border-radius: 12px; padding: 6px; box-shadow: var(--shadow-pop);
      display: none; z-index: 40;
    }
    .ws-dropdown.open { display: block; }
    .ws-dropdown-hd { font-size: 11px; font-weight: 600; color: var(--muted-2); padding: 4px 8px 6px; }
    .ws-opt {
      display: flex; align-items: center; gap: 8px;
      padding: 7px 9px; border-radius: 8px; cursor: pointer;
      font-family: var(--mono); font-size: 12px; color: var(--text-2);
      overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }
    .ws-opt:hover { background: var(--surface-hover); color: var(--text); }
    .ws-opt.active { background: var(--primary-soft); color: var(--primary-soft-text); font-weight: 600; }

    .hdr-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

    /* Buttons */
    button {
      font-family: inherit;
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      border: 0; border-radius: 9px; padding: 7px 12px;
      font-size: 12.5px; font-weight: 600; cursor: pointer;
      transition: all .15s ease; white-space: nowrap;
    }
    .btn-primary {
      background: linear-gradient(135deg, #4f46e5, #6366f1);
      color: #fff;
      box-shadow: 0 3px 12px rgba(79, 70, 229, 0.28), inset 0 1px 0 rgba(255,255,255,.22);
    }
    .btn-primary:hover { filter: brightness(1.07); transform: translateY(-0.5px); }
    .btn-primary.warn {
      background: linear-gradient(135deg, #f59e0b, #d97706);
      box-shadow: 0 3px 12px rgba(245, 158, 11, 0.25);
    }
    .btn-ghost {
      background: var(--surface-solid);
      color: var(--text-2);
      border: 1px solid var(--border-strong);
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .btn-ghost:hover { background: var(--surface-hover); color: var(--text); }
    .btn-subtle {
      background: transparent; color: var(--muted-2); padding: 5px 8px; font-size: 12px;
    }
    .btn-subtle:hover { background: var(--surface-hover); color: var(--text); }
    .btn-danger-soft {
      background: var(--rose-soft); color: var(--rose-text); border: 1px solid rgba(244,63,94,0.22);
    }
    .btn-danger-soft:hover { background: var(--rose); color: #fff; }
    .btn-sm { padding: 5px 9px; font-size: 11.5px; border-radius: 7px; }
    .btn-icon { width: 30px; height: 30px; padding: 0; border-radius: 8px; }

    /* Main Bento Layout */
    main {
      flex: 1;
      display: grid;
      grid-template-columns: 295px minmax(420px, 1fr) 415px;
      gap: 12px;
      padding: 12px 16px 14px;
      min-height: 0;
    }

    .panel {
      background: var(--surface);
      backdrop-filter: blur(18px);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      display: flex;
      flex-direction: column;
      min-height: 0;
      overflow: hidden;
    }
    .panel-hd {
      height: 48px;
      padding: 0 14px;
      border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      flex-shrink: 0;
    }
    .panel-title {
      display: flex; align-items: center; gap: 8px;
      font-size: 13px; font-weight: 700; color: var(--text);
    }
    .panel-title svg { color: var(--primary); }
    .count-tag {
      font-size: 11px; font-weight: 600; color: var(--muted-2);
      background: var(--surface-2); border: 1px solid var(--border);
      padding: 1px 7px; border-radius: 999px;
    }
    .scroll { flex: 1; overflow-y: auto; padding: 12px 14px; min-height: 0; }

    /* Left Rail: Agents & Tasks */
    .sec-label {
      display: flex; align-items: center; justify-content: space-between;
      font-size: 11px; font-weight: 700; letter-spacing: .4px;
      text-transform: uppercase; color: var(--muted-2);
      margin: 2px 0 8px;
    }
    .agent-card {
      display: flex; align-items: center; gap: 10px;
      padding: 9px 10px; border-radius: 11px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      margin-bottom: 7px;
      transition: all .15s;
    }
    .agent-card:hover { background: var(--surface-solid); border-color: var(--border-strong); box-shadow: 0 2px 8px rgba(15,23,42,0.04); }
    .agent-card.standby { opacity: .74; border-style: dashed; background: transparent; }
    .avatar {
      width: 31px; height: 31px; border-radius: 9px; flex-shrink: 0;
      display: grid; place-items: center; font-weight: 700; font-size: 12px; color: #fff;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.12);
    }
    .av-antigravity { background: linear-gradient(135deg, #2563eb, #4f46e5); }
    .av-gemini { background: linear-gradient(135deg, #7c3aed, #db2777); }
    .av-claude { background: linear-gradient(135deg, #f97316, #ea580c); }
    .av-codex { background: linear-gradient(135deg, #10b981, #059669); }
    .av-user { background: linear-gradient(135deg, #f59e0b, #d97706); }
    .av-system { background: linear-gradient(135deg, #64748b, #475569); }
    .av-other { background: linear-gradient(135deg, #64748b, #475569); }

    .agent-info { flex: 1; min-width: 0; }
    .agent-name-row { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
    .agent-name { font-size: 12.5px; font-weight: 650; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .agent-time { font-size: 10.5px; color: var(--muted-2); }
    .agent-role { font-size: 11px; color: var(--muted-2); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

    /* Task filter pills */
    .filter-row {
      display: flex; gap: 4px; margin-bottom: 9px;
      background: var(--surface-2); padding: 3px; border-radius: 9px; border: 1px solid var(--border);
    }
    .f-pill {
      flex: 1; text-align: center; padding: 4px 6px; border-radius: 7px;
      font-size: 11.5px; font-weight: 600; color: var(--muted-2); cursor: pointer;
      transition: all .15s;
    }
    .f-pill.active {
      background: var(--surface-solid); color: var(--primary);
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
    }

    .task-card {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-left: 3px solid var(--primary);
      border-radius: 10px;
      padding: 10px 11px;
      margin-bottom: 8px;
      transition: all .15s;
    }
    .task-card:hover { background: var(--surface-solid); border-color: var(--border-strong); border-left-color: var(--primary); box-shadow: 0 3px 10px rgba(15,23,42,0.05); }
    .task-card.st-done { border-left-color: var(--green); opacity: .72; }
    .task-card.st-in_review { border-left-color: var(--purple); }
    .task-card.st-in_progress { border-left-color: var(--blue); }
    .task-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; }
    .task-title { font-size: 12.5px; font-weight: 650; color: var(--text); line-height: 1.4; }
    .task-summary { font-size: 11.5px; color: var(--muted-2); margin-top: 5px; line-height: 1.45; }
    .task-foot {
      display: flex; align-items: center; justify-content: space-between; gap: 6px;
      margin-top: 8px; padding-top: 7px; border-top: 1px solid var(--border);
      font-size: 11px; color: var(--muted-2);
    }
    .task-badges { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .task-ops { display: flex; gap: 3px; }

    .chip {
      display: inline-flex; align-items: center; gap: 4px;
      padding: 2px 7px; border-radius: 6px; font-size: 10.5px; font-weight: 600;
    }
    .c-antigravity { background: var(--blue-soft); color: var(--blue-text); }
    .c-gemini { background: var(--purple-soft); color: var(--purple-text); }
    .c-claude { background: var(--orange-soft); color: var(--orange-text); }
    .c-codex { background: var(--green-soft); color: var(--green-text); }
    .c-user { background: var(--amber-soft); color: var(--amber-text); }
    .c-neutral { background: var(--surface-hover); color: var(--text-2); }
    .c-done { background: var(--green-soft); color: var(--green-text); }
    .c-review { background: var(--purple-soft); color: var(--purple-text); }
    .c-progress { background: var(--blue-soft); color: var(--blue-text); }

    /* Center Stage: Chat Hall */
    .empty-hero {
      margin: 22px auto;
      max-width: 540px;
      text-align: center;
      padding: 28px 22px;
      border-radius: 16px;
      background: var(--surface-2);
      border: 1px dashed var(--border-strong);
    }
    .empty-hero h3 { margin: 12px 0 6px; font-size: 15.5px; color: var(--text); }
    .empty-hero p { margin: 0 0 18px; font-size: 12.5px; color: var(--muted-2); line-height: 1.65; }
    .quick-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; text-align: left; }
    .quick-card {
      padding: 12px 13px; border-radius: 11px;
      background: var(--surface-solid); border: 1px solid var(--border);
      cursor: pointer; transition: all .15s;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .quick-card:hover { border-color: var(--primary); transform: translateY(-1px); box-shadow: 0 6px 18px rgba(79, 70, 229, 0.10); }
    .quick-card strong { display: block; font-size: 12.5px; color: var(--text); margin-bottom: 4px; }
    .quick-card span { font-size: 11.5px; color: var(--muted-2); line-height: 1.45; }

    .msg-row { display: flex; gap: 11px; margin-bottom: 14px; animation: fadeIn .18s ease-out; }
    @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
    .msg-main { flex: 1; min-width: 0; }
    .msg-meta { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap; }
    .msg-sender { font-size: 12.5px; font-weight: 700; color: var(--text); }
    .msg-time { font-size: 11px; color: var(--muted-2); }
    .msg-bubble {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 4px 13px 13px 13px;
      padding: 10px 13px;
      font-size: 13px; line-height: 1.65; color: var(--text);
      white-space: pre-wrap; word-break: break-word;
    }
    .msg-row.is-user .msg-bubble {
      background: var(--user-bubble-bg);
      border-color: var(--user-bubble-border);
    }
    .mention-pill {
      display: inline-block; padding: 0 5px; border-radius: 5px;
      background: var(--primary-soft); color: var(--primary-soft-text);
      font-weight: 600; font-size: 12px;
    }
    .doc-attach {
      margin-top: 8px;
      display: inline-flex; align-items: center; gap: 7px;
      padding: 6px 10px; border-radius: 8px;
      background: var(--surface-solid);
      border: 1px solid rgba(79, 70, 229, 0.25);
      color: var(--primary); font-size: 12px; font-weight: 600; cursor: pointer;
      transition: all .15s;
    }
    .doc-attach:hover { background: var(--primary-soft); }
    .msg-row.is-system .msg-bubble {
      background: var(--amber-soft);
      border-color: rgba(245, 158, 11, 0.30);
      font-size: 12.2px;
      color: var(--text-2);
    }
    .msg-actions {
      display: flex; flex-wrap: wrap; gap: 6px; margin-top: 7px;
      padding-top: 7px; border-top: 1px dashed var(--border-strong);
    }
    .msg-act-btn {
      display: inline-flex; align-items: center; gap: 4px;
      padding: 3px 8px; border-radius: 7px; font-size: 11px; font-weight: 600;
      background: var(--surface-solid); color: var(--text-2);
      border: 1px solid var(--border-strong); cursor: pointer;
      transition: all .15s;
    }
    .msg-act-btn:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }
    .msg-act-btn.gem:hover { border-color: #7c3aed; color: var(--purple-text); background: var(--purple-soft); }
    .wake-banner {
      display: none; align-items: center; gap: 8px;
      margin-bottom: 8px; padding: 6px 10px; border-radius: 9px;
      background: var(--blue-soft); color: var(--blue-text);
      font-size: 12px; font-weight: 600;
      border: 1px solid rgba(37, 99, 235, 0.22);
    }
    .wake-banner.show { display: flex; }
    .wake-toggle {
      display: none; align-items: center; gap: 5px;
      padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 650;
      border: 1px solid var(--border-strong);
      background: var(--surface-2); color: var(--muted-2);
      cursor: pointer; transition: all .15s;
    }
    .wake-toggle.visible { display: inline-flex; }
    .wake-toggle.on {
      background: var(--green-soft); color: var(--green-text);
      border-color: rgba(16, 185, 129, 0.35);
    }
    .wake-toggle .w-dot {
      width: 6px; height: 6px; border-radius: 50%; background: var(--muted);
    }
    .wake-toggle.on .w-dot { background: var(--green); }
    .wake-toggle.busy .w-dot { background: var(--blue, #2563eb); animation: pulse 1s infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }

    /* Composer */
    .composer-wrap {
      padding: 10px 14px 12px;
      border-top: 1px solid var(--border);
      background: var(--composer-bg);
    }
    .composer-box {
      background: var(--input-bg);
      border: 1px solid var(--border-strong);
      border-radius: 12px;
      padding: 8px 10px;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
      transition: border-color .15s, box-shadow .15s;
    }
    .composer-box:focus-within {
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12);
    }
    .composer-bar {
      display: flex; align-items: center; justify-content: space-between;
      gap: 6px; margin-bottom: 6px; flex-wrap: wrap;
    }
    .mention-btns { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
    .m-btn {
      padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 600;
      background: var(--surface-2); color: var(--text-2); border: 1px solid var(--border);
    }
    .m-btn:hover { background: var(--primary-soft); color: var(--primary-soft-text); border-color: rgba(79,70,229,0.3); }
    .doc-select {
      background: var(--surface-2); color: var(--text-2);
      border: 1px solid var(--border); border-radius: 7px;
      padding: 3px 8px; font-size: 11.5px; outline: none; max-width: 170px;
    }
    .composer-box textarea {
      width: 100%; border: 0; background: transparent; color: var(--text);
      font-family: inherit; font-size: 13px; line-height: 1.5;
      resize: none; height: 56px; outline: none;
    }
    .composer-foot { display: flex; align-items: center; justify-content: space-between; margin-top: 4px; }
    .kbd-hint { font-size: 11px; color: var(--muted-2); }

    /* Right Panel: Shared Docs */
    .doc-tabs-bar {
      display: flex; align-items: center; gap: 5px;
      padding: 8px 12px;
      border-bottom: 1px solid var(--border);
      overflow-x: auto; flex-shrink: 0;
      background: var(--surface-2);
    }
    .doc-tab {
      padding: 5px 10px; border-radius: 8px; font-size: 12px; font-weight: 500;
      background: transparent; color: var(--muted-2); border: 1px solid transparent;
      flex-shrink: 0;
    }
    .doc-tab:hover { background: var(--surface-hover); color: var(--text); }
    .doc-tab.active {
      background: var(--surface-solid); color: var(--primary);
      border-color: var(--border-strong); font-weight: 650;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    }
    .doc-tab .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--green); }
    .doc-tab .dot.empty { background: var(--muted); opacity: .45; }

    .seg-toggle {
      display: inline-flex; background: var(--surface-2);
      border: 1px solid var(--border); border-radius: 8px; padding: 2px;
    }
    .seg-toggle button {
      padding: 3px 9px; font-size: 11.5px; border-radius: 6px;
      background: transparent; color: var(--muted-2);
    }
    .seg-toggle button.active {
      background: var(--surface-solid); color: var(--primary);
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }

    .md-view {
      flex: 1; overflow-y: auto; padding: 16px 18px;
      font-size: 13px; line-height: 1.72; color: var(--text-2);
    }
    .md-view h1 { font-size: 17px; margin: 0 0 10px; padding-bottom: 6px; border-bottom: 1px solid var(--border); color: var(--text); }
    .md-view h2 { font-size: 14.5px; margin: 16px 0 8px; color: var(--text); }
    .md-view h3 { font-size: 13.5px; margin: 12px 0 6px; color: var(--text); }
    .md-view p { margin: 0 0 10px; }
    .md-view ul, .md-view ol { margin: 0 0 10px; padding-left: 20px; }
    .md-view li { margin-bottom: 4px; }
    .md-view code {
      font-family: var(--mono); font-size: 12px;
      background: var(--inline-code-bg); color: var(--inline-code-text);
      padding: 1px 5px; border-radius: 5px;
    }
    .md-view pre {
      background: var(--code-bg); border: 1px solid var(--border-strong);
      border-radius: 10px; padding: 11px 13px; overflow-x: auto; margin: 8px 0 12px;
    }
    .md-view pre code { background: transparent; padding: 0; color: var(--code-text); font-size: 12px; }
    .md-view blockquote {
      margin: 8px 0 12px; padding: 8px 12px;
      border-left: 3px solid var(--primary);
      background: var(--primary-soft);
      border-radius: 0 8px 8px 0; color: var(--text-2);
    }
    .md-empty { color: var(--muted-2); text-align: center; padding: 52px 18px; font-size: 12.5px; line-height: 1.75; }

    .doc-editor-wrap { flex: 1; display: none; flex-direction: column; min-height: 0; }
    .doc-editor-wrap.active { display: flex; }
    .doc-editor {
      flex: 1; width: 100%; border: 0; background: var(--input-bg); color: var(--text);
      font-family: var(--mono); font-size: 12.5px; line-height: 1.65;
      padding: 14px 16px; resize: none; outline: none;
    }
    .doc-footer {
      height: 44px; padding: 0 14px;
      border-top: 1px solid var(--border);
      background: var(--surface-2);
      display: flex; align-items: center; justify-content: space-between;
      font-size: 11.5px; color: var(--muted-2); flex-shrink: 0;
    }

    /* Modals */
    .modal-backdrop {
      position: fixed; inset: 0;
      background: var(--backdrop);
      backdrop-filter: blur(6px);
      display: none; align-items: center; justify-content: center;
      z-index: 60; padding: 16px;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      width: min(540px, 100%);
      background: var(--surface-solid);
      border: 1px solid var(--border-strong);
      border-radius: 16px;
      box-shadow: var(--shadow-pop);
      overflow: hidden;
      animation: fadeIn .16s ease-out;
    }
    .modal-hd {
      padding: 15px 18px; border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between;
    }
    .modal-hd h2 { margin: 0; font-size: 15px; font-weight: 700; color: var(--text); }
    .modal-body { padding: 16px 18px; display: flex; flex-direction: column; gap: 14px; }
    .modal-foot {
      padding: 12px 18px; border-top: 1px solid var(--border);
      display: flex; justify-content: flex-end; gap: 8px;
      background: var(--surface-2);
    }
    .field label { display: block; font-size: 12px; font-weight: 600; color: var(--text-2); margin-bottom: 6px; }
    .field input, .field select, .field textarea {
      width: 100%; background: var(--input-bg); color: var(--text);
      border: 1px solid var(--border-strong); border-radius: 9px;
      padding: 9px 11px; font-size: 13px; font-family: inherit; outline: none;
    }
    .field input:focus, .field textarea:focus { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12); }
    .copy-box {
      display: flex; align-items: center; gap: 8px;
      background: var(--surface-2); border: 1px solid var(--border-strong);
      border-radius: 9px; padding: 7px 9px;
    }
    .copy-box code {
      flex: 1; font-family: var(--mono); font-size: 12px; color: var(--primary);
      overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }
    .hint-box {
      background: var(--primary-soft); border: 1px solid rgba(79, 70, 229, 0.2);
      border-radius: 10px; padding: 10px 12px; font-size: 12px; color: var(--primary-soft-text); line-height: 1.6;
    }
    .dev-list { display: flex; flex-direction: column; gap: 9px; max-height: 400px; overflow-y: auto; }
    .dev-card {
      background: var(--surface-2); border: 1px solid var(--border-strong);
      border-radius: 11px; padding: 11px 13px;
      display: flex; flex-direction: column; gap: 6px;
    }
    .dev-card.revoked { opacity: .62; }
    .dev-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
    .dev-title { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; color: var(--text); }
    .dev-meta { font-size: 11.5px; color: var(--muted-2); display: flex; flex-wrap: wrap; gap: 10px; }
    .dev-ua { font-size: 11px; color: var(--muted); font-family: var(--mono); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .dev-ops { display: flex; align-items: center; gap: 6px; margin-top: 2px; }

    /* Toast */
    .toast {
      position: fixed; right: 20px; bottom: 20px;
      background: var(--surface-solid); border: 1px solid var(--border-strong);
      color: var(--text); padding: 10px 15px; border-radius: 11px;
      font-size: 12.5px; font-weight: 600;
      box-shadow: var(--shadow-pop);
      display: none; align-items: center; gap: 8px; z-index: 99;
    }
    .toast.show { display: flex; animation: fadeIn .16s ease-out; }

    @media (max-width: 1160px) {
      body { height: auto; overflow: auto; }
      header { height: auto; padding: 10px 12px; flex-wrap: wrap; gap: 10px; }
      .ws-wrap { order: 3; flex: 1 1 100%; max-width: none; }
      .hdr-actions { gap: 6px; }
      main { grid-template-columns: 1fr; padding: 10px 12px 16px; }
      .panel { min-height: 440px; }
      .quick-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="logo">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>
        </svg>
      </div>
      <div class="brand-text">
        <span class="brand-title">反重力 × Gemini 协作中枢</span>
        <span class="brand-sub">
          <span class="status-dot" id="tunnelDot"></span>
          <span id="tunnelStatusText">连接检测中...</span>
        </span>
      </div>
    </div>

    <div class="ws-wrap">
      <div class="ws-pill">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
        </svg>
        <input id="wsInput" placeholder="输入项目目录路径，例如 D:\projects\my-app 或 /workspace/app" autocomplete="off" />
        <button class="btn-subtle btn-sm" onclick="toggleRecentWs()" title="最近项目">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
        </button>
        <button class="btn-ghost btn-sm" onclick="switchWorkspace()">切换</button>
      </div>
      <div class="ws-dropdown" id="wsDropdown">
        <div class="ws-dropdown-hd">最近切换过的项目</div>
        <div id="recentList"></div>
      </div>
    </div>

    <div class="hdr-actions">
      <button class="btn-primary" id="quickCopyBtn" onclick="copyGeminiPrimary()">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
        </svg>
        <span id="quickCopyLabel">复制 Gemini 链接</span>
      </button>
      <button class="btn-ghost" id="devicesBtn" onclick="openDevicesModal()" style="display:none;">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/>
        </svg>
        设备管理
        <span class="count-tag" id="devicesBadge" style="margin-left:2px;">0</span>
      </button>
      <button class="btn-ghost" onclick="openModal('connModal')">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>
        </svg>
        接入配置
      </button>
      <button class="btn-ghost btn-icon" id="themeBtn" onclick="toggleTheme()" title="切换深色 / 浅色外观">
        <svg id="themeIcon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
        </svg>
      </button>
      <a href="/logout" id="logoutBtn" style="display:none;text-decoration:none;">
        <button class="btn-subtle btn-sm" title="退出远程登录">退出</button>
      </a>
    </div>
  </header>

  <main>
    <!-- Left Column: Team & Tasks -->
    <section class="panel">
      <div class="panel-hd">
        <div class="panel-title">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          团队与任务
        </div>
        <button class="btn-ghost btn-sm" onclick="openModal('taskModal')">+ 新建任务</button>
      </div>
      <div class="scroll">
        <div class="sec-label">
          <span>常驻双核与按需队友</span>
          <span id="agentCount">0 已活动</span>
        </div>
        <div id="agentsBox"></div>

        <div class="sec-label" style="margin-top:16px;">
          <span>协作任务板</span>
          <span>Review ≤ 2轮</span>
        </div>
        <div class="filter-row">
          <div class="f-pill active" data-filter="all" onclick="setTaskFilter('all')">全部</div>
          <div class="f-pill" data-filter="open" onclick="setTaskFilter('open')">进行中</div>
          <div class="f-pill" data-filter="done" onclick="setTaskFilter('done')">已完成</div>
        </div>
        <div id="tasksBox"></div>
      </div>
    </section>

    <!-- Center Column: Multi-Agent Chat Hall -->
    <section class="panel">
      <div class="panel-hd">
        <div class="panel-title">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
          协作大厅 <span class="count-tag" id="msgCount">0 条</span>
        </div>
        <div style="display:flex;gap:4px;">
          <button class="btn-subtle btn-sm" onclick="refreshAll()" title="刷新">刷新</button>
          <button class="btn-subtle btn-sm" onclick="openModal('clearModal')" title="清空消息">清空</button>
        </div>
      </div>

      <div class="scroll" id="messagesBox"></div>

      <div class="composer-wrap">
        <div class="wake-banner" id="wakeBanner">
          <span class="status-dot" style="background:var(--primary);animation:pulse 1s infinite;"></span>
          <span id="wakeBannerText">Antigravity (agy) 正在思考中...</span>
        </div>
        <div class="composer-box">
          <div class="composer-bar">
            <div class="mention-btns">
              <button class="m-btn" onclick="insertMention('@antigravity')">@antigravity</button>
              <button class="m-btn" onclick="insertMention('@gemini')">@gemini</button>
              <button class="m-btn" onclick="insertMention('@claude')">@claude</button>
              <button class="m-btn" onclick="insertMention('@codex')">@codex</button>
            </div>
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
              <button class="wake-toggle" id="autoWakeBtn" onclick="toggleAutoWake()" title="开启后，发送 @antigravity 消息会自动唤醒本机 agy CLI 回复（不后台轮询、平时 0 额度消耗）">
                <span class="w-dot"></span>
                <span id="autoWakeLabel">自动唤醒 @antigravity：关</span>
              </button>
              <select id="docRefSelect" class="doc-select" title="附带共享白板文档">
                <option value="">不附带文档</option>
              </select>
            </div>
          </div>
          <textarea id="msgInput" placeholder="发消息并 @antigravity / @gemini（@antigravity 开自动唤醒可直回；@gemini 需点「复制给 Gemini」粘贴触发）"></textarea>
          <div class="composer-foot">
            <span class="kbd-hint">Ctrl+Enter 发送 · MCP 为按需拉取（不后台轮询空烧额度）</span>
            <button class="btn-primary btn-sm" onclick="sendUserMsg()">发送消息</button>
          </div>
        </div>
      </div>
    </section>

    <!-- Right Column: .collab/ Shared Whiteboard -->
    <section class="panel">
      <div class="panel-hd">
        <div class="panel-title">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          .collab 共享白板
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <div class="seg-toggle">
            <button id="modePreviewBtn" class="active" onclick="setDocMode('preview')">预览</button>
            <button id="modeEditBtn" onclick="setDocMode('edit')">编辑</button>
          </div>
          <button class="btn-ghost btn-icon" onclick="openModal('docModal')" title="新建共享文档">+</button>
        </div>
      </div>

      <div class="doc-tabs-bar" id="docTabs"></div>

      <div class="md-view" id="mdPreview"></div>
      <div class="doc-editor-wrap" id="docEditorWrap">
        <textarea class="doc-editor" id="docEditor" placeholder="在此编写 Markdown 方案、交接摘要或评审意见..."></textarea>
      </div>

      <div class="doc-footer">
        <span id="docStatus">未选择文档</span>
        <div style="display:flex;gap:6px;">
          <button class="btn-ghost btn-sm" id="docEditSwitchBtn" onclick="toggleDocMode()">编辑文档</button>
          <button class="btn-primary btn-sm" id="docSaveBtn" style="display:none;" onclick="saveCurrentDoc()">保存 (Ctrl+S)</button>
        </div>
      </div>
    </section>
  </main>

  <!-- Connection Info Modal -->
  <div class="modal-backdrop" id="connModal" onclick="backdropClose(event, 'connModal')">
    <div class="modal">
      <div class="modal-hd">
        <h2>多端 MCP 接入配置</h2>
        <button class="btn-subtle btn-icon" onclick="closeModal('connModal')">✕</button>
      </div>
      <div class="modal-body">
        <div class="field">
          <label>1. Gemini 桌面端 / 网页版（推荐：选「无鉴权 / None」直接粘贴）</label>
          <div class="copy-box">
            <code id="mGeminiSecret">等待 HTTPS 隧道...</code>
            <button class="btn-primary btn-sm" onclick="copyFromEl('mGeminiSecret')">复制</button>
          </div>
        </div>
        <div class="field">
          <label>2. Gemini OAuth 备用链接（仅当弹窗强制要求 OAuth 登录时使用）</label>
          <div class="copy-box">
            <code id="mGeminiOauth">等待 HTTPS 隧道...</code>
            <button class="btn-ghost btn-sm" onclick="copyFromEl('mGeminiOauth')">复制</button>
          </div>
        </div>
        <div class="field">
          <label>3. 安全口令（Secret Token，用于 OAuth 弹窗授权或 Bearer Header）</label>
          <div class="copy-box">
            <code id="mSecretToken">••••••••••••••••</code>
            <button class="btn-subtle btn-sm" onclick="toggleSecretMask()">显隐</button>
            <button class="btn-ghost btn-sm" onclick="copySecret()">复制</button>
          </div>
        </div>
        <div class="field">
          <label>4. 手机 / 其他设备远程访问网页链接（需口令登录，支持记住 30 天）</label>
          <div class="copy-box">
            <code id="mRemoteWebUrl">等待 HTTPS 隧道...</code>
            <button class="btn-ghost btn-sm" onclick="copyFromEl('mRemoteWebUrl')">复制</button>
          </div>
        </div>
        <div class="field" id="customPwdField">
          <label>5. 远程登录密码（支持 ≥4 位短密码，留空点保存可恢复仅用安全口令）</label>
          <div style="display:flex;gap:8px;">
            <input id="customPwdInput" type="password" placeholder="输入 ≥4 位自定义远程密码" />
            <button class="btn-ghost btn-sm" onclick="saveWebPassword()">保存密码</button>
          </div>
          <div id="customPwdStatus" style="font-size:11.5px;color:var(--muted-2);margin-top:5px;"></div>
        </div>
        <div class="field">
          <label>6. 本机直连地址（反重力已自动配好；Claude Code / Codex 按需接入用）</label>
          <div class="copy-box">
            <code id="mLocalUrl">http://127.0.0.1:8787/mcp</code>
            <button class="btn-ghost btn-sm" onclick="copyFromEl('mLocalUrl')">复制</button>
          </div>
        </div>
        <div class="hint-box">
          <strong>安全说明：</strong>其他设备打开公网链接必须通过口令验证（支持 30 天加密 HttpOnly Cookie + 防爆破限流）；所有未知路径扫描（如 <code>/.env</code>）均直接 <code>403</code> 拒绝；切换项目目录无需修改任何链接。
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn-ghost" onclick="closeModal('connModal')">关闭</button>
      </div>
    </div>
  </div>

  <!-- Device Management Modal (Localhost Only) -->
  <div class="modal-backdrop" id="devicesModal" onclick="backdropClose(event, 'devicesModal')">
    <div class="modal" style="width:min(620px,100%);">
      <div class="modal-hd">
        <h2>远程访问设备管理（仅本机可见）</h2>
        <button class="btn-subtle btn-icon" onclick="closeModal('devicesModal')">✕</button>
      </div>
      <div class="modal-body">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
          <span style="font-size:12.5px;color:var(--muted-2);">查看所有登录过公网协作台的设备，可随时改备注或一键踢下线。</span>
          <div style="display:flex;gap:6px;">
            <button class="btn-ghost btn-sm" onclick="loadDevices()">刷新列表</button>
            <button class="btn-danger-soft btn-sm" onclick="revokeAllDevices()">全部踢下线</button>
          </div>
        </div>
        <div class="dev-list" id="devicesList"></div>
      </div>
      <div class="modal-foot">
        <button class="btn-ghost" onclick="closeModal('devicesModal')">关闭</button>
      </div>
    </div>
  </div>

  <!-- Rename Device Modal -->
  <div class="modal-backdrop" id="renameModal" onclick="backdropClose(event, 'renameModal')">
    <div class="modal" style="width:min(400px,100%);">
      <div class="modal-hd">
        <h2>设置设备备注</h2>
        <button class="btn-subtle btn-icon" onclick="closeModal('renameModal')">✕</button>
      </div>
      <div class="modal-body">
        <div class="field">
          <label>设备备注名称（例如：我的 iPhone、公司笔记本）</label>
          <input id="renameDeviceInput" placeholder="输入备注名，留空则恢复默认名称" />
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn-ghost" onclick="closeModal('renameModal')">取消</button>
        <button class="btn-primary" onclick="submitRenameDevice()">保存备注</button>
      </div>
    </div>
  </div>

  <!-- New Task Modal -->
  <div class="modal-backdrop" id="taskModal" onclick="backdropClose(event, 'taskModal')">
    <div class="modal" style="width:min(440px,100%);">
      <div class="modal-hd">
        <h2>新建协作任务</h2>
        <button class="btn-subtle btn-icon" onclick="closeModal('taskModal')">✕</button>
      </div>
      <div class="modal-body">
        <div class="field">
          <label>任务标题</label>
          <input id="newTaskTitle" placeholder="例如：重构登录鉴权模块并补齐单测" />
        </div>
        <div class="field">
          <label>指派负责人</label>
          <select id="newTaskAssignee">
            <option value="antigravity">Antigravity（主力施工）</option>
            <option value="gemini">Gemini（架构 / 审稿）</option>
            <option value="claude">Claude Code（按需外援）</option>
            <option value="codex">Codex（按需外援）</option>
          </select>
        </div>
        <div class="field">
          <label>简短说明 / 验收标准（可选）</label>
          <textarea id="newTaskSummary" rows="3" placeholder="写明核心目标或关联 .collab/plan.md"></textarea>
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn-ghost" onclick="closeModal('taskModal')">取消</button>
        <button class="btn-primary" onclick="submitNewTask()">创建任务</button>
      </div>
    </div>
  </div>

  <!-- New Doc Modal -->
  <div class="modal-backdrop" id="docModal" onclick="backdropClose(event, 'docModal')">
    <div class="modal" style="width:min(400px,100%);">
      <div class="modal-hd">
        <h2>新建 .collab 共享文档</h2>
        <button class="btn-subtle btn-icon" onclick="closeModal('docModal')">✕</button>
      </div>
      <div class="modal-body">
        <div class="field">
          <label>文件名（自动保存到当前项目 .collab/ 目录）</label>
          <input id="newDocName" placeholder="例如：architecture.md 或 brief.md" />
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn-ghost" onclick="closeModal('docModal')">取消</button>
        <button class="btn-primary" onclick="submitNewDoc()">创建并编辑</button>
      </div>
    </div>
  </div>

  <!-- Clear Messages Confirm Modal -->
  <div class="modal-backdrop" id="clearModal" onclick="backdropClose(event, 'clearModal')">
    <div class="modal" style="width:min(380px,100%);">
      <div class="modal-hd">
        <h2>清空协作大厅记录？</h2>
        <button class="btn-subtle btn-icon" onclick="closeModal('clearModal')">✕</button>
      </div>
      <div class="modal-body">
        <div style="font-size:13px;color:var(--text-2);line-height:1.6;">
          仅清空 <code>#main</code> 大厅的历史聊天记录，不会影响任务看板和项目里的 <code>.collab/</code> 文档。
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn-ghost" onclick="closeModal('clearModal')">取消</button>
        <button class="btn-danger-soft" onclick="confirmClearRoom()">确认清空</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    const state = {
      secret_token: '',
      tunnel_url: '',
      local_mcp_url: 'http://127.0.0.1:8787/mcp',
      active_workspace: '',
      active_doc: '',
      doc_mode: 'preview',
      doc_dirty: false,
      task_filter: 'all',
      secret_visible: false,
      docs: [],
      tasks: [],
      messages: [],
      auto_wake_antigravity: false,
      agy_wake: {},
      lastMsgId: 0
    };

    /* Theme (Light default + Dark toggle) */
    function applyTheme(theme) {
      document.documentElement.setAttribute('data-theme', theme);
      localStorage.setItem('collab_hub_theme', theme);
      const icon = document.getElementById('themeIcon');
      if (theme === 'dark') {
        icon.innerHTML = '<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>';
      } else {
        icon.innerHTML = '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';
      }
    }
    function toggleTheme() {
      const curr = document.documentElement.getAttribute('data-theme') || 'light';
      applyTheme(curr === 'light' ? 'dark' : 'light');
    }
    applyTheme(localStorage.getItem('collab_hub_theme') || 'light');

    function toast(msg) {
      const el = document.getElementById('toast');
      el.innerHTML = `<span style="width:8px;height:8px;border-radius:50%;background:var(--primary);"></span><span>${esc(msg)}</span>`;
      el.classList.add('show');
      clearTimeout(window._t);
      window._t = setTimeout(() => el.classList.remove('show'), 2600);
    }

    function esc(s) {
      return String(s || '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
    }

    function agentStyle(name) {
      const n = (name || '').toLowerCase();
      if (n.includes('anti')) return { av: 'av-antigravity', chip: 'c-antigravity', letter: 'A', label: 'Antigravity' };
      if (n.includes('gem'))  return { av: 'av-gemini', chip: 'c-gemini', letter: 'G', label: 'Gemini' };
      if (n.includes('clau')) return { av: 'av-claude', chip: 'c-claude', letter: 'C', label: 'Claude' };
      if (n.includes('codex')) return { av: 'av-codex', chip: 'c-codex', letter: 'X', label: 'Codex' };
      if (n === 'user')       return { av: 'av-user', chip: 'c-user', letter: '我', label: '我 (指挥官)' };
      if (n === 'system')     return { av: 'av-system', chip: 'c-neutral', letter: '!', label: '系统提示' };
      return { av: 'av-other', chip: 'c-neutral', letter: (n[0] || '?').toUpperCase(), label: name };
    }

    function openModal(id) {
      document.getElementById(id).classList.add('open');
      if (id === 'taskModal') setTimeout(() => document.getElementById('newTaskTitle').focus(), 40);
      if (id === 'docModal') setTimeout(() => document.getElementById('newDocName').focus(), 40);
    }
    function closeModal(id) { document.getElementById(id).classList.remove('open'); }
    function backdropClose(e, id) { if (e.target.id === id) closeModal(id); }

    function toggleRecentWs() { document.getElementById('wsDropdown').classList.toggle('open'); }
    document.addEventListener('click', e => {
      if (!e.target.closest('.ws-wrap')) document.getElementById('wsDropdown').classList.remove('open');
    });

    async function copyRaw(text, label) {
      if (!text || text.includes('等待') || text.includes('未检测到')) {
        toast('尚未检测到 HTTPS 隧道，请通过「启动协作台.bat」运行');
        return;
      }
      await navigator.clipboard.writeText(text);
      toast(label || '已复制到剪贴板');
    }

    async function copyGeminiPrimary() {
      if (!state.tunnel_url) {
        openModal('connModal');
        toast('尚未检测到公网隧道，请确认通过「启动协作台.bat」启动');
        return;
      }
      await copyRaw(`${state.tunnel_url}/s/${state.secret_token}/mcp`, 'Gemini 专用 HTTPS 链接已复制，直接去粘贴！');
    }

    async function copyFromEl(id) { await copyRaw(document.getElementById(id).textContent.trim(), '已复制到剪贴板'); }
    async function copySecret() { await copyRaw(state.secret_token, '安全口令已复制'); }

    function toggleSecretMask() {
      state.secret_visible = !state.secret_visible;
      document.getElementById('mSecretToken').textContent = state.secret_visible ? state.secret_token : '••••••••••••••••••••••••';
    }

    function renderMarkdown(md) {
      if (!md || !md.trim()) {
        return `<div class="md-empty">当前文档为空<br/>可以让 Gemini 把方案写入此文档，或点击右上角「编辑」手动编写。</div>`;
      }
      const codeBlocks = [];
      let text = md.replace(/```([\w-]*)\n([\s\S]*?)```/g, (_, lang, code) => {
        const idx = codeBlocks.length;
        codeBlocks.push(`<pre><code>${esc(code.replace(/\n$/, ''))}</code></pre>`);
        return `@@CODEBLOCK_${idx}@@`;
      });

      const lines = text.split(/\r?\n/);
      let out = '';
      let inUl = false;
      let inOl = false;

      const inline = s => esc(s)
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
        .replace(/\*([^*]+)\*/g, '<em>$1</em>');

      const closeLists = () => {
        if (inUl) { out += '</ul>'; inUl = false; }
        if (inOl) { out += '</ol>'; inOl = false; }
      };

      for (const line of lines) {
        const cb = line.match(/^@@CODEBLOCK_(\d+)@@$/);
        if (cb) { closeLists(); out += codeBlocks[Number(cb[1])]; continue; }
        if (/^\s*$/.test(line)) { closeLists(); continue; }
        const h3 = line.match(/^###\s+(.+)/);
        if (h3) { closeLists(); out += `<h3>${inline(h3[1])}</h3>`; continue; }
        const h2 = line.match(/^##\s+(.+)/);
        if (h2) { closeLists(); out += `<h2>${inline(h2[1])}</h2>`; continue; }
        const h1 = line.match(/^#\s+(.+)/);
        if (h1) { closeLists(); out += `<h1>${inline(h1[1])}</h1>`; continue; }
        const bq = line.match(/^>\s?(.*)/);
        if (bq) { closeLists(); out += `<blockquote>${inline(bq[1])}</blockquote>`; continue; }
        const ul = line.match(/^\s*[-*]\s+(.+)/);
        if (ul) {
          if (inOl) { out += '</ol>'; inOl = false; }
          if (!inUl) { out += '<ul>'; inUl = true; }
          let item = ul[1].replace(/^\[x\]\s*/i, '☑ ').replace(/^\[\s\]\s*/, '☐ ');
          out += `<li>${inline(item)}</li>`;
          continue;
        }
        const ol = line.match(/^\s*\d+\.\s+(.+)/);
        if (ol) {
          if (inUl) { out += '</ul>'; inUl = false; }
          if (!inOl) { out += '<ol>'; inOl = true; }
          out += `<li>${inline(ol[1])}</li>`;
          continue;
        }
        closeLists();
        out += `<p>${inline(line)}</p>`;
      }
      closeLists();
      return out;
    }

    function setDocMode(mode) {
      state.doc_mode = mode;
      const isEdit = mode === 'edit';
      document.getElementById('modePreviewBtn').classList.toggle('active', !isEdit);
      document.getElementById('modeEditBtn').classList.toggle('active', isEdit);
      document.getElementById('mdPreview').style.display = isEdit ? 'none' : 'block';
      document.getElementById('docEditorWrap').classList.toggle('active', isEdit);
      document.getElementById('docSaveBtn').style.display = isEdit ? 'inline-flex' : 'none';
      document.getElementById('docEditSwitchBtn').textContent = isEdit ? '返回预览' : '编辑文档';
      if (!isEdit) {
        document.getElementById('mdPreview').innerHTML = renderMarkdown(document.getElementById('docEditor').value);
      } else {
        document.getElementById('docEditor').focus();
      }
    }
    function toggleDocMode() { setDocMode(state.doc_mode === 'edit' ? 'preview' : 'edit'); }

    function setTaskFilter(f) {
      state.task_filter = f;
      document.querySelectorAll('.f-pill').forEach(el => el.classList.toggle('active', el.dataset.filter === f));
      renderTasks();
    }

    function renderTasks() {
      const box = document.getElementById('tasksBox');
      let list = state.tasks || [];
      if (state.task_filter === 'open') list = list.filter(t => t.status !== 'done');
      if (state.task_filter === 'done') list = list.filter(t => t.status === 'done');
      if (!list.length) {
        box.innerHTML = `<div style="font-size:12px;color:var(--muted-2);padding:12px 4px;">暂无对应任务，点击右上角「+ 新建任务」开始。</div>`;
        return;
      }
      box.innerHTML = list.map(t => {
        const stMap = {
          todo: { txt: '待开始', cls: 'c-neutral' },
          in_progress: { txt: '施工中', cls: 'c-progress' },
          in_review: { txt: '待评审', cls: 'c-review' },
          done: { txt: '已完成', cls: 'c-done' },
        };
        const st = stMap[t.status] || { txt: t.status, cls: 'c-neutral' };
        const as = t.assignee ? agentStyle(t.assignee) : null;
        return `
          <div class="task-card st-${esc(t.status)}">
            <div class="task-top">
              <span class="task-title">#${t.id} ${esc(t.title)}</span>
              <span class="chip ${st.cls}">${esc(st.txt)}</span>
            </div>
            ${t.summary ? `<div class="task-summary">${esc(t.summary)}</div>` : ''}
            <div class="task-foot">
              <div class="task-badges">
                ${as ? `<span class="chip ${as.chip}">${esc(as.label)}</span>` : ''}
                <span>Review ${t.review_round}/2</span>
              </div>
              <div class="task-ops">
                ${t.status !== 'done' ? `<button class="btn-subtle btn-sm" style="color:var(--green-text);" onclick="markDone(${t.id})">完成</button>` : ''}
                <button class="btn-subtle btn-sm" style="color:var(--rose-text);" onclick="delTask(${t.id})">删除</button>
              </div>
            </div>
          </div>
        `;
      }).join('');
    }

    function renderAgents(agents) {
      const box = document.getElementById('agentsBox');
      const map = {};
      for (const a of (agents || [])) map[a.name.toLowerCase()] = a;
      document.getElementById('agentCount').textContent = `${(agents || []).length} 已活动`;

      const defaults = [
        { name: 'antigravity', role: '主力施工 · 改代码与验证', standby: false },
        { name: 'gemini', role: '架构规划 · 独立 Code Review', standby: false },
        { name: 'claude', role: '按需专家 · Orca 点名召唤', standby: true },
        { name: 'codex', role: '按需专家 · Orca 点名召唤', standby: true },
      ];
      const shown = new Set();
      const cards = [];

      for (const d of defaults) {
        shown.add(d.name);
        const live = map[d.name];
        const st = agentStyle(d.name);
        const isStandby = !live && d.standby;
        cards.push(`
          <div class="agent-card ${isStandby ? 'standby' : ''}">
            <div class="avatar ${st.av}">${st.letter}</div>
            <div class="agent-info">
              <div class="agent-name-row">
                <span class="agent-name">${esc(st.label)}</span>
                <span class="agent-time">${live ? esc((live.last_seen || '').slice(11, 16)) : (d.standby ? '按需待命' : '等待发言')}</span>
              </div>
              <div class="agent-role">${esc((live && live.role) || d.role)}</div>
            </div>
          </div>
        `);
      }

      for (const a of (agents || [])) {
        if (shown.has(a.name.toLowerCase())) continue;
        const st = agentStyle(a.name);
        cards.push(`
          <div class="agent-card">
            <div class="avatar ${st.av}">${st.letter}</div>
            <div class="agent-info">
              <div class="agent-name-row">
                <span class="agent-name">${esc(a.name)}</span>
                <span class="agent-time">${esc((a.last_seen || '').slice(11, 16))}</span>
              </div>
              <div class="agent-role">${esc(a.role || a.client || '已接入')}</div>
            </div>
          </div>
        `);
      }
      box.innerHTML = cards.join('');
    }

    function formatMsgContent(text) {
      return esc(text).replace(/@([a-zA-Z0-9_-]+)/g, '<span class="mention-pill">@$1</span>');
    }

    async function copyGeminiStarterPrompt() {
      const prompt = '请先调用 collab-hub MCP 的 hub_status 和 list_project_files 了解我当前项目结构，之后我们可以一起把开发方案写进 .collab/plan.md，再交给 @antigravity 施工。';
      await copyRaw(prompt, 'Gemini 开场引导语已复制，去 Gemini 粘贴发送即可！');
    }

    function quickFillPlanTemplate() {
      const tpl = `# 开发实施方案 (plan.md)\n\n## 1. 目标与范围\n- \n\n## 2. 涉及文件与改动设计\n- \n\n## 3. 边界条件与注意事项\n- \n\n## 4. 验收标准\n- [ ] \n`;
      loadDoc('plan.md').then(() => {
        document.getElementById('docEditor').value = tpl;
        setDocMode('edit');
        toast('已填充 plan.md 模板，编辑后点保存');
      });
    }

    async function openDevicesModal() {
      openModal('devicesModal');
      await loadDevices();
    }

    async function loadDevices() {
      const box = document.getElementById('devicesList');
      const res = await fetch('/api/devices');
      if (!res.ok) {
        box.innerHTML = '<div style="font-size:12.5px;color:var(--muted-2);padding:16px 0;">仅本机电脑可查看和管理设备。</div>';
        return;
      }
      const data = await res.json();
      const list = data.devices || [];
      if (!list.length) {
        box.innerHTML = '<div style="font-size:12.5px;color:var(--muted-2);text-align:center;padding:28px 12px;border:1px dashed var(--border-strong);border-radius:12px;">暂无远程设备登录记录。<br/>当手机或其他电脑用密码登录公网链接后，会实时显示在这里。</div>';
        return;
      }
      box.innerHTML = list.map(d => {
        const isActive = d.state === 'active';
        const stBadge = d.state === 'active'
          ? '<span class="chip c-done">有效 · 在线</span>'
          : (d.state === 'revoked' ? '<span class="chip c-neutral">已踢下线</span>' : '<span class="chip c-neutral">已过期</span>');
        const methodTxt = d.login_method === 'password' ? '密码登录' : '安全口令登录';
        const title = d.nickname ? `${esc(d.nickname)} (${esc(d.device_name)})` : esc(d.device_name);
        return `
          <div class="dev-card ${isActive ? '' : 'revoked'}">
            <div class="dev-top">
              <div class="dev-title">${title} ${stBadge}</div>
              <div class="dev-ops">
                <button class="btn-ghost btn-sm" onclick="renameDevice(${JSON.stringify(d.session_id)}, ${JSON.stringify(d.nickname || '')})">备注</button>
                ${isActive ? `<button class="btn-danger-soft btn-sm" onclick="revokeDevice(${JSON.stringify(d.session_id)})">踢下线</button>` : ''}
                <button class="btn-subtle btn-sm" onclick="deleteDevice(${JSON.stringify(d.session_id)})">删除</button>
              </div>
            </div>
            <div class="dev-meta">
              <span>IP: ${esc(d.ip || '未知')}</span>
              <span>方式: ${methodTxt}</span>
              <span>首次登录: ${esc(d.created_at)}</span>
              <span>最近活跃: ${esc(d.last_seen)}</span>
            </div>
            <div class="dev-ua" title="${esc(d.user_agent)}">${esc(d.user_agent)}</div>
          </div>
        `;
      }).join('');
    }

    let renameTargetSid = '';
    function renameDevice(sid, current) {
      renameTargetSid = sid;
      const inp = document.getElementById('renameDeviceInput');
      inp.value = current || '';
      openModal('renameModal');
      setTimeout(() => inp.focus(), 40);
    }

    async function submitRenameDevice() {
      if (!renameTargetSid) return;
      const nick = document.getElementById('renameDeviceInput').value.trim();
      await fetch(`/api/devices/${encodeURIComponent(renameTargetSid)}/rename`, {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ nickname: nick })
      });
      closeModal('renameModal');
      toast('设备备注已更新');
      await loadDevices();
    }

    async function revokeDevice(sid) {
      await fetch(`/api/devices/${encodeURIComponent(sid)}/revoke`, { method: 'POST' });
      toast('已将该设备踢下线，其 Cookie 立即失效');
      await loadDevices();
      await refreshAll();
    }

    async function revokeAllDevices() {
      const res = await fetch('/api/devices/revoke-all', { method: 'POST' });
      const data = await res.json();
      toast(`已踢下线 ${data.revoked_count || 0} 台设备`);
      await loadDevices();
      await refreshAll();
    }

    async function deleteDevice(sid) {
      await fetch(`/api/devices/${encodeURIComponent(sid)}`, { method: 'DELETE' });
      toast('设备记录已删除');
      await loadDevices();
      await refreshAll();
    }

    async function saveWebPassword() {
      const input = document.getElementById('customPwdInput');
      const res = await fetch('/api/web-password', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ password: input.value })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || '保存失败'); return; }
      input.value = '';
      toast(data.has_custom_web_password ? '自定义远程登录密码已保存' : '已清除自定义密码，恢复仅用安全口令');
      await refreshAll();
    }

    async function refreshAll() {
      const res = await fetch('/api/state');
      if (res.status === 401) { location.href = '/login'; return; }
      const data = await res.json();
      state.secret_token = data.secret_token;
      state.tunnel_url = data.tunnel_url || '';
      state.local_mcp_url = data.local_mcp_url;
      state.active_workspace = data.active_workspace;
      state.tasks = data.tasks || [];

      if (document.activeElement !== document.getElementById('wsInput')) {
        document.getElementById('wsInput').value = data.active_workspace;
      }

      document.getElementById('recentList').innerHTML = (data.recent_workspaces || []).map(w => `
        <div class="ws-opt ${w === data.active_workspace ? 'active' : ''}" onclick="quickSwitch(${JSON.stringify(w)})" title="${esc(w)}">
          ${esc(w)}
        </div>
      `).join('');

      const dot = document.getElementById('tunnelDot');
      const stTxt = document.getElementById('tunnelStatusText');
      const qBtn = document.getElementById('quickCopyBtn');
      const qLbl = document.getElementById('quickCopyLabel');

      document.getElementById('mLocalUrl').textContent = data.local_mcp_url;
      document.getElementById('mSecretToken').textContent = state.secret_visible ? state.secret_token : '••••••••••••••••••••••••';

      if (state.tunnel_url) {
        dot.classList.remove('warn');
        stTxt.textContent = '本机 + 公网 HTTPS 隧道在线';
        qBtn.classList.remove('warn');
        qLbl.textContent = '复制 Gemini 链接';
        document.getElementById('mGeminiSecret').textContent = `${state.tunnel_url}/s/${state.secret_token}/mcp`;
        document.getElementById('mGeminiOauth').textContent = `${state.tunnel_url}/mcp`;
        document.getElementById('mRemoteWebUrl').textContent = `${state.tunnel_url}/`;
      } else {
        dot.classList.add('warn');
        stTxt.textContent = '仅本地在线（隧道未启动）';
        qBtn.classList.add('warn');
        qLbl.textContent = '查看接入配置';
        document.getElementById('mGeminiSecret').textContent = '未检测到隧道（双击「启动协作台.bat」自动开启）';
        document.getElementById('mGeminiOauth').textContent = '未检测到隧道';
        document.getElementById('mRemoteWebUrl').textContent = '未检测到隧道';
      }
      document.getElementById('customPwdStatus').textContent = data.has_custom_web_password
        ? '当前状态：已启用自定义远程密码（同时也兼容安全口令登录）'
        : '当前状态：未设自定义密码（直接使用安全口令即可在手机登录）';
      const isLocal = !!data.is_local;
      state.auto_wake_antigravity = !!data.auto_wake_antigravity;
      state.agy_wake = data.agy_wake || {};
      const wakeBtn = document.getElementById('autoWakeBtn');
      const wakeLbl = document.getElementById('autoWakeLabel');
      const wakeBanner = document.getElementById('wakeBanner');
      const wakeBannerText = document.getElementById('wakeBannerText');
      if (isLocal) {
        wakeBtn.classList.add('visible');
        wakeBtn.classList.toggle('on', state.auto_wake_antigravity);
        wakeBtn.classList.toggle('busy', !!state.agy_wake.running);
        if (!state.agy_wake.available) {
          wakeLbl.textContent = '未检测到 agy CLI';
          wakeBtn.disabled = true;
        } else if (state.agy_wake.running) {
          wakeLbl.textContent = `正在回复 #${state.agy_wake.active_message_id}...`;
          wakeBtn.disabled = false;
        } else {
          wakeLbl.textContent = state.auto_wake_antigravity ? '自动唤醒 @antigravity：开' : '自动唤醒 @antigravity：关';
          wakeBtn.disabled = false;
        }
      } else {
        wakeBtn.classList.remove('visible');
      }
      if (state.agy_wake.running) {
        wakeBanner.classList.add('show');
        wakeBannerText.textContent = `Antigravity (agy) 正在后台沙箱处理消息 #${state.agy_wake.active_message_id}，完成后会自动发回大厅...`;
      } else {
        wakeBanner.classList.remove('show');
      }
      document.getElementById('devicesBtn').style.display = isLocal ? 'inline-flex' : 'none';
      document.getElementById('devicesBadge').textContent = `${data.active_devices_count || 0}`;
      document.getElementById('customPwdField').style.display = isLocal ? 'block' : 'none';
      document.getElementById('logoutBtn').style.display = isLocal ? 'none' : 'inline-block';
      if (!isLocal) {
        document.getElementById('mSecretToken').textContent = '仅在本机电脑端显示';
      }

      renderAgents(data.agents);
      renderTasks();

      const msgs = data.messages || [];
      state.messages = msgs;
      document.getElementById('msgCount').textContent = `${msgs.length} 条`;
      const mBox = document.getElementById('messagesBox');
      const atBottom = mBox.scrollHeight - mBox.scrollTop - mBox.clientHeight < 80;
      const latestId = msgs.length ? msgs[msgs.length - 1].id : 0;

      if (!msgs.length) {
        mBox.innerHTML = `
          <div class="empty-hero">
            <div style="width:44px;height:44px;margin:0 auto;border-radius:13px;background:var(--primary-soft);display:grid;place-items:center;color:var(--primary);">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
            </div>
            <h3>多 Agent 协作大厅已就绪</h3>
            <p>推荐分工：<strong>Gemini</strong> 看代码出方案与审稿，<strong>Antigravity</strong> 改代码跑测试；需要时随时点名 <strong>Claude / Codex</strong> 支援。</p>
            <div class="quick-grid">
              <div class="quick-card" onclick="copyGeminiPrimary()">
                <strong>1. 复制 Gemini 接入链接</strong>
                <span>一键复制 https:// 密钥地址，贴到 Gemini 自定义 MCP 框</span>
              </div>
              <div class="quick-card" onclick="copyGeminiStarterPrompt()">
                <strong>2. 复制 Gemini 开场指令</strong>
                <span>让 Gemini 自动连上本项目、查看目录并准备写方案</span>
              </div>
              <div class="quick-card" onclick="quickFillPlanTemplate()">
                <strong>3. 初始化 plan.md 模板</strong>
                <span>在右侧共享白板一键生成标准方案模板</span>
              </div>
              <div class="quick-card" onclick="openModal('taskModal')">
                <strong>4. 创建第一张任务卡</strong>
                <span>把当前需求挂上任务板，追踪 Review 轮次</span>
              </div>
            </div>
          </div>
        `;
      } else {
        mBox.innerHTML = msgs.map(m => {
          const st = agentStyle(m.sender);
          const lowerText = String(m.content || '').toLowerCase();
          const mMentions = (m.mentions || []).map(x => String(x || '').toLowerCase());
          const hasGemini = mMentions.includes('gemini') || lowerText.includes('@gemini');
          const hasAgy = mMentions.includes('antigravity') || mMentions.includes('agr') || lowerText.includes('@antigravity') || lowerText.includes('@agr');
          const rowCls = m.sender === 'user' ? 'is-user' : (m.sender === 'system' ? 'is-system' : '');
          const actBtns = [];
          if (m.sender === 'user' && hasGemini) {
            actBtns.push(`<button class="msg-act-btn gem" onclick="copyTriggerForMsg(${m.id}, 'gemini')">复制给 Gemini 触发</button>`);
          }
          if (m.sender === 'user' && hasAgy) {
            actBtns.push(`<button class="msg-act-btn" onclick="copyTriggerForMsg(${m.id}, 'antigravity')">复制给 Antigravity 触发</button>`);
          }
          return `
            <div class="msg-row ${rowCls}">
              <div class="avatar ${st.av}">${st.letter}</div>
              <div class="msg-main">
                <div class="msg-meta">
                  <span class="msg-sender">${esc(st.label)}</span>
                  <span class="msg-time">#${m.id} · ${esc(m.created_at)}</span>
                </div>
                <div class="msg-bubble">${formatMsgContent(m.content)}${
                  m.doc_ref ? `<div><div class="doc-attach" onclick="openDocByRef(${JSON.stringify(m.doc_ref)})">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    查看关联文档：${esc(m.doc_ref)}
                  </div></div>` : ''
                }${actBtns.length ? `<div class="msg-actions">${actBtns.join('')}</div>` : ''}</div>
              </div>
            </div>
          `;
        }).join('');
      }
      if (atBottom || latestId !== state.lastMsgId) {
        mBox.scrollTop = mBox.scrollHeight;
        state.lastMsgId = latestId;
      }

      state.docs = data.docs || [];
      const presets = ['plan.md', 'handoff.md', 'review.md'];
      const allNames = Array.from(new Set([...presets, ...state.docs.map(d => d.name)]));
      document.getElementById('docTabs').innerHTML = allNames.map(name => {
        const exists = state.docs.some(d => d.name === name);
        const cls = state.active_doc === name ? 'doc-tab active' : 'doc-tab';
        return `<button class="${cls}" onclick="loadDoc(${JSON.stringify(name)})"><span class="dot ${exists ? '' : 'empty'}"></span>${esc(name)}</button>`;
      }).join('');

      const sel = document.getElementById('docRefSelect');
      const curSel = sel.value;
      sel.innerHTML = `<option value="">不附带文档</option>` + allNames.map(n => `<option value=".collab/${esc(n)}">.collab/${esc(n)}</option>`).join('');
      sel.value = curSel;

      if (!state.active_doc && allNames.length) {
        await loadDoc(allNames[0]);
      } else if (state.active_doc && state.doc_mode === 'preview' && !state.doc_dirty) {
        await loadDoc(state.active_doc, true);
      }
    }

    async function switchWorkspace(pathOverride) {
      const p = pathOverride || document.getElementById('wsInput').value.trim();
      if (!p) return;
      document.getElementById('wsDropdown').classList.remove('open');
      const res = await fetch('/api/workspace', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ path: p })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || '切换失败'); return; }
      toast('已切换活跃项目目录');
      state.active_doc = '';
      state.doc_dirty = false;
      await refreshAll();
    }

    async function quickSwitch(p) {
      document.getElementById('wsInput').value = p;
      await switchWorkspace(p);
    }

    function insertMention(tag) {
      const ta = document.getElementById('msgInput');
      if (!ta.value.includes(tag)) ta.value = tag + ' ' + ta.value;
      ta.focus();
    }

    async function toggleAutoWake() {
      const next = !state.auto_wake_antigravity;
      const res = await fetch('/api/auto-wake', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ enabled: next })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || data.detail || '设置失败'); return; }
      toast(data.auto_wake_antigravity
        ? '已开启 @antigravity 自动唤醒（仅在你主动 @ 时触发本机 agy）'
        : '已关闭 @antigravity 自动唤醒');
      await refreshAll();
    }

    async function copyTriggerForMsg(msgId, target) {
      const m = (state.messages || []).find(x => x.id === msgId);
      const sinceId = Math.max(0, msgId - 1);
      if (target === 'gemini') {
        const prompt = `请调用已连接的 collab-hub MCP：若未登记身份请先执行 register_agent(name="gemini", role="架构规划与评审", client="Gemini")；然后调用 read_messages(since_id=${sinceId}) 查看大厅消息 #${msgId}（${m ? m.content.slice(0, 80) : ''}），把详细内容写入 .collab/ 文档并用 post_message(sender="gemini", mentions=["user","antigravity"]) 回复大厅。`;
        await copyRaw(prompt, `已复制 #${msgId} 的触发指令，粘贴到 Gemini 对话框发送即可！`);
      } else {
        const prompt = `请调用已连接的 collab-hub MCP，执行 read_messages(since_id=${sinceId}) 查看大厅消息 #${msgId}，处理完成后用 post_message(sender="antigravity", mentions=["user"]) 回复大厅。`;
        await copyRaw(prompt, `已复制 #${msgId} 的触发指令，粘贴到 Antigravity 窗口发送即可！`);
      }
    }

    async function sendUserMsg() {
      const ta = document.getElementById('msgInput');
      const content = ta.value.trim();
      if (!content) return;
      const mentions = Array.from(content.matchAll(/@([a-zA-Z0-9_-]+)/g)).map(m => m[1]);
      const doc_ref = document.getElementById('docRefSelect').value;
      const res = await fetch('/api/messages', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ sender: 'user', content, mentions, doc_ref })
      });
      const data = await res.json();
      ta.value = '';
      document.getElementById('docRefSelect').value = '';
      const lowerM = mentions.map(x => x.toLowerCase());
      const hasGem = lowerM.includes('gemini');
      const hasAgy = lowerM.includes('antigravity') || lowerM.includes('agr');
      const wake = data.auto_wake || {};
      if (wake.started && hasGem) {
        toast('已自动唤醒 @antigravity！@gemini 需点消息上的「复制给 Gemini 触发」');
      } else if (wake.started) {
        toast('已自动唤醒 @antigravity (agy) 执行并回复，请稍候...');
      } else if (wake.reason === 'busy') {
        toast('@antigravity 正在处理上一条消息，请稍候或复制提示到桌面端');
      } else if (hasGem) {
        toast('消息已入大厅！点消息上的「复制给 Gemini 触发」粘贴到 Gemini');
      } else if (hasAgy) {
        toast('消息已入大厅！可点「自动唤醒」或消息上的「复制给 Antigravity 触发」');
      }
      await refreshAll();
    }

    async function confirmClearRoom() {
      await fetch('/api/messages', { method: 'DELETE' });
      closeModal('clearModal');
      toast('大厅记录已清空');
      await refreshAll();
    }

    async function submitNewTask() {
      const title = document.getElementById('newTaskTitle').value.trim();
      if (!title) { toast('请输入任务标题'); return; }
      const assignee = document.getElementById('newTaskAssignee').value;
      const summary = document.getElementById('newTaskSummary').value.trim();
      await fetch('/api/tasks', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ title, assignee, summary, owner: 'user' })
      });
      document.getElementById('newTaskTitle').value = '';
      document.getElementById('newTaskSummary').value = '';
      closeModal('taskModal');
      toast('任务已创建');
      await refreshAll();
    }

    async function markDone(id) {
      await fetch(`/api/tasks/${id}`, {
        method: 'PATCH', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ status: 'done' })
      });
      toast(`任务 #${id} 已标记完成`);
      await refreshAll();
    }

    async function delTask(id) {
      await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
      toast(`任务 #${id} 已删除`);
      await refreshAll();
    }

    async function loadDoc(name, silent = false) {
      state.active_doc = name;
      const res = await fetch(`/api/doc?name=${encodeURIComponent(name)}`);
      const data = await res.json();
      const content = data.content || '';
      if (!silent || !state.doc_dirty) {
        document.getElementById('docEditor').value = content;
        document.getElementById('mdPreview').innerHTML = renderMarkdown(content);
      }
      document.getElementById('docStatus').textContent = data.exists ? `.collab/${name}` : `.collab/${name}（尚未创建）`;
      document.querySelectorAll('.doc-tab').forEach(el => {
        el.classList.toggle('active', el.textContent.trim() === name);
      });
    }

    async function openDocByRef(ref) {
      const fname = ref.replace(/\\/g, '/').split('/').pop();
      if (fname) {
        await loadDoc(fname);
        setDocMode('preview');
      }
    }

    async function submitNewDoc() {
      let name = document.getElementById('newDocName').value.trim();
      if (!name) { toast('请输入文档名'); return; }
      if (!name.endsWith('.md') && !name.endsWith('.txt')) name += '.md';
      document.getElementById('newDocName').value = '';
      closeModal('docModal');
      await loadDoc(name);
      setDocMode('edit');
    }

    async function saveCurrentDoc() {
      if (!state.active_doc) return;
      const content = document.getElementById('docEditor').value;
      const res = await fetch('/api/doc', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name: state.active_doc, content })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || '保存失败'); return; }
      state.doc_dirty = false;
      document.getElementById('mdPreview').innerHTML = renderMarkdown(content);
      toast(`已保存 .collab/${data.name}`);
      await refreshAll();
    }

    document.getElementById('docEditor').addEventListener('input', () => { state.doc_dirty = true; });
    document.getElementById('docEditor').addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        saveCurrentDoc();
      }
    });
    document.getElementById('msgInput').addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') sendUserMsg();
    });
    document.getElementById('wsInput').addEventListener('keydown', e => {
      if (e.key === 'Enter') switchWorkspace();
    });

    refreshAll();
    setInterval(refreshAll, 4000);
  </script>
</body>
</html>
"""

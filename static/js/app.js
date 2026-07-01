/* ============================================================
   Barcode Cloud API — global UI helpers (theme, sidebar, toasts)
   ============================================================ */
(function (global) {
  "use strict";

  // ---- Theme ----
  const THEME_KEY = "bc-theme";
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    localStorage.setItem(THEME_KEY, t);
    const ico = document.querySelector("#themeToggle .bi");
    if (ico) ico.className = "bi " + (t === "dark" ? "bi-sun-fill" : "bi-moon-stars-fill");
  }
  function initTheme() {
    const saved = localStorage.getItem(THEME_KEY)
      || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    applyTheme(saved);
    const btn = document.getElementById("themeToggle");
    if (btn) btn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme");
      applyTheme(cur === "dark" ? "light" : "dark");
    });
  }

  // ---- Sidebar (mobile) ----
  function initSidebar() {
    const sb = document.getElementById("sidebar");
    const bd = document.getElementById("sbBackdrop");
    const tg = document.getElementById("sidebarToggle");
    if (tg) tg.addEventListener("click", () => { sb.classList.toggle("open"); bd.classList.toggle("show"); });
    if (bd) bd.addEventListener("click", () => { sb.classList.remove("open"); bd.classList.remove("show"); });
  }

  // ---- Toasts ----
  function toast(msg, type = "info", ms = 3500) {
    let host = document.querySelector(".bc-toasts");
    if (!host) { host = document.createElement("div"); host.className = "bc-toasts"; document.body.appendChild(host); }
    const el = document.createElement("div");
    el.className = "bc-toast " + type;
    el.innerHTML = `<div class="d-flex align-items-start gap-2">
      <i class="bi ${type === "success" ? "bi-check-circle-fill text-success" : type === "error" ? "bi-x-circle-fill text-danger" : "bi-info-circle-fill text-primary"}"></i>
      <div class="small">${msg}</div></div>`;
    host.appendChild(el);
    setTimeout(() => el.remove(), ms);
  }

  // ---- Loading overlay ----
  function loading(on) {
    let ov = document.querySelector(".overlay-loading");
    if (!ov) {
      ov = document.createElement("div");
      ov.className = "overlay-loading";
      ov.innerHTML = '<div class="card-glass d-flex align-items-center gap-3"><span class="spinner"></span><span>Working…</span></div>';
      document.body.appendChild(ov);
    }
    ov.classList.toggle("show", !!on);
  }

  // ---- Utils ----
  function copy(text, okMsg = "Copied to clipboard") {
    navigator.clipboard.writeText(text).then(() => toast(okMsg, "success"))
      .catch(() => toast("Copy failed", "error"));
  }
  function fmtNum(n) { return (n ?? 0).toLocaleString(); }
  function fmtDate(s) { if (!s) return "—"; const d = new Date(s); return d.toLocaleString(); }
  function timeAgo(s) {
    const d = new Date(s), diff = (Date.now() - d.getTime()) / 1000;
    if (diff < 60) return Math.floor(diff) + "s ago";
    if (diff < 3600) return Math.floor(diff / 60) + "m ago";
    if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
    return Math.floor(diff / 86400) + "d ago";
  }
  function escapeHtml(s) {
    return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function statusClass(code) { return code < 400 ? "h-ok" : code < 500 ? "h-warn" : "h-bad"; }

  function roleBadge(role) {
    const cls = { admin: "badge-role-admin", developer: "badge-role-developer", viewer: "badge-role-viewer" }[role] || "badge-role-viewer";
    return `<span class="badge ${cls}">${escapeHtml(role)}</span>`;
  }

  // ---- Growth delta badge ----
  function delta(pct) {
    const n = Number(pct) || 0;
    const dir = n > 0 ? "up" : n < 0 ? "down" : "flat";
    const icon = n > 0 ? "arrow-up-right" : n < 0 ? "arrow-down-right" : "dash";
    return `<span class="delta ${dir}"><i class="bi bi-${icon}"></i>${Math.abs(n)}%</span>`;
  }

  // ---- Tiny inline sparkline (no chart lib) ----
  function sparkline(canvas, data, color) {
    if (!canvas || !data || !data.length) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width = canvas.clientWidth || 72, h = canvas.height = 26;
    const max = Math.max(...data, 1), min = Math.min(...data, 0);
    const span = max - min || 1;
    ctx.clearRect(0, 0, w, h);
    ctx.beginPath();
    data.forEach((v, i) => {
      const x = (i / (data.length - 1 || 1)) * (w - 2) + 1;
      const y = h - 2 - ((v - min) / span) * (h - 4);
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    });
    ctx.strokeStyle = color || getComputedStyle(document.documentElement).getPropertyValue("--bc-primary").trim() || "#2563eb";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }

  // ---- Auto-refresh that pauses when the tab is hidden ----
  function every(ms, fn) {
    let id = null;
    const tick = () => { if (!document.hidden) fn(); };
    const start = () => { if (!id) id = setInterval(tick, ms); };
    const stop = () => { clearInterval(id); id = null; };
    document.addEventListener("visibilitychange", () => (document.hidden ? stop() : start()));
    start();
    return stop;
  }

  // ---- Command palette (Ctrl/⌘+K) ----
  function initPalette() {
    // Build actions from the server-rendered sidebar (respects role visibility).
    const navActions = Array.from(document.querySelectorAll(".bc-nav a")).map(a => ({
      label: a.textContent.trim(),
      icon: (a.querySelector(".bi") || {}).className || "bi bi-arrow-right",
      hint: "Page",
      run: () => (window.location.href = a.getAttribute("href")),
    }));
    const extra = [
      { label: "Toggle theme", icon: "bi bi-circle-half", hint: "Action",
        run: () => document.getElementById("themeToggle")?.click() },
      { label: "Open Swagger docs", icon: "bi bi-file-earmark-code", hint: "External",
        run: () => window.open("/api/docs/", "_blank") },
      { label: "Export analytics CSV", icon: "bi bi-download", hint: "Action",
        run: () => (window.location.href = "/api/analytics/export") },
      { label: "Sign out", icon: "bi bi-box-arrow-right", hint: "Action",
        run: () => (window.location.href = "/logout/") },
    ];
    const actions = navActions.concat(extra);

    const bd = document.createElement("div");
    bd.className = "cmdk-backdrop";
    bd.innerHTML = `<div class="cmdk" role="dialog" aria-modal="true">
      <div class="cmdk-input"><i class="bi bi-search"></i>
        <input type="text" placeholder="Search pages & actions…" aria-label="Command search">
        <span class="kbd">esc</span></div>
      <div class="cmdk-list"></div></div>`;
    document.body.appendChild(bd);
    const input = bd.querySelector("input");
    const list = bd.querySelector(".cmdk-list");
    let filtered = actions, cursor = 0;

    function render() {
      if (!filtered.length) { list.innerHTML = `<div class="cmdk-empty">No matches</div>`; return; }
      list.innerHTML = filtered.map((a, i) => `<div class="cmdk-item ${i === cursor ? "active" : ""}" data-i="${i}">
        <i class="${a.icon}"></i><span>${escapeHtml(a.label)}</span><small>${a.hint}</small></div>`).join("");
      list.querySelectorAll(".cmdk-item").forEach(el => {
        el.addEventListener("click", () => choose(Number(el.dataset.i)));
      });
    }
    function filter(q) {
      q = q.trim().toLowerCase();
      filtered = q ? actions.filter(a => a.label.toLowerCase().includes(q)) : actions;
      cursor = 0; render();
    }
    function open() { bd.classList.add("show"); input.value = ""; filter(""); input.focus(); }
    function close() { bd.classList.remove("show"); }
    function choose(i) { const a = filtered[i]; if (a) { close(); a.run(); } }

    input.addEventListener("input", e => filter(e.target.value));
    input.addEventListener("keydown", e => {
      if (e.key === "ArrowDown") { cursor = Math.min(cursor + 1, filtered.length - 1); render(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { cursor = Math.max(cursor - 1, 0); render(); e.preventDefault(); }
      else if (e.key === "Enter") { choose(cursor); e.preventDefault(); }
      else if (e.key === "Escape") { close(); }
    });
    bd.addEventListener("click", e => { if (e.target === bd) close(); });
    document.addEventListener("keydown", e => {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName);
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); open(); }
      else if (e.key === "/" && !typing && !bd.classList.contains("show")) { e.preventDefault(); open(); }
    });
    document.querySelectorAll("[data-cmdk-open]").forEach(el => el.addEventListener("click", open));
    global.UI.openPalette = open;
  }

  global.UI = { toast, loading, copy, fmtNum, fmtDate, timeAgo, escapeHtml, statusClass, roleBadge, delta, sparkline, every };

  document.addEventListener("DOMContentLoaded", () => { initTheme(); initSidebar(); initPalette(); });
})(window);

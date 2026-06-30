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

  global.UI = { toast, loading, copy, fmtNum, fmtDate, timeAgo, escapeHtml, statusClass, roleBadge };

  document.addEventListener("DOMContentLoaded", () => { initTheme(); initSidebar(); });
})(window);

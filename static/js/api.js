/* ============================================================
   Barcode Cloud API — front-end API client
   Uses a session-issued JWT so dashboard pages call the JSON API
   exactly like external clients (single source of truth).
   ============================================================ */
(function (global) {
  "use strict";

  const state = { access: null, refresh: null };

  async function bootstrapToken() {
    if (state.access) return state.access;
    const res = await fetch("/session-token/", { credentials: "same-origin" });
    if (!res.ok) throw new Error("Not authenticated");
    const data = await res.json();
    state.access = data.access;
    state.refresh = data.refresh;
    return state.access;
  }

  async function request(method, path, body, opts = {}) {
    await bootstrapToken();
    const headers = { Authorization: "Bearer " + state.access };
    let payload;
    if (body !== undefined && body !== null) {
      headers["Content-Type"] = "application/json";
      payload = JSON.stringify(body);
    }
    let res = await fetch(path, { method, headers, body: payload, credentials: "same-origin" });

    // Token expired -> refresh once.
    if (res.status === 401 && state.refresh) {
      const r = await fetch("/api/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh: state.refresh }),
      });
      if (r.ok) {
        state.access = (await r.json()).access;
        headers.Authorization = "Bearer " + state.access;
        res = await fetch(path, { method, headers, body: payload, credentials: "same-origin" });
      }
    }

    const ct = res.headers.get("Content-Type") || "";
    if (opts.raw) return res;
    const data = ct.includes("application/json") ? await res.json() : await res.text();
    if (!res.ok) {
      const detail = (data && data.error && data.error.detail) || data.detail || ("HTTP " + res.status);
      const err = new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  const API = {
    token: bootstrapToken,
    get: (p) => request("GET", p),
    post: (p, b) => request("POST", p, b),
    patch: (p, b) => request("PATCH", p, b),
    put: (p, b) => request("PUT", p, b),
    del: (p) => request("DELETE", p),
    raw: (p) => request("GET", p, null, { raw: true }),
  };

  global.API = API;
})(window);

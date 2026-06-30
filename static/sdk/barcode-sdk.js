/* ============================================================
   Barcode Cloud API — Official JavaScript SDK  (v1.0.0)
   ------------------------------------------------------------
   Usage:
     Barcode.configure({ baseUrl: "https://api.yourdomain.com", apiKey: "bca_xxx" });
     Barcode.render({ element: "#barcode", value: "0102202600001", type: "Code128" });

   The SDK calls YOUR API only — it never talks to the provider directly.
   ============================================================ */
(function (global) {
  "use strict";

  const config = { baseUrl: "", apiKey: "", token: "" };

  function configure(opts) { Object.assign(config, opts || {}); return Barcode; }

  function buildHeaders() {
    const h = {};
    if (config.apiKey) h["X-API-Key"] = config.apiKey;
    if (config.token) h["Authorization"] = "Bearer " + config.token;
    return h;
  }

  function endpoint() {
    return (config.baseUrl || "").replace(/\/+$/, "") + "/api/barcode";
  }

  /** Call the API and resolve with the JSON envelope { success, image, ... }. */
  async function generate(params) {
    const body = {
      code: params.value,
      type: params.type || "Code128",
      scale: params.scale, rotation: params.rotation,
      fg_color: params.fgColor, bg_color: params.bgColor,
      show_text: params.showText, image_type: params.imageType,
    };
    Object.keys(body).forEach(k => body[k] === undefined && delete body[k]);

    const res = await fetch(endpoint(), {
      method: "POST",
      headers: Object.assign({ "Content-Type": "application/json" }, buildHeaders()),
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok || !data.success) {
      const msg = (data && data.error && data.error.detail) || "Barcode generation failed";
      throw new Error(msg);
    }
    return data;
  }

  /** Generate and inject an <img> into the target element. */
  async function render(params) {
    const target = typeof params.element === "string"
      ? document.querySelector(params.element) : params.element;
    if (!target) throw new Error("Barcode.render: target element not found: " + params.element);

    target.innerHTML = '<span style="font:13px sans-serif;color:#888">Generating…</span>';
    try {
      const data = await generate(params);
      const img = new Image();
      img.alt = params.value;
      img.src = data.image;
      img.style.maxWidth = "100%";
      if (params.width) img.style.width = params.width + "px";
      img.onload = () => { target.innerHTML = ""; target.appendChild(img); if (params.onLoad) params.onLoad(data); };
      img.onerror = () => { target.innerHTML = '<span style="color:#dc2626">Failed to load barcode image</span>'; };
      return data;
    } catch (e) {
      target.innerHTML = '<span style="color:#dc2626">' + e.message + "</span>";
      if (params.onError) params.onError(e);
      throw e;
    }
  }

  /** Auto-render any element with data-barcode attributes on DOM ready. */
  function auto() {
    document.querySelectorAll("[data-barcode]").forEach(el => {
      render({
        element: el,
        value: el.getAttribute("data-barcode"),
        type: el.getAttribute("data-type") || "Code128",
        scale: parseInt(el.getAttribute("data-scale") || "2", 10),
      }).catch(() => {});
    });
  }

  const Barcode = { configure, generate, render, auto, version: "1.0.0" };
  global.Barcode = Barcode;

  if (document.readyState !== "loading") setTimeout(auto, 0);
  else document.addEventListener("DOMContentLoaded", auto);
})(window);

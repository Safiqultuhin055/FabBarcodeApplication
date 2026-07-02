/* ============================================================
   Barcode Cloud — QR SDK
   Drop-in: renders a QR from our own /api/qr/image endpoint.

     <script src="https://YOURHOST/static/sdk/qr-sdk.js"></script>
     <div id="qr"></div>
     <script>
       QR.configure({ baseUrl: "https://YOURHOST" });
       QR.render({ element: "#qr", type: "url", fields: { url: "https://dbl-digital.com" },
                   style: { gradient: "radial", module_style: "rounded" } });
     </script>

   The image endpoint is public, so no API key is needed to render.
   ============================================================ */
(function (global) {
  "use strict";

  var cfg = { baseUrl: (global.location ? global.location.origin : ""), apiKey: null };

  function configure(opts) { Object.assign(cfg, opts || {}); return QR; }

  function url(opts) {
    opts = opts || {};
    var params = Object.assign({ type: opts.type || "url" }, opts.fields || {}, opts.style || {});
    var qs = Object.keys(params)
      .filter(function (k) { return params[k] !== undefined && params[k] !== null && params[k] !== ""; })
      .map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(params[k]); })
      .join("&");
    return cfg.baseUrl.replace(/\/$/, "") + "/api/qr/image?" + qs;
  }

  function render(opts) {
    opts = opts || {};
    var el = typeof opts.element === "string"
      ? document.querySelector(opts.element) : opts.element;
    if (!el) throw new Error("QR.render: target element not found");
    var img = new Image();
    img.src = url(opts);
    img.alt = "QR code";
    img.style.maxWidth = "100%";
    el.innerHTML = "";
    el.appendChild(img);
    return img;
  }

  var QR = { configure: configure, render: render, url: url };
  global.QR = QR;
})(window);

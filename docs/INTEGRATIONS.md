# Client Integration Samples

Every sample calls **your** Barcode Cloud API (never TEC-IT directly). Replace
`https://your-host` and `YOUR_API_KEY`. The endpoint returns JSON whose `image`
field is the ready-to-display barcode URL.

> Tip: the dashboard **API Playground** generates these snippets live for any
> symbology and value.

---

## 1. Static HTML / JavaScript (SDK)
```html
<script src="https://your-host/static/sdk/barcode-sdk.js"></script>
<div id="barcode"></div>
<script>
  Barcode.configure({ baseUrl: "https://your-host", apiKey: "YOUR_API_KEY" });
  Barcode.render({ element: "#barcode", value: "0102202600001", type: "Code128" });
</script>
```
Or declaratively (auto-render):
```html
<span data-barcode="0102202600001" data-type="Code128"></span>
```

## 2. Plain fetch (JavaScript)
```js
fetch("https://your-host/api/barcode?code=0102202600001&type=Code128", {
  headers: { "X-API-Key": "YOUR_API_KEY" }
})
  .then(r => r.json())
  .then(d => { document.getElementById("barcode").src = d.image; });
```

## 3. React
```jsx
import { useEffect, useState } from "react";

export default function Barcode({ value, type = "Code128" }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    fetch(`https://your-host/api/barcode?code=${encodeURIComponent(value)}&type=${type}`,
      { headers: { "X-API-Key": "YOUR_API_KEY" } })
      .then(r => r.json()).then(d => setSrc(d.image));
  }, [value, type]);
  return src ? <img src={src} alt={value} /> : <span>Loading…</span>;
}
```

## 4. Angular (service + component)
```ts
// barcode.service.ts
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class BarcodeService {
  constructor(private http: HttpClient) {}
  generate(code: string, type = 'Code128') {
    return this.http.get<any>('https://your-host/api/barcode',
      { params: { code, type },
        headers: new HttpHeaders({ 'X-API-Key': 'YOUR_API_KEY' }) });
  }
}
```
```html
<img *ngIf="img" [src]="img" alt="barcode" />
```

## 5. Vue 3
```vue
<script setup>
import { ref, onMounted } from "vue";
const img = ref("");
onMounted(async () => {
  const r = await fetch("https://your-host/api/barcode?code=0102202600001&type=Code128",
    { headers: { "X-API-Key": "YOUR_API_KEY" } });
  img.value = (await r.json()).image;
});
</script>
<template><img v-if="img" :src="img" alt="barcode" /></template>
```

## 6. PHP
```php
<?php
$ch = curl_init("https://your-host/api/barcode?code=0102202600001&type=Code128");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, ["X-API-Key: YOUR_API_KEY"]);
$data = json_decode(curl_exec($ch), true);
curl_close($ch);
echo '<img src="' . htmlspecialchars($data["image"]) . '" alt="barcode">';
```

## 7. Laravel (controller)
```php
use Illuminate\Support\Facades\Http;

public function barcode()
{
    $res = Http::withHeaders(['X-API-Key' => env('BARCODE_API_KEY')])
        ->get('https://your-host/api/barcode', ['code' => '0102202600001', 'type' => 'Code128']);
    return view('barcode', ['image' => $res->json('image')]);
}
```
```blade
<img src="{{ $image }}" alt="barcode">
```

## 8. ASP.NET MVC / Core (C#)
```csharp
public async Task<IActionResult> Barcode()
{
    using var http = new HttpClient();
    http.DefaultRequestHeaders.Add("X-API-Key", "YOUR_API_KEY");
    var json = await http.GetStringAsync(
        "https://your-host/api/barcode?code=0102202600001&type=Code128");
    var doc = System.Text.Json.JsonDocument.Parse(json);
    ViewBag.Image = doc.RootElement.GetProperty("image").GetString();
    return View();
}
```
```cshtml
<img src="@ViewBag.Image" alt="barcode" />
```

## 9. Oracle APEX (PL/SQL)
```sql
DECLARE
  l_response CLOB;
  l_image    VARCHAR2(4000);
BEGIN
  apex_web_service.g_request_headers.DELETE;
  apex_web_service.g_request_headers(1).name  := 'X-API-Key';
  apex_web_service.g_request_headers(1).value := 'YOUR_API_KEY';

  l_response := apex_web_service.make_rest_request(
    p_url         => 'https://your-host/api/barcode?code=0102202600001&type=Code128',
    p_http_method => 'GET');

  l_image := json_value(l_response, '$.image');
  sys.htp.p('<img src="' || l_image || '" alt="barcode">');
END;
```
In a Classic Report, return the `image` URL and use a column **Display As → Image**.

## 10. WordPress (shortcode plugin)
```php
<?php
/* Plugin Name: Barcode Cloud */
add_shortcode('barcode', function ($atts) {
    $a = shortcode_atts(['code' => '', 'type' => 'Code128'], $atts);
    $url = add_query_arg(
        ['code' => $a['code'], 'type' => $a['type']],
        'https://your-host/api/barcode');
    $res = wp_remote_get($url, ['headers' => ['X-API-Key' => 'YOUR_API_KEY']]);
    if (is_wp_error($res)) return 'Barcode error';
    $img = json_decode(wp_remote_retrieve_body($res), true)['image'] ?? '';
    return '<img src="' . esc_url($img) . '" alt="barcode">';
});
// Usage in a post:  [barcode code="0102202600001" type="Code128"]
```

## 11. Mobile (any platform)
Issue the same `GET /api/barcode` request with the `X-API-Key` header and load the
returned `image` URL into your native image view (`UIImageView`, `ImageView`,
`Image`, etc.).

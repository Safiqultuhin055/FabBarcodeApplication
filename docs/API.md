# Barcode Cloud API — Reference

Base URL (dev): `http://127.0.0.1:8000`
Interactive docs: `/api/docs/` (Swagger) · `/api/redoc/` (ReDoc) · `/api/schema/` (OpenAPI)

## Authentication

Two schemes are accepted on protected endpoints:

### 1. JWT (Bearer)
```http
POST /api/auth/login
Content-Type: application/json

{ "username": "admin", "password": "Admin@12345" }
```
Response:
```json
{ "success": true, "access": "<jwt>", "refresh": "<jwt>", "user": { "...": "..." } }
```
Use it:
```http
Authorization: Bearer <access>
```
Refresh:
```http
POST /api/auth/refresh
{ "refresh": "<jwt>" }
```

### 2. API key
```http
X-API-Key: bca_<prefix>_<secret>
```
Create one in the dashboard (**API Keys → Create Key**) or `POST /api/apikeys/`.
The raw key is shown **once**.

## Error envelope

All errors share one shape:
```json
{ "success": false, "error": { "code": "validation_error", "detail": "..." } }
```
| HTTP | When |
|------|------|
| 400 / 422 | validation failure |
| 401 / 403 | auth / permission |
| 404 | not found |
| 429 | rate limited |
| 500 | render error (invalid data for symbology) |

---

## Barcode

### Generate — `GET /api/barcode`
| Param | Type | Default | Notes |
|-------|------|---------|-------|
| `code` | string | — | **required** — the data |
| `type` | string | `Code128` | symbology key |
| `scale` | int | `2` | 1–12 → px per module (1D) / cell size (2D) |
| `rotation` | int | `0` | 0/90/180/270 |
| `fg_color`/`bg_color` | hex | `000000`/`FFFFFF` | foreground/background |
| `show_text` | bool | `true` | human-readable text (1D only) |
| `image_type` | enum | `png` | png/svg/gif/jpg/bmp |

Barcodes are rendered natively in-process (**no external provider**). The
`image` field is a URL to our own public image endpoint.

```json
{
  "success": true,
  "barcode": "0102202600001",
  "type": "Code128",
  "provider": "Barcode Cloud",
  "image": "https://YOURHOST/api/barcode/image?code=0102202600001&type=Code128&...",
  "options": { "scale": 2, "rotation": 0, "...": "..." },
  "response_time_ms": 3
}
```

### Generate — `POST /api/barcode`
Same fields as JSON body, plus `width`, `height`, `margin`, `font_size`.

### Image — `GET /api/barcode/image`  *(public)*
Same params as generate; returns the raw image bytes (`image/png`,
`image/svg+xml`, …). Embeddable in `<img>` and shareable. This is the URL
returned in the generate response.

### Supported types — `GET /api/barcode/types`  *(public)*
Returns the 14 symbologies with `key`, `label`, `category`, `sample`.

### Download — `GET /api/barcode/download`
Same params as generate; streams the rendered image with
`Content-Disposition: attachment`. Use `image_type=png|svg`.

### History — `GET /api/barcode/history/`
Paginated list. Filter `?type=Code128`. Admins see all; others see their own.

---

## QR Codes — `/api/qr/`
Typed QR payloads (URL, Wi-Fi, vCard, …) rendered natively with rich styling.

### Content types — `GET /api/qr/types`  *(public)*
Returns 17 types across categories, each with `icon`, `color`, `category`,
and field specs:
- **Basic**: `url`, `text`, `email`, `phone`, `sms`, `wifi`, `geo`, `event`
- **Contact**: `vcard`
- **Social**: `whatsapp`, `youtube`, `instagram`, `facebook`, `telegram`,
  `linkedin`, `twitter`, `appstore`

### Generate — `POST /api/qr`
Body: `type` + that type's flat fields + styling. Styling:
| Field | Default | Notes |
|-------|---------|-------|
| `ecc` | `M` | L/M/Q/H (auto-H with a logo) |
| `scale` | `8` | 1–40 px per module |
| `border` | `4` | quiet-zone modules |
| `fg_color`/`bg_color`/`gradient_color` | hex | colours |
| `module_style` | `square` | square/rounded/dots/gapped/vbars/hbars |
| `gradient` | `none` | none/radial/horizontal/vertical/square |
| `image_type` | `png` | png/svg/gif/jpg/bmp |

```json
{ "success": true, "type": "wifi", "content": "WIFI:T:WPA;S:...;;",
  "provider": "Barcode Cloud",
  "image": "https://YOURHOST/api/qr/image?type=wifi&ssid=...&...",
  "options": { "...": "..." }, "response_time_ms": 4 }
```

### Image — `GET /api/qr/image`  *(public)*
Same params as generate; returns the image bytes (no logo). Embeddable/shareable.

### Render with logo — `POST /api/qr/render`  *(multipart)*
Same fields + optional `logo` file → image bytes with a centre logo.

### Download — `GET /api/qr/download` · History — `GET /api/qr/history/`

---

## Users — `/api/users/` *(Admin only)*
Standard REST CRUD. Create body:
```json
{ "username": "dev1", "password": "Passw0rd!", "role": "developer", "email": "..." }
```
Roles: `admin`, `developer`, `viewer`.

## Profile — `/api/auth/me` (GET, PATCH) · `/api/auth/change-password` (POST)

## API Keys — `/api/apikeys/`
- `POST` create → returns raw key once.
- `POST /api/apikeys/{id}/revoke/` deactivate.
- `DELETE /api/apikeys/{id}/` remove.

## Analytics — `/api/analytics/`
| Endpoint | Returns |
|----------|---------|
| `summary` | widget counters + growth deltas (`today_growth`, `monthly_growth`) |
| `breakdown` | top types, top consumers, success/failure split |
| `timeseries?period=daily\|weekly\|monthly\|yearly` | labelled series (served from persisted daily aggregates; `source` field = `aggregate`\|`live`) |
| `hourly?days=7` | calls bucketed by hour-of-day over the window |
| `export` | daily usage as a CSV download |

> Usage is rolled up into `analytics_daily_usage` / `analytics_daily_type_usage`
> — kept current by an `ApiLog` `post_save` signal and rebuildable via
> `manage.py rollup_analytics` (schedule nightly for `distinct_users` accuracy).

## Logs — `/api/logs/` *(Developer/Admin)*
`requests/` (all), `errors/` (status ≥ 400), `activity/` (audit timeline).

## Health — *(public)*
`GET /api/health` · `GET /api/health/sql` · `GET /api/health/tecit` (native render-engine self-test)

---

## Supported symbologies
`Code128, Code39, Code93, Code11, EAN13, EAN8, UPC, GS1-128, MSI, Codabar,
QRCode, PDF417, DataMatrix, Aztec`

## Rate limits
Default `60/min` anonymous, `600/min` authenticated user (configurable via `.env`).

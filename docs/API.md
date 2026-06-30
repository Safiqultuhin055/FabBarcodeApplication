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
| 502 | TEC-IT provider error |

---

## Barcode

### Generate — `GET /api/barcode`
| Param | Type | Default | Notes |
|-------|------|---------|-------|
| `code` | string | — | **required** — the data |
| `type` | string | `Code128` | symbology key |
| `scale` | int | `2` | 1–12 → dpi = scale×96 |
| `rotation` | int | `0` | 0/90/180/270 |
| `fg_color`/`bg_color` | hex | `000000`/`FFFFFF` | foreground/background |
| `show_text` | bool | `true` | human-readable text |
| `image_type` | enum | `png` | png/svg/gif/jpg |

```json
{
  "success": true,
  "barcode": "0102202600001",
  "type": "Code128",
  "provider": "TEC-IT",
  "image": "https://barcode.tec-it.com/barcode.ashx?data=...&code=Code128&translate-esc=on&...",
  "options": { "scale": 2, "rotation": 0, "...": "..." },
  "response_time_ms": 3
}
```

### Generate — `POST /api/barcode`
Same fields as JSON body, plus `width`, `height`, `margin`, `font_size`.

### Supported types — `GET /api/barcode/types`  *(public)*
Returns the 14 symbologies with `key`, `label`, `category`, `sample`.

### Download — `GET /api/barcode/download`
Same params as generate; streams the rendered image with
`Content-Disposition: attachment`. Use `image_type=png|svg`.

### History — `GET /api/barcode/history/`
Paginated list. Filter `?type=Code128`. Admins see all; others see their own.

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
| `summary` | widget counters (total/today/monthly calls, users, top type, avg ms, success rate) |
| `breakdown` | top types, top consumers, success/failure split |
| `timeseries?period=daily\|weekly\|monthly\|yearly` | labelled series |

## Logs — `/api/logs/` *(Developer/Admin)*
`requests/` (all), `errors/` (status ≥ 400), `activity/` (audit timeline).

## Health — *(public)*
`GET /api/health` · `GET /api/health/sql` · `GET /api/health/tecit`

---

## Supported symbologies
`Code128, Code39, Code93, Code11, EAN13, EAN8, UPC, GS1-128, MSI, Codabar,
QRCode, PDF417, DataMatrix, Aztec`

## Rate limits
Default `60/min` anonymous, `600/min` authenticated user (configurable via `.env`).

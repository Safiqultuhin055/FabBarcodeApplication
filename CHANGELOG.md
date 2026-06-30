# Changelog

All notable changes to **Barcode Cloud API** are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/) and
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-07-01

### Added
- **Barcode engine** — 14 symbologies via the TEC-IT provider, with width, height,
  scale, rotation, margin, foreground/background color, font size, show-text, and
  PNG/SVG download. Provider logic isolated server-side.
- **REST API** — `GET`/`POST /api/barcode`, `/api/barcode/types`,
  `/api/barcode/download`, `/api/barcode/history/`.
- **Authentication** — JWT login/refresh with role claims, plus API-key
  authentication (`X-API-Key`) hashed at rest.
- **Role-based access** — Admin, Developer, Viewer.
- **Premium dashboard** — 15 Bootstrap 5 pages with dark/light themes, glass cards,
  Chart.js visualizations, generator, history, analytics, API playground, users,
  API keys, logs, error logs, activity timeline, settings, and profile.
- **Analytics** — daily/weekly/monthly/yearly trends, top types, top consumers,
  success/failure rates, average response time.
- **Health & monitoring** — `/api/health`, `/api/health/sql`, `/api/health/tecit`.
- **Security** — rate limiting, validation layer, input sanitization, audit logs,
  CORS, defensive HTTP headers, structured JSON logging.
- **Developer portal** — live API tester, 7-language code generator, JavaScript SDK.
- **Docs & tooling** — Swagger UI, ReDoc, OpenAPI schema, Postman collection,
  ER diagram, reference SQL schema, integration samples for 9 platforms.
- **Ops** — Docker + docker-compose (with SQL Server), Gunicorn/Waitress configs,
  Windows + IIS deployment guides, GitHub Actions CI, 31 automated tests.

### Notes
- `rest_framework_simplejwt.token_blacklist` is intentionally omitted for SQL Server
  compatibility (its `0008` migration conflicts with mssql-django). Refresh-token
  rotation remains enabled.

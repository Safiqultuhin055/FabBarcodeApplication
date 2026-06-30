<div align="center">

# 🏷️ Barcode Cloud API

### Enterprise Barcode Generation Platform — *Generate. Secure. Scale.*

Production-ready middleware that turns a barcode number into a ready-to-display image
through the **TEC-IT** service — exposed via a clean REST API, a premium dashboard,
JWT + API-key security, analytics, and a drop-in JavaScript SDK.

<br/>

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.17-A30000?style=for-the-badge&logo=django&logoColor=white)](https://www.django-rest-framework.org/)
[![SQL Server](https://img.shields.io/badge/SQL%20Server-2022-CC2927?style=for-the-badge&logo=microsoftsqlserver&logoColor=white)](https://www.microsoft.com/sql-server)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

[![Tests](https://img.shields.io/badge/tests-31%20passing-success?style=flat-square&logo=pytest)](tests/)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.0-6BA539?style=flat-square&logo=openapiinitiative)](docs/API.md)
[![Code Style](https://img.shields.io/badge/style-PEP8-blue?style=flat-square)](https://peps.python.org/pep-0008/)
[![Status](https://img.shields.io/badge/status-production--ready-brightgreen?style=flat-square)](#)

<br/>

[**🚀 Quick Start**](#-quick-start) ·
[**📖 API Docs**](docs/API.md) ·
[**🧩 Integrations**](docs/INTEGRATIONS.md) ·
[**🐳 Docker**](#-run-with-docker) ·
[**🚢 Deploy**](docs/DEPLOYMENT.md)

<br/>

<img src="docs/assets/preview.png" alt="Barcode Cloud API — landing & dashboard preview" width="100%"/>

</div>

---

## 📑 Table of Contents

- [Why Barcode Cloud API](#-why-barcode-cloud-api)
- [Feature Highlights](#-feature-highlights)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Quick Start](#-quick-start)
- [Run with Docker](#-run-with-docker)
- [API Overview](#-api-overview)
- [Dashboard Tour](#-dashboard-tour)
- [JavaScript SDK](#-javascript-sdk)
- [Security](#-security)
- [Testing](#-testing)
- [Project Structure](#-project-structure)
- [Documentation](#-documentation)
- [Configuration](#-configuration)
- [License](#-license)

---

## 💡 Why Barcode Cloud API

Most teams scatter the barcode-provider URL across every frontend, leaking provider
keys and coupling clients to a third party. **Barcode Cloud API** puts a hardened
gateway in the middle:

```
Client App  ──►  Barcode Cloud API  ──►  TEC-IT  ──►  Barcode Image URL
(APEX, .NET,      (Django + DRF,          (provider,    (returned as JSON)
 PHP, React…)      SQL Server, auth)       hidden)
```

> **The provider URL and parameter logic live only on the server** (`barcodes/provider.py`).
> Clients call *your* API with an API key or JWT — nothing else.

---

## ✨ Feature Highlights

| | |
|---|---|
| 🏷️ **14 Symbologies** | Code128/39/93/11, EAN13/8, UPC, GS1-128, MSI, Codabar, QR, PDF417, DataMatrix, Aztec |
| 🎨 **Full Control** | width, height, scale, rotation, margin, fg/bg color, font size, show-text, PNG/SVG |
| 🔐 **Dual Auth** | JWT (login/refresh, roles) **and** API keys (`X-API-Key`, hashed at rest) |
| 👥 **RBAC** | Admin · Developer · Viewer with enforced permissions |
| 📊 **Analytics** | daily/weekly/monthly/yearly trends, top types, top consumers, success/failure |
| 🖥️ **Premium Dashboard** | 15 pages, dark/light, glass cards, Chart.js, fully responsive |
| 🧪 **Developer Portal** | live API tester + code generator (7 languages) + downloadable SDK |
| 🩺 **Health & Monitoring** | `/api/health` for API, SQL Server, and TEC-IT with latencies |
| 🛡️ **Security** | rate limiting, validation, sanitization, audit logs, CORS, defensive headers |
| 📚 **Docs** | Swagger UI, ReDoc, OpenAPI schema, Postman collection, ER diagram |
| 🐳 **Ops** | Docker + Compose, Gunicorn/Waitress, IIS guide, GitHub Actions CI |

---

## 🏗️ Architecture

Clean, layered architecture — each Django app follows
**`models → repositories → services → serializers → views/urls`**.

```mermaid
flowchart LR
    subgraph Clients
      A[Oracle APEX / .NET / PHP / React / Vue / WordPress / Mobile]
    end
    A -->|JWT or X-API-Key| B{{Barcode Cloud API}}
    subgraph Django
      B --> M[Middleware: security · logging · exceptions]
      M --> V[DRF Views]
      V --> S[Service Layer]
      S --> R[Repositories]
      R --> DB[(SQL Server)]
      S --> P[TEC-IT Provider]
    end
    P -->|barcode.ashx| T[TEC-IT Service]
    B --> UI[Bootstrap 5 Dashboard]
```

See the full data model in **[docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md)**.

---

## 🧰 Tech Stack

**Backend** Python 3.13 · Django 5.2 · Django REST Framework · SimpleJWT · drf-spectacular
**Database** Microsoft SQL Server (mssql-django + pyodbc) · Django ORM · migrations · sqlite fallback
**Frontend** HTML5 · Bootstrap 5 · Chart.js · vanilla ES2024 · dark/light themes
**Provider** TEC-IT Barcode Service (server-side only)
**Ops** Docker · docker-compose · Gunicorn · Waitress · WhiteNoise · GitHub Actions

---

## 🚀 Quick Start

> **Windows + SQL Server LocalDB** (the default development target).

```powershell
# One command: venv, dependencies, database, migrations, seed, static
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1

# Start the dev server
.\.venv\Scripts\python.exe manage.py runserver
```

Open **<http://127.0.0.1:8000/login/>** and sign in:

| Role | Username | Password |
|------|----------|----------|
| Administrator | `admin` | `Admin@12345` |

> 💡 **No SQL Server handy?** Set `DB_ENGINE=sqlite` in `.env` and run instantly.

<details>
<summary><b>Manual setup (step by step)</b></summary>

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe manage.py create_database   # auto-creates BarcodeAPI
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_data --demo
.\.venv\Scripts\python.exe manage.py runserver
```
</details>

---

## 🐳 Run with Docker

Spin up the API **and** SQL Server in one command:

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| API | <http://localhost:8000> |
| Swagger UI | <http://localhost:8000/api/docs/> |
| Health | <http://localhost:8000/api/health> |

The container waits for SQL Server, creates the database, migrates, optionally
seeds, then serves via Gunicorn.

---

## 🔌 API Overview

```http
GET /api/barcode?code=0102202600001&type=Code128
X-API-Key: bca_xxxxxxxx_xxxxxxxxxxxx
```

```json
{
  "success": true,
  "barcode": "0102202600001",
  "type": "Code128",
  "provider": "TEC-IT",
  "image": "https://barcode.tec-it.com/barcode.ashx?data=0102202600001&code=Code128&translate-esc=on&..."
}
```

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` `POST` | `/api/barcode` | Generate a barcode |
| `GET` | `/api/barcode/types` | List supported symbologies |
| `GET` | `/api/barcode/download` | Download PNG / SVG |
| `GET` | `/api/barcode/history/` | Generation history |
| `POST` | `/api/auth/login` · `/api/auth/refresh` | JWT tokens |
| `CRUD` | `/api/users/` · `/api/apikeys/` | Management |
| `GET` | `/api/analytics/{summary,breakdown,timeseries}` | Analytics |
| `GET` | `/api/logs/{requests,errors,activity}/` | Logs & audit |
| `GET` | `/api/health` · `/health/sql` · `/health/tecit` | Health checks |

Full reference → **[docs/API.md](docs/API.md)** · Interactive → `/api/docs/`

---

## 🖥️ Dashboard Tour

A premium, SaaS-grade control center built with Bootstrap 5 — **15 pages**:

> **Dashboard** · **Generate Barcode** · **History** · **Analytics** · **API Playground**
> · **Users** · **API Keys** · **API Logs** · **Error Logs** · **Activity Timeline**
> · **Swagger Docs** · **Settings** · **Profile**

Widgets: total / today / monthly calls · total users · most-used type · API / Server /
SQL / TEC-IT health · average response time · top consumers · success vs. failure.
Dark & light themes, glass cards, live charts, loading states, responsive sidebar.

---

## 🧩 JavaScript SDK

Drop one script tag on any page — it calls your API and renders the barcode:

```html
<script src="https://your-host/static/sdk/barcode-sdk.js"></script>
<div id="barcode"></div>
<script>
  Barcode.configure({ baseUrl: "https://your-host", apiKey: "YOUR_API_KEY" });
  Barcode.render({ element: "#barcode", value: "0102202600001", type: "Code128" });
</script>
```

Ready-made samples for **Oracle APEX, ASP.NET, PHP, Laravel, React, Angular, Vue,
WordPress, and Static HTML** → **[docs/INTEGRATIONS.md](docs/INTEGRATIONS.md)**.

---

## 🛡️ Security

- **JWT** access/refresh tokens with rotation + role claims
- **API keys** hashed (SHA-256) at rest, shown once, revocable, rate-limited
- **Role-based authorization** (Admin / Developer / Viewer)
- **Rate limiting** per anon / user / API key
- **Input sanitization** + DRF validation layer
- **Audit logs** and structured JSON request logs
- **Defensive headers** (nosniff, frame, referrer-policy) + CORS control
- **SQL-injection safe** via the Django ORM

---

## 🧪 Testing

```powershell
$env:DB_ENGINE='sqlite'; .\.venv\Scripts\python.exe -m pytest
```

**31 unit + integration tests** covering the provider, type registry, barcode API,
JWT auth & roles, API keys, health checks, and analytics. CI runs them on every push
via **[GitHub Actions](.github/workflows/ci.yml)**.

---

## 📁 Project Structure

```
FabBarcodeApplication/
├── barcode_cloud/        # settings (base/dev/prod), urls, wsgi, asgi
├── core/                 # config, logging, exceptions, middleware, health, repo base
├── accounts/             # custom User + roles, JWT auth, user CRUD
├── apikeys/              # API key model, auth backend, management
├── barcodes/             # TEC-IT provider, generation service, types, history
├── analytics/            # usage aggregation services + endpoints
├── apilogs/              # request logs + audit/activity timeline
├── dashboard/            # server-rendered Bootstrap 5 pages
├── templates/  static/   # UI templates, CSS/JS, JavaScript SDK
├── sql/                  # reference T-SQL schema
├── docs/                 # API, install, deploy, Windows, IIS, ER diagram, integrations
├── postman/              # Postman collection
├── docker/               # Dockerfile, entrypoint, gunicorn config
├── scripts/              # Windows bootstrap + Waitress server
└── tests/                # pytest suite
```

---

## 📚 Documentation

| Guide | Link |
|-------|------|
| 🔌 API Reference | [docs/API.md](docs/API.md) |
| 🧩 Client Integrations | [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md) |
| ⚙️ Installation | [docs/INSTALLATION.md](docs/INSTALLATION.md) |
| 🚢 Deployment (Linux/Docker) | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| 🪟 Windows Deployment | [docs/WINDOWS_DEPLOYMENT.md](docs/WINDOWS_DEPLOYMENT.md) |
| 🌐 IIS Deployment | [docs/IIS_DEPLOYMENT.md](docs/IIS_DEPLOYMENT.md) |
| 🗺️ ER Diagram | [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md) |
| 🗄️ SQL Schema | [sql/schema.sql](sql/schema.sql) |
| 📮 Postman Collection | [postman/](postman/BarcodeCloudAPI.postman_collection.json) |

---

## ⚙️ Configuration

All settings are environment-driven via `.env` (see [.env.example](.env.example)):

| Key | Default | Notes |
|-----|---------|-------|
| `DB_ENGINE` | `mssql` | `mssql` or `sqlite` |
| `DB_HOST` | `(localdb)\MSSQLLocalDB` | SQL Server instance |
| `DB_TRUSTED_CONNECTION` | `yes` | Windows Authentication |
| `DB_NAME` | `BarcodeAPI` | auto-created if missing |
| `TECIT_BASE_URL` | `https://barcode.tec-it.com/barcode.ashx` | provider endpoint |
| `JWT_ACCESS_MINUTES` / `JWT_REFRESH_DAYS` | `60` / `7` | token lifetimes |
| `THROTTLE_ANON` / `THROTTLE_USER` | `60/min` / `600/min` | rate limits |

---

## 📝 License

Released under a **commercial license** — see [LICENSE](LICENSE).
© 2026 DBL Digital. All rights reserved.

<div align="center">
<br/>
<sub>Built with ❤️ using Django, DRF & SQL Server — engineered to be sold commercially.</sub>
</div>

# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | ✅ |

## Reporting a vulnerability

Please report security issues privately to **ai@dbl-digital.com**.
Do **not** open public GitHub issues for vulnerabilities.

Include:
- a description and impact assessment,
- steps to reproduce or a proof of concept,
- affected version / environment.

We aim to acknowledge reports within 3 business days and to provide a remediation
timeline after triage.

## Built-in protections

- JWT and hashed API-key authentication with role-based authorization
- Rate limiting (per anon / user / API key)
- Input validation and sanitization
- Audit and structured request logging
- CORS controls and defensive HTTP headers
- ORM-based data access (SQL-injection safe)
- Secrets configured via environment variables (`.env` is git-ignored)

## Hardening checklist for production

- `DEBUG=False`, strong unique `SECRET_KEY`
- Explicit `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`
- Restrict `CORS_ALLOWED_ORIGINS` (no `*`)
- Serve over HTTPS (`SECURE_SSL_REDIRECT=True`, HSTS enabled in prod settings)
- Run `python manage.py check --deploy`

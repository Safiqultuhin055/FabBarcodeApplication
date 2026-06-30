# Contributing

Thanks for your interest in improving **Barcode Cloud API**. This guide gets you
productive quickly.

## Development setup

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env          # set DB_ENGINE=sqlite for the fastest loop
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_data --demo
.\.venv\Scripts\python.exe manage.py runserver
```

## Project conventions

- **Layered architecture** per app: `models → repositories → services → serializers → views/urls`.
  Keep data access in repositories and business rules in services — views stay thin.
- **Provider isolation**: anything TEC-IT-specific belongs in `barcodes/provider.py`.
- **Style**: PEP 8, 4-space indent, type hints where they add clarity.
- **Errors**: raise domain errors from `core.exceptions`; the global handler shapes
  the JSON envelope.

## Tests

Run the full suite before opening a PR:

```powershell
$env:DB_ENGINE='sqlite'; .\.venv\Scripts\python.exe -m pytest
```

Add tests under `tests/` for any new endpoint or behavior. Mock TEC-IT HTTP calls
with the `responses` library (see `tests/test_health_analytics.py`).

## Commit & PR

1. Branch from `main`: `feature/<short-name>` or `fix/<short-name>`.
2. Keep commits focused; write clear messages (Conventional Commits welcome).
3. Ensure `pytest` and `python manage.py check` pass.
4. Open a PR describing **what** changed and **why**.

## Reporting issues

Include steps to reproduce, expected vs. actual behavior, and environment details
(OS, Python version, `DB_ENGINE`). For security reports see [SECURITY.md](SECURITY.md).

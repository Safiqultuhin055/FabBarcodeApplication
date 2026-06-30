# Deployment Guide (Linux / Docker)

## Option A — Docker Compose (API + SQL Server)

```bash
# Optional: set secrets
export SECRET_KEY="$(openssl rand -hex 32)"
export DB_PASSWORD="Strong!Passw0rd"
export ADMIN_PASSWORD="ChangeMe123!"

docker compose up --build -d
docker compose logs -f web
```

The `web` container entrypoint waits for SQL Server, runs `create_database`,
`migrate`, optionally `seed_data` (`SEED_ON_START=true`), then starts Gunicorn.

- API: http://localhost:8000
- Swagger: http://localhost:8000/api/docs/

Stop / reset:
```bash
docker compose down            # keep data
docker compose down -v         # also drop the SQL Server volume
```

## Option B — Bare metal / VM (Gunicorn + Nginx)

```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_SETTINGS_MODULE=barcode_cloud.settings.prod
export SECRET_KEY=...           # required
export ALLOWED_HOSTS=api.yourdomain.com
export DB_ENGINE=mssql DB_HOST=... DB_USER=... DB_PASSWORD=... DB_TRUSTED_CONNECTION=no
python manage.py create_database
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn barcode_cloud.wsgi:application -c docker/gunicorn.conf.py
```

### systemd unit (`/etc/systemd/system/barcode-api.service`)
```ini
[Unit]
Description=Barcode Cloud API
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/barcode-cloud
EnvironmentFile=/opt/barcode-cloud/.env
ExecStart=/opt/barcode-cloud/.venv/bin/gunicorn barcode_cloud.wsgi:application -c docker/gunicorn.conf.py
Restart=always

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable --now barcode-api
```

### Nginx reverse proxy
```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    location /static/ { alias /opt/barcode-cloud/staticfiles/; }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
Add TLS with `certbot --nginx`. The prod settings honor `X-Forwarded-Proto` and
enable HSTS + secure cookies.

## Production checklist

- [ ] `DEBUG=False`, strong unique `SECRET_KEY`
- [ ] `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` set to real hosts
- [ ] `CORS_ALLOWED_ORIGINS` restricted (no `*`)
- [ ] SQL Server backups configured
- [ ] HTTPS terminated (Nginx/IIS/LB) — `SECURE_SSL_REDIRECT=True`
- [ ] Log rotation in place (`logs/app.log`, `logs/error.log` already rotate)
- [ ] Run `manage.py check --deploy`

## Monitoring

- `GET /api/health` — overall (server + SQL + TEC-IT), use for load-balancer probes.
- `GET /api/health/sql`, `/api/health/tecit` — component checks.
- Structured JSON logs in `logs/` (ship to ELK/Loki/CloudWatch).
- `X-Response-Time-ms` header on every response.

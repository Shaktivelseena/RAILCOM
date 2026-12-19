# Deployment Guide

## 1. Configuration
Copy `.env.example` and set these environment variables on the server:

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | **Required.** Long random string (`python -c "import secrets;print(secrets.token_hex(32))"`). |
| `RAILCOM_ADMIN_PASSWORD` | Password of the initial `admin` user (used only when no admin exists). |
| `DATABASE_URL` | Optional. Defaults to SQLite at `instance/railcom.db`. For PostgreSQL: `postgresql://user:pass@host/railcom` and `pip install psycopg2-binary`. |

## 2. Run with gunicorn (Linux server)
```bash
pip install -r requirements.txt
gunicorn -w 3 -b 0.0.0.0:8000 wsgi:app
```
Put nginx in front for HTTPS (proxy to `127.0.0.1:8000`) and set `client_max_body_size 5m;`.

## 3. Docker
```bash
docker build -t railcom .
docker run -d -p 8000:8000 -e SECRET_KEY=... -e RAILCOM_ADMIN_PASSWORD=... \
  -v railcom_data:/app/instance -v railcom_uploads:/app/uploads railcom
```

## 4. PaaS (Render / Railway / Heroku)
The `Procfile` is included. Use a managed PostgreSQL database via `DATABASE_URL`, because
free-tier disks are ephemeral (SQLite and uploads would be lost on redeploy).

## 5. Backups
* SQLite: copy `instance/railcom.db` daily.  * Uploads: back up the `uploads/` folder.

## 6. Pre-launch checklist
- [ ] `SECRET_KEY` set  - [ ] admin password changed  - [ ] HTTPS enabled
- [ ] `python -m pytest -q` passes  - [ ] backups scheduled

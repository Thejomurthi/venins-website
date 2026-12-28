# VENINS Website

Production-oriented Flask implementation for VENINS PVT LTD IT services.

## Features

- Responsive VENINS PVT LTD website with enterprise IT services, industries, insights and careers.
- Contact, quote and application forms with database storage and CSRF protection.
- Flask-Login administration, CSV exports and resume downloads.
- Grounded AI assistant with disabled-provider fallback.
- Dark/light theme, mobile navigation, scroll reveal and reduced-motion support.
- Locally bundled stock photography and video for the homepage and company pages, plus CSS-based technology diagrams.

## Stage 2 setup

```powershell
cd venins-website
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
flask db upgrade
flask run
```

## Create an administrator and seed content

```powershell
flask create-admin --email admin@example.com --name Administrator
flask seed
```

## Render preview deployment

The repository includes a `render.yaml` Blueprint for a Free web service and Free Postgres database in Singapore. In Render, choose **New → Blueprint**, connect `Thejomurthi/venins-website`, and sync the Blueprint. When prompted, enter a Brevo API key and a sender email address that is registered and verified in Brevo. Keep these values in Render's environment settings; do not commit them.

The app initializes database migrations and idempotent seed content when it starts. Contact, quote, and career notifications use Brevo's HTTPS API when `EMAIL_PROVIDER=brevo`; local development continues to use SMTP by default. Career resumes are attached to the email.

This Free setup is for preview use only: the web service may sleep after inactivity, Free Postgres expires after 30 days, and uploaded resume files are on ephemeral storage. Back up any database data you need before the free database expires. The service can continue to collect records only while the database exists.

## Linux deployment

System packages:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx
```

Application setup:

```bash
sudo adduser --system --group venins
sudo mkdir -p /srv/venins-website
sudo chown venins:venins /srv/venins-website
cd /srv/venins-website
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
flask db upgrade
flask seed
gunicorn -c gunicorn.conf.py wsgi:app
```

Create `/etc/systemd/system/venins-website.service` with:

```ini
[Unit]
Description=VENINS PVT LTD website
After=network.target

[Service]
User=venins
Group=venins
WorkingDirectory=/srv/venins-website
EnvironmentFile=/srv/venins-website/.env
ExecStart=/srv/venins-website/.venv/bin/gunicorn -c gunicorn.conf.py wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now venins-website
sudo cp deploy/nginx.conf.sample /etc/nginx/sites-available/venins-website
sudo ln -s /etc/nginx/sites-available/venins-website /etc/nginx/sites-enabled/venins-website
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d example.com -d www.example.com
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

## Tests

```powershell
python -m pytest -q
```

## Database backup

```bash
pg_dump "$DATABASE_URL" > /srv/backups/venins-$(date +%F).sql
```

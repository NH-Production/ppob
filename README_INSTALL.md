# NHPro PPOB — Installation & Deployment

Installer/deployment files are added as deployment scaffolding for the existing Flask project.

## Ubuntu/Debian VPS (systemd)

Clone repository, then run:

```bash
git clone https://github.com/NH-Production/ppob.git
cd ppob
sudo bash install.sh
```

The installer creates the `nhpro-ppob` system service, Python virtual environment, and environment file. It uses SQLite in `/opt/nhpro-ppob/data/nhpro_ppob.db` and binds Gunicorn to `127.0.0.1:5000`. Configure Nginx and HTTPS separately before public exposure.

Service:
```bash
sudo systemctl status nhpro-ppob
sudo journalctl -u nhpro-ppob -f
sudo systemctl restart nhpro-ppob
```

## Docker

Copy `.env.example` to `.env`, set a strong `SECRET_KEY`, and run:

```bash
docker compose up -d --build
docker compose logs -f nhpro-ppob
```

Data and backup directories are persisted in named volumes. The container listens on localhost port 5000.

## Update

On systemd installation: `sudo bash update.sh`. This creates a database backup first, updates source using fast-forward pull, installs requirements, and restarts the service.

## Backup

`sudo bash scripts/backup.sh`

## Health check

`bash scripts/healthcheck.sh`

## Uninstall

`sudo bash uninstall.sh` — requires typing REMOVE. This removes the service and application source while intending to preserve data/backups.

## Important notes

- This iteration provides deployment scripts; it does not yet include a browser-based setup wizard.
- Verify reverse proxy, HTTPS, firewall rules, and credentials before production use.
- Demo mode is enabled by default; review `.env` and the application settings after first start.

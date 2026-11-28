# NHPro PPOB
### Platform PPOB & Digital Payment NHProduction

[![Flask](https://img.shields.io/badge/Flask-3.0-blue)](https://flask.palletsprojects.com/)
[![Python](https://img.shields.io/badge/Python-3.8%2B-yellow)](https://python.org)
[![Digiflazz](https://img.shields.io/badge/API-Digiflazz-orange)](https://digiflazz.com)

NHPro PPOB merupakan aplikasi pengelolaan produk dan transaksi PPOB berbasis Flask yang dikembangkan dari repository PPOB asli dan disesuaikan untuk brand NHProduction. Proyek ini mempertahankan integrasi Digiflazz serta database lokal SQLite.

> **Status:** tahap pengembangan. Deployment installer tersedia sebagai source, tetapi belum diuji pada VPS produksi.

## Fitur

- Katalog produk PPOB (pulsa, paket data, PLN, e-money, games, dan layanan lainnya sesuai ketersediaan provider).
- Sinkronisasi katalog produk Digiflazz.
- Inquiry/validasi pelanggan untuk alur yang didukung aplikasi.
- Transaksi dan pemantauan status transaksi.
- Riwayat transaksi dan statistik.
- Pengaturan API Digiflazz.
- Demo mode untuk pengujian.
- Penyimpanan SQLite.
- Enkripsi API key dengan Fernet.
- Log sinkronisasi dan webhook.
- Backup database.
- Deployment Ubuntu/Debian dengan systemd.
- Deployment Docker Compose.

## Teknologi

- Python
- Flask
- Flask-SQLAlchemy
- SQLite (default)
- Digiflazz API
- APScheduler
- Cryptography / Fernet

## Quick Start (Local)

### 1. Clone

```bash
git clone https://github.com/NH-Production/ppob.git
cd ppob
```

### 2. Buat virtual environment

**Windows PowerShell**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows CMD**
```bat
python -m venv venv
venv\Scripts\activate.bat
```

**Linux/macOS**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependency & run

```bash
pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000`.

## Instalasi VPS Ubuntu/Debian

Installer otomatis menyiapkan Python environment, dependency, environment file, user service, dan systemd service.

```bash
git clone https://github.com/NH-Production/ppob.git
cd ppob
sudo bash install.sh
```

Service:

```bash
sudo systemctl status nhpro-ppob
sudo systemctl restart nhpro-ppob
sudo journalctl -u nhpro-ppob -f
```

Aplikasi di VPS di-bind ke `127.0.0.1:5000`. Gunakan Nginx/Apache reverse proxy dan HTTPS sebelum akses dari internet. Konfigurasi reverse proxy belum otomatis dipasang oleh installer.

Panduan lebih lengkap: [README_INSTALL.md](README_INSTALL.md).

## Docker

1. Buat file environment dari contoh:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` (set `SECRET_KEY` yang kuat dan konfigurasi provider sesuai kebutuhan).
3. Build dan jalankan:
   ```bash
   docker compose up -d --build
   ```
4. Lihat log:
   ```bash
   docker compose logs -f nhpro-ppob
   ```

Data dan backup disimpan pada Docker volumes. Port aplikasi dipetakan ke localhost `5000`.

## Update VPS

```bash
sudo bash update.sh
```

Script update melakukan backup terlebih dahulu, kemudian menarik perubahan Git (fast-forward), menginstal dependency, dan me-restart service. Pastikan backup tersedia sebelum update; script belum menyediakan rollback source otomatis.

## Backup & Health Check

Backup database:

```bash
sudo bash scripts/backup.sh
```

Health check:

```bash
bash scripts/healthcheck.sh
```

## Uninstall

```bash
sudo bash uninstall.sh
```

Uninstaller meminta konfirmasi ketik `REMOVE`. Tinjau script terlebih dahulu dan simpan backup terpisah sebelum uninstall.

## Konfigurasi Digiflazz

1. Siapkan akun dan akses API Digiflazz.
2. Masukkan username/API key melalui pengaturan aplikasi sesuai fitur yang tersedia.
3. Gunakan Demo Mode untuk uji coba awal.
4. Nonaktifkan Demo Mode hanya saat konfigurasi kredensial dan IP provider sudah benar.

**Jangan commit file `.env`, API key, database, atau data transaksi ke GitHub.**

## Struktur Repository

```text
.
├── app.py
├── config.py
├── models.py
├── digiflazz.py
├── crypto_utils.py
├── backup.py
├── manual_sync.py
├── install.sh
├── update.sh
├── uninstall.sh
├── Dockerfile
├── docker-compose.yml
├── README.md
├── README_INSTALL.md
├── scripts/
│   ├── backup.sh
│   └── healthcheck.sh
├── templates/
└── static/
```

## Roadmap NHPro PPOB

- [x] Penyesuaian branding repository NHProduction
- [x] Source installer VPS (systemd)
- [x] Docker deployment scaffold
- [x] Script backup dan health-check
- [ ] Uji instalasi end-to-end di VPS
- [ ] Wizard setup web
- [ ] Penyempurnaan dashboard dan navigasi
- [ ] Pengaturan harga jual/markup
- [ ] Member/reseller dan wallet
- [ ] Deposit, komisi, serta laporan
- [ ] Audit dan hardening keamanan produksi

## Kontribusi & Pengembangan

Repository ini merupakan proyek pengembangan NHProduction. Perubahan sebaiknya dilakukan bertahap, diuji, dan tidak menghapus fitur dasar aplikasi yang sudah ada tanpa evaluasi.

## Lisensi

Periksa lisensi dan ketentuan repository upstream sebelum mendistribusikan atau menjual hasil turunan. Dokumentasi ini tidak menyatakan kepemilikan atas source upstream.

---
**NHProduction — NHPro PPOB**

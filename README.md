# 🛒 Admin Panel Pulsa/PPOB - Digiflazz

Admin panel untuk jual pulsa, paket data, dan layanan PPOB terintegrasi dengan [Digiflazz API](https://digiflazz.com).

![Demo Mode](https://img.shields.io/badge/Demo-Mode-green) ![Flask](https://img.shields.io/badge/Flask-3.0-blue) ![Python](https://img.shields.io/badge/Python-3.8+-yellow)

---

## ✨ Fitur Utama

| Fitur | Deskripsi |
|-------|-----------|
| 📦 **Produk Lengkap** | Pulsa, Data, Games, PLN, E-Money, BPJS, PDAM, dll |
| 🔍 **Inquiry** | Validasi data pelanggan sebelum transaksi |
| 🔄 **Real-time Polling** | Update status transaksi otomatis setiap 5 detik |
| 🔐 **Enkripsi API Key** | API Key dienkripsi dengan Fernet (AES-128) |
| 💾 **Auto Backup** | Backup otomatis setiap hari saat app dijalankan |
| 🧪 **Demo Mode** | Test tanpa API key asli |
| ⚠️ **Status Produk** | Badge peringatan untuk produk yang sedang gangguan |

---

## 🚀 Instalasi

### Clone Repository

```bash
# Clone dari GitHub
git clone https://github.com/AFZA-FAHMI/SIstem-penjualan-digital-menggunakan-API-digiflazz.git

# Masuk ke folder
cd SIstem-penjualan-digital-menggunakan-API-digiflazz
```

### Setup Environment

```bash
# Buat virtual environment
python -m venv venv

# Aktifkan venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Windows CMD:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Jalankan Aplikasi

```bash
python app.py
# Buka browser: http://127.0.0.1:5000
```

### Update ke Versi Terbaru (Pull)

Jika ada update baru dari repository, jalankan:

```bash
git pull origin main
pip install -r requirements.txt  # Jika ada dependency baru
```

---

## 📁 Struktur File Python

### 🔧 File Utama

| File | Fungsi |
|------|--------|
| `app.py` | Server Flask utama & semua API endpoints |
| `config.py` | Konfigurasi aplikasi (secret key, interval sync) |
| `models.py` | Model database (Product, Transaction, SyncLog, Settings) |
| `digiflazz.py` | Client untuk berkomunikasi dengan Digiflazz API |

### 🛠️ File Utility

| File | Fungsi |
|------|--------|
| `crypto_utils.py` | Enkripsi/dekripsi API Key dengan Fernet |
| `backup.py` | Backup & restore database SQLite |
| `manual_sync.py` | Sync produk manual via command line |

---
## Pass di Google HP mu
## 📜 Penjelasan Detail Setiap File

### 1️⃣ `app.py` - Server Utama

**Fungsi utama:** Menjalankan Flask server dan handle semua HTTP requests.

#### API Endpoints:

| Endpoint | Method | Fungsi |
|----------|--------|--------|
| `/` | GET | Render halaman utama |
| `/api/products` | GET | Ambil daftar produk dengan filter & paginasi |
| `/api/products/categories` | GET | Ambil daftar kategori produk |
| `/api/products/brands` | GET | Ambil daftar brand berdasarkan kategori |
| `/api/products/sync` | POST | Sinkronisasi produk dari Digiflazz |
| `/api/sync/status` | GET | Status sync terakhir + jumlah produk |
| `/api/transactions` | GET | Riwayat transaksi |
| `/api/transactions` | POST | Buat transaksi baru |
| `/api/transactions/stats` | GET | Statistik transaksi (total, sukses, pending, gagal) |
| `/api/transactions/check-pending` | POST | Cek status transaksi pending |
| `/api/balance` | GET | Cek saldo Digiflazz |
| `/api/settings` | GET/POST | Ambil/Simpan pengaturan |
| `/api/inquiry` | POST | Validasi data pelanggan sebelum transaksi |

---

### 2️⃣ `models.py` - Database Models

| Model | Fungsi | Fields Penting |
|-------|--------|----------------|
| `Product` | Menyimpan daftar produk | `buyer_sku_code`, `product_name`, `price`, `seller_product_status` |
| `Transaction` | Riwayat transaksi | `ref_id`, `status`, `customer_no`, `sn` |
| `SyncLog` | Log sinkronisasi | `status`, `products_count`, `created_at` |
| `Settings` | Pengaturan aplikasi | `key`, `value` |

---

### 3️⃣ `digiflazz.py` - API Client

| Method | Fungsi | Endpoint |
|--------|--------|----------|
| `get_balance()` | Cek saldo | `/v1/cek-saldo` |
| `get_price_list()` | Daftar harga | `/v1/price-list` |
| `topup()` | Transaksi prepaid | `/v1/transaction` |
| `inquiry_pln()` | Cek data PLN | `/v1/inquiry-pln` |
| `inquiry_pasca()` | Inquiry pascabayar | `/v1/transaction` |
| `pay_pasca()` | Bayar pascabayar | `/v1/transaction` |
| `check_status()` | Cek status transaksi | `/v1/transaction` |

---

### 4️⃣ `config.py` - Konfigurasi

```python
SECRET_KEY = '...'           # Untuk enkripsi
SQLALCHEMY_DATABASE_URI = 'sqlite:///digiflazz.db'
AUTO_SYNC_INTERVAL = 3600    # Sync setiap 1 jam
```

---

### 5️⃣ `crypto_utils.py` - Enkripsi

| Fungsi | Deskripsi |
|--------|-----------|
| `encrypt_api_key()` | Enkripsi API key dengan Fernet |
| `decrypt_api_key()` | Dekripsi API key |

---

### 6️⃣ `backup.py` - Backup & Restore

```bash
python backup.py backup              # Backup sekarang
python backup.py list                # Lihat daftar backup
python backup.py restore             # Restore backup terbaru
python backup.py restore 20241219    # Restore tanggal tertentu
python backup.py clean               # Hapus backup lama
```

---

### 7️⃣ `manual_sync.py` - Manual Sync

```bash
# Jika sync dari web terkena RC 83 (rate limit):
python manual_sync.py
```

---

## ⚙️ Konfigurasi API Digiflazz

1. Daftar di https://member.digiflazz.com
2. Deposit minimal Rp 100.000
3. Ambil **Username** dan **API Key** dari menu API
4. **Whitelist IP** komputer/server kamu
5. Masukkan ke aplikasi via ⚙️ **Settings**

---

## 📊 Response Code (RC) Digiflazz

| RC | Arti | Aksi |
|----|------|------|
| `00` | ✅ Sukses | Transaksi berhasil |
| `03` | ⏳ Pending | Tunggu update |
| `01`, `02` | ❌ Gagal | Cek nomor/produk |
| `14` | ⚠️ Duplikat | ref_id sudah dipakai |
| `39`, `44` | 💰 Saldo kurang | Deposit dulu |
| `41` | 🔑 Signature salah | Cek API Key |
| `55` | 🚫 Produk gangguan | Coba produk lain |
| `83` | ⏱️ Rate limit | Tunggu beberapa menit |

---

## 🔄 Sistem Polling

Status transaksi di-update via polling setiap **5 detik**.

```
Transaksi → Pending → Auto-check → Sukses/Gagal
```

---

## ⚠️ Status Produk

| Status | Badge | Bisa Dibeli? |
|--------|-------|--------------|
| Normal | - | ✅ Ya |
| Gangguan | ⚠️ Kuning | ✅ Ya (dengan peringatan) |

---

## 🧪 Demo Mode

| Digit Terakhir | Transaksi | Inquiry |
|----------------|-----------|---------|
| **0** | ✅ Sukses | ✅ Sukses |
| **2** | ❌ Gagal | ❌ Tidak ditemukan |
| **3** | ⏳ Pending | ✅ Sukses |

---

## 🔐 Keamanan

- ✅ API Key dienkripsi (Fernet AES-128)
- ✅ Auto backup harian
- ✅ Database lokal
- ✅ Signature MD5 untuk setiap request

---

## ❓ FAQ

**Q: Perlu MySQL?**
A: Tidak. SQLite cukup.

**Q: Transaksi error 400?**
A: Cek RC code. Biasanya signature salah (RC 41) atau saldo kurang (RC 39).

**Q: Games tidak bisa inquiry?**
A: Normal. Digiflazz tidak support inquiry untuk produk prepaid.

**Q: Produk 0 setelah sync?**
A: Mungkin terkena rate limit (RC 83). Tunggu dan coba lagi.

---

## 📄 License

MIT License - Bebas digunakan dan dimodifikasi.

---

**Dibuat oleh Akhmad Fahmi Zaenal Abidin dengan Flask + Digiflazz API**

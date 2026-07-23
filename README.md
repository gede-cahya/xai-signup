# xAI Console Auto Signup Script

Automation script untuk registrasi akun xAI Console secara otomatis via API & Camoufox headless browser, serta terintegrasi langsung dengan 9router.

---

> [!CAUTION]
> **DISCLAIMER**:
> Script ini dibuat **hanya untuk tujuan edukasi, pengujian internal (testing), dan riset pengembangan software**.
> Penggunaan script ini untuk aktivitas otomatisasi massal atau melanggar *Terms of Service* (ToS) dari xAI merupakan tanggung jawab pengguna masing-masing.

---

## 🚀 Fitur Utama

- **Automatic Active Temp Mail Detection**: Secara otomatis memeriksa dan memilih domain email sementara berstatus *ONLINE / GOOD* di `generator.email`.
- **Automated OTP Retrieval**: Mengambil kode verifikasi email 6 digit secara otomatis tanpa campur tangan pengguna.
- **Camoufox Headless Turnstile Solver**: Menyelesaikan Cloudflare Turnstile CAPTCHA menggunakan headless Firefox browser anti-detect tanpa bergantung pada API solver berbayar.
- **Direct 9router Integration**: Terhubung secara otomatis dengan instance 9router lokal (`localhost:20128`) menggunakan otentikasi JWT dinamis.
- **Parallel Multi-threading**: Mendukung pembuatan beberapa akun secara simultan dengan alokasi thread paralel.

---

## 🛠️ Persyaratan Sistem

- Python 3.10+
- Firefox & Camoufox Dependencies
- Node.js & 9router (`npm install -g 9router`)

---

## 📦 Instalasi & Persiapan

1. **Clone Repository**:
   ```bash
   git clone https://github.com/gede-cahya/xai-signup.git
   cd xai-signup
   ```

2. **Buat Virtual Environment & Install Dependensi**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Install Browser Camoufox**:
   ```bash
   camoufox fetch
   ```

---

## 💡 Cara Penggunaan

1. **Jalankan Script**:
   ```bash
   python main.py
   ```

2. **Masukkan Input Interaktif**:
   - **Berapa banyak akun yang ingin dibuat?**: Isikan jumlah akun (misal: `1`).
   - **Berapa thread (proses paralel)?**: Isikan jumlah proses paralel (misal: `1`).
   - **Mau pakai proxy? (y/n)**: Jawab `n` jika menggunakan koneksi langsung, atau `y` lalu masukkan format proxy `http://user:pass@host:port`.

3. **Hasil Registrasi**:
   Akun yang berhasil teregister akan disimpan secara otomatis di file `accounts.txt` (terisolasi dari repositori Git demi keamanan) dengan format:
   ```text
   email|password|nama_lengkap|user_id|router=connected|waktu_dibuat
   ```

---

## 🛡️ Otentikasi 9router

Script ini secara otomatis membaca Kunci Rahasia lokal dari `~/.9router/jwt-secret` untuk men-generate JWT auth token secara dinamis. Pastikan 9router global sudah berjalan di latar belakang:

```bash
9router -t
```

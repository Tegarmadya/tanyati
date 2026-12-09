# Panduan Deploy TanyaTI ke Streamlit Community Cloud

Panduan ini menjelaskan langkah-langkah men-deploy prototipe **TanyaTI** ke **Streamlit Community Cloud** ([share.streamlit.io](https://share.streamlit.io/)) secara gratis menggunakan repositori GitHub **Private**.

---

## 1. Persiapan Repositori & File Sensitif
1. Pastikan Anda memiliki akun [GitHub](https://github.com/) dan [Streamlit Community Cloud](https://share.streamlit.io/).
2. Pastikan dokumen resmi prodi (`.pdf`, `.docx`, `.txt`) sudah berada di folder `docs/`.
3. Pastikan file sensitif dan file lokal **tidak ikut ter-commit** (sudah diatur di `.gitignore`):
   - `.env`
   - `.streamlit/secrets.toml`
   - `venv/`
   - `data/chroma_db/`
   - `logs/*.csv` (termasuk `logs/chat_log.csv`)

> **PERINGATAN PRIVASI DOKUMEN:**  
> Buat repositori GitHub dengan visibilitas **Private** agar dokumen resmi prodi di dalam folder `docs/` tidak dapat diunduh secara bebas oleh publik.

---

## 2. Push Proyek ke Repositori GitHub Private
1. Buat repositori baru di GitHub dengan nama misalnya `tanyati-d3ti-usu` dan pilih **Private**.
2. Jalankan perintah berikut di terminal lokal pada folder proyek:

```powershell
# Inisialisasi git jika belum ada
git init

# Periksa file yang akan di-commit (pastikan .env, venv/, data/chroma_db/, dan logs/chat_log.csv TIDAK muncul)
git status

# Commit dan push ke GitHub (ganti USERNAME dengan username GitHub Anda)
git add .
git commit -m "Siapkan TanyaTI untuk Streamlit Community Cloud"
git branch -M main
git remote add origin https://github.com/USERNAME/tanyati-d3ti-usu.git
git push -u origin main
```

---

## 3. Deploy di Streamlit Community Cloud
1. Buka [https://share.streamlit.io/](https://share.streamlit.io/) dan masuk menggunakan akun GitHub Anda.
2. Klik **Create app** (atau **New app**) → pilih **Yep, I have an app**.
3. Isi konfigurasi berikut:
   - **Repository:** `USERNAME/tanyati-d3ti-usu`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Klik **Advanced settings...** (atau buka **Settings → Secrets** setelah app dibuat), lalu masukkan **Secrets** dalam format **TOML**:

```toml
GEMINI_API_KEY = "masukkan_api_key_gemini_anda_di_sini"
APP_PASSWORD = "masukkan_password_akses_pilihan_anda"
```

*(Catatan: Jika ingin akses terbuka tanpa layar login, hapus baris `APP_PASSWORD` atau kosongkan nilainya `""`.)*

5. Klik **Deploy!** dan tunggu proses instalasi dependensi dari `requirements.txt` selesai.

---

## 4. Perilaku Server Setelah Deploy
- **Auto-Ingest Otomatis:** Saat aplikasi pertama kali dibuka (atau setelah server *sleep* / *restart*), TanyaTI otomatis mendeteksi koleksi ChromaDB kosong lalu menjalankan `ingest` menggunakan embedding Gemini API (`gemini-embedding-001`) dari dokumen di folder `docs/`.
- **Log Bersifat Sementara (Ephemeral):** Penyimpanan file di Streamlit Community Cloud bersifat sementara, sehingga `logs/chat_log.csv` dapat ter-reset saat aplikasi di-reboot atau di-redeploy. Untuk pengujian Bab IV, jalankan skrip evaluasi secara lokal atau ekspor log sebelum restart.

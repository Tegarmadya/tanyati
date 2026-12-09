# Catatan Kemajuan Proyek TanyaTI

**Nama Proyek:** TanyaTI — Chatbot Akademik Berbasis AI (RAG)  
**Target Pengguna:** Mahasiswa Program Studi D3 Teknologi Informasi USU  
**Konteks Akademik:** Proyek Mata Kuliah Teknik Penulisan Karya Ilmiah (Bab III & IV)  
**Tanggal Rekap:** 10 Desember 2026  

---

## 1. Ringkasan Arsitektur & Teknologi
- **Bahasa & Runtime:** Python 3.11.9 (`venv` lokal)
- **Antarmuka Web:** Streamlit (`app.py`)
- **Vector Database Lokal:** ChromaDB (`data/chroma_db/`, metrik `cosine`)
- **Embedding Multibahasa:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- **LLM:** Google Gemini API (`gemini-2.5-flash` via `google-genai`, `TEMPERATURE = 0.1`)
- **Ekstraksi Dokumen:** `pypdf` (PDF), `python-docx` (DOCX), pembacaan UTF-8 (TXT)
- **Logging & Evaluasi:** `csv` / `pandas` (`logs/chat_log.csv` dan `eval/`)

---

## 2. Perkembangan Proyek dari Awal Hingga Sekarang

### Tahap 1 — Struktur Folder & Konfigurasi Awal
- Membuat struktur direktori proyek: `docs/`, `data/chroma_db/`, `logs/`, `eval/`, dan `src/`.
- Membuat [src/config.py](src/config.py) untuk konfigurasi terpusat (`CHUNK_SIZE = 1800`, `CHUNK_OVERLAP = 250`, `TOP_K = 4`, `SIMILARITY_THRESHOLD = 0.35`, `TEMPERATURE = 0.1`).
- Membuat [requirements.txt](requirements.txt), [.env.example](.env.example), dan [.gitignore](.gitignore) agar API key dan file sensitif tidak ikut ter-commit.

### Tahap 2 — Ingest Dokumen & Uji Retrieval
- Membuat [src/ingest.py](src/ingest.py):
  - Mengekstrak teks dari file `.pdf` (per halaman), `.docx` (paragraf & tabel), dan `.txt` di folder `docs/`.
  - Memecah teks menjadi chunk ±500 token (`1800` karakter, *overlap* `250`) tanpa memotong kata.
  - Menyimpan metadata `source` (nama file), `page` (nomor halaman), dan `chunk_index`.
  - Menggunakan ID deterministik (hash SHA-256 nama file + `chunk_index`) dan `upsert` sehingga aman dijalankan berulang tanpa duplikasi.
  - Menampilkan ringkasan akhir (dokumen berhasil, jumlah chunk, dan file gagal).
- Membuat [src/test_retrieve.py](src/test_retrieve.py) untuk menguji *retrieval* 4 chunk teratas beserta skor *cosine similarity* tanpa memanggil LLM.

### Tahap 3 — Pipeline RAG (Retrieval + Generate) & Log CSV
- Membuat [src/rag.py](src/rag.py) dengan kelas `TanyaTIRAG`:
  - **Ambang kemiripan (`SIMILARITY_THRESHOLD = 0.35`):** jika skor chunk teratas di bawah ambang, LLM tidak dipanggil dan chatbot langsung menolak dengan sopan (`PESAN_PENOLAKAN`) sambil menyarankan menghubungi staf prodi.
  - **Prompt sistem ketat:** memaksa jawaban hanya dari konteks dokumen, memperlakukan isi dokumen sebagai data (mencegah *indirect prompt injection*), dan wajib menyertakan nama dokumen + halaman sumber.
  - **Penanganan error API:** menangani kuota habis (`429`), API key salah (`401`/`403`), *timeout*, dan gangguan jaringan tanpa *crash*.
- Membuat [src/logger.py](src/logger.py) untuk mencatat interaksi ke `logs/chat_log.csv` (`waktu`, `pertanyaan`, `jawaban`, `sumber`, `skor_teratas`, `status`, `penilaian`).
- Membuat [src/test_rag.py](src/test_rag.py) untuk menguji alur lengkap RAG dari CLI.

### Tahap 4 — Antarmuka Web Streamlit
- Membuat [app.py](app.py):
  - Menggunakan `@st.cache_resource` agar model embedding dan koneksi ChromaDB hanya dimuat sekali.
  - Menyimpan riwayat percakapan dalam `st.session_state`.
  - Menampilkan sumber dokumen + halaman di dalam `st.expander`, serta toggle sidebar untuk menampilkan/menyembunyikan skor kemiripan.
  - Menambahkan tombol penilaian **👍 Jawaban membantu** dan **👎 Kurang tepat** di bawah setiap jawaban yang langsung memperbarui kolom `penilaian` di `logs/chat_log.csv`.
  - Menambahkan sidebar berisi metrik jumlah dokumen & chunk, tombol **🔄 Ingest Ulang Dokumen**, dan catatan verifikasi ke staf prodi.

### Tahap 5 — Evaluasi (Bab III & IV) & Dokumentasi
- Membuat [eval/dataset_uji.csv](eval/dataset_uji.csv) berisi 30 baris uji (24 pertanyaan dalam dokumen dengan *placeholder* untuk diisi dari dokumen asli + 6 pertanyaan di luar dokumen).
- Membuat [eval/evaluate.py](eval/evaluate.py) untuk menjalankan 30 pertanyaan uji, mencatat metadata konfigurasi ke `eval/ringkasan_evaluasi.txt`, menyimpan hasil ke `eval/hasil_evaluasi.csv`, dan menghitung metrik (`--hitung`: akurasi ketat, akurasi berbobot, tingkat penolakan benar, dan jumlah halusinasi).
- Membuat [eval/kuesioner_likert.md](eval/kuesioner_likert.md) dengan skala Likert 1–5 (aspek Akurasi, Relevansi, Kemudahan Penggunaan) + pertanyaan terbuka + rumus persentase kelayakan.
- Membuat [README.md](README.md) lengkap dengan cara instalasi, panduan penggunaan, dan diagram alur sistem dalam format Mermaid.

### Kemudahan Eksekusi Lokal & Persiapan Deploy (Hugging Face Spaces)
- Membuat [jalankan.bat](jalankan.bat) untuk menjalankan proyek sekali klik (aktivasi `venv`, cek `.env` & `GEMINI_API_KEY` tanpa mencetak isinya, auto-ingest jika database kosong, jalankan Streamlit, dan `pause` di seluruh jalur error).
- Memperbarui [src/config.py](src/config.py) dengan fungsi `ambil_konfigurasi(...)` yang mendukung `.env` lokal maupun `st.secrets` / environment variable di server.
- Memperbarui [app.py](app.py) dengan fitur:
  - Auto-ingest saat *startup* jika koleksi ChromaDB kosong dan file di `docs/` tersedia.
  - Perlindungan kata sandi akses opsional (`APP_PASSWORD`).
  - Pembatasan jumlah pertanyaan per sesi (`MAX_QUESTIONS_PER_SESSION = 20`).
- Menambahkan header YAML Hugging Face Spaces pada [README.md](README.md), memperbarui [.gitignore](.gitignore) (mengecualikan `.env`, `.streamlit/secrets.toml`, `logs/*.csv`), dan membuat panduan [DEPLOY.md](DEPLOY.md).

---

## 3. Hasil Pengujian & Perbaikan Hari Ini
- **Instalasi Lingkungan:** `Python 3.11.9`, `venv` dibuat, seluruh dependensi di `requirements.txt` berhasil terinstal tanpa error.
- **Konfigurasi `.env`:** Sudah dibuat dan diisi oleh pengguna (`GEMINI_API_KEY` terdeteksi).
- **Verifikasi Server (`jalankan.bat`):**
  - Model embedding `paraphrase-multilingual-MiniLM-L12-v2` berhasil diunduh ke *cache* lokal.
  - Server Streamlit berhasil menyala di `http://localhost:8501` dan lolos *health check* (`/_stcore/health` membalas `ok`, HTTP 200).
- **Perbaikan Bug Koleksi ChromaDB Kosong (`src/rag.py`):**
  - **Masalah:** Sebelumnya, saat koleksi `tanyati_docs` belum dibuat atau `data/chroma_db` kosong, muncul pesan teknis `Collection [tanyati_docs] does not exist`.
  - **Perbaikan:** Menambahkan `PESAN_BASIS_KOSONG` dan pengecekan `self.info_koleksi() == 0` sebelum *retrieval*, sehingga sistem mengembalikan pesan ramah (`"Basis pengetahuan masih kosong. Masukkan dokumen ke folder docs/ lalu klik Ingest Ulang Dokumen di sidebar."`) dengan `status = "error"` di `logs/chat_log.csv`.
  - **Hasil Uji:** Diuji dengan menghapus `data/chroma_db` lalu menjalankan `python -m src.test_rag "Kapan jadwal pengisian KRS?"` — output dan log CSV sesuai dengan perbaikan.

---

## 4. Status Saat Ini & Langkah Berikutnya (To-Do)
- [ ] **Isi Folder `docs/`:** Masukkan dokumen resmi Prodi D3 Teknologi Informasi USU (`.pdf`, `.docx`, atau `.txt`), lalu jalankan ingest (otomatis via `jalankan.bat` atau tombol di sidebar Streamlit).
- [ ] **Lengkapi `eval/dataset_uji.csv`:** Ganti 24 *placeholder* `[ISI_...]` dengan pertanyaan dan kunci jawaban dari dokumen resmi prodi.
- [ ] **Jalankan Evaluasi Bab IV:** Eksekusi `python -m eval.evaluate`, lakukan penilaian manual pada `eval/hasil_evaluasi.csv`, lalu hitung metrik dengan `python -m eval.evaluate --hitung`.
- [ ] **Sebarkan Kuesioner:** Gunakan [eval/kuesioner_likert.md](eval/kuesioner_likert.md) untuk pengujian oleh mahasiswa.
- [ ] **Deploy Online (Opsional):** Ikuti panduan pada [DEPLOY.md](DEPLOY.md) untuk mengunggah ke Hugging Face Spaces.

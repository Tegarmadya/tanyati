# TanyaTI — Chatbot Akademik D3 Teknologi Informasi USU

Prototipe asisten tanya-jawab akademik berbasis **Retrieval-Augmented Generation (RAG)** untuk mahasiswa Program Studi D3 Teknologi Informasi Universitas Sumatera Utara (USU). TanyaTI menjawab pertanyaan seputar KRS, jadwal kuliah, prosedur praktik kerja, dan kalender akademik **hanya berdasarkan dokumen resmi prodi** yang diunggah ke folder `docs/`.

---

## Fitur Utama
- **Berbasis Dokumen Resmi (RAG):** Menggunakan ChromaDB lokal dan model embedding multibahasa `paraphrase-multilingual-MiniLM-L12-v2` yang mendukung bahasa Indonesia.
- **Sumber Terverifikasi:** Setiap jawaban menyertakan nama dokumen dan nomor halaman sumber.
- **Anti-Halusinasi & Penolakan Sopan:** Jika skor kemiripan di bawah ambang (`SIMILARITY_THRESHOLD`), LLM tidak dipanggil dan sistem langsung menolak secara sopan sambil menyarankan menghubungi staf prodi.
- **Antarmuka Web Streamlit:** Dilengkapi riwayat chat sesi, expander sumber & skor kemiripan, tombol penilaian pengguna, serta fitur ingest ulang dokumen.
- **Logging & Evaluasi Lengkap:** Setiap interaksi tercatat di `logs/chat_log.csv`, disertai skrip evaluasi 30 soal dan template kuesioner Likert 1–5.

---

## Struktur Proyek

```text
├── docs/                   # Dokumen resmi prodi (PDF, DOCX, TXT)
├── data/chroma_db/         # Vector store lokal ChromaDB
├── logs/                   # Log interaksi chat_log.csv
├── eval/
│   ├── dataset_uji.csv     # 30 pertanyaan uji (24 dalam dokumen, 6 luar dokumen)
│   ├── evaluate.py         # Skrip evaluasi & perhitungan metrik
│   └── kuesioner_likert.md # Template kuesioner Likert 1–5 untuk responden
├── src/
│   ├── config.py           # Konfigurasi model, path, threshold, dan .env
│   ├── ingest.py           # Ekstraksi dokumen, chunking, & upsert ke ChromaDB
│   ├── rag.py              # Pipeline retrieve, threshold gate, & generate Gemini
│   ├── logger.py           # Pencatatan & pembaruan penilaian di CSV
│   ├── test_retrieve.py    # Uji retrieval (tanpa LLM)
│   └── test_rag.py         # Uji RAG satu pertanyaan via CLI
├── app.py                  # Antarmuka web Streamlit
├── .env.example            # Template environment variables
└── requirements.txt        # Daftar dependensi Python
```

---

## Cara Instalasi

1. **Pastikan Python 3.11+ sudah terpasang**, lalu buat dan aktifkan *virtual environment*:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. **Instal seluruh dependensi:**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Konfigurasi API Key:**
   Salin `.env.example` menjadi `.env`, lalu isi `GEMINI_API_KEY` (gratis melalui [Google AI Studio](https://aistudio.google.com/)):
   ```powershell
   Copy-Item .env.example .env
   ```

---

## Cara Penggunaan

### 1. Ingest Dokumen Resmi
Masukkan file `.pdf`, `.docx`, atau `.txt` resmi prodi ke dalam folder `docs/`, lalu jalankan:
```powershell
python -m src.ingest
```

### 2. Menjalankan Antarmuka Web (Streamlit)
```powershell
streamlit run app.py
```

### 3. Pengujian & Evaluasi (Bab III & IV)
1. Isi pertanyaan dan kunci jawaban asli pada [eval/dataset_uji.csv](eval/dataset_uji.csv).
2. Jalankan skrip evaluasi:
   ```powershell
   python -m eval.evaluate
   ```
3. Isi kolom `penilaian_manual` (`benar` / `sebagian` / `salah`) dan `halusinasi` (`ya` / `tidak`) pada `eval/hasil_evaluasi.csv`, lalu hitung metrik akhir:
   ```powershell
   python -m eval.evaluate --hitung
   ```

---

## Diagram Alur Sistem (Untuk Bab III)

```mermaid
flowchart TD
    subgraph P1["1. Tahap Ingest Dokumen (Offline)"]
        A["Dokumen Resmi Prodi<br/>(PDF, DOCX, TXT di docs/)"] --> B["Ekstraksi Teks & Metadata<br/>(Nama File, Halaman)"]
        B --> C["Chunking Teks<br/>(±500 Token, Overlap 250 Karakter)"]
        C --> D["Embedding Multibahasa<br/>(MiniLM-L12-v2)"]
        D --> E[("Vector Store Lokal<br/>(ChromaDB)")]
    end

    subgraph P2["2. Tahap Tanya-Jawab RAG (Online)"]
        F["Pertanyaan Mahasiswa<br/>(Streamlit UI)"] --> G["Embedding Pertanyaan"]
        G --> H["Retrieval Top-K=4 Chunk<br/>(Cosine Similarity)"]
        E -.-> H
        H --> I{"Skor Teratas >=<br/>SIMILARITY_THRESHOLD?"}
        I -- Tidak --> J["Penolakan Sopan:<br/>Info Tidak Ditemukan &<br/>Sarankan Hubungi Staf Prodi"]
        I -- Ya --> K["Susun Prompt Ketat + Konteks<br/>(Temperature 0.1)"]
        K --> L["Google Gemini API<br/>(gemini-2.5-flash)"]
        L --> M["Jawaban + Sumber Dokumen<br/>& Halaman"]
        J --> N["Catat ke logs/chat_log.csv<br/>& Tampilkan di UI"]
        M --> N
    end
```

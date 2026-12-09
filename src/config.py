"""
Konfigurasi terpusat untuk prototipe chatbot akademik TanyaTI.
Membaca pengaturan sensitif (seperti API key) dari file .env.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Menentukan direktori root proyek secara otomatis
BASE_DIR = Path(__file__).resolve().parent.parent

# Memuat variabel lingkungan dari file .env di root proyek (untuk penggunaan lokal)
load_dotenv(BASE_DIR / ".env")


def ambil_konfigurasi(nama: str, default: str = "") -> str:
    """
    Membaca nilai konfigurasi dari environment variable / .env terlebih dahulu,
    lalu fallback ke st.secrets (untuk deployment di Hugging Face / Streamlit Cloud).
    """
    nilai = os.getenv(nama, "").strip()
    if nilai:
        return nilai
    try:
        import streamlit as st
        if nama in st.secrets:
            return str(st.secrets[nama]).strip()
    except Exception:
        pass
    return default

# Direktori penyimpanan data, dokumen, dan log
DOCS_DIR = BASE_DIR / "docs"
CHROMA_DIR = BASE_DIR / "data" / "chroma_db"
LOGS_DIR = BASE_DIR / "logs"
LOG_FILE = LOGS_DIR / "chat_log.csv"

# Nama koleksi di ChromaDB
COLLECTION_NAME = "tanyati_docs"

# Pengaturan pemecahan teks (chunking)
# ±500 token setara sekitar 1800-2000 karakter untuk teks bahasa Indonesia
CHUNK_SIZE = 1800
CHUNK_OVERLAP = 250

# Jumlah potongan dokumen teratas yang diambil saat retrieval
TOP_K = 4

# Ambang batas skor kemiripan minimum (cosine similarity, rentang 0.0 - 1.0)
# Jika skor chunk teratas di bawah nilai ini, LLM tidak dipanggil (langsung ditolak sopan)
SIMILARITY_THRESHOLD = 0.70

# Model embedding via Google Gemini API (mendukung bahasa Indonesia & ringan untuk cloud)
EMBEDDING_MODEL = ambil_konfigurasi(
    "EMBEDDING_MODEL",
    "gemini-embedding-001",
)

# Konfigurasi LLM (Google Gemini API)
GEMINI_API_KEY = ambil_konfigurasi("GEMINI_API_KEY", "")
GEMINI_MODEL = ambil_konfigurasi("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Temperature rendah (0.0 - 0.2) agar jawaban konsisten dan faktual untuk pengujian
TEMPERATURE = 0.1

# Perlindungan deployment:
# Password akses sederhana (kosongkan jika ingin akses terbuka tanpa password)
APP_PASSWORD = ambil_konfigurasi("APP_PASSWORD", "")

# Batas maksimum pertanyaan per sesi pengguna untuk melindungi kuota API
MAX_QUESTIONS_PER_SESSION = 20

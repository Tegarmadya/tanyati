@echo off
setlocal
chcp 65001 >nul

echo ==========================================
echo   Menjalankan TanyaTI (Asisten Akademik)
echo ==========================================

REM 1. Cek dan aktifkan virtual environment
if not exist "venv\Scripts\activate.bat" (
    echo [GAGAL] Folder venv tidak ditemukan.
    echo Buat terlebih dahulu dengan perintah: python -m venv venv
    echo Lalu instal dependensi: pip install -r requirements.txt
    pause
    exit /b 1
)
call "venv\Scripts\activate.bat"

REM 2. Cek file .env ada
if not exist ".env" (
    echo [GAGAL] File .env tidak ditemukan.
    echo Salin .env.example menjadi .env lalu isi GEMINI_API_KEY Anda.
    pause
    exit /b 1
)

REM 3. Cek GEMINI_API_KEY terisi tanpa mencetak isinya
python -c "from src.config import GEMINI_API_KEY; import sys; sys.exit(0 if GEMINI_API_KEY and GEMINI_API_KEY != 'masukkan_api_key_gemini_anda_di_sini' else 1)"
if errorlevel 1 (
    echo [GAGAL] GEMINI_API_KEY di file .env masih kosong atau belum diganti.
    echo Silakan buka file .env dan masukkan API key Google Gemini Anda.
    pause
    exit /b 1
)

REM 4. Jalankan ingest otomatis jika koleksi ChromaDB masih kosong
python -c "from src.rag import TanyaTIRAG; import sys; sys.exit(0 if TanyaTIRAG().info_koleksi() > 0 else 1)"
if errorlevel 1 (
    echo [INFO] Database ChromaDB masih kosong. Menjalankan ingest dokumen...
    python -m src.ingest
    if errorlevel 1 (
        echo [GAGAL] Proses ingest dokumen gagal. Periksa file di folder docs/.
        pause
        exit /b 1
    )
)

REM 5. Jalankan aplikasi Streamlit
echo [OK] Membuka TanyaTI di browser (http://localhost:8501)...
streamlit run app.py
if errorlevel 1 (
    echo [GAGAL] Server Streamlit berhenti dengan error. Periksa pesan di atas.
    pause
    exit /b 1
)

"""
Modul ingest dokumen untuk TanyaTI.
Membaca file PDF, DOCX, dan TXT dari folder docs/, memecahnya menjadi chunk,
menghasilkan embedding menggunakan Google Gemini API, dan menyimpannya
ke ChromaDB secara idempoten (aman dijalankan berulang tanpa duplikasi).
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Tuple

import chromadb
from docx import Document as DocxDocument
from google import genai
from google.genai import types as genai_types
from pypdf import PdfReader

from src.config import (
    CHROMA_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    DOCS_DIR,
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
)

# Ekstensi file yang didukung oleh sistem
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def buat_id_chunk(nama_file: str, indeks_chunk: int) -> str:
    """Membuat ID unik dan deterministik dari hash nama file dan indeks chunk."""
    hash_nama = hashlib.sha256(nama_file.encode("utf-8")).hexdigest()[:16]
    return f"{hash_nama}_{indeks_chunk}"


def pecah_teks(teks: str, ukuran: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """
    Memecah teks panjang menjadi beberapa potongan (chunk) dengan overlap.
    Berusaha memotong pada batas spasi/baris baru agar kata tidak terpotong.
    """
    teks_bersih = " ".join(teks.split())
    if not teks_bersih:
        return []

    if len(teks_bersih) <= ukuran:
        return [teks_bersih]

    chunks: List[str] = []
    mulai = 0
    panjang = len(teks_bersih)

    while mulai < panjang:
        akhir = min(mulai + ukuran, panjang)

        # Jika belum di akhir teks, cari spasi terdekat agar tidak memotong kata
        if akhir < panjang:
            batas_spasi = teks_bersih.rfind(" ", mulai + int(ukuran * 0.7), akhir)
            if batas_spasi != -1:
                akhir = batas_spasi

        potongan = teks_bersih[mulai:akhir].strip()
        if potongan:
            chunks.append(potongan)

        if akhir >= panjang:
            break

        # Geser posisi awal mundur sebesar overlap untuk menjaga konteks antar chunk
        mulai = max(akhir - overlap, mulai + 1)

    return chunks


def baca_pdf(path_file: Path) -> List[Tuple[int, str]]:
    """Membaca PDF per halaman. Mengembalikan list pasangan (nomor_halaman, teks)."""
    reader = PdfReader(str(path_file))
    hasil: List[Tuple[int, str]] = []
    for nomor_hal, halaman in enumerate(reader.pages, start=1):
        teks = halaman.extract_text() or ""
        if teks.strip():
            hasil.append((nomor_hal, teks))
    return hasil


def baca_docx(path_file: Path) -> List[Tuple[int, str]]:
    """Membaca file DOCX (paragraf dan tabel). Nomor halaman diset 0 (tidak berhalaman)."""
    doc = DocxDocument(str(path_file))
    bagian_teks: List[str] = [p.text for p in doc.paragraphs if p.text.strip()]

    # Ekstrak juga isi tabel jika ada (sering berisi jadwal atau syarat SKS)
    for tabel in doc.tables:
        for baris in tabel.rows:
            sel_teks = [sel.text.strip() for sel in baris.cells if sel.text.strip()]
            if sel_teks:
                bagian_teks.append(" | ".join(sel_teks))

    teks_gabungan = "\n".join(bagian_teks)
    return [(0, teks_gabungan)] if teks_gabungan.strip() else []


def baca_txt(path_file: Path) -> List[Tuple[int, str]]:
    """Membaca file TXT dengan encoding UTF-8. Nomor halaman diset 0."""
    teks = path_file.read_text(encoding="utf-8", errors="replace")
    return [(0, teks)] if teks.strip() else []


def ekstrak_dokumen(path_file: Path) -> List[Tuple[int, str]]:
    """Memilih fungsi pembaca yang sesuai berdasarkan ekstensi file."""
    ekstensi = path_file.suffix.lower()
    if ekstensi == ".pdf":
        return baca_pdf(path_file)
    if ekstensi == ".docx":
        return baca_docx(path_file)
    if ekstensi == ".txt":
        return baca_txt(path_file)
    raise ValueError(f"Ekstensi tidak didukung: {ekstensi}")


def jalankan_ingest() -> Dict[str, object]:
    """
    Menjalankan proses ingest seluruh dokumen di DOCS_DIR ke ChromaDB.
    Mengembalikan ringkasan jumlah dokumen, chunk, dan file yang gagal dibaca.
    """
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    # Kumpulkan seluruh file yang didukung di folder docs/
    daftar_file = sorted(
        f for f in DOCS_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not daftar_file:
        print(f"Tidak ada file PDF/DOCX/TXT ditemukan di: {DOCS_DIR}")
        return {"dokumen_sukses": 0, "total_chunk": 0, "file_gagal": []}

    if not GEMINI_API_KEY or GEMINI_API_KEY == "masukkan_api_key_gemini_anda_di_sini":
        raise ValueError(
            "GEMINI_API_KEY belum diatur di file .env atau Secrets. "
            "Diperlukan untuk membuat embedding dokumen."
        )

    print(f"Menggunakan model embedding Gemini API: {EMBEDDING_MODEL} ...")
    klien_gemini = genai.Client(api_key=GEMINI_API_KEY)

    # Inisialisasi ChromaDB lokal dengan metrik cosine similarity
    klien_chroma = chromadb.PersistentClient(path=str(CHROMA_DIR))
    koleksi = klien_chroma.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    dokumen_sukses = 0
    total_chunk = 0
    file_gagal: List[Tuple[str, str]] = []

    for path_file in daftar_file:
        nama_file = path_file.name
        try:
            halaman_teks = ekstrak_dokumen(path_file)
            if not halaman_teks:
                file_gagal.append((nama_file, "File kosong atau teks tidak dapat diekstrak"))
                continue

            ids_file: List[str] = []
            teks_file: List[str] = []
            meta_file: List[Dict[str, object]] = []

            indeks_chunk = 0
            for nomor_hal, teks_hal in halaman_teks:
                potongan_list = pecah_teks(teks_hal)
                for potongan in potongan_list:
                    ids_file.append(buat_id_chunk(nama_file, indeks_chunk))
                    teks_file.append(potongan)
                    meta_file.append(
                        {
                            "source": nama_file,
                            "page": nomor_hal,
                            "chunk_index": indeks_chunk,
                        }
                    )
                    indeks_chunk += 1

            if not teks_file:
                file_gagal.append((nama_file, "Tidak ada chunk yang dihasilkan"))
                continue

            # Hitung embedding per batch via Gemini API dengan task_type RETRIEVAL_DOCUMENT
            vektor: List[List[float]] = []
            for i in range(0, len(teks_file), 50):
                resp = klien_gemini.models.embed_content(
                    model=EMBEDDING_MODEL,
                    contents=teks_file[i : i + 50],
                    config=genai_types.EmbedContentConfig(
                        task_type="RETRIEVAL_DOCUMENT",
                    ),
                )
                vektor.extend(list(e.values) for e in resp.embeddings)

            # Upsert per batch agar aman untuk dokumen berukuran besar & bebas duplikat
            ukuran_batch = 100
            for i in range(0, len(ids_file), ukuran_batch):
                koleksi.upsert(
                    ids=ids_file[i : i + ukuran_batch],
                    documents=teks_file[i : i + ukuran_batch],
                    embeddings=vektor[i : i + ukuran_batch],
                    metadatas=meta_file[i : i + ukuran_batch],
                )

            dokumen_sukses += 1
            total_chunk += len(ids_file)
            print(f"[OK] {nama_file} -> {len(ids_file)} chunk disimpan.")

        except Exception as err:
            file_gagal.append((nama_file, str(err)))
            print(f"[GAGAL] {nama_file}: {err}")

    # Tampilkan ringkasan akhir proses ingest
    print("\n=== RINGKASAN INGEST ===")
    print(f"Jumlah dokumen berhasil : {dokumen_sukses}")
    print(f"Jumlah chunk diproses   : {total_chunk}")
    print(f"Total chunk di ChromaDB : {koleksi.count()}")
    print(f"Jumlah file gagal       : {len(file_gagal)}")
    if file_gagal:
        print("Daftar file gagal dibaca:")
        for nama, alasan in file_gagal:
            print(f"  - {nama}: {alasan}")

    return {
        "dokumen_sukses": dokumen_sukses,
        "total_chunk": total_chunk,
        "file_gagal": file_gagal,
    }


if __name__ == "__main__":
    jalankan_ingest()

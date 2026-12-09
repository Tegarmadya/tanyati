"""
Skrip uji coba retrieval (tanpa LLM generate) untuk memverifikasi hasil ingest di ChromaDB.
Menampilkan 4 chunk teratas beserta metadata sumber dan skor kemiripan (cosine similarity).
"""

import sys

from src.config import TOP_K
from src.rag import TanyaTIRAG


def uji_retrieval(pertanyaan: str, top_k: int = TOP_K) -> None:
    """Mencari dan mencetak top_k chunk paling relevan untuk sebuah pertanyaan."""
    rag = TanyaTIRAG()
    if rag.info_koleksi() == 0:
        print("Database ChromaDB belum ditemukan atau kosong. Jalankan `python -m src.ingest` terlebih dahulu.")
        return

    chunks = rag.retrieve(pertanyaan, top_k=top_k)

    print(f"\nPertanyaan: {pertanyaan}")
    print(f"Menampilkan {len(chunks)} chunk teratas:\n" + "=" * 60)

    for urutan, item in enumerate(chunks, start=1):
        teks = item["teks"]
        meta = item["meta"]
        skor_kemiripan = item["skor"]
        sumber = meta.get("source", "tidak diketahui")
        halaman = meta.get("page", 0)
        indeks = meta.get("chunk_index", 0)

        info_hal = f"Hal. {halaman}" if halaman and int(halaman) > 0 else "Non-halaman"
        print(
            f"[{urutan}] Skor Kemiripan: {skor_kemiripan:.4f} | "
            f"Sumber: {sumber} ({info_hal}, Chunk #{indeks})"
        )
        print(f"Isi: {teks[:400]}{'...' if len(teks) > 400 else ''}")
        print("-" * 60)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        tanya = " ".join(sys.argv[1:])
    else:
        tanya = input("Masukkan pertanyaan uji: ").strip()

    if tanya:
        uji_retrieval(tanya)
    else:
        print("Pertanyaan tidak boleh kosong.")

"""
Skrip CLI untuk menguji alur lengkap RAG (Retrieval + Generate + Log CSV)
untuk satu pertanyaan sebelum masuk ke tahap antarmuka Streamlit.
"""

import sys

from src.config import LOG_FILE, SIMILARITY_THRESHOLD
from src.rag import TanyaTIRAG


def main() -> None:
    if len(sys.argv) > 1:
        pertanyaan = " ".join(sys.argv[1:])
    else:
        pertanyaan = input("Masukkan pertanyaan untuk TanyaTI: ").strip()

    if not pertanyaan:
        print("Pertanyaan tidak boleh kosong.")
        return

    rag = TanyaTIRAG()
    hasil = rag.tanya(pertanyaan)

    print("\n" + "=" * 60)
    print(f"Pertanyaan   : {pertanyaan}")
    print(f"Status       : {hasil['status'].upper()}")
    print(f"Skor Teratas : {hasil['skor_teratas']:.4f} (Ambang: {SIMILARITY_THRESHOLD})")
    print(f"Sumber       : {', '.join(hasil['sumber']) if hasil['sumber'] else '-'}")
    print("-" * 60)
    print("Jawaban:")
    print(hasil["jawaban"])
    print("=" * 60)
    print(f"Log tersimpan ke: {LOG_FILE}")


if __name__ == "__main__":
    main()

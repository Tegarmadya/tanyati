"""
Skrip evaluasi otomatis & perhitungan metrik untuk TanyaTI (Bab III & IV).

Cara pakai:
1. Isi pertanyaan dan kunci jawaban asli pada eval/dataset_uji.csv.
2. Jalankan pengujian seluruh pertanyaan:
   python -m eval.evaluate
3. Isi kolom 'penilaian_manual' (benar / sebagian / salah) dan 'halusinasi' (ya / tidak)
   pada file eval/hasil_evaluasi.csv yang terbuka.
4. Hitung metrik akhir:
   python -m eval.evaluate --hitung
"""

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from src.config import (
    BASE_DIR,
    EMBEDDING_MODEL,
    GEMINI_MODEL,
    SIMILARITY_THRESHOLD,
    TEMPERATURE,
    TOP_K,
)
from src.rag import TanyaTIRAG

EVAL_DIR = BASE_DIR / "eval"
DATASET_PATH = EVAL_DIR / "dataset_uji.csv"
HASIL_PATH = EVAL_DIR / "hasil_evaluasi.csv"
RINGKASAN_PATH = EVAL_DIR / "ringkasan_evaluasi.txt"

KOLOM_HASIL = [
    "id",
    "pertanyaan",
    "kategori",
    "bisa_dijawab",
    "jawaban_kunci",
    "dokumen_sumber_kunci",
    "jawaban_chatbot",
    "sumber_chatbot",
    "skor_teratas",
    "status_sistem",
    "penilaian_manual",
    "halusinasi",
    "catatan_penilai",
]


def buka_file_otomatis(path_file: Path) -> None:
    """Membuka file CSV dengan aplikasi default OS (mis. Excel) untuk penilaian manual."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path_file))  # type: ignore[attr-defined]
    except Exception as err:
        print(f"Info: tidak dapat membuka file otomatis ({err}). Buka manual di: {path_file}")


def jalankan_pengujian(buka_file: bool = True) -> None:
    """Menjalankan seluruh pertanyaan di dataset_uji.csv melalui TanyaTIRAG."""
    if not DATASET_PATH.exists():
        print(f"Dataset uji tidak ditemukan di: {DATASET_PATH}")
        return

    with open(DATASET_PATH, mode="r", encoding="utf-8-sig", newline="") as f:
        baris_uji = list(csv.DictReader(f))

    if not baris_uji:
        print("Dataset uji kosong.")
        return

    # Peringatkan pengguna jika masih ada placeholder yang belum diisi dari dokumen asli
    jumlah_placeholder = sum(
        1 for b in baris_uji if "[ISI_" in b.get("pertanyaan", "") or "[ISI_" in b.get("jawaban_kunci", "")
    )
    if jumlah_placeholder > 0:
        print(
            f"PERINGATAN: Ditemukan {jumlah_placeholder} baris yang masih berisi placeholder '[ISI_...]'. "
            "Untuk hasil evaluasi valid, pastikan Anda mengisi pertanyaan & kunci jawaban dari dokumen asli."
        )

    rag = TanyaTIRAG()
    tanggal_uji = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    hasil_list: List[Dict[str, str]] = []

    print(
        f"Memulai evaluasi {len(baris_uji)} pertanyaan...\n"
        f"Model: {GEMINI_MODEL} | Threshold: {SIMILARITY_THRESHOLD} | Top-K: {TOP_K}"
    )

    for idx, baris in enumerate(baris_uji, start=1):
        pertanyaan = baris.get("pertanyaan", "").strip()
        if not pertanyaan:
            continue

        print(f"[{idx}/{len(baris_uji)}] Menguji ID {baris.get('id', idx)}...")
        respons = rag.tanya(pertanyaan, catat_ke_csv=False)

        sumber_str = "; ".join(respons["sumber"]) if respons["sumber"] else "-"
        hasil_list.append(
            {
                "id": baris.get("id", str(idx)),
                "pertanyaan": pertanyaan,
                "kategori": baris.get("kategori", "-"),
                "bisa_dijawab": baris.get("bisa_dijawab", "ya").strip().lower(),
                "jawaban_kunci": baris.get("jawaban_kunci", ""),
                "dokumen_sumber_kunci": baris.get("dokumen_sumber", ""),
                "jawaban_chatbot": respons["jawaban"],
                "sumber_chatbot": sumber_str,
                "skor_teratas": f"{respons['skor_teratas']:.4f}",
                "status_sistem": respons["status"],
                "penilaian_manual": "",
                "halusinasi": "",
                "catatan_penilai": "",
            }
        )

    with open(HASIL_PATH, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=KOLOM_HASIL)
        writer.writeheader()
        writer.writerows(hasil_list)

    # Simpan metadata konfigurasi pengujian agar eksperimen dapat diulang (reproducible)
    info_konfig = (
        f"=== METADATA PENGUJIAN TANYATI ===\n"
        f"Tanggal Pengujian     : {tanggal_uji}\n"
        f"Model LLM             : {GEMINI_MODEL}\n"
        f"Model Embedding       : {EMBEDDING_MODEL}\n"
        f"SIMILARITY_THRESHOLD  : {SIMILARITY_THRESHOLD}\n"
        f"TOP_K                 : {TOP_K}\n"
        f"TEMPERATURE           : {TEMPERATURE}\n"
        f"Total Pertanyaan      : {len(hasil_list)}\n"
    )
    RINGKASAN_PATH.write_text(info_konfig, encoding="utf-8")

    print("\n" + info_konfig)
    print(f"Hasil mentah tersimpan ke: {HASIL_PATH}")
    print(
        "Langkah berikutnya:\n"
        "1. Isi kolom 'penilaian_manual' (benar / sebagian / salah) dan 'halusinasi' (ya / tidak).\n"
        "2. Simpan file CSV, lalu jalankan: python -m eval.evaluate --hitung"
    )

    if buka_file:
        buka_file_otomatis(HASIL_PATH)


def hitung_metrik() -> None:
    """Menghitung metrik akurasi, penolakan benar, dan halusinasi dari hasil_evaluasi.csv."""
    if not HASIL_PATH.exists():
        print(f"File hasil evaluasi belum ada: {HASIL_PATH}. Jalankan `python -m eval.evaluate` dulu.")
        return

    with open(HASIL_PATH, mode="r", encoding="utf-8-sig", newline="") as f:
        baris_hasil = list(csv.DictReader(f))

    if not baris_hasil:
        print("File hasil evaluasi kosong.")
        return

    in_scope = [b for b in baris_hasil if b.get("bisa_dijawab", "").strip().lower() == "ya"]
    out_scope = [b for b in baris_hasil if b.get("bisa_dijawab", "").strip().lower() == "tidak"]

    benar = sum(1 for b in in_scope if b.get("penilaian_manual", "").strip().lower() == "benar")
    sebagian = sum(1 for b in in_scope if b.get("penilaian_manual", "").strip().lower() == "sebagian")
    salah = sum(1 for b in in_scope if b.get("penilaian_manual", "").strip().lower() == "salah")
    belum_dinilai = len(in_scope) - (benar + sebagian + salah)

    total_in = len(in_scope)
    akurasi_ketat = (benar / total_in * 100) if total_in > 0 else 0.0
    akurasi_berbobot = ((benar + 0.5 * sebagian) / total_in * 100) if total_in > 0 else 0.0

    # Penolakan benar: pertanyaan luar dokumen yang ditolak sistem atau dinilai benar oleh penilai
    total_out = len(out_scope)
    tolak_benar = sum(
        1
        for b in out_scope
        if b.get("status_sistem", "").strip().lower() == "ditolak"
        or b.get("penilaian_manual", "").strip().lower() == "benar"
    )
    tingkat_penolakan = (tolak_benar / total_out * 100) if total_out > 0 else 0.0

    jumlah_halusinasi = sum(
        1 for b in baris_hasil if b.get("halusinasi", "").strip().lower() == "ya"
    )
    persen_halusinasi = (jumlah_halusinasi / len(baris_hasil) * 100) if baris_hasil else 0.0

    laporan = (
        f"\n=== HASIL METRIK EVALUASI TANYATI ===\n"
        f"Konfigurasi: Model={GEMINI_MODEL}, Threshold={SIMILARITY_THRESHOLD}, Top-K={TOP_K}\n"
        f"1. Pertanyaan Bisa Dijawab (Total: {total_in})\n"
        f"   - Benar            : {benar}\n"
        f"   - Sebagian         : {sebagian}\n"
        f"   - Salah            : {salah}\n"
        f"   - Belum dinilai    : {belum_dinilai}\n"
        f"   - Akurasi Ketat    : {akurasi_ketat:.2f}%\n"
        f"   - Akurasi Berbobot : {akurasi_berbobot:.2f}% (benar=1, sebagian=0.5)\n\n"
        f"2. Pertanyaan Di Luar Dokumen (Total: {total_out})\n"
        f"   - Penolakan Benar  : {tolak_benar}/{total_out} ({tingkat_penolakan:.2f}%)\n\n"
        f"3. Halusinasi (Dari Total {len(baris_hasil)} Pertanyaan)\n"
        f"   - Jumlah Halusinasi: {jumlah_halusinasi} ({persen_halusinasi:.2f}%)\n"
    )

    print(laporan)

    # Gabungkan dengan metadata yang sudah tercatat sebelumnya
    isi_lama = RINGKASAN_PATH.read_text(encoding="utf-8") if RINGKASAN_PATH.exists() else ""
    RINGKASAN_PATH.write_text(isi_lama + laporan, encoding="utf-8")
    print(f"Ringkasan lengkap disimpan ke: {RINGKASAN_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Skrip Evaluasi TanyaTI")
    parser.add_argument(
        "--hitung",
        action="store_true",
        help="Hitung metrik dari hasil_evaluasi.csv yang sudah dinilai manual.",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Jangan buka file hasil_evaluasi.csv secara otomatis.",
    )
    args = parser.parse_args()

    if args.hitung:
        hitung_metrik()
    else:
        jalankan_pengujian(buka_file=not args.no_open)


if __name__ == "__main__":
    main()

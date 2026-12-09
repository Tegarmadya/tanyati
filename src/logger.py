"""
Modul pencatatan (logging) interaksi TanyaTI ke file CSV.
Digunakan untuk merekam riwayat tanya-jawab dan penilaian pengguna sebagai bahan pengujian.
"""

import csv
from datetime import datetime
from pathlib import Path
from typing import List

from src.config import LOG_FILE, LOGS_DIR

KOLOM_CSV = ["waktu", "pertanyaan", "jawaban", "sumber", "skor_teratas", "status", "penilaian"]


def _pastikan_header_csv(path_log: Path) -> List[dict]:
    """Membaca isi CSV yang ada; jika kolom 'penilaian' belum ada, tambahkan default '-'."""
    if not path_log.exists() or path_log.stat().st_size == 0:
        return []
    with open(path_log, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        baris_list = []
        for row in reader:
            baris_lengkap = {kol: row.get(kol, "-") for kol in KOLOM_CSV}
            baris_list.append(baris_lengkap)
        return baris_list


def catat_log(
    pertanyaan: str,
    jawaban: str,
    sumber: List[str],
    skor_teratas: float,
    status: str,
    penilaian: str = "-",
    path_log: Path = LOG_FILE,
) -> int:
    """
    Menyimpan satu baris log tanya-jawab ke file CSV.
    Mengembalikan indeks baris (0-based) agar kolom 'penilaian' dapat diperbarui nanti.
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    baris_lama = _pastikan_header_csv(path_log)

    waktu_sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sumber_str = "; ".join(sumber) if sumber else "-"

    baris_baru = {
        "waktu": waktu_sekarang,
        "pertanyaan": pertanyaan,
        "jawaban": jawaban,
        "sumber": sumber_str,
        "skor_teratas": f"{skor_teratas:.4f}",
        "status": status,
        "penilaian": penilaian,
    }
    baris_lama.append(baris_baru)

    with open(path_log, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=KOLOM_CSV)
        writer.writeheader()
        writer.writerows(baris_lama)

    return len(baris_lama) - 1


def perbarui_penilaian(indeks_baris: int, penilaian: str, path_log: Path = LOG_FILE) -> bool:
    """Memperbarui kolom 'penilaian' pada baris tertentu di file log CSV."""
    baris_list = _pastikan_header_csv(path_log)
    if indeks_baris < 0 or indeks_baris >= len(baris_list):
        return False

    baris_list[indeks_baris]["penilaian"] = penilaian
    with open(path_log, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=KOLOM_CSV)
        writer.writeheader()
        writer.writerows(baris_list)
    return True

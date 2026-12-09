"""
Antarmuka web Streamlit untuk chatbot akademik TanyaTI
Program Studi D3 Teknologi Informasi USU.
"""

import streamlit as st

from src.config import (
    APP_PASSWORD,
    DOCS_DIR,
    MAX_QUESTIONS_PER_SESSION,
    SIMILARITY_THRESHOLD,
)
from src.ingest import SUPPORTED_EXTENSIONS, jalankan_ingest
from src.logger import perbarui_penilaian
from src.rag import TanyaTIRAG

st.set_page_config(
    page_title="TanyaTI - Asisten Akademik D3 TI USU",
    page_icon="🎓",
    layout="centered",
)


@st.cache_resource(show_spinner="Menyiapkan koneksi basis pengetahuan...")
def inisialisasi_rag() -> TanyaTIRAG:
    """
    Memuat instance TanyaTIRAG sekali saja.
    Jika koleksi masih kosong namun dokumen di docs/ tersedia, jalankan ingest otomatis.
    """
    rag = TanyaTIRAG()
    if rag.info_koleksi() == 0 and hitung_dokumen_lokal() > 0:
        try:
            jalankan_ingest()
            rag.segarkan_koleksi()
        except Exception as err:
            st.warning(f"Auto-ingest saat startup gagal: {err}")
    return rag


def hitung_dokumen_lokal() -> int:
    """Menghitung jumlah file PDF/DOCX/TXT di folder docs/."""
    if not DOCS_DIR.exists():
        return 0
    return sum(
        1 for f in DOCS_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def tampilkan_detail_sumber(pesan: dict, tampilkan_skor: bool) -> None:
    """Menampilkan daftar sumber dokumen dan skor kemiripan di dalam expander."""
    sumber_list = pesan.get("sumber", [])
    chunks = pesan.get("chunks", [])
    skor_teratas = pesan.get("skor_teratas", 0.0)

    if not sumber_list and not tampilkan_skor:
        return

    with st.expander("Sumber Dokumen & Detail Pengujian"):
        if tampilkan_skor:
            st.caption(
                f"Skor kemiripan teratas: **{skor_teratas:.4f}** "
                f"(Ambang batas: {SIMILARITY_THRESHOLD})"
            )

        if sumber_list:
            st.markdown("**Dokumen rujukan:**")
            for s in sumber_list:
                st.markdown(f"- {s}")
        else:
            st.write("Tidak ada dokumen rujukan yang memenuhi ambang kemiripan.")

        if tampilkan_skor and chunks:
            st.markdown("**Potongan teks teratas (untuk verifikasi):**")
            for idx, c in enumerate(chunks, start=1):
                st.caption(
                    f"[{idx}] {c['sumber_label']} — Skor: {c['skor']:.4f}"
                )
                st.text(c["teks"][:250] + ("..." if len(c["teks"]) > 250 else ""))


def tampilkan_tombol_penilaian(idx_pesan: int, pesan: dict) -> None:
    """Menampilkan tombol penilaian 'Jawaban membantu' / 'Kurang tepat'."""
    indeks_log = pesan.get("indeks_log", -1)
    penilaian_saat_ini = pesan.get("penilaian")

    if penilaian_saat_ini:
        st.caption(f"Penilaian Anda: **{penilaian_saat_ini}** (tersimpan ke log)")
        return

    kol1, kol2, _ = st.columns([1.4, 1.4, 3.2])
    with kol1:
        if st.button("👍 Jawaban membantu", key=f"ok_{idx_pesan}"):
            pesan["penilaian"] = "Jawaban membantu"
            if indeks_log >= 0:
                perbarui_penilaian(indeks_log, "Jawaban membantu")
            st.rerun()
    with kol2:
        if st.button("👎 Kurang tepat", key=f"bad_{idx_pesan}"):
            pesan["penilaian"] = "Kurang tepat"
            if indeks_log >= 0:
                perbarui_penilaian(indeks_log, "Kurang tepat")
            st.rerun()


def cek_akses_password() -> bool:
    """Memeriksa password akses sederhana jika APP_PASSWORD diatur di secrets/.env."""
    if not APP_PASSWORD:
        return True
    if st.session_state.get("terautentikasi", False):
        return True

    st.title("🎓 TanyaTI")
    st.info("Aplikasi ini dilindungi kata sandi akses.")
    kata_sandi = st.text_input("Masukkan kata sandi akses:", type="password")
    if st.button("Masuk"):
        if kata_sandi == APP_PASSWORD:
            st.session_state.terautentikasi = True
            st.rerun()
        else:
            st.error("Kata sandi salah. Silakan coba lagi.")
    return False


def main() -> None:
    if not cek_akses_password():
        st.stop()

    rag = inisialisasi_rag()

    # --- Sidebar ---
    with st.sidebar:
        st.header("Pengaturan TanyaTI")

        jumlah_dok = hitung_dokumen_lokal()
        jumlah_chunk = rag.info_koleksi()

        st.metric("Dokumen di folder docs/", jumlah_dok)
        st.metric("Total chunk di ChromaDB", jumlah_chunk)

        if st.button("🔄 Ingest Ulang Dokumen", use_container_width=True):
            with st.spinner("Memproses dokumen di folder docs/..."):
                ringkasan = jalankan_ingest()
                rag.segarkan_koleksi()
            st.success(
                f"Selesai: {ringkasan['dokumen_sukses']} dokumen, "
                f"{ringkasan['total_chunk']} chunk diproses."
            )
            if ringkasan["file_gagal"]:
                st.warning(f"{len(ringkasan['file_gagal'])} file gagal dibaca.")
            st.rerun()

        st.divider()
        tampilkan_skor = st.toggle(
            "Tampilkan skor kemiripan",
            value=True,
            help="Berguna untuk pengujian akurasi dan kalibrasi ambang batas.",
        )

        st.divider()
        st.info(
            "**Catatan:** TanyaTI adalah prototipe asisten AI berbasis dokumen prodi. "
            "Jawaban chatbot dapat keliru; informasi akademik yang bersifat krusial "
            "tetap perlu dikonfirmasi ke staf Prodi D3 Teknologi Informasi USU."
        )

    # --- Area Utama ---
    st.title("🎓 TanyaTI")
    st.caption(
        "Chatbot Akademik Mahasiswa Program Studi D3 Teknologi Informasi USU"
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "jumlah_pertanyaan" not in st.session_state:
        st.session_state.jumlah_pertanyaan = 0

    # Pesan ramah jika database ChromaDB masih kosong
    if rag.info_koleksi() == 0:
        st.warning(
            "Basis pengetahuan masih kosong (belum ada dokumen yang di-ingest). "
            "Masukkan file PDF, DOCX, atau TXT resmi prodi ke folder `docs/`, "
            "lalu klik tombol **Ingest Ulang Dokumen** di sidebar."
        )

    # Tampilkan riwayat percakapan pada sesi ini
    for idx, pesan in enumerate(st.session_state.messages):
        with st.chat_message(pesan["role"]):
            st.markdown(pesan["content"])
            if pesan["role"] == "assistant":
                tampilkan_detail_sumber(pesan, tampilkan_skor)
                tampilkan_tombol_penilaian(idx, pesan)

    # Cek batas maksimum pertanyaan per sesi
    sisa_kuota = MAX_QUESTIONS_PER_SESSION - st.session_state.jumlah_pertanyaan
    if sisa_kuota <= 0:
        st.warning(
            f"Batas maksimum {MAX_QUESTIONS_PER_SESSION} pertanyaan per sesi telah tercapai. "
            "Muat ulang halaman (refresh) untuk memulai sesi baru."
        )
        return

    # Input pertanyaan mahasiswa
    pertanyaan = st.chat_input(
        f"Tanyakan seputar jadwal, KRS, praktik kerja, atau kalender akademik... (sisa {sisa_kuota})"
    )
    if pertanyaan:
        st.session_state.jumlah_pertanyaan += 1
        st.session_state.messages.append({"role": "user", "content": pertanyaan})
        with st.chat_message("user"):
            st.markdown(pertanyaan)

        with st.chat_message("assistant"):
            with st.spinner("Mencari jawaban di dokumen prodi..."):
                hasil = rag.tanya(pertanyaan)

            st.markdown(hasil["jawaban"])
            pesan_baru = {
                "role": "assistant",
                "content": hasil["jawaban"],
                "sumber": hasil["sumber"],
                "skor_teratas": hasil["skor_teratas"],
                "chunks": hasil["chunks"],
                "status": hasil["status"],
                "indeks_log": hasil.get("indeks_log", -1),
                "penilaian": None,
            }
            st.session_state.messages.append(pesan_baru)
            tampilkan_detail_sumber(pesan_baru, tampilkan_skor)
            tampilkan_tombol_penilaian(len(st.session_state.messages) - 1, pesan_baru)


if __name__ == "__main__":
    main()

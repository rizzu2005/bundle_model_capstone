"""Panduan APM berdasarkan tombol dan alur di App.jsx dan Chatbot.jsx."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Guide:
    match: str
    title: str
    steps: tuple[str, ...]
    note: str = ""

    def reply(self):
        steps = "\n".join(f"{index}. {step}" for index, step in enumerate(self.steps, 1))
        return "\n\n".join(part for part in (f"**{self.title}**", steps, self.note) if part)


SETTINGS = "Di Dashboard Status, buka **Kelola Siklus**, lalu pilih **Edit Pengaturan Siklus**."
STOCK = "Isi **Tanggal mulai siklus**, **Stok awal ayam (ekor)**, dan **Total pembelian ayam (Rp)**."
HISTORY = "Buka **Riwayat Prediksi** dari menu aplikasi."
DETAIL = "Klik ikon mata **Lihat Detail** pada kolom **Aksi** di baris siklus yang dipilih."
GRAPHS = "Di **Dashboard Status**, gulir ke **Grafik & Analisis Siklus**."
ADVISOR = "Buka **AI Business Advisor** dari menu aplikasi."

GUIDES = (
    Guide(r"\b(?:fitur|menu)\b.*\b(?:aplikasi|apm|tersedia|apa saja)\b|\bapa saja\b.*\bfitur\b",
          "Fitur aplikasi APM", (
              "**Dashboard Status** untuk mengatur siklus, mencatat pesanan, susut dan ayam mati, serta memantau stok dan grafik.",
              "**Riwayat Prediksi** untuk membuka detail siklus, mengganti nama siklus, mengarsipkan siklus yang selesai, dan mengunduh riwayat penjualan ke Excel.",
              "**AI Business Advisor** untuk bertanya tentang usaha atau meminta panduan penggunaan aplikasi.",
          )),
    Guide(r"\b(?:excel|xlsx|ekspor|export|download|unduh|mengunduh|di-download)\b",
          "Unduh riwayat penjualan ke Excel", (
              HISTORY,
              "Untuk satu siklus, klik ikon unduh pada kolom **Aksi** di baris siklus tersebut.",
              "Untuk semua riwayat yang tampil, atur pencarian atau filter sesuai kebutuhan, lalu klik **Ekspor Excel**.",
              "Buka file **riwayat-penjualan-apm.xlsx** dari unduhan browser.",
          )),
    Guide(r"\b(?:hapus|menghapus|bersihkan|kosongkan|reset)\b.*\b(?:percakapan|chat|chatbot)\b",
          "Hapus percakapan", (
              ADVISOR,
              "Klik **Hapus Percakapan**, lalu klik **Hapus Percakapan** lagi pada jendela konfirmasi. Pilih **Batal** untuk tetap menyimpan percakapan.",
          ), "Tombol aktif jika sesi sudah memiliki percakapan. Penghapusan hanya berlaku untuk percakapan sesi ini."),
    Guide(r"\b(?:hapus|menghapus|arsip|arsipkan|mengarsipkan)\b.*\b(?:riwayat|siklus)\b",
          "Arsipkan siklus dari riwayat", (
              HISTORY,
              "Klik ikon tempat sampah pada kolom **Aksi** di baris siklus yang sudah selesai.",
              "Pada konfirmasi **Hapus dari riwayat?**, pilih **Hapus**.",
          ), "Siklus aktif belum bisa diarsipkan. Pengarsipan menyembunyikan siklus dari daftar, sementara pesanan, catatan stok, dan prediksinya tetap tersimpan."),
    Guide(r"\b(?:edit|ubah|mengubah|ganti|mengganti)\b.*\bnama siklus\b|\bikon pensil\b",
          "Ganti nama siklus di riwayat", (
              HISTORY, "Klik ikon pensil pada kolom **Aksi**.",
              "Pada **Edit Siklus**, ubah **Nama siklus** dan klik **Simpan**.",
          ), "Nama siklus aktif maupun yang sudah selesai dapat diubah selama siklusnya masih tampil di riwayat dan memiliki ikon pensil yang aktif. Pengaturan stok dan pembelian siklus aktif tersedia di Dashboard Status."),
    Guide(r"\b(?:edit|ubah|koreksi|perbaiki|membetulkan|mengedit|mengubah|hapus|salah)\b.*\bpesanan\b|\bpesanan\b.*\bsalah\b",
          "Periksa pesanan yang salah", (
              "Di **Dashboard Status**, klik **Edit Pencatatan** untuk memeriksa **Pesanan seluruh siklus**.",
              "Untuk pesanan hari ini, Anda juga bisa membuka **Lihat Pesanan Hari Ini**.",
          ), "Pesanan yang sudah tersimpan belum bisa diedit atau dihapus dari aplikasi. Ikon pensil di Riwayat Prediksi hanya mengubah nama siklus."),
    Guide(r"\b(?:susut|ayam mati|kematian|tidak layak jual)\b",
          "Catat susut dan ayam mati", (
              "Di **Dashboard Status**, klik **Edit Pencatatan**, lalu **Susut dan ayam mati**.",
              "Pada **Catat Susut & Mati**, isi **Total susut siklus (kg)** dan **Total ayam mati / tidak layak jual (kg)**, lalu klik **Simpan**.",
          ), "Masukkan total untuk siklus tersebut. Pilihan ini tersedia saat pencatatan hari berjalan masih terbuka."),
    Guide(r"\b(?:selesai|selesaikan|menyelesaikan|lanjut|lanjutkan|melanjutkan)\b.*\b(?:hari|input|pencatatan)\b|\bhari berikutnya\b",
          "Selesaikan input hari ini", (
              "Pastikan stok awal sudah diatur dan periksa catatan hari ini di **Dashboard Status**.",
              "Klik **Selesai Input Hari Ini**, periksa ringkasannya, lalu klik **Ya, Selesai Input**.",
          ), "Hari 1 dan Hari 2 langsung dilanjutkan ke hari berikutnya. Setelah input Hari 3 selesai, siklus bisa ditutup."),
    Guide(r"\b(?:tutup|menutup|akhiri)\b.*\bsiklus\b|\bsiklus selesai\b",
          "Tutup siklus", (
              "Selesaikan input sampai **Hari 3** di **Dashboard Status**.",
              "Pilih **Kelola Siklus** → **Tutup Siklus**, atau klik **Siklus Selesai**.",
              "Klik **Konfirmasi** untuk menyimpan ringkasan ke **Riwayat Prediksi**.",
          ), "Untuk memulai lagi, isi pengaturan siklus baru. Stok dan pembelian perlu diisi kembali."),
    Guide(r"\b(?:grafik|chart|tren di (?:aplikasi|dashboard))\b",
          "Lihat dan baca grafik usaha", (
              GRAPHS,
              "Pilih **Siklus aktif** untuk melihat volume penjualan dan omzet per hari serta grafik **Stok aktual dan penyesuaian**.",
              "Untuk riwayat, pilih **Seluruh histori** atau rentang hari. Bandingkan garis pembelian dan penjualan dalam kg, harga jual dan harga beli dalam Rp/kg, serta stok akhir dan susut & mati.",
              "Arahkan penunjuk ke grafik untuk membaca angka pada periode tertentu. Pada grafik riwayat, Anda juga bisa memakai tombol panah ketika grafik sedang dipilih.",
          ), "Selisih harga beli dan harga jual di grafik membantu membaca perubahan harga. Laba usaha juga dipengaruhi oleh jumlah terjual dan catatan lainnya."),
    Guide(r"\b(?:apa arti|arti|maksud|artinya)\b.*\b(?:estimasi|prediksi)\b|\bestimasi hasil siklus\b.*\bartinya\b",
          "Arti Estimasi Hasil Siklus", (
              "**Estimasi Hasil Siklus** menunjukkan perkiraan hasil sampai akhir siklus berdasarkan data yang sudah dicatat.",
              "Baca status bersama persentase dan nominal perkiraan. Jika hasil belum tersedia, aplikasi menunggu data pencatatan yang diperlukan.",
              "Lihat ringkasannya di **Dashboard Status** atau buka tab **Hasil Prediksi** dari detail siklus di **Riwayat Prediksi**.",
          )),
    Guide(r"\b(?:ringkasan harian|ringkasan hari ini|penjualan hari ini)\b",
          "Lihat ringkasan harian", (
              "Di **Dashboard Status**, lihat kartu **Penjualan Hari Ini** untuk membaca omzet, berat, dan jumlah pesanan.",
              "Klik **Lihat Pesanan Hari Ini** untuk melihat rincian pesanannya.",
          )),
    Guide(r"\b(?:riwayat|ikon mata|detail siklus|ringkasan|pencatatan stok|pemesanan|hasil prediksi)\b",
          "Lihat detail siklus", (
              HISTORY, DETAIL,
              "Buka **Ringkasan** untuk total siklus, **Pemesanan** untuk daftar pesanan, **Pencatatan Stok** untuk susut dan ayam mati, atau **Hasil Prediksi** untuk melihat perkiraan hasil siklus.",
          ), "Perkiraan siklus aktif juga tampil pada **Estimasi Hasil Siklus** di Dashboard Status."),
    Guide(r"\b(?:lihat|melihat|cek)\b.*\b(?:pesanan|order)\b.*\bhari ini\b",
          "Lihat pesanan hari ini", ("Di bagian bawah **Dashboard Status**, klik **Lihat Pesanan Hari Ini**.",)),
    Guide(r"\b(?:input|(?:me)?masuk\w*|(?:men)?catat\w*|(?:men)?tambah\w*|simpan|menyimpan)\b.*\b(?:pesanan|order)\b",
          "Catat pesanan pelanggan", (
              "Di **Dashboard Status**, buka bagian **Input Pesanan**.",
              "Isi **Jumlah ayam (ekor)** dan **Berat ayam per ekor (kg)**. **Nama pelanggan (opsional)** boleh dikosongkan.",
              "Periksa harga dari **Price List**, lalu klik **Simpan Pesanan**.",
          ), "Siklus aktif perlu punya stok dan modal, hari pencatatan masih terbuka, dan bobot pesanan harus tersedia di daftar harga."),
    Guide(r"\b(?:lihat|melihat|cek)\b.*\bsisa (?:stok|ayam)\b",
          "Lihat sisa stok", (
              "Di **Dashboard Status**, lihat kartu **Sisa Ayam**.",
              "Buka **Pantau Stok & Siklus** untuk melihat stok bersama penjualan dan susut.",
          )),
    Guide(r"\b(?:kelola siklus|stok|modal|pembelian|harga beli rata-rata|pengaturan siklus|siklus baru|mulai siklus)\b",
          "Atur stok awal dan pembelian siklus", (
              SETTINGS, STOCK,
              "Periksa **Harga beli rata-rata (otomatis)** yang ditampilkan dalam rupiah per kg, lalu klik **Simpan**.",
          ), "Jika tidak ada siklus aktif, langkah ini membuat siklus baru. Jika masih ada siklus aktif, langkah ini mengedit siklus tersebut. Untuk berganti siklus, tutup siklus lama setelah selesai mencatat Hari 3."),
    Guide(r"\bedit pencatatan\b",
          "Buka Edit Pencatatan", (
              "Di **Dashboard Status**, klik **Edit Pencatatan** pada bagian ringkasan siklus.",
              "Pilih **Stok awal dan total pembelian** atau **Susut dan ayam mati**. Di jendela yang sama, Anda dapat meninjau **Pesanan seluruh siklus**.",
          )),
    Guide(r"\b(?:chatbot|business advisor|contoh pertanyaan|bertanya|pertanyaan lanjutan|bandingkan antarhari|bandingkan antarsiklus)\b",
          "Gunakan AI Business Advisor", (
              ADVISOR,
              "Klik salah satu **Contoh Pertanyaan**, atau ketik pertanyaan dan tekan Enter atau tombol kirim.",
              "Coba minta ringkasan harian, ringkasan siklus tertentu, atau perbandingan hari maupun siklus. Untuk melanjutkan, tanyakan misalnya «Kalau Hari 2?» dalam percakapan yang sama.",
          )),
)

GUIDE_INTENT = re.compile(r"\b(?:cara|gimana|bagaimana (?:saya|aku|bisa|untuk)|di mana|dimana|langkah|panduan|apa arti|maksud|artinya|apa saja fitur)\b", re.I)
FOLLOW_GUIDE = re.compile(
    r"(?:kalau (?:hanya )?satu siklus|(?:di mana|dimana) (?:tombolnya|ikon itu)|"
    r"(?:tombol|ikon) yang mana|(?:lalu |terus )?setelah itu(?: gimana)?|langkah berikutnya(?: apa)?|"
    r"(?:yang )?tadi(?: gimana)?|(?:terus|lalu) gimana)",
    re.I,
)
COMBINED = re.compile(r"(?:\s+(?:dan|lalu|sekalian|serta)\s+|[;?]\s*)(?=(?:berapa|bandingkan|rangkum|analisis|bagaimana (?:kondisi|tren|prediksi))\b)", re.I)
GUIDE_AFTER_ANALYSIS = re.compile(r"(?:\s+(?:dan|lalu|sekalian|serta)\s+|[;?]\s*)(?=(?:bagaimana cara|cara|di mana|dimana)\b)", re.I)
ACTION_REQUEST = re.compile(r"^\s*(?:(?:tolong|coba|langsung)\s+)*(?:tutup siklus|mulai siklus|download|unduh|ekspor|selesaikan input|hapus percakapan|input stok|input pesanan)\b", re.I)
UNSUPPORTED = re.compile(r"\b(?:impor|import|unggah|upload|pdf|cetak|whatsapp|login|password)\b", re.I)
CORRECTION_INTENT = re.compile(r"\bsalah\b.*\b(?:nama siklus|pesanan|stok awal)\b|\b(?:nama siklus|pesanan|stok awal)\b.*\bsalah\b", re.I)
CORRECTION_TARGET = re.compile(r"\b(nama siklus|stok awal|pesanan)\b")
GUIDES_BY_TITLE = {guide.title: guide for guide in GUIDES}
CLARIFY_GUIDE = Guide(r"(?!)", "Panduan aplikasi", (), "Bagian mana yang ingin Anda gunakan atau ubah? Misalnya nama siklus, stok awal, atau pesanan.")
UNAVAILABLE_GUIDE = Guide(r"(?!)", "Panduan belum tersedia", (), "Fitur yang Anda tanyakan belum tersedia di aplikasi APM.")
GUIDE_ALIASES = (
    (r"\b(?:ngedit|ngubah|ngerubah|mengoreksi|koreksi|ngebenerin|benerin\w*|betulin)\b", "edit"),
    (r"\b(?:ngisi|nginput|masukin|masukkin|masukin\w*)\b", "input"),
    (r"\b(?:ngapus|ngehapus|hapuskan)\b", "hapus"),
    (r"\b(?:gmn|gmna|gimana|giman)\b", "gimana"),
    (r"\b(?:sikls|sikuls|silkus|sikluss)\b", "siklus"),
    (r"\b(?:exel|excell|xlxs)\b", "excel"),
    (r"\b(?:pesnan|pesenan|orderan)\b", "pesanan"),
    (r"\b(?:stock|stokk)\b", "stok"),
)


def normalize_question(question):
    text = " ".join(question.casefold().split())
    for pattern, replacement in GUIDE_ALIASES:
        text = re.sub(pattern, replacement, text)
    return text


def is_guide_request(question):
    cleaned = normalize_question(question)
    return bool(GUIDE_INTENT.search(cleaned) or CORRECTION_INTENT.search(cleaned))


def needs_guide_resolution(question):
    cleaned = normalize_question(question)
    return is_guide_request(cleaned) and bool(re.search(
        r"\b(?:aplikasi|apm|halaman|fitur|menu|tombol|ikon|dashboard|riwayat|periode|form|pengaturan|"
        r"edit|memperbarui|ubah|hapus|unggah|unduh|ekspor|input)\b",
        cleaned,
    ))

def find_guide(question):
    question = normalize_question(question)
    question = re.split(r"\bbukan\s+(?:cara\s+)?", question, maxsplit=1)[0]
    correction = re.search(r"\b(?:edit|ubah|mengubah|ganti|mengganti|mengedit|perbaiki|salah)\b", question)
    if correction:
        target = CORRECTION_TARGET.search(question, correction.end()) or CORRECTION_TARGET.search(question)
        if target:
            title = {
                "nama siklus": "Ganti nama siklus di riwayat",
                "stok awal": "Atur stok awal dan pembelian siklus",
                "pesanan": "Periksa pesanan yang salah",
            }[target[1]]
            return GUIDES_BY_TITLE[title]
    if re.search(r"\b(?:grafik|chart)\b", question, re.I):
        return GUIDES_BY_TITLE["Lihat dan baca grafik usaha"]
    if re.search(r"\b(?:contoh pertanyaan|pertanyaan lanjutan|bandingkan antarhari|bandingkan antarsiklus)\b", question, re.I) or (
        re.search(r"\b(?:chatbot|business advisor)\b", question, re.I)
        and re.search(r"\b(?:ringkasan|bandingkan|bertanya)\b", question, re.I)
    ):
        return GUIDES[-1]
    return next((guide for guide in GUIDES if re.search(guide.match, question, re.I)), None)


def resolve_guide(question, previous_question=None):
    """Return a guide and optional analytical question without guessing a feature."""
    cleaned = normalize_question(question)
    if FOLLOW_GUIDE.fullmatch(cleaned.rstrip("?!.")):
        if previous_question and is_guide_request(previous_question):
            return find_guide(previous_question), None
        return None, None
    if not is_guide_request(cleaned):
        return None, None
    if UNSUPPORTED.search(cleaned):
        return UNAVAILABLE_GUIDE, None
    analysis_first = GUIDE_AFTER_ANALYSIS.split(question, maxsplit=1)
    if len(analysis_first) == 2:
        guide = find_guide(analysis_first[1])
        if guide:
            return guide, analysis_first[0]
    guidance, *analysis = COMBINED.split(question, maxsplit=1)
    guide = find_guide(guidance)
    return guide, analysis[0] if guide and analysis else None

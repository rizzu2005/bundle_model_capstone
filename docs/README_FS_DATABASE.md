# Database Neon PostgreSQL

Lingkungan tim menggunakan database `neondb` pada branch Neon `development`. Flask memakai psycopg2 dan transaksi PostgreSQL. Konfigurasi pengembangan utama memakai URL koneksi Neon dengan TLS dari Neon Connect. Lihat [konfigurasi proyek](../README.md#menjalankan-aplikasi).

| Objek | Fungsi dan relasi |
|---|---|
| `cycles` | Tanggal mulai, stok, ekor, modal, hari aktif, waktu penutupan dan arsip. Nama unik. Indeks parsial mengizinkan satu siklus terbuka. |
| `cycle_days` | Hari 1–3 dan waktu konfirmasi. PK gabungan `(cycle_id, day)`, dengan FK ke siklus. |
| `price_lists` | Harga per ekor berdasarkan kelas bobot. PK `weight_kg`. |
| `orders` | Pesanan dan harga pada saat pencatatan, dengan UUID, FK bobot, dan FK gabungan ke hari siklus. |
| `stock_losses` | Entri susut atau kematian dengan UUID, berat, ekor, dan FK gabungan ke hari siklus. |
| `stock_loss_day_totals` | Total efektif per hari dan jenis. PK `(cycle_id, day, kind)`, FK gabungan ke hari siklus. |
| `stock_losses_effective` | View atas tabel susut mentah dan total harian. Total harian menggantikan rincian untuk pasangan hari dan jenis yang sama. Total nol tidak dimunculkan sebagai baris. |
| `predictions` | Input dan hasil JSONB, artefak dan waktu prediksi, dengan FK gabungan. Unik berdasarkan siklus, hari, input, dan artefak. |
| `legacy_import` | Satu snapshot lama dengan FK opsional ke siklus yang diteruskan. |
| `chat_sessions` | Hash identitas sesi dan revisi percakapan. |
| `chat_turns` | Pertanyaan, balasan, presentasi JSONB, dan waktu. PK gabungan sesi dan urutan. ID request unik per sesi. |

![ERD Database APM](../evaluasi/fullstack/diagram/erd_database_apm.svg)

ERD mengikuti tipe data dan constraint pada [operasional](../migrations/001_operations.sql), [impor](../migrations/002_legacy_import.sql), [total susut](../migrations/003_loss_totals.sql), [arsip](../migrations/004_archive_cycles.sql), dan [chat](../migrations/005_chat_history.sql). Jenis numerik bobot dikoreksi menjadi `numeric(5,3)` untuk kelas daftar harga dan bobot per ekor pada pesanan, serta `numeric(14,3)` untuk stok dan kehilangan. Harga per ekor memakai `numeric(12,2)`, modal memakai `numeric(18,2)`. Tabel chatbot berelasi satu ke banyak melalui `session_hash`. Relasi ke siklus dapat hadir sebagai metadata dalam isi balasan.

![Daftar tabel dan view pada Neon development dengan informasi akun dan hash sesi disamarkan](../evaluasi/fullstack/database/neon_daftar_tabel_disamarkan.png)

# Database Neon PostgreSQL

Lingkungan tim menggunakan database `neondb` pada branch Neon `development`. Flask memakai psycopg2 dan transaksi PostgreSQL. Konfigurasi pengembangan utama memakai URL koneksi Neon dengan TLS dari Neon Connect. Lihat [konfigurasi proyek](../README.md#menjalankan-aplikasi).

| Objek | Fungsi dan relasi |
|---|---|
| `cycles` | Tanggal mulai, stok, ekor, modal, hari aktif, waktu penutupan dan arsip. Nama unik. Indeks parsial mengizinkan satu siklus terbuka. |
| `cycle_days` | Hari 1–3, tanggal operasional, dan waktu penyelesaian input. PK gabungan `(cycle_id, day)`, dengan FK ke siklus. |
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

Migration [006](../migrations/006_operational_dates.sql) menambahkan `cycle_days.operational_date` bertipe `date` yang dapat bernilai NULL. Migration ini telah diterapkan pada branch Neon `development` untuk pengembangan lokal dan `demo` untuk aplikasi online.

`orders.recorded_on` mengikuti tanggal operasional. Saat tanggal hari aktif diperbarui, tanggal pesanan pada hari tersebut ikut diperbarui dalam transaksi yang sama. Susut dan ayam mati mengambil tanggal dari hari siklus terkait. Timestamp pembuatan catatan tetap tersimpan. Catatan lama yang tanggalnya belum dapat dipastikan tetap tersedia untuk ditinjau.

## Hasil audit skema

Audit membandingkan katalog database Neon yang dikonfigurasi proyek dalam transaksi baca-saja dengan [operasional](../migrations/001_operations.sql), [impor](../migrations/002_legacy_import.sql), [total susut](../migrations/003_loss_totals.sql), [arsip](../migrations/004_archive_cycles.sql), dan [chat](../migrations/005_chat_history.sql). Audit awal mencakup migration 001–005. Migration 006 menambah tanggal operasional tanpa mengubah relasi. Screenshot Neon mendokumentasikan daftar objek pada branch `development`. Pembacaan katalog mengembalikan ID branch, sedangkan nama branch diambil dari screenshot.

Nama kolom dan seluruh tipe data dicantumkan di ERD. Pada 10 tabel, semua kolom wajib (`NOT NULL`) kecuali yang disebutkan pada kolom **Boleh NULL**. Default eksplisit dan identity dicantumkan di bawah. UUID pada tabel tidak memiliki default generator di database.

| Tabel | Boleh NULL | Default atau identity | CHECK, UNIQUE, dan indeks tambahan |
|---|---|---|---|
| `chat_sessions` | — | `revision = 0` | — |
| `chat_turns` | `presentation` | `created_at = now()` | UNIQUE `(session_hash, request_id)`. |
| `cycle_days` | `operational_date`, `completed_at` | — | `day` antara 1 dan 3. Satu siklus dapat memiliki 0–3 baris hari. |
| `cycles` | `finished_at`, `archived_at` | `id GENERATED ALWAYS AS IDENTITY`, `current_day = 1`, `created_at = now()` | `stock_kg`, `birds`, dan `capital` positif. `current_day` antara 1 dan 3. UNIQUE `name`. Indeks unik parsial `one_active_cycle` pada ekspresi `(true)` dengan kondisi `finished_at IS NULL` membatasi siklus terbuka menjadi paling banyak satu. |
| `legacy_import` | `active_cycle_id` | `imported_at = now()` | `id = 1` membatasi tabel menjadi paling banyak satu baris. FK opsional `active_cycle_id → cycles.id`. |
| `orders` | — | `created_at = now()` | `quantity > 0`, `price_rp > 0`. Indeks `orders_cycle_day (cycle_id, day)`. |
| `predictions` | — | `id GENERATED ALWAYS AS IDENTITY`, `created_at = now()` | UNIQUE `(cycle_id, day, inputs, model_file)`. |
| `price_lists` | — | — | `weight_kg > 0`, `price_rp > 0`. |
| `stock_loss_day_totals` | — | `updated_at = now()` | `kind` hanya `shrinkage` atau `mortality`. `weight_kg >= 0`. PK `(cycle_id, day, kind)` membatasi setiap hari menjadi 0–2 total. |
| `stock_losses` | — | `created_at = now()` | `kind` hanya `shrinkage` atau `mortality`. `weight_kg > 0`. `birds > 0` untuk `mortality`, dan `birds = 0` untuk `shrinkage`. Indeks `losses_cycle_day (cycle_id, day)`. |

PostgreSQL mendukung setiap PK dan UNIQUE dengan indeks unik. Garis solid ERD menunjukkan FK fisik. FK `(cycle_id, day)` pada pesanan, prediksi, dan kedua tabel susut menunjuk ke PK gabungan `cycle_days`. FK bobot pesanan menunjuk ke `price_lists.weight_kg`. FK percakapan hanya menghubungkan giliran chat ke sesi melalui `session_hash`. Referensi siklus dalam isi chat merupakan metadata logis.

### View stok efektif

`stock_losses_effective` adalah view biasa. Garis putus-putus di ERD menunjukkan dependensi pada `stock_losses` dan `stock_loss_day_totals`. View memakai kombinasi `(cycle_id, day, kind)` sebagai kunci pencocokan. Jika ada total harian, baris rincian untuk kombinasi tersebut dikeluarkan dari view. Total positif muncul sebagai satu baris dan total nol tidak mengeluarkan baris pengganti. Pada baris total, `created_at` berasal dari `updated_at`, dan `birds` dapat bernilai NULL untuk kematian tanpa jumlah ekor. Katalog melaporkan kolom view tanpa constraint NOT NULL, PK, FK, atau indeks tersendiri.

Backend membaca view tersebut untuk stok dan riwayat, serta membaca atau menulis tabel fisik sesuai alur operasional. Penyimpanan chat memakai tabel sesi dan giliran tersendiri. Lihat [operasional](../operations.py) dan [riwayat chat](../chat_history.py).

![Tangkapan asli Neon development dengan informasi akun dan hash sesi disamarkan](../evaluasi/fullstack/database/neon_daftar_tabel_disamarkan.png)

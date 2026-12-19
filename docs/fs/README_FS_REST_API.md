# REST API dan validasi

Kontrak diverifikasi dari [rute Flask](../api.py), [blueprint chatbot](../chatbot.py), [model request Pydantic](../schemas.py), [data contract](../data_contract.py), dan [klien Fetch](../src/api.js). Pada pengembangan, aplikasi memanggil prefix `/api/v1` melalui proxy Vite ke Flask. Untuk koneksi antarasalan yang berbeda, konfigurasi asal frontend di `CORS_ORIGINS`.

## Endpoint

Semua jalur di bawah memakai prefix `/api/v1`, kecuali rute kompatibilitas yang ditulis lengkap. `{cycle_id}` adalah bilangan bulat pada path. Payload POST dan PATCH memakai JSON ketika dicantumkan.

| Method dan path | Request | Respons berhasil |
|---|---|---|
| GET `/health` | — | 200, status proses, ketersediaan model, dan database. Alias `GET /api/health`. |
| GET `/dashboard` | — | 200, siklus aktif, riwayat, hari, pesanan, penjualan, prediksi, dan susut. |
| GET `/data` | — | 200, kelompok `actual`, `business`, dan `predictions`. |
| GET `/prices` | — | 200, daftar kelas bobot dan harga per ekor dalam `prices`. |
| GET `/analytics` | Query `period=all` meminta riwayat lengkap | 200, grafik historis dengan metadata sumber. Alias `GET /api/analytics`. |
| POST `/cycles` | `name`, `startedAt`, `totalKg`, `totalBirds`, `totalCapital` | 201, siklus yang disimpan. |
| PATCH `/cycles/{cycle_id}` | Field pengaturan siklus yang sama | 200, siklus yang diperbarui. |
| PATCH `/cycles/{cycle_id}/name` | `name` | 200, snapshot dashboard. |
| DELETE `/cycles/{cycle_id}` | — | 200, snapshot setelah siklus selesai diarsipkan. |
| POST `/cycles/{cycle_id}/orders` | `id`, `day`, `quantity`, `weight`, `customerName` opsional | 201 untuk entri baru, 200 untuk pengulangan idempoten, serta snapshot. |
| POST `/cycles/{cycle_id}/losses` | `id`, `day`, `kind`, `weight`, `birds` sesuai jenis | 201 untuk entri baru, 200 untuk pengulangan idempoten, serta snapshot. |
| PATCH `/cycles/{cycle_id}/losses` | `day`, `shrinkage_kg`, `mortality_kg` | 200, snapshot setelah total efektif diperbarui. |
| PATCH `/cycles/{cycle_id}/days/date` | `day`, `operationalDate` (YYYY-MM-DD), `confirmed: true` | 200, snapshot dengan tanggal hari yang tersimpan. |
| POST `/cycles/{cycle_id}/days/complete` | `day` | 200, snapshot setelah input hari ditutup. |
| POST `/cycles/{cycle_id}/complete` | — | 200, snapshot setelah siklus ditutup. |
| POST `/cycles/{cycle_id}/rollover` | — | 200, snapshot setelah siklus ditutup dengan `rolloverCycleId: null`. Siklus baru dibuat melalui pengaturan siklus. |
| POST `/cycles/{cycle_id}/predictions` | `day` | 200, snapshot dengan hasil prediksi dari input tersimpan. |
| POST `/api/predict` | Bobot awal, harga beli dan jual/kg, deret penjualan serta hari mulai | 200, hasil prediksi langsung. Lihat [kontrak model](../README_integrasi.md). |
| POST `/history/export/{format}` | Format path `xlsx` atau `csv`, body `sale_ids` berupa daftar string ID penjualan | 200, unduhan biner XLSX atau CSV. |
| POST `/chat` | `message`, opsional `history`, `conversation_id`, dan `advisor_topic`. Format kompatibilitas memakai `messages`. Untuk penyimpanan, sertakan header sesi dan `X-Chat-Turn`. | 200, `success`, `reply`, `sources`, dan presentasi serta revisi bila tersedia. |
| GET `/chat/history` | Header sesi. Query `before` untuk paginasi. | 200, `revision`, `messages`, dan cursor `before`. |
| DELETE `/chat/history` | Header sesi | 200, revisi baru setelah percakapan sesi dihapus. |

Header sesi adalah `Authorization: Bearer <token-sesi-browser>`. Untuk POST yang menyimpan giliran, `X-Chat-Turn` berisi `<revisi>:<UUID-request>`. Token merupakan identitas sesi percakapan pada browser. ID request dan revisi memisahkan permintaan ulang dari giliran baru.

## Validasi dan error

- Siklus memakai tanggal ISO, bobot positif, jumlah ekor bilangan bulat positif, serta modal positif. Nama siklus maksimal 100 karakter.
- Hari 1 mengikuti tanggal mulai siklus. Hari 2 dan Hari 3 memerlukan tanggal operasional sebelum pencatatan dapat disimpan. Tanggal boleh sama atau berjeda, selama tidak lebih awal dari hari sebelumnya. Hari yang ditutup tetap terkunci.
- Hari pencatatan berupa bilangan bulat 1–3. Order memakai UUID, jumlah ekor positif, dan bobot positif maksimal tiga desimal. Backend mencocokkan bobot dengan daftar harga dan menyimpan harga yang berlaku pada transaksi.
- Entri susut dan kematian memakai jenis yang ditentukan. Entri kematian individual memerlukan jumlah ekor positif, sedangkan susut individual memakai nol ekor. Form total menerima bobot nonnegatif. Pemeriksaan tambahan mencakup stok, status hari, dan total hari sebelumnya.
- Input model langsung memeriksa harga dan bobot positif, penjualan tidak melebihi stok, serta data penjualan berurutan dari Hari 1. Prediksi per siklus menggunakan input dari basis data.
- Chat memvalidasi format pesan, batas panjang, jumlah giliran, serta urutan role. Format `history` menerima maksimal enam pesan dengan pasangan user dan model lengkap.
- Flask mengembalikan `400` untuk payload tidak valid, `404` untuk objek yang tidak ditemukan, `409` untuk konflik keadaan, dan `503` jika database, model, atau dataset tidak tersedia. Jalur chat juga memiliki `401` untuk sesi tidak valid, `429` untuk batas permintaan Gemini, `502` untuk kegagalan Gemini, `503` ketika penyedia tidak tersedia, dan `504` untuk batas waktu Gemini.
- Respons operasional gagal memakai `detail`. Chat memakai objek `error` dengan `code` dan `message`.

## Contoh ilustratif

Respons `GET /api/v1/health`:

```json
{"status":"ok","model":"files_present","database":"ready"}
```

Payload untuk `POST /api/v1/cycles/1/orders`:

```json
{"id":"9075d1b8-8b6a-44a6-beae-0658c0aa4362","day":1,"quantity":5,"weight":0.9}
```

Respons untuk sesi baru pada `GET /api/v1/chat/history`:

```json
{"revision":0,"messages":[],"before":null}
```

## Aliran data

UI mengirim tanggal, jumlah, berat, dan modal melalui kontrak request. Flask menulisnya sebagai data operasional PostgreSQL. `data_contract.py` mengelompokkan catatan dan hasil prediksi untuk konsumsi backend. Flask membentuk input model dari catatan siklus dan mengirim konteks terbatas ke Gemini. Bukti penolakan input ada pada [pengujian](README_FS_PENGUJIAN.md). Keberadaan implementasi kontrak tidak menunjukkan tanggal kesepakatannya.

# Tech Checklist Full-Stack APM

Acuan audit adalah tab [Tech Stack - 3 LP](https://docs.google.com/spreadsheets/d/10_QvTS25T4c8GNX1OyalCuC1VwlVfjUUQ1ZKZa1YrE8/edit?gid=1025982235#gid=1025982235). Urutan dan redaksi Full-Stack mengikuti spreadsheet. Status di bawah adalah penilaian dokumentasi terhadap kode, bukti visual, migrasi, dan riwayat Git.

## Main Quest

| No. | Tech Checklist | Kategori | Status | Implementasi | Dokumentasi Pendukung |
|---:|---|---|---|---|---|
| 1 | Menyelesaikan satu masalah UMKM yang jelas untuk pengguna yang spesifik. | Wajib | Terpenuhi | Pencatatan siklus penjualan untuk pengelola usaha ayam APM. | [Bukti](README_FS_UI_UX.md) |
| 2 | Memiliki minimal 2 fitur utama yang menjawab masalah tersebut. | Wajib | Terpenuhi | Pengelolaan stok dan pesanan, estimasi hasil, serta riwayat. | [Bukti](README_FS_UI_UX.md) |
| 3 | Memberikan hasil yang sesuai dengan aksi atau input pengguna. | Wajib | Terpenuhi | Bukti notifikasi, perubahan rekap, validasi input, dan hasil ekspor. | [Bukti](README_FS_PENGUJIAN.md) |
| 4 | Memberi tanda yang jelas saat aksi berhasil, gagal, atau sedang diproses. | Wajib | Terpenuhi | Notifikasi berhasil, pesan validasi, dan indikator pemrosesan chatbot. | [Bukti](README_FS_PENGUJIAN.md) |
| 5 | Mudah digunakan pelaku UMKM dengan panduan yang jelas. | Wajib | Terpenuhi | Panduan langkah dengan label antarmuka aktual dan contoh pertanyaan. Uji kegunaan formal dengan pelaku UMKM belum tercatat. | [Bukti](README_FS_UI_UX.md) |
| 6 | Dapat diakses publik secara online melalui browser, termasuk di ponsel. | Wajib | Belum terpenuhi | Belum ada bukti akses publik frontend dan backend. | [Bukti](README_FS_ARSITEKTUR.md) |

## Side Quest

| No. | Tech Checklist | Kategori | Status | Implementasi | Dokumentasi Pendukung |
|---:|---|---|---|---|---|
| 1 | Front-end dan Back-end dibangun terpisah (decoupled) dan saling terhubung memalui networking call | Arsitektur & Teknologi | Terpenuhi | React berkomunikasi dengan Flask melalui HTTP Fetch. | [Bukti](README_FS_ARSITEKTUR.md) |
| 2 | Front-end dibangun dengan module bundler (seperti Vite atau Webpack) | Arsitektur & Teknologi | Terpenuhi | Build frontend memakai Vite. | [Bukti](README_FS_ARSITEKTUR.md) |
| 3 | Back-end dibangun dengan Express dan URL API sesuai konvensi (misal: /api/v1/resource) | Arsitektur & Teknologi | Tidak diterapkan | Layanan memakai Flask dan prefix /api/v1. | [Bukti](README_FS_REST_API.md) |
| 4 | Antarmuka menggunakan CSS framework dan UI component modern | Arsitektur & Teknologi | Terpenuhi sebagian | Komponen React dan Lucide tersedia. Styling memakai CSS proyek tanpa framework CSS. | [Bukti](README_FS_RESPONSIVE.md) |
| 5 | Networking calls menggunakan Axios | Arsitektur & Teknologi | Tidak diterapkan | Permintaan HTTP memakai Fetch. | [Bukti](README_FS_REST_API.md) |
| 6 | Data tersimpan secara persisten. | Integrasi & Data | Terpenuhi | Operasional tersimpan di Neon PostgreSQL. | [Bukti](README_FS_DATABASE.md) |
| 7 | Layanan Gen AI diakses melalui Backend, bukan langsung dari Frontend. | Integrasi & Data | Terpenuhi | Flask memanggil Gemini melalui Google Gen AI SDK. | [Bukti](README_FS_INTEGRASI_GENAI.md) |
| 8 | Hasil tim Data Science (dasbor, prediksi, atau rekomendasi) tampil pada fitur yang relevan. | Integrasi & Data | Terpenuhi | Prediksi siklus dan grafik terintegrasi ke antarmuka. | [Bukti](README_FS_INTEGRASI_DS.md) |
| 9 | Riwayat hasil layanan Gen AI tersimpan di database. | Integrasi & Data | Terpenuhi | Pasangan pesan dan presentasi JSONB disimpan per sesi di Neon. | [Bukti](README_FS_INTEGRASI_GENAI.md) |
| 10 | Backend memvalidasi data menggunakan schema validation (seperti Joi). | Keandalan | Terpenuhi | Payload divalidasi Pydantic, lalu aturan bisnis diperiksa backend. | [Bukti](README_FS_REST_API.md) |
| 11 | Menangani kegagalan aplikasi maupun layanan Gen AI dan Data Science dengan pesan yang jelas. | Keandalan | Terpenuhi sebagian | Pesan kegagalan diimplementasikan. Bukti pengujian beberapa jalur tersedia, cakupan visual end-to-end seluruh kegagalan belum lengkap. | [Bukti](README_FS_PENGUJIAN.md) |
| 12 | Mockup dibuat sebelum pengembangan. | Pengalaman Pengguna | Belum diverifikasi | Desain awal, revisi, dan prototype tersedia. Urutan terhadap awal pengembangan belum dapat diverifikasi. | [Bukti](README_FS_UI_UX.md) |
| 13 | Antarmuka responsif dengan keputusan desain yang jelas, bukan sekadar mengikuti template umum. | Pengalaman Pengguna | Terpenuhi | Grid, navigasi, form, tabel, dan grafik menyesuaikan lebar konten dengan bukti emulasi browser. | [Bukti](README_FS_RESPONSIVE.md) |
| 14 | Riwayat kode dikelola dengan Git dan GitHub (atau layanan sejenis). | Kolaborasi & Distribusi | Terpenuhi | Log lokal dan bukti GitHub menunjukkan commit, branch, dan pull request. | [Bukti](README_FS_VERSION_CONTROL.md) |
| 15 | Kontrak API atau format data disepakati dengan tim Gen AI dan Data Science sebelum pengembangan. | Kolaborasi & Distribusi | Belum diverifikasi | Kontrak dan keterhubungan fitur tersedia. Bukti persetujuan lintas tim sebelum pengembangan masih diperlukan. | [Bukti](README_FS_REST_API.md) |
| 16 | Aplikasi di-deploy ke layanan gratis atau free tier (seperti Netlify, Render, Neon, atau Cloudflare Pages). | Kolaborasi & Distribusi | Belum terpenuhi | Neon menyimpan data. Belum ada bukti deployment frontend dan backend. | [Bukti](README_FS_ARSITEKTUR.md) |

## Rekap

| Status | Main Quest | Side Quest |
|---|---:|---:|
| Terpenuhi | 5 | 9 |
| Terpenuhi sebagian | 0 | 2 |
| Tidak diterapkan | 0 | 2 |
| Belum diverifikasi | 0 | 2 |
| Belum terpenuhi | 1 | 1 |

Main Quest 1–5 dan Side Quest 1, 2, 6–10, 13, serta 14 didukung bukti untuk ditandai terpenuhi. Bukti tambahan yang dibutuhkan mencakup akses publik aplikasi, urutan waktu mockup terhadap pengembangan, kesepakatan kontrak sebelum implementasi, dan bukti pengujian kegagalan layanan yang lebih lengkap.

## Indeks dokumentasi

- [Perancangan dan panduan penggunaan](README_FS_UI_UX.md)
- [Responsive design](README_FS_RESPONSIVE.md)
- [Arsitektur, flowchart, dan integrasi API](README_FS_ARSITEKTUR.md)
- [Database dan ERD](README_FS_DATABASE.md)
- [REST API, schema validation, dan kontrak](README_FS_REST_API.md)
- [Pengujian](README_FS_PENGUJIAN.md)
- [Integrasi Data Science](README_FS_INTEGRASI_DS.md)
- [Integrasi Gen AI](README_FS_INTEGRASI_GENAI.md)
- [Git dan GitHub](README_FS_VERSION_CONTROL.md)

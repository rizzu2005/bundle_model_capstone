# Tech Checklist Full-Stack APM

Acuan audit adalah tab [Tech Stack - 3 LP](https://docs.google.com/spreadsheets/d/10_QvTS25T4c8GNX1OyalCuC1VwlVfjUUQ1ZKZa1YrE8/edit?gid=1025982235#gid=1025982235). Urutan dan redaksi Full-Stack mengikuti spreadsheet. Status di bawah merangkum bukti dari kode, screenshot, migrasi, dan riwayat Git. Referensi teknis mencakup [tanggal operasional dan migration 006](README_FS_DATABASE.md), [kontrak REST API](README_FS_REST_API.md), serta [deployment production](README_FS_DEPLOYMENT.md).

## Main Quest

| No. | Tech Checklist | Kategori | Status | Implementasi | Dokumentasi Pendukung |
|---:|---|---|---|---|---|
| 1 | Menyelesaikan satu masalah UMKM yang jelas untuk pengguna yang spesifik. | Wajib | Terpenuhi | Pencatatan siklus penjualan untuk pengelola usaha ayam APM. | [Bukti](README_FS_UI_UX.md) |
| 2 | Memiliki minimal 2 fitur utama yang menjawab masalah tersebut. | Wajib | Terpenuhi | Pengelolaan stok dan pesanan, estimasi hasil, serta riwayat. | [Bukti](README_FS_UI_UX.md) |
| 3 | Memberikan hasil yang sesuai dengan aksi atau input pengguna. | Wajib | Terpenuhi | Bukti notifikasi, perubahan rekap, validasi input, dan hasil ekspor. | [Bukti](README_FS_PENGUJIAN.md) |
| 4 | Memberi tanda yang jelas saat aksi berhasil, gagal, atau sedang diproses. | Wajib | Terpenuhi | Notifikasi berhasil, pesan validasi, dan indikator pemrosesan chatbot. | [Bukti](README_FS_PENGUJIAN.md) |
| 5 | Mudah digunakan pelaku UMKM dengan panduan yang jelas. | Wajib | Terpenuhi | Panduan langkah dengan label antarmuka aktual dan contoh pertanyaan. Uji kegunaan formal dengan pelaku UMKM belum tercatat. | [Bukti](README_FS_UI_UX.md) |
| 6 | Dapat diakses publik secara online melalui browser, termasuk di ponsel. | Wajib | Terpenuhi | Frontend dan backend dapat dijangkau melalui URL publik di Vercel. Fitur operasional memerlukan kode akses. Bukti mobile memakai emulasi Chrome 390 × 844. | [Deployment](README_FS_DEPLOYMENT.md#11-pengujian-aplikasi-setelah-deployment) · [Login online](../evaluasi/fullstack/deployment/deployment_login.png) · [Dashboard desktop](../evaluasi/fullstack/deployment/deployment_desktop.png) · [Dashboard mobile](../evaluasi/fullstack/deployment/deployment_mobile.png) |

## Side Quest

| No. | Tech Checklist | Kategori | Status | Implementasi | Dokumentasi Pendukung |
|---:|---|---|---|---|---|
| 1 | Front-end dan Back-end dibangun terpisah (decoupled) dan saling terhubung memalui networking call | Arsitektur & Teknologi | Terpenuhi | Frontend React dan backend Flask berada di proyek Vercel terpisah. Browser memakai Fetch ke rute satu origin dan Vercel meneruskannya ke backend melalui rewrite. | [Diagram](../evaluasi/fullstack/diagram/arsitektur_apm.svg) · [Rewrite](../vercel.json) · [Klien API](../src/api.js) |
| 2 | Front-end dibangun dengan module bundler (seperti Vite atau Webpack) | Arsitektur & Teknologi | Terpenuhi | Vite membangun frontend React untuk deployment. | [Konfigurasi build](../package.json) · [Deployment frontend](../evaluasi/fullstack/deployment/vercel_frontend_deployment.png) |
| 3 | Back-end dibangun dengan Express dan URL API sesuai konvensi (misal: /api/v1/resource) | Arsitektur & Teknologi | Tidak diterapkan | Backend menggunakan Flask. Konvensi URL /api/v1 diterapkan, sedangkan syarat Express tidak terpenuhi. | [API Flask](../api.py) · [REST API](README_FS_REST_API.md) |
| 4 | Antarmuka menggunakan CSS framework dan UI component modern | Arsitektur & Teknologi | Terpenuhi sebagian | Komponen React dan ikon Lucide tersedia. Styling menggunakan CSS proyek dan tidak menggunakan framework CSS. | [Dependensi frontend](../package.json) · [Tampilan responsif](README_FS_RESPONSIVE.md) |
| 5 | Networking calls menggunakan Axios | Arsitektur & Teknologi | Tidak diterapkan | Permintaan HTTP menggunakan Fetch bawaan browser. | [Klien API](../src/api.js) |
| 6 | Data tersimpan secara persisten. | Integrasi & Data | Terpenuhi | Data operasional tersimpan di PostgreSQL. Deployment memakai Neon branch demo yang terpisah dari development. | [Database](README_FS_DATABASE.md) · [Neon demo](../evaluasi/fullstack/deployment/neon_database_demo.png) |
| 7 | Layanan Gen AI diakses melalui Backend, bukan langsung dari Frontend. | Integrasi & Data | Terpenuhi | Flask mengakses Gemini melalui Google Gen AI SDK. Bukti online menunjukkan bagian balasan Advisor yang terlihat. | [Integrasi Gen AI](README_FS_INTEGRASI_GENAI.md) · [Advisor online](../evaluasi/fullstack/deployment/deployment_ai_business_advisor.png) |
| 8 | Hasil tim Data Science (dasbor, prediksi, atau rekomendasi) tampil pada fitur yang relevan. | Integrasi & Data | Terpenuhi | Prediksi siklus dan grafik terintegrasi ke antarmuka. | [Bukti](README_FS_INTEGRASI_DS.md) |
| 9 | Riwayat hasil layanan Gen AI tersimpan di database. | Integrasi & Data | Terpenuhi | Pasangan pesan dan presentasi JSONB disimpan per sesi di Neon. | [Bukti](README_FS_INTEGRASI_GENAI.md) |
| 10 | Backend memvalidasi data menggunakan schema validation (seperti Joi). | Keandalan | Terpenuhi | Payload divalidasi Pydantic, lalu aturan bisnis diperiksa backend. | [Bukti](README_FS_REST_API.md) |
| 11 | Menangani kegagalan aplikasi maupun layanan Gen AI dan Data Science dengan pesan yang jelas. | Keandalan | Terpenuhi sebagian | Pesan kegagalan tersedia untuk aplikasi, model prediksi, dan Gen AI. Screenshot serta tes otomatis mencakup beberapa jalur. Cakupan pengujian visual end-to-end seluruh skenario belum tercatat. | [Pengujian](README_FS_PENGUJIAN.md) · [Kegagalan backend](../evaluasi/fullstack/pengujian/error_handling_backend.png) · [Kegagalan prediksi](../evaluasi/fullstack/pengujian/error_handling_prediksi.png) · [Kegagalan chatbot](../evaluasi/fullstack/pengujian/error_handling_chatbot.png) · [Tes Gemini](../tests/test_gemini_service.py) |
| 12 | Mockup dibuat sebelum pengembangan. | Pengalaman Pengguna | Terpenuhi sebagian | Perancangan antarmuka aplikasi dilakukan menggunakan Figma sebagai acuan implementasi frontend. Riwayat versi Figma menunjukkan aktivitas desain sejak 6 November 2026. Desain tersebut digunakan sebagai referensi dalam pengembangan antarmuka, penyesuaian tata letak, dan penyempurnaan tampilan aplikasi. | [Bukti perancangan Figma](README_FS_UI_UX.md) · [Screenshot desain awal](../evaluasi/fullstack/figma/desain_awal/figma_desain_awal.png) · [Screenshot desain revisi](../evaluasi/fullstack/figma/desain_revisi/figma_desain_revisi.png) · [Version History](../evaluasi/fullstack/figma/figma_version_history.png) · [Commit ba137b6](https://github.com/rizzu2005/bundle_model_capstone/commit/ba137b6) |
| 13 | Antarmuka responsif dengan keputusan desain yang jelas, bukan sekadar mengikuti template umum. | Pengalaman Pengguna | Terpenuhi | Grid, navigasi, form, tabel, dan grafik menyesuaikan lebar konten dengan bukti emulasi browser. | [Bukti](README_FS_RESPONSIVE.md) |
| 14 | Riwayat kode dikelola dengan Git dan GitHub (atau layanan sejenis). | Kolaborasi & Distribusi | Terpenuhi | Log lokal dan bukti GitHub menunjukkan commit, branch, dan pull request. | [Bukti](README_FS_VERSION_CONTROL.md) |
| 15 | Kontrak API atau format data disepakati dengan tim Gen AI dan Data Science sebelum pengembangan. | Kolaborasi & Distribusi | Belum diverifikasi | Kontrak API tersedia. Screenshot koordinasi menunjukkan pembahasan integrasi model dan penyesuaian UI chatbot, tanpa bukti persetujuan kontrak sebelum pengembangan. | [Kontrak REST API](README_FS_REST_API.md) · [Koordinasi lintas tim](../evaluasi/fullstack/kolaborasi/koordinasi_integrasi_lintas_tim.png) |
| 16 | Aplikasi di-deploy ke layanan gratis atau free tier (seperti Netlify, Render, Neon, atau Cloudflare Pages). | Kolaborasi & Distribusi | Terpenuhi | Frontend dan backend berjalan pada Vercel Hobby, dengan PostgreSQL pada Neon branch demo. Bukti deployment menunjukkan status Ready dan health backend mengembalikan HTTP 200. | [Deployment](README_FS_DEPLOYMENT.md) · [Frontend](../evaluasi/fullstack/deployment/vercel_frontend_deployment.png) · [Backend](../evaluasi/fullstack/deployment/vercel_backend_deployment.png) · [Health](../evaluasi/fullstack/deployment/vercel_backend_health.png) |

## Rekap

| Status | Main Quest | Side Quest |
|---|---:|---:|
| Terpenuhi | 6 | 10 |
| Terpenuhi sebagian | 0 | 3 |
| Tidak diterapkan | 0 | 2 |
| Belum diverifikasi | 0 | 1 |
| **Total** | **6** | **16** |

Seluruh **6 Main Quest** dan **10 dari 16 Side Quest** terpenuhi. Side Quest 3 dan 5 tidak diterapkan karena proyek memakai Flask dan Fetch. Side Quest 4, 11, dan 12 terpenuhi sebagian. Side Quest 15 belum dapat diverifikasi berdasarkan bukti yang tersedia.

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
- [Deployment publik, pengujian HTTP, dan delapan screenshot](README_FS_DEPLOYMENT.md)

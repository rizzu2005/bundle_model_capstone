# Arsitektur dan integrasi aplikasi

Pengelola UMKM menggunakan aplikasi React di browser. Vite menyediakan lingkungan pengembangan dan build produksi. Klien menggunakan Fetch untuk memanggil REST API Flask. Flask memakai Pydantic untuk memvalidasi payload dan Waitress sebagai server HTTP untuk pengembangan lokal. Di production, Flask berjalan sebagai Python Function di Vercel. Permintaan `/api/v1/*` dari frontend diteruskan ke backend melalui rewrite Vercel.

Backend menangani transaksi Neon PostgreSQL, membaca artefak prediksi dan data historis saat diperlukan, serta memanggil Gemini untuk balasan yang membutuhkan analisis. Panduan aplikasi yang sudah jelas dapat dijawab menggunakan basis panduan di backend. Browser berkomunikasi dengan Flask, sedangkan koneksi Neon dan kredensial Gemini berada di backend.

![Arsitektur Sistem APM](../evaluasi/fullstack/diagram/arsitektur_apm.svg)

![Alur Request dan Response API](../evaluasi/fullstack/diagram/integrasi_rest_api.svg)

![Alur Pencatatan Siklus APM](../evaluasi/fullstack/diagram/flowchart_siklus.svg)

Flowchart diperbaiki dengan memisahkan pengaturan stok dan modal awal dari input harian. Konfirmasi penutupan hari membuka hari berikutnya untuk Hari 1–2. Penyelesaian Hari 3 memungkinkan penutupan siklus. Estimasi dapat dilihat selama siklus saat input mencukupi, sedangkan penutupan menyimpan siklus untuk dilihat di riwayat. Lihat [alur penggunaan](README_FS_UI_UX.md).

Rujukan [api.py](../api.py), [src/api.js](../src/api.js), [vite.config.js](../vite.config.js) dan [chatbot.py](../chatbot.py).

Aplikasi utilitas latar belakang (_background service_) berbasis Python yang secara otomatis memantau folder `Downloads`, mencegah duplikasi dokumen berdasarkan isi kontennya, dan menamai ulang file berdasarkan judul asli di dalam dokumen.

Dibuat untuk mengatasi masalah klasik menumpuknya file referensi/jurnal dengan nama acak (seperti `document (1).pdf`, `12345.pdf`) yang sebenarnya merupakan dokumen yang sama.

## Fitur Utama (MVP)

- **Pemantauan Folder Real-Time:** Mengawasi folder `~/Downloads` secara otomatis menggunakan `watchdog`, lengkap dengan penanganan file sementara dari _browser_ (`.crdownload`, `.part`, `.tmp`).
- **Deteksi Duplikat Berbasis Konten (SHA-256):** Menghitung sidik jari biner dari setiap dokumen PDF dan DOCX. Jika dokumen identik sudah pernah disimpan sebelumnya, file duplikat baru akan langsung dihapus dan informasi lokasi file lama ditampilkan.
- **Auto-Rename Berbasis Judul Dokumen:** Membaca teks dengan ukuran _font_ terbesar pada halaman pertama PDF (atau paragraf awal pada DOCX) serta _metadata_ dokumen untuk dijadikan nama file yang rapi dan mudah dicari.
- **Database Riwayat Lokal:** Menyimpan riwayat sidik jari (_hash_) dan lokasi dokumen menggunakan SQLite (`documents.db`).

## Struktur Proyek

```text
doc-deduplicator/
├── main.py          # Titik masuk utama untuk menjalankan pemantau folder
├── watcher.py       # Logika event handler download, pengecekan duplikat, dan pemindahan file
├── extractor.py     # Modul kalkulasi SHA-256 dan ekstraksi judul dari PDF/DOCX
├── database.py      # Manajemen database SQLite lokal
├── requirements.txt # Daftar dependensi Python
└── README.md        # Dokumentasi proyek
```

## Cara Instalasi & Menjalankan (Linux/Ubuntu)

1. **Clone repository dan masuk ke direktori proyek:**

   ```bash
   git clone <url-repository-anda>
   cd doc-deduplicator
   ```

2. **Buat dan aktifkan Virtual Environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Instal pustaka yang dibutuhkan:**

   ```bash
   pip install watchdog pymupdf python-docx
   ```

4. **Jalankan aplikasi:**
   ```bash
   python main.py
   ```
   Aplikasi akan memantau folder `~/Downloads` dan menyimpan dokumen baru yang telah dirapikan ke dalam `~/Downloads/Dokumen_Tersimpan`. Tekan `Ctrl+C` untuk menghentikan program.

## Rencana Pengembangan Selanjutnya

- [ ] Notifikasi desktop native Linux (`notify-send`) saat file duplikat terdeteksi.
- [ ] Menjalankan aplikasi secara otomatis saat startup sistem (`systemd` user service).
- [ ] Pembuatan ekstensi _browser_ (Chrome/Firefox) untuk mencegat unduhan duplikat sebelum file selesai diunduh.

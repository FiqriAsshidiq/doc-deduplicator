<div align="center">

# Doc-Deduplicator & Auto-Renamer

**Utilitas latar belakang otomatis untuk mencegah penumpukan dokumen duplikat dan menamai ulang file referensi berdasarkan judul aslinya.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Linux%20%28Ubuntu%2FDebian%29-E95420?style=flat-square&logo=ubuntu&logoColor=white)](#)
[![Release](https://img.shields.io/badge/Release-v2.0-success?style=flat-square)](#)
[![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)](#)

[Fitur Utama](#fitur-utama) •
[Prasyarat Sistem](#prasyarat-sistem) •
[Instalasi](#instalasi) •
[Penggunaan](#penggunaan) •
[Arsitektur Proyek](#arsitektur-proyek) •
[Roadmap](#roadmap)

</div>

---

## Tentang Proyek

**Doc-Deduplicator & Auto-Renamer** adalah layanan desktop ringan berbasis Python yang berjalan di latar belakang untuk memantau folder `~/Downloads` secara _real-time_. Proyek ini dibuat untuk menyelesaikan masalah klasik peneliti, mahasiswa, dan pembaca jurnal:

1. File unduhan dengan nama acak atau tidak deskriptif (seperti `1706.03762.pdf`, `document (1).pdf`, `12345.docx`).
2. Dokumen kembar yang diunduh ulang secara tidak sengaja atau berasal dari repositori berbeda (misalnya _arXiv_, _IEEE_, dan _ResearchGate_).

---

## Fitur Utama

- **Pemantauan Real-Time & Background Service (`systemd`)**
  - Mengawasi `~/Downloads` secara otomatis sejak pengguna masuk (_login_) ke sesi desktop tanpa perlu membuka jendela terminal.
  - Menunggu file unduhan sementara _browser_ (`.crdownload`, `.part`, `.tmp`) selesai ditulis sepenuhnya sebelum diproses.
- **Deteksi Duplikat 2 Lapis & Auto-Sync Database**
  - **Lapis 1 — Sidik Jari Biner (`SHA-256`):** Mendeteksi file yang 100% identik secara biner meskipun nama filenya berbeda.
  - **Lapis 2 — Kemiripan Judul (_Fuzzy Matching_ $\ge 85\%$):** Mendeteksi dokumen yang sama dari sumber atau versi berbeda (beda _watermark_ atau tingkat kompresi).
  - **Auto-Sync SQLite:** Otomatis membersihkan catatan usang apabila file fisik dihapus manual lewat File Manager, sehingga unduhan ulang di masa mendatang tidak memicu peringatan duplikat palsu.
- **Ekstraksi Judul Cerdas (`PyMuPDF` & `python-docx`)**
  - Membaca teks horizontal dengan ukuran _font_ terbesar pada 45% area atas halaman pertama PDF (mengabaikan _watermark_ samping/vertikal dan metadata sistem) serta paragraf awal pada file `.docx`.
- **Pop-Up Konfirmasi Interaktif (`Tkinter`)**
  - Muncul di tengah layar saat duplikat terdeteksi dengan tombol **Salin Judul** sekali klik beserta panduan pencarian file lama.
  - Mendukung opsi **Hapus File Baru** atau **Tetap Simpan** dengan penomoran urut `(1)` maupun label sumber kustom seperti `(IEEE)` atau `(arXiv)`.
  - Dilengkapi dialog langkah kedua berbasis _checkbox_ untuk memilih dan menghapus dokumen lama apabila pengguna ingin menggantinya dengan versi baru.
- **Notifikasi Pasif & Dashboard GUI**
  - Notifikasi desktop ringan (`notify-send`) setiap kali dokumen baru selesai dirapikan.
  - Aplikasi **Dashboard GUI** terintegrasi di menu aplikasi desktop untuk mengelola riwayat dokumen, pencarian cepat, dan kontrol layanan (`Start`, `Stop`, `Restart`) dalam satu klik.

---

## Prasyarat Sistem

- Sistem Operasi: **Linux (Ubuntu 20.04+ / Debian atau turunan berbasis GNOME/X11/Wayland)**
- **Python 3.10** atau lebih baru
- Paket sistem pendukung GUI dan notifikasi desktop: `python3-venv`, `python3-tk`, `libnotify-bin`

---

## Instalasi

### 1. Instal Dependensi Sistem

```bash
sudo apt update && sudo apt install -y git python3-venv python3-tk libnotify-bin
```

### 2. Clone Repositori & Siapkan Virtual Environment

```bash
git clone https://github.com/FiqriAsshidiq/doc-deduplicator.git
cd doc-deduplicator

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Pasang sebagai Layanan Latar Belakang (`systemd` User Service)

Pastikan terminal berada di dalam direktori proyek `doc-deduplicator`, lalu jalankan perintah berikut agar jalur direktori terdeteksi secara dinamis:

```bash
mkdir -p ~/.config/systemd/user

cat << EOF > ~/.config/systemd/user/doc-deduplicator.service
[Unit]
Description=Doc-Deduplicator & Auto-Renamer Background Service
After=graphical-session.target

[Service]
Type=simple
WorkingDirectory=$(pwd)
ExecStart=$(pwd)/venv/bin/python -u $(pwd)/main.py
Environment=DISPLAY=${DISPLAY:-:0}
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now doc-deduplicator.service
```

### 4. Pasang Peluncur Aplikasi Desktop (`.desktop` Launcher)

Tambahkan ikon **Doc-Deduplicator Dashboard** ke daftar menu aplikasi sistem:

```bash
mkdir -p ~/.local/share/applications

cat << EOF > ~/.local/share/applications/doc-deduplicator.desktop
[Desktop Entry]
Version=2.0
Type=Application
Name=Doc-Deduplicator Dashboard
Comment=Kelola riwayat dokumen tersimpan dan layanan pemantau Downloads
Exec=$(pwd)/venv/bin/python $(pwd)/dashboard.py
Path=$(pwd)
Icon=system-file-manager
Terminal=false
Categories=Utility;Office;
StartupNotify=true
EOF

chmod +x ~/.local/share/applications/doc-deduplicator.desktop
update-desktop-database ~/.local/share/applications/ 2>/dev/null || true
```

---

## Penggunaan

### Alur Kerja Otomatis

1. Unduh file `.pdf` atau `.docx` melalui _browser_ (Chrome, Firefox, Edge, dll.) ke folder `~/Downloads`.
2. **Jika dokumen baru:** File otomatis diganti namanya sesuai judul di dalam dokumen, dipindahkan ke `~/Downloads/Dokumen_Tersimpan/`, dan notifikasi desktop akan muncul.
3. **Jika dokumen duplikat:** Jendela **Peringatan Dokumen Duplikat** akan muncul untuk memberi pilihan menghapus file baru, menyimpannya dengan label sumber kustom, atau mengganti versi dokumen lama.

### Membuka Dashboard GUI

Tekan tombol **Super** (Windows) di keyboard, ketik **Doc-Deduplicator**, lalu klik ikon **Doc-Deduplicator Dashboard**.

### Manajemen Layanan via Terminal (Opsional)

| Perintah                                            | Fungsi                                            |
| :-------------------------------------------------- | :------------------------------------------------ |
| `systemctl --user status doc-deduplicator.service`  | Memeriksa status layanan latar belakang           |
| `systemctl --user restart doc-deduplicator.service` | Memuat ulang layanan setelah pembaruan kode       |
| `systemctl --user stop doc-deduplicator.service`    | Menghentikan layanan pemantau sementara           |
| `journalctl --user -u doc-deduplicator.service -f`  | Memantau log aktivitas layanan secara _real-time_ |

---

## Arsitektur Proyek

```text
doc-deduplicator/
├── main.py             # Titik masuk utama background service
├── watcher.py          # Event handler pemantau Downloads, alur penyaringan & notifikasi
├── extractor.py        # Kalkulasi hash SHA-256 & ekstraksi judul cerdas PDF/DOCX
├── database.py         # Manajemen database SQLite, auto-sync & fuzzy matching judul
├── dialog.py           # Antarmuka Pop-Up konfirmasi interaktif v2 (Tkinter)
├── dashboard.py        # Dashboard GUI riwayat dokumen & kontrol systemd service
├── requirements.txt    # Daftar dependensi Python
├── .gitignore          # Pengecualian file lokal (venv, documents.db)
└── README.md           # Dokumentasi proyek
```

---

## Roadmap

- [x] Pemantauan folder `~/Downloads` _real-time_ dan ekstraksi judul berbasis ukuran _font_ tertinggi.
- [x] Deteksi duplikat 2 lapis (`SHA-256` + _Fuzzy Matching_ judul $\ge 85\%$).
- [x] Pop-Up konfirmasi interaktif dengan fitur _Salin Judul_, label kustom, dan ganti dokumen lama.
- [x] Notifikasi pasif desktop (`notify-send`) dan sinkronisasi otomatis database SQLite.
- [x] Layanan latar belakang otomatis (`systemd`) dan Dashboard GUI dengan peluncur desktop.
- [x] Ekstensi pendamping _browser_ (Chrome/Firefox) untuk mencegat unduhan duplikat sebelum file selesai diunduh.

---

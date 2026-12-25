import time
import shutil
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

import database
import extractor

# Ekstensi dokumen yang akan diproses
ALLOWED_EXTENSIONS = {".pdf", ".docx"}
# Ekstensi file sementara saat browser masih proses mengunduh
TEMP_EXTENSIONS = {".crdownload", ".part", ".tmp"}

class DownloadHandler(FileSystemEventHandler):
    def __init__(self, watch_dir: Path, target_dir: Path):
        self.watch_dir = watch_dir
        self.target_dir = target_dir
        self.target_dir.mkdir(parents=True, exist_ok=True)

    def on_created(self, event):
        if not event.is_directory:
            self._handle_file(Path(event.src_path))

    def on_moved(self, event):
        # Browser sering membuat file .crdownload lalu me-rename (move) menjadi .pdf saat selesai
        if not event.is_directory:
            self._handle_file(Path(event.dest_path))

    def _wait_until_ready(self, file_path: Path, timeout: int = 15) -> bool:
        """Menunggu hingga file selesai ditulis ke disk (ukurannya tidak berubah lagi)."""
        last_size = -1
        for _ in range(timeout * 2):
            if not file_path.exists():
                return False
            current_size = file_path.stat().st_size
            if current_size > 0 and current_size == last_size:
                return True
            last_size = current_size
            time.sleep(0.5)
        return False

    def _get_unique_target_path(self, base_name: str, ext: str) -> Path:
        """Menghindari bentrok nama jika ada dua dokumen berbeda namun judulnya sama."""
        candidate = self.target_dir / f"{base_name}{ext}"
        counter = 1
        while candidate.exists():
            candidate = self.target_dir / f"{base_name} ({counter}){ext}"
            counter += 1
        return candidate

    def _handle_file(self, file_path: Path):
        # Hanya proses file yang berada langsung di folder Downloads (bukan subfolder)
        if file_path.parent != self.watch_dir:
            return

        ext = file_path.suffix.lower()
        if ext in TEMP_EXTENSIONS or ext not in ALLOWED_EXTENSIONS:
            return

        # Tunggu file selesai di-download sempurna
        if not self._wait_until_ready(file_path):
            return

        print(f"\n[Terdeteksi] Memeriksa file: {file_path.name}")

        # 1. Hitung sidik jari (hash) isi dokumen
        file_hash = extractor.calculate_sha256(file_path)

        # 2. Cek apakah sidik jari sudah ada di database
        existing_doc = database.check_duplicate(file_hash)
        if existing_doc:
            print(f"[DUPLIKAT DITEMUKAN!] File ini sama persis dengan yang sudah ada.")
            print(f"   -> Nama tersimpan : {existing_doc['saved_name']}")
            print(f"   -> Lokasi         : {existing_doc['saved_path']}")
            
            # Hapus file duplikat yang baru saja diunduh
            try:
                file_path.unlink()
                print(f"   -> File duplikat '{file_path.name}' otomatis dihapus.")
            except Exception as e:
                print(f"   -> Gagal menghapus file duplikat: {e}")
            return

        # 3. Jika dokumen baru: Ekstrak judul dari isi dokumen
        new_title = extractor.get_document_title(file_path)
        target_path = self._get_unique_target_path(new_title, ext)

        # 4. Pindahkan & ganti nama file ke folder Dokumen_Tersimpan
        try:
            shutil.move(str(file_path), str(target_path))
            database.save_document_record(
                file_hash=file_hash,
                original_name=file_path.name,
                saved_name=target_path.name,
                saved_path=str(target_path)
            )
            print(f"[DOKUMEN BARU DISIMPAN]")
            print(f"   -> Nama Asli : {file_path.name}")
            print(f"   -> Nama Baru : {target_path.name}")
        except Exception as e:
            print(f"[Error] Gagal memindahkan file: {e}")
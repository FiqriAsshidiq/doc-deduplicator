import shutil
import subprocess
import time
from pathlib import Path
from watchdog.events import FileSystemEventHandler

import api_server
import database
import dialog
import extractor

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
TEMP_EXTENSIONS = {".crdownload", ".part", ".tmp"}


class DownloadHandler(FileSystemEventHandler):
    def __init__(self, watch_dir: Path, target_dir: Path):
        self.watch_dir = watch_dir
        self.target_dir = target_dir
        self.target_dir.mkdir(parents=True, exist_ok=True)
        self._processing_files: set[Path] = set()

    def on_created(self, event):
        if not event.is_directory:
            self._handle_file(Path(event.src_path))

    def on_moved(self, event):
        if not event.is_directory:
            self._handle_file(Path(event.dest_path))

    def on_modified(self, event):
        if not event.is_directory:
            self._handle_file(Path(event.src_path))

    def _wait_until_ready(self, file_path: Path, timeout: int = 15) -> bool:
        """Menunggu hingga file selesai ditulis ke disk."""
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

    def _notify_desktop(self, title: str, message: str):
        """Menampilkan notifikasi pasif desktop Ubuntu (notify-send)."""
        try:
            subprocess.run(
                ["notify-send", "-a", "Doc-Deduplicator", "-i", "document-save", title, message],
                check=False
            )
        except Exception:
            pass

    def _get_unique_target_path(self, base_name: str, ext: str, custom_suffix: str | None = None) -> Path:
        """Menentukan nama file tujuan (mendukung suffix kustom seperti '(juminfo)' atau angka urut)."""
        if custom_suffix:
            clean_suffix = extractor.sanitize_filename(custom_suffix, max_length=30)
            styled_base = f"{base_name} ({clean_suffix})"
        else:
            styled_base = base_name

        candidate = self.target_dir / f"{styled_base}{ext}"
        counter = 1
        while candidate.exists():
            candidate = self.target_dir / f"{styled_base} ({counter}){ext}"
            counter += 1
        return candidate

    def _delete_duplicate(self, file_path: Path):
        """Menghapus file duplikat dengan aman."""
        try:
            if file_path.exists():
                file_path.unlink()
                print(f"   -> File '{file_path.name}' dihapus sesuai pilihan pengguna.")
        except Exception as e:
            print(f"   -> Gagal menghapus file: {e}")

    def _delete_old_documents(self, doc_ids: list[int]):
        """Menghapus file fisik dan catatan database untuk dokumen lama yang dicentang user."""
        if not doc_ids:
            return
        all_docs = {d["id"]: d for d in database.get_all_documents()}
        for doc_id in doc_ids:
            doc = all_docs.get(doc_id)
            if doc:
                old_path = Path(doc["saved_path"])
                try:
                    if old_path.exists():
                        old_path.unlink()
                    database.delete_document_record(doc_id)
                    print(f"   -> Dokumen lama '{doc['saved_name']}' dihapus sesuai pilihan pengguna.")
                except Exception as e:
                    print(f"   -> Gagal menghapus dokumen lama '{doc['saved_name']}': {e}")

    def _save_file(self, file_path: Path, file_hash: str, title: str, ext: str, custom_suffix: str | None = None):
        """Memindahkan file ke folder tujuan dan mencatatnya ke database."""
        target_path = self._get_unique_target_path(title, ext, custom_suffix=custom_suffix)
        source_url = api_server.pop_pending_url(file_path.name)
        try:
            shutil.move(str(file_path), str(target_path))
            database.save_document_record(
                file_hash=file_hash,
                title=title,
                original_name=file_path.name,
                saved_name=target_path.name,
                saved_path=str(target_path),
                source_url=source_url
            )
            print("[DOKUMEN DISIMPAN]")
            print(f"   -> Nama Asli : {file_path.name}")
            print(f"   -> Nama Baru : {target_path.name}")
            self._notify_desktop("Dokumen Baru Disimpan", f"Tersimpan sebagai:\n{target_path.name}")
        except Exception as e:
            print(f"[Error] Gagal memindahkan file: {e}")

    def _handle_file(self, file_path: Path):
        if file_path.parent != self.watch_dir:
            return

        ext = file_path.suffix.lower()
        if ext in TEMP_EXTENSIONS or ext not in ALLOWED_EXTENSIONS:
            return

        if file_path in self._processing_files:
            return

        self._processing_files.add(file_path)
        try:
            if not self._wait_until_ready(file_path):
                return

            print(f"\n[Terdeteksi] Memeriksa file: {file_path.name}")
            file_hash = extractor.calculate_sha256(file_path)
            new_title = extractor.get_document_title(file_path)

            # --- LAPIS 1: Cek Sidik Jari Biner (SHA-256) ---
            existing_doc = database.check_duplicate(file_hash)
            if existing_doc:
                if not Path(existing_doc["saved_path"]).exists():
                    database.delete_document_record(existing_doc["id"])
                else:
                    print("[DUPLIKAT IDENTIK (SHA-256)!] Menunggu konfirmasi pop-up...")
                    matches = database.get_matching_documents(file_hash, new_title)
                    action, custom_suffix, delete_ids = dialog.ask_duplicate_action(
                        duplicate_type="hash",
                        new_filename=file_path.name,
                        new_title=new_title,
                        existing_doc=existing_doc,
                        matching_docs=matches
                    )
                    if action == "keep":
                        self._delete_old_documents(delete_ids)
                        self._save_file(file_path, file_hash, new_title, ext, custom_suffix)
                    else:
                        self._delete_duplicate(file_path)
                    return

            # --- LAPIS 2: Cek Kemiripan Judul (Fuzzy Matching >= 85%) ---
            similar_result = database.check_similar_title(new_title, threshold=0.85)
            if similar_result:
                existing_doc, similarity = similar_result
                if not Path(existing_doc["saved_path"]).exists():
                    database.delete_document_record(existing_doc["id"])
                else:
                    print(f"[DUPLIKAT JUDUL SERUPA ({similarity:.0%})!] Menunggu konfirmasi pop-up...")
                    matches = database.get_matching_documents(file_hash, new_title)
                    action, custom_suffix, delete_ids = dialog.ask_duplicate_action(
                        duplicate_type="title",
                        new_filename=file_path.name,
                        new_title=new_title,
                        existing_doc=existing_doc,
                        similarity=similarity,
                        matching_docs=matches
                    )
                    if action == "keep":
                        self._delete_old_documents(delete_ids)
                        self._save_file(file_path, file_hash, new_title, ext, custom_suffix)
                    else:
                        self._delete_duplicate(file_path)
                    return

            # --- Jika Dokumen Benar-Benar Baru ---
            self._save_file(file_path, file_hash, new_title, ext)
        finally:
            self._processing_files.discard(file_path)
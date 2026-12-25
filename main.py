import time
from pathlib import Path
from watchdog.observers import Observer

import database
from watcher import DownloadHandler

def main():
    # Inisialisasi database SQLite
    database.init_db()

    # Tentukan folder Downloads bawaan user Linux & folder tujuan penyimpanan rapi
    downloads_dir = Path.home() / "Downloads"
    saved_docs_dir = downloads_dir / "Dokumen_Tersimpan"

    event_handler = DownloadHandler(watch_dir=downloads_dir, target_dir=saved_docs_dir)
    observer = Observer()
    observer.schedule(event_handler, str(downloads_dir), recursive=False)
    observer.start()

    print("====================================================")
    print("Aplikasi Anti-Duplikat & Auto-Rename Dokumen AKTIF")
    print(f"Memantau folder : {downloads_dir}")
    print(f"Folder tujuan   : {saved_docs_dir}")
    print("Tekan Ctrl+C untuk menghentikan aplikasi.")
    print("====================================================")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nMenghentikan aplikasi...")
        observer.stop()
    observer.join()

if __name__ == "__main__":
    main()
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

import database
import os_utils

SERVICE_NAME = "doc-deduplicator.service"
TARGET_DIR = Path.home() / "Downloads" / "Dokumen_Tersimpan"

class _TargetFolderHandler(FileSystemEventHandler):
    """Memicu refresh tabel dashboard secara aman saat ada file berubah/dihapus di folder tujuan."""
    def __init__(self, app: "DashboardApp"):
        self.app = app

    def on_any_event(self, event):
        if not event.is_directory:
            # Jadwalkan refresh di main thread Tkinter (aman dari race condition)
            self.app.root.after(200, self.app.load_documents)

class DashboardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Doc-Deduplicator — Dashboard & Riwayat Dokumen")
        self.root.geometry("820x520")
        self.root.minsize(720, 450)

        self._build_ui()
        self.refresh_service_status()
        self.load_documents()
        self._start_folder_watcher()
        self.root.bind("<FocusIn>", lambda _: self.load_documents())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill="both", expand=True)

        # --- BAGIAN 1: Kontrol Layanan Latar Belakang ---
        ctrl_frame = ttk.LabelFrame(main_frame, text="Kontrol Layanan Pemantau (Background Service)", padding=10)
        ctrl_frame.pack(fill="x", pady=(0, 12))

        self.lbl_status = ttk.Label(ctrl_frame, text="Status: Memeriksa...", font=("Sans", 10, "bold"))
        self.lbl_status.pack(side="left", padx=(0, 15))

        ttk.Button(ctrl_frame, text="▶ Nyalakan", command=lambda: self._control_service("start")).pack(side="left", padx=4)
        ttk.Button(ctrl_frame, text="⏹ Matikan", command=lambda: self._control_service("stop")).pack(side="left", padx=4)
        ttk.Button(ctrl_frame, text="🔄 Restart", command=lambda: self._control_service("restart")).pack(side="left", padx=4)

        ttk.Button(ctrl_frame, text="📂 Buka Folder Penyimpanan", command=self._open_target_folder).pack(side="right")

        # --- BAGIAN 2: Pencarian Dokumen ---
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(search_frame, text="Cari Judul / Nama File:").pack(side="left", padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.load_documents())

        entry_search = ttk.Entry(search_frame, textvariable=self.search_var)
        entry_search.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ttk.Button(search_frame, text="Segarkan Data", command=self.load_documents).pack(side="right")

        # --- BAGIAN 3: Tabel Riwayat Dokumen ---
        table_frame = ttk.Frame(main_frame)
        table_frame.pack(fill="both", expand=True, pady=(0, 10))

        columns = ("id", "saved_name", "original_name", "created_at")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("id", text="ID")
        self.tree.heading("saved_name", text="Nama Tersimpan (Judul)")
        self.tree.heading("original_name", text="Nama Unduhan Asli")
        self.tree.heading("created_at", text="Waktu Disimpan")

        self.tree.column("id", width=45, anchor="center")
        self.tree.column("saved_name", width=340)
        self.tree.column("original_name", width=210)
        self.tree.column("created_at", width=150, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Klik dua kali pada baris langsung membuka file
        self.tree.bind("<Double-1>", lambda _: self._open_selected_file())

        # --- BAGIAN 4: Tombol Aksi Dokumen Terpilih ---
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill="x")

        ttk.Button(action_frame, text="📄 Buka File Terpilih", command=self._open_selected_file).pack(side="left", padx=(0, 6))
        ttk.Button(action_frame, text="🗑️ Hapus File & Catatan", command=self._delete_selected_doc).pack(side="left")

        self.lbl_count = ttk.Label(action_frame, text="Total: 0 dokumen", foreground="#4b5563")
        self.lbl_count.pack(side="right")

    def refresh_service_status(self):
        """Mengecek apakah systemd user service sedang aktif."""
        res = subprocess.run(
            ["systemctl", "--user", "is-active", SERVICE_NAME],
            capture_output=True, text=True
        )
        status = res.stdout.strip()
        if status == "active":
            self.lbl_status.config(text="Status: ● AKTIF (Memantau Downloads)", foreground="#15803d")
        else:
            self.lbl_status.config(text=f"Status: ○ NONAKTIF ({status})", foreground="#b91c1c")

    def _control_service(self, action: str):
        """Menjalankan start/stop/restart pada systemd user service."""
        subprocess.run(["systemctl", "--user", action, SERVICE_NAME], check=False)
        self.refresh_service_status()

    def load_documents(self):
        """Memuat ulang daftar dokumen dari database sekaligus menyinkronkan file yang terhapus manual."""
        docs = database.get_all_documents(self.search_var.get())
        valid_docs = []
        for doc in docs:
            if Path(doc["saved_path"]).exists():
                valid_docs.append(doc)
            else:
                database.delete_document_record(doc["id"])

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.doc_map = {}
        for doc in valid_docs:
            tgl = doc["created_at"].replace("T", " ")[:16]
            item_id = self.tree.insert(
                "", "end",
                values=(doc["id"], doc["saved_name"], doc["original_name"], tgl)
            )
            self.doc_map[item_id] = doc

        self.lbl_count.config(text=f"Total: {len(valid_docs)} dokumen")

    def _get_selected_doc(self) -> dict | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Pilih Dokumen", "Silakan klik salah satu dokumen di tabel terlebih dahulu.")
            return None
        return self.doc_map.get(selected[0])

    def _open_selected_file(self):
        doc = self._get_selected_doc()
        if not doc:
            return
        file_path = Path(doc["saved_path"])
        if file_path.exists():
            subprocess.Popen(["xdg-open", str(file_path)])
        else:
            messagebox.showwarning("File Hilang", f"File fisik sudah tidak ditemukan di:\n{file_path}")

    def _open_target_folder(self):
        TARGET_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.Popen(["xdg-open", str(TARGET_DIR)])

    def _delete_selected_doc(self):
        doc = self._get_selected_doc()
        if not doc:
            return
        confirm = messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Yakin ingin menghapus file dan catatannya secara permanen?\n\n{doc['saved_name']}"
        )
        if confirm:
            file_path = Path(doc["saved_path"])
            if file_path.exists():
                file_path.unlink()
            database.delete_document_record(doc["id"])
            self.load_documents()

    def _start_folder_watcher(self):
        """Memantau folder Dokumen_Tersimpan selama jendela Dashboard terbuka."""
        TARGET_DIR.mkdir(parents=True, exist_ok=True)
        self._observer = Observer()
        self._observer.schedule(_TargetFolderHandler(self), str(TARGET_DIR), recursive=False)
        self._observer.start()

    def _on_close(self):
        if hasattr(self, "_observer"):
            self._observer.stop()
            self._observer.join()
        self.root.destroy()

    def refresh_service_status(self):
        """Mengecek apakah background service sedang aktif (Linux & Windows)."""
        is_active, status = os_utils.get_service_status()
        if is_active:
            self.lbl_status.config(text="Status: ● AKTIF (Memantau Downloads)", foreground="#15803d")
        else:
            self.lbl_status.config(text=f"Status: ○ NONAKTIF ({status})", foreground="#b91c1c")

    def _control_service(self, action: str):
        """Menjalankan start/stop/restart pada background service (Linux & Windows)."""
        os_utils.control_service(action)
        self.root.after(600, self.refresh_service_status)

    def _open_selected_file(self):
        doc = self._get_selected_doc()
        if not doc:
            return
        file_path = Path(doc["saved_path"])
        if file_path.exists():
            os_utils.open_path(file_path)
        else:
            messagebox.showwarning("File Hilang", f"File fisik sudah tidak ditemukan di:\n{file_path}")

    def _open_target_folder(self):
        TARGET_DIR.mkdir(parents=True, exist_ok=True)
        os_utils.open_path(TARGET_DIR)

if __name__ == "__main__":
    database.init_db()
    root = tk.Tk()
    app = DashboardApp(root)
    root.mainloop()
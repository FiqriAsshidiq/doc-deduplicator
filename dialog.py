import tkinter as tk
from tkinter import ttk, messagebox


def _ask_replace_old_documents(parent: tk.Tk, new_doc_display: str, matching_docs: list[dict]) -> list[int] | None:
    """
    Pop-up langkah ke-2 (Pop-Up v2):
    Menampilkan daftar dokumen lama dengan checkbox agar pengguna bisa memilih
    dokumen lama mana yang ingin dihapus saat menyimpan dokumen baru.
    Mengembalikan list ID dokumen yang dicentang, atau None jika pengguna membatalkan.
    """
    selected_ids: list[int] = []
    cancelled = {"value": True}

    win = tk.Toplevel(parent)
    win.title("Kelola Dokumen Lama (Pop-Up v2)")
    win.attributes("-topmost", True)
    win.resizable(False, False)
    win.grab_set()  # Fokus penuh ke jendela ini

    w, h = 520, 420
    x = int((win.winfo_screenwidth() / 2) - (w / 2))
    y = int((win.winfo_screenheight() / 2) - (h / 2))
    win.geometry(f"{w}x{h}+{x}+{y}")

    frame = ttk.Frame(win, padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(
        frame,
        text="🔄 Pertahankan atau Hapus Dokumen Lama?",
        font=("Sans", 11, "bold"),
        foreground="#1d4ed8"
    ).pack(anchor="w", pady=(0, 8))

    ttk.Label(
        frame,
        text=f"Dokumen baru yang akan disimpan:\n📄 {new_doc_display}",
        font=("Sans", 9, "bold"),
        background="#eff6ff",
        foreground="#1e3a8a",
        padding=8
    ).pack(fill="x", pady=(0, 10))

    ttk.Label(
        frame,
        text="Centang dokumen lama di bawah ini HANYA jika ingin menghapusnya.\n(Biarkan tidak tercentang jika ingin tetap mempertahankan semuanya):",
        font=("Sans", 8),
        foreground="#374151",
        justify="left"
    ).pack(anchor="w", pady=(0, 8))

    # Area daftar checkbox dokumen lama (bisa di-scroll jika banyak)
    list_container = ttk.LabelFrame(frame, text="Daftar Dokumen Lama Terkait", padding=8)
    list_container.pack(fill="both", expand=True, pady=(0, 12))

    canvas = tk.Canvas(list_container, highlightthickness=0, height=140)
    scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
    scrollable_frame = ttk.Frame(canvas)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    check_vars: list[tuple[int, tk.BooleanVar]] = []
    for doc in matching_docs:
        var = tk.BooleanVar(value=False)
        tgl = doc.get("created_at", "")[:10]
        label_text = f"{doc['saved_name']}  (Disimpan: {tgl})"
        cb = ttk.Checkbutton(scrollable_frame, text=label_text, variable=var)
        cb.pack(anchor="w", pady=3)
        check_vars.append((doc["id"], var))

    btn_row = ttk.Frame(frame)
    btn_row.pack(fill="x")

    def on_cancel():
        cancelled["value"] = True
        win.destroy()

    def on_confirm():
        selected_ids.extend([doc_id for doc_id, var in check_vars if var.get()])
        cancelled["value"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_cancel)

    ttk.Button(btn_row, text="← Kembali", command=on_cancel).pack(side="left", expand=True, fill="x", padx=(0, 6), ipady=4)
    ttk.Button(btn_row, text="✅ Konfirmasi & Simpan", command=on_confirm).pack(side="right", expand=True, fill="x", padx=(6, 0), ipady=4)

    parent.wait_window(win)
    return None if cancelled["value"] else selected_ids


def ask_duplicate_action(
    duplicate_type: str,
    new_filename: str,
    new_title: str,
    existing_doc: dict,
    similarity: float | None = None,
    matching_docs: list[dict] | None = None
) -> tuple[str, str | None, list[int]]:
    """
    Memunculkan pop-up konfirmasi saat duplikat terdeteksi (Pop-Up v2).
    Mengembalikan tuple: (action, custom_suffix, ids_to_delete)
    """
    result = {"action": "delete", "suffix": None, "delete_ids": []}

    root = tk.Tk()
    root.title("Peringatan Dokumen Duplikat")
    root.attributes("-topmost", True)
    root.resizable(False, False)

    window_width = 520
    window_height = 470
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x_pos = int((screen_width / 2) - (window_width / 2))
    y_pos = int((screen_height / 2) - (window_height / 2))
    root.geometry(f"{window_width}x{window_height}+{x_pos}+{y_pos}")

    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill="both", expand=True)

    # 1. Header Peringatan
    if duplicate_type == "hash":
        header_text = "⚠️ Duplikat Identik Terdeteksi (Isi File 100% Sama)"
    else:
        sim_pct = f"{similarity:.0%}" if similarity else ""
        header_text = f"⚠️ Dokumen dengan Judul Serupa Terdeteksi ({sim_pct})"

    ttk.Label(main_frame, text=header_text, font=("Sans", 11, "bold"), foreground="#b91c1c").pack(anchor="w", pady=(0, 8))
    ttk.Label(main_frame, text=f"File baru diunduh : {new_filename}", font=("Sans", 9)).pack(anchor="w")
    ttk.Label(main_frame, text=f"Sudah tersimpan    : {existing_doc['saved_name']}", font=("Sans", 9, "bold")).pack(anchor="w", pady=(2, 12))

    # 2. Bagian Judul Tersimpan + Tombol Salin
    copy_frame = ttk.LabelFrame(main_frame, text="Judul Dokumen Tersimpan (Untuk Pencarian)", padding=10)
    copy_frame.pack(fill="x", pady=(0, 10))

    existing_title = existing_doc.get("title", existing_doc["saved_name"])
    title_var = tk.StringVar(value=existing_title)

    entry_title = ttk.Entry(copy_frame, textvariable=title_var, state="readonly", font=("Sans", 9))
    entry_title.pack(side="left", fill="x", expand=True, padx=(0, 8))

    def copy_to_clipboard():
        root.clipboard_clear()
        root.clipboard_append(existing_title)
        root.update()
        btn_copy.config(text="✓ Tersalin!")
        root.after(2000, lambda: btn_copy.config(text="Salin Judul"))

    btn_copy = ttk.Button(copy_frame, text="Salin Judul", command=copy_to_clipboard)
    btn_copy.pack(side="right")

    # 3. Panduan Pencarian
    guide_text = (
        "💡 Cara mengecek file lama:\n"
        "1. Klik tombol 'Salin Judul' di atas.\n"
        "2. Buka folder penyimpanan (Dokumen_Tersimpan).\n"
        "3. Tekan Ctrl+F (Search), lalu tempel (Ctrl+V) judul yang disalin."
    )
    ttk.Label(
        main_frame, text=guide_text, font=("Sans", 8),
        background="#f3f4f6", foreground="#374151", padding=8, justify="left"
    ).pack(fill="x", pady=(0, 12))

    # 4. Opsi Penamaan Jika Tetap Simpan
    rename_frame = ttk.LabelFrame(main_frame, text="Opsi Penamaan (Jika Memilih Tetap Simpan)", padding=10)
    rename_frame.pack(fill="x", pady=(0, 15))

    naming_mode = tk.StringVar(value="default")
    custom_label_var = tk.StringVar()

    def toggle_custom_entry():
        if naming_mode.get() == "custom":
            entry_custom.config(state="normal")
            entry_custom.focus()
        else:
            entry_custom.config(state="disabled")

    ttk.Radiobutton(
        rename_frame,
        text="Default otomatis — Contoh: Judul Dokumen (1).pdf",
        variable=naming_mode,
        value="default",
        command=toggle_custom_entry
    ).pack(anchor="w", pady=(0, 4))

    custom_row = ttk.Frame(rename_frame)
    custom_row.pack(fill="x")

    ttk.Radiobutton(
        custom_row,
        text="Tulis penanda sumber sendiri:",
        variable=naming_mode,
        value="custom",
        command=toggle_custom_entry
    ).pack(side="left")

    entry_custom = ttk.Entry(custom_row, textvariable=custom_label_var, state="disabled", width=22)
    entry_custom.pack(side="left", padx=(8, 4))

    ttk.Label(custom_row, text="-> Judul (label).pdf", font=("Sans", 8), foreground="#6b7280").pack(side="left")

    # 5. Tombol Keputusan Akhir
    btn_frame = ttk.Frame(main_frame)
    btn_frame.pack(fill="x", pady=(5, 0))

    def on_delete():
        result["action"] = "delete"
        root.destroy()

    def on_keep():
        if naming_mode.get() == "custom":
            label = custom_label_var.get().strip()
            if not label:
                messagebox.showwarning("Label Kosong", "Silakan isi penanda sumber (contoh: juminfo) atau pilih opsi Default.", parent=root)
                return
            suffix = label
            preview_name = f"{new_title} ({label})"
        else:
            suffix = None
            preview_name = f"{new_title} (otomatis)"

        # Jika ada daftar dokumen lama, tampilkan Pop-Up Langkah 2 (Checkbox Hapus Dokumen Lama)
        docs_list = matching_docs if matching_docs else [existing_doc]
        ids_to_del = _ask_replace_old_documents(root, preview_name, docs_list)
        if ids_to_del is None:
            # Pengguna menekan tombol Kembali, tetap di pop-up pertama
            return

        result["suffix"] = suffix
        result["delete_ids"] = ids_to_del
        result["action"] = "keep"
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_delete)

    ttk.Button(btn_frame, text="🗑️ Hapus File Baru", command=on_delete).pack(side="left", expand=True, fill="x", padx=(0, 6), ipady=4)
    ttk.Button(btn_frame, text="💾 Tetap Simpan →", command=on_keep).pack(side="right", expand=True, fill="x", padx=(6, 0), ipady=4)

    root.mainloop()
    return result["action"], result["suffix"], result["delete_ids"]
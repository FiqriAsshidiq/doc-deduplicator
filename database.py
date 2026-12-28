import sqlite3
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

DB_PATH = Path(__file__).parent / "documents.db"


def init_db():
    """Membuat tabel database jika belum ada dan memastikan kolom v3.0 tersedia."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_hash TEXT NOT NULL,
                title TEXT NOT NULL,
                original_name TEXT NOT NULL,
                saved_name TEXT NOT NULL,
                saved_path TEXT NOT NULL,
                source_url TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        # Migrasi aman untuk database v2.0 yang sudah ada (menambah kolom source_url jika belum ada)
        cursor = conn.execute("PRAGMA table_info(documents)")
        columns = [row[1] for row in cursor.fetchall()]
        if "source_url" not in columns:
            conn.execute("ALTER TABLE documents ADD COLUMN source_url TEXT DEFAULT ''")
        conn.commit()


def check_duplicate(file_hash: str) -> dict | None:
    """Lapis 1: Mengecek apakah hash SHA-256 file sudah ada di database."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM documents WHERE file_hash = ? ORDER BY id ASC LIMIT 1", (file_hash,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def check_similar_title(new_title: str, threshold: float = 0.85) -> tuple[dict, float] | None:
    """Lapis 2: Mengecek kemiripan judul (fuzzy matching) dengan dokumen yang sudah tersimpan."""
    normalized_new = new_title.lower().strip()
    if len(normalized_new) < 5:
        return None

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM documents ORDER BY id ASC")
        rows = cursor.fetchall()

        best_match = None
        highest_ratio = 0.0

        for row in rows:
            existing_title = row["title"].lower().strip()
            ratio = SequenceMatcher(None, normalized_new, existing_title).ratio()
            if ratio >= threshold and ratio > highest_ratio:
                highest_ratio = ratio
                best_match = dict(row)

        if best_match:
            return best_match, highest_ratio
    return None


def check_pre_download(original_name: str, source_url: str = "", tab_title: str = "") -> dict | None:
    """
    Pengecekan cepat untuk Ekstensi Browser sebelum file selesai diunduh:
    1. Cocokkan source_url persis.
    2. Cocokkan original_name persis.
    3. Cocokkan kemiripan judul tab halaman web (>= 85%).
    Memastikan file fisiknya masih ada di disk (auto-sync).
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute("SELECT * FROM documents ORDER BY id ASC").fetchall()]

    valid_rows = []
    for doc in rows:
        if Path(doc["saved_path"]).exists():
            valid_rows.append(doc)
        else:
            delete_document_record(doc["id"])

    # 1. Cek URL sumber
    clean_url = source_url.strip()
    if clean_url:
        for doc in valid_rows:
            if doc.get("source_url") and doc["source_url"].strip() == clean_url:
                return doc

    # 2. Cek nama file unduhan asli
    clean_name = original_name.strip().lower()
    if clean_name:
        for doc in valid_rows:
            if doc["original_name"].strip().lower() == clean_name:
                return doc

    # 3. Cek kemiripan judul tab halaman browser
    clean_tab = tab_title.strip().lower()
    if len(clean_tab) >= 8:
        for doc in valid_rows:
            existing_title = doc["title"].strip().lower()
            if existing_title and (existing_title in clean_tab or SequenceMatcher(None, clean_tab, existing_title).ratio() >= 0.85):
                return doc

    return None


def get_all_documents(search_query: str = "") -> list[dict]:
    """Mengambil seluruh catatan dokumen untuk ditampilkan di Dashboard."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if search_query.strip():
            q = f"%{search_query.strip()}%"
            cursor = conn.execute(
                "SELECT * FROM documents WHERE saved_name LIKE ? OR original_name LIKE ? OR title LIKE ? ORDER BY id DESC",
                (q, q, q)
            )
        else:
            cursor = conn.execute("SELECT * FROM documents ORDER BY id DESC")
        return [dict(row) for row in cursor.fetchall()]


def get_matching_documents(file_hash: str, title: str, threshold: float = 0.85) -> list[dict]:
    """Mengambil semua dokumen lama yang identik hash-nya atau mirip judulnya (untuk Pop-Up v2)."""
    normalized_new = title.lower().strip()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM documents ORDER BY id ASC").fetchall()

    matches = []
    for row in rows:
        doc = dict(row)
        if not Path(doc["saved_path"]).exists():
            continue
        is_same_hash = doc["file_hash"] == file_hash
        ratio = SequenceMatcher(None, normalized_new, doc["title"].lower().strip()).ratio() if len(normalized_new) >= 5 else 0.0
        if is_same_hash or ratio >= threshold:
            matches.append(doc)
    return matches


def save_document_record(
    file_hash: str,
    title: str,
    original_name: str,
    saved_name: str,
    saved_path: str,
    source_url: str = ""
):
    """Menyimpan catatan dokumen baru ke database."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO documents (file_hash, title, original_name, saved_name, saved_path, source_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (file_hash, title, original_name, saved_name, saved_path, source_url, datetime.now().isoformat())
        )
        conn.commit()


def delete_document_record(doc_id: int):
    """Menghapus catatan dokumen dari database jika file fisiknya sudah tidak ada."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "documents.db"

def init_db():
    """Membuat tabel database jika belum ada."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_hash TEXT UNIQUE NOT NULL,
                original_name TEXT NOT NULL,
                saved_name TEXT NOT NULL,
                saved_path TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

def check_duplicate(file_hash: str) -> dict | None:
    """Mengecek apakah hash file sudah ada di database. 
    Mengembalikan info dokumen lama jika duplikat, atau None jika baru."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM documents WHERE file_hash = ?", (file_hash,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

def save_document_record(file_hash: str, original_name: str, saved_name: str, saved_path: str):
    """Menyimpan catatan dokumen baru ke database."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO documents (file_hash, original_name, saved_name, saved_path, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (file_hash, original_name, saved_name, saved_path, datetime.now().isoformat())
        )
        conn.commit()
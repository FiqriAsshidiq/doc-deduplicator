import hashlib
import re
from pathlib import Path
import fitz  # PyMuPDF
from docx import Document

def calculate_sha256(file_path: Path) -> str:
    """Menghitung hash SHA-256 dari isi file secara efisien."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def sanitize_filename(title: str, max_length: int = 100) -> str:
    """Membersihkan teks judul agar aman dijadikan nama file di Linux/Windows."""
    # Ganti enter/tab/spasi berlebih menjadi satu spasi
    clean = re.sub(r'\s+', ' ', title).strip()
    # Hapus karakter ilegal untuk nama file: / \ : * ? " < > |
    clean = re.sub(r'[\\/*?:"<>|]', '', clean)
    # Potong jika terlalu panjang
    if len(clean) > max_length:
        clean = clean[:max_length].rstrip()
    return clean

def extract_pdf_title(file_path: Path) -> str | None:
    """Mencari judul PDF berdasarkan ukuran font terbesar di halaman pertama."""
    try:
        with fitz.open(file_path) as doc:
            if len(doc) == 0:
                return None

            # 1. Coba cari teks dengan ukuran font terbesar di halaman pertama
            page = doc[0]
            blocks = page.get_text("dict")["blocks"]
            
            max_font_size = 0
            title_spans = []

            for block in blocks:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        size = round(span["size"], 1)
                        # Abaikan teks terlalu pendek (misal nomor halaman atau simbol)
                        if len(text) < 4:
                            continue
                        if size > max_font_size:
                            max_font_size = size
                            title_spans = [text]
                        elif size == max_font_size:
                            title_spans.append(text)

            if title_spans:
                candidate = " ".join(title_spans)
                if len(candidate) >= 5:
                    return sanitize_filename(candidate)

            # 2. Fallback ke metadata title jika ekstraksi font gagal
            meta_title = doc.metadata.get("title", "").strip()
            if meta_title and len(meta_title) >= 5:
                return sanitize_filename(meta_title)

    except Exception as e:
        print(f"[Error PDF] Gagal membaca {file_path.name}: {e}")
    return None

def extract_docx_title(file_path: Path) -> str | None:
    """Mencari judul dari paragraf tidak kosong pertama pada file DOCX."""
    try:
        doc = Document(file_path)
        for para in doc.paragraphs:
            text = para.text.strip()
            if len(text) >= 5:
                return sanitize_filename(text)
    except Exception as e:
        print(f"[Error DOCX] Gagal membaca {file_path.name}: {e}")
    return None

def get_document_title(file_path: Path) -> str:
    """Fungsi utama untuk mendapatkan judul dokumen atau fallback ke nama asli."""
    ext = file_path.suffix.lower()
    extracted = None

    if ext == ".pdf":
        extracted = extract_pdf_title(file_path)
    elif ext == ".docx":
        extracted = extract_docx_title(file_path)

    # Jika berhasil dapat judul yang valid, gunakan itu; jika tidak, pakai nama asli
    return extracted if extracted else sanitize_filename(file_path.stem)
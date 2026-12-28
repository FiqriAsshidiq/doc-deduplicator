import hashlib
import re
from pathlib import Path
import pymupdf  # Menggunakan import pymupdf terbaru (tanpa warning)
from docx import Document

def calculate_sha256(file_path: Path) -> str:
    """Menghitung hash SHA-256 dari isi file secara efisien."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def sanitize_filename(title: str, max_length: int = 100) -> str:
    """Membersihkan teks judul agar aman dijadikan nama file."""
    clean = re.sub(r'\s+', ' ', title).strip()
    clean = re.sub(r'[\\/*?:"<>|]', '', clean)
    if len(clean) > max_length:
        clean = clean[:max_length].rstrip()
    return clean

def extract_pdf_title(file_path: Path) -> str | None:
    """Mencari judul PDF berdasarkan teks horizontal dengan font terbesar di bagian atas halaman 1."""
    try:
        with pymupdf.open(file_path) as doc:
            if len(doc) == 0:
                return None

            page = doc[0]
            page_height = page.rect.height
            blocks = page.get_text("dict")["blocks"]
            
            max_font_size = 0
            title_spans = []

            # Pola teks sampah/watermark yang harus diabaikan
            ignore_patterns = re.compile(r'^(arxiv:|doi:|http|www\.|issn|vol\.|volume\s+\d)', re.IGNORECASE)

            for block in blocks:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    # 1. Abaikan teks vertikal/miring (seperti watermark samping arXiv)
                    # Teks horizontal normal memiliki vektor arah (1.0, 0.0)
                    dir_x, dir_y = line.get("dir", (1.0, 0.0))
                    if round(dir_x, 1) != 1.0 or round(dir_y, 1) != 0.0:
                        continue

                    for span in line["spans"]:
                        text = span["text"].strip()
                        size = round(span["size"], 1)
                        y_pos = span["bbox"][1]  # Koordinat vertikal dari atas halaman

                        # 2. Abaikan teks terlalu pendek, berada di bagian bawah halaman, atau cocok pola sampah
                        if len(text) < 4 or y_pos > (page_height * 0.45):
                            continue
                        if ignore_patterns.match(text):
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

            # Fallback ke metadata title jika ekstraksi font gagal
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

    return extracted if extracted else sanitize_filename(file_path.stem)
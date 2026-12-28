import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import database

HOST = "127.0.0.1"
PORT = 8765

# Menyimpan sementara pasangan {nama_file_asli: source_url} dari browser
# agar watcher.py dapat mencatat source_url saat file selesai diunduh
_pending_urls: dict[str, str] = {}
_lock = threading.Lock()


def register_pending_url(filename: str, source_url: str):
    if filename and source_url:
        with _lock:
            _pending_urls[filename.strip().lower()] = source_url.strip()


def pop_pending_url(filename: str) -> str:
    if not filename:
        return ""
    with _lock:
        return _pending_urls.pop(filename.strip().lower(), "")


class ExtensionAPIHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"status": "ok"})

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "active", "version": "3.0"})
        else:
            self._send_json(404, {"error": "Endpoint tidak ditemukan"})

    def do_POST(self):
        if self.path != "/check":
            self._send_json(404, {"error": "Endpoint tidak ditemukan"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
            data = json.loads(raw_body)
        except Exception:
            self._send_json(400, {"error": "Payload JSON tidak valid"})
            return

        filename = data.get("filename", "")
        url = data.get("url", "")
        tab_title = data.get("tab_title", "")
        force_allow = bool(data.get("force_allow", False))

        # Jika user menekan "Tetap Unduh" dari notifikasi browser, loloskan & catat URL-nya
        if force_allow:
            register_pending_url(filename, url)
            self._send_json(200, {"decision": "ALLOW"})
            return

        duplicate_doc = database.check_pre_download(
            original_name=filename,
            source_url=url,
            tab_title=tab_title
        )

        if duplicate_doc:
            print(f"\n[Browser Intercept] Duplikat dicegat sebelum selesai unduh: {filename}")
            print(f"   -> Sudah tersimpan sebagai : {duplicate_doc['saved_name']}")
            self._send_json(200, {
                "decision": "DUPLICATE",
                "saved_name": duplicate_doc["saved_name"],
                "title": duplicate_doc["title"]
            })
        else:
            register_pending_url(filename, url)
            self._send_json(200, {"decision": "ALLOW"})

    def log_message(self, format, *args):
        # Supaya log terminal/systemd tetap bersih dari log HTTP rutin
        return


def start_api_server() -> ThreadingHTTPServer:
    """Menjalankan server API lokal di thread latar belakang (daemon)."""
    server = ThreadingHTTPServer((HOST, PORT), ExtensionAPIHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"API Ekstensi Browser AKTIF di http://{HOST}:{PORT}")
    return server
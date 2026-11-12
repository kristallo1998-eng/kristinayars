#!/usr/bin/env python3
"""Локальный сервер для проверки сайта — с поддержкой чистых URL.

    python3 tools/serve.py [порт]

Cloudflare Pages отдаёт адреса без .html (/product/14473589),
поэтому обычный http.server такие ссылки не открывает.
Этот сервер подставляет .html и index.html.
"""

import http.server
import os
import socketserver
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        rel = path.split("?")[0].split("#")[0].lstrip("/")
        target = ROOT / rel
        if target.is_dir():
            target = target / "index.html"
        elif not target.exists():
            for cand in (target.with_suffix(".html"), target / "index.html"):
                if cand.exists():
                    target = cand
                    break
        return str(target)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    os.chdir(ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", PORT), Handler) as httpd:
        print(f"Сайт: http://localhost:{PORT}/  (Ctrl+C — остановить)")
        httpd.serve_forever()

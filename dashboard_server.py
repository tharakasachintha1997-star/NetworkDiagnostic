#!/usr/bin/env python3
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"
HTML_FILE = BASE_DIR / "dashboard" / "index.html"
HOST = "127.0.0.1"
PORT = 8080

def load_reports():
    results = []
    for file in sorted(REPORT_DIR.glob("report_*.json")):
        try:
            data = json.loads(file.read_text())
            results.append({
                "date": data.get("date", file.stem),
                "target": data.get("target", "Unknown"),
                "score": data.get("score", data.get("quality_score", 0)),
                "quality": data.get("quality", "Unknown"),
                "overall": data.get("overall", "Unknown"),
                "file": file.name
            })
        except (OSError, ValueError):
            continue
    return results

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            if not HTML_FILE.is_file():
                self.send_error(404, "Dashboard HTML file not found")
                return
            content = HTML_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        elif self.path == "/api/reports":
            content = json.dumps(load_reports()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        else:
            self.send_error(404, "Not found")

    def log_message(self, fmt, *args):
        print("[Dashboard] " + (fmt % args))

if __name__ == "__main__":
    print("=" * 45)
    print(" NETWORK DIAGNOSTIC DASHBOARD v3.0")
    print("=" * 45)
    print(f"Dashboard: http://{HOST}:{PORT}")
    print(f"API:       http://{HOST}:{PORT}/api/reports")
    print("Local device access only.")
    try:
        ThreadingHTTPServer((HOST, PORT), DashboardHandler).serve_forever()
    except OSError as error:
        print("Server error:", error)

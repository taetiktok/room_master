"""
Room Master Server
- รันบนเครื่องตัวเอง: ดับเบิ้ลคลิก เริ่มใช้งาน-roommaster.bat
- รันบน Render: deploy อัตโนมัติ
"""
import http.server, json, urllib.request, re, threading, webbrowser, os, sys

PORT = int(os.environ.get("PORT", 8766))
IS_CLOUD = os.environ.get("RENDER") is not None  # ตรวจว่ารันบน Render หรือเปล่า
HTML_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "room-master-v20.html")

def make_csv_url(url):
    if "/edit" in url:
        base = url.split("/edit")[0]
        m = re.search(r'gid=(\d+)', url)
        return f"{base}/export?format=csv&gid={m.group(1)}" if m else f"{base}/export?format=csv"
    if "/pub" in url:
        return url
    return url

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args): pass  # ปิด log

    def do_GET(self):
        # ── serve HTML ──────────────────────────────────────────
        if self.path == "/" or self.path == "/index.html":
            try:
                with open(HTML_FILE, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", len(data))
                self.end_headers()
                self.wfile.write(data)
            except FileNotFoundError:
                self.send_error(404, "ไม่พบไฟล์ room-master-v20.html")
            return

        # ── proxy Google Sheets ─────────────────────────────────
        if self.path.startswith("/proxy?url="):
            from urllib.parse import unquote
            sheet_url = unquote(self.path[len("/proxy?url="):])
            csv_url   = make_csv_url(sheet_url)
            try:
                req  = urllib.request.Request(csv_url, headers={"User-Agent": "Mozilla/5.0"})
                resp = urllib.request.urlopen(req, timeout=15)
                data = resp.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", len(data))
                self.end_headers()
                self.wfile.write(data)
            except Exception as e:
                err = json.dumps({"error": str(e)}).encode()
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(err)
            return

        self.send_error(404)

def open_browser():
    import time; time.sleep(0.8)
    webbrowser.open(f"http://localhost:{PORT}")

if __name__ == "__main__":
    if not os.path.exists(HTML_FILE):
        print(f"❌ ไม่พบไฟล์ {HTML_FILE}")
        print("กรุณาวางไฟล์ server.py และ room-master-v20.html ไว้โฟลเดอร์เดียวกัน")
        input("กด Enter เพื่อปิด...")
        sys.exit(1)

    host = "0.0.0.0"  # รับ connection จากทุก IP (ใช้ได้ทั้ง local และ cloud)

    if not IS_CLOUD:
        threading.Thread(target=open_browser, daemon=True).start()
        print(f"✅ เซิร์ฟเวอร์เริ่มแล้วที่ http://localhost:{PORT}")
        print("🌐 เบราว์เซอร์จะเปิดขึ้นอัตโนมัติ...")
        print("⛔ กด Ctrl+C เพื่อหยุด")
    else:
        print(f"✅ Room Master running on port {PORT}")

    try:
        httpd = http.server.HTTPServer((host, PORT), Handler)
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nหยุดเซิร์ฟเวอร์แล้ว")

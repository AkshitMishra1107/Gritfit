"""Share only the release APK on a chosen local interface for two hours."""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import shutil
import threading


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True, help='Laptop Wi-Fi IPv4 address')
    parser.add_argument('--port', type=int, default=18080)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    apk = root / 'dist/gritfit.apk'
    if not apk.is_file():
        parser.error('Build dist/gritfit.apk first')
    import qrcode
    path = '/' + secrets.token_urlsafe(16) + '/gritfit.apk'
    url = f'http://{args.host}:{args.port}{path}'

    class DownloadHandler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.download(False)

        def do_GET(self):
            self.download(True)

        def download(self, body):
            if self.path not in (path, '/gritfit.apk'):
                self.send_error(404)
                return
            with apk.open('rb') as source:
                self.send_response(200)
                self.send_header('Content-Type', 'application/vnd.android.package-archive')
                self.send_header('Content-Disposition', 'attachment; filename="gritfit.apk"')
                self.send_header('Content-Length', str(os.fstat(source.fileno()).st_size))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.end_headers()
                if body:
                    try:
                        shutil.copyfileobj(source, self.wfile, 256 * 1024)
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        pass

    server = ThreadingHTTPServer((args.host, args.port), DownloadHandler)
    qrcode.make(url).save(root / 'dist/gritfit-download-qr.png')
    metadata = {
        'url': url,
        'pid': os.getpid(),
        'expires': (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
    }
    (root / '.tools').mkdir(exist_ok=True)
    (root / '.tools/apk-download.json').write_text(json.dumps(metadata), encoding='utf-8')
    timer = threading.Timer(7200, server.shutdown)
    timer.daemon = True
    timer.start()
    print(url, flush=True)
    try:
        server.serve_forever()
    finally:
        timer.cancel()
        server.server_close()


if __name__ == '__main__':
    main()

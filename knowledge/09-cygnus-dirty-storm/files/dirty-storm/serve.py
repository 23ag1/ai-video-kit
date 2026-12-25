"""Local server for the twilight-launch renderer.

Serves this src/ folder on 127.0.0.1 and accepts the finished PNG at
POST /save?name=<name>, written into the output folder given on the
command line.

    python3 serve.py 8773 ../01_images
"""
import http.server
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8773
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, '..', '01_images')
MAX_BYTES = 200 * 1024 * 1024
NAME = re.compile(r'/save\?name=([A-Za-z0-9_-]{1,64})')


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_POST(self):
        match = NAME.fullmatch(self.path)
        if not match:
            self.send_error(400, 'expected /save?name=<name>')
            return
        size = int(self.headers.get('Content-Length', 0))
        if size <= 0 or size > MAX_BYTES:
            self.send_error(413, 'bad size')
            return
        data = self.rfile.read(size)
        if not data.startswith(b'\x89PNG'):
            self.send_error(415, 'not a PNG')
            return
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, match.group(1) + '.png')
        with open(path, 'wb') as f:
            f.write(data)
        sys.stderr.write(f'saved {path} ({size} bytes)\n')
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')


if __name__ == '__main__':
    print(f'serving {ROOT} on http://127.0.0.1:{PORT}, saving to {OUT}', flush=True)
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()

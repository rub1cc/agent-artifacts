"""Local gallery for ~/agent-artifacts. Standard library only.

  python3 -I ~/agent-artifacts/_gallery/server.py [--port 4747]

Serves, on 127.0.0.1 only:
  /                      the gallery page (_gallery/index.html)
  /view/<folder>/        an artifact inside a top bar (home, title menu: rename, move, delete)
  /api/artifacts         every artifact: folders with an index.html, typed by their artifact.json when present
  /api/types             the types in _types/*/type.json
  /api/folders           where an artifact can move to
  POST /api/rename       {path, title}
  POST /api/move         {path, dest}
  POST /api/delete       {path}          moves the folder to the macOS Trash
  /_thumb/<folder>       a screenshot of the artifact (headless Chrome), cached in _gallery/.cache until it changes
  /<anything else>       files under ~/agent-artifacts, so artifacts open with their relative links intact
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import threading
import urllib.parse
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / '_types' / '_lib'))
from catalog import scan, types  # noqa: E402
import ops  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = HERE / '.cache' / 'thumbs'
CHROME = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
SHOTS = threading.Semaphore(2)
LOCKS = {}
PORT = 4747


def thumbnail(rel):
    """Path to a PNG screenshot of the artifact at rel, made when missing or older than the artifact."""
    folder = (ROOT / rel).resolve()
    page = folder / 'index.html'
    if ROOT not in folder.parents or not page.exists():
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / (hashlib.sha1(rel.encode()).hexdigest()[:16] + '.png')
    newest = max(f.stat().st_mtime for f in [page, *folder.glob('artifact.json')])
    if out.exists() and out.stat().st_mtime >= newest:
        return out
    lock = LOCKS.setdefault(rel, threading.Lock())
    with lock:
        if out.exists() and out.stat().st_mtime >= newest:
            return out
        if not CHROME.exists():
            return None
        with SHOTS:
            profile = tempfile.mkdtemp(prefix='gallery-chrome-')
            raw = out.with_suffix('.raw.png')
            try:
                subprocess.run([str(CHROME), '--headless=new', '--disable-gpu', '--hide-scrollbars', '--mute-audio',
                                f'--user-data-dir={profile}', '--window-size=1280,800', '--virtual-time-budget=5000',
                                f'--screenshot={raw}', f'http://127.0.0.1:{PORT}/{urllib.parse.quote(rel)}/'],
                               capture_output=True, timeout=60)
                if raw.exists():
                    subprocess.run(['sips', '-Z', '760', str(raw), '--out', str(out)], capture_output=True, timeout=30)
                    if not out.exists():
                        raw.replace(out)
            except (OSError, subprocess.SubprocessError):
                pass
            finally:
                raw.unlink(missing_ok=True)
                shutil.rmtree(profile, ignore_errors=True)
    return out if out.exists() else None


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, data, status=HTTPStatus.OK):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, ctype, cache='no-store'):
        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', cache)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass    # the browser stopped waiting (scrolled past a thumbnail, closed the tab)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(url.path)
        if path in ('/', '/index.html'):
            return self.send_file(HERE / 'index.html', 'text/html; charset=utf-8')
        if path == '/view' or path.startswith('/view/'):
            return self.send_file(HERE / 'view.html', 'text/html; charset=utf-8')
        if path == '/favicon.ico':
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
            return
        if path == '/api/artifacts':
            return self.send_json({'root': str(ROOT), 'items': scan()})
        if path == '/api/types':
            return self.send_json(types())
        if path == '/api/folders':
            return self.send_json(ops.folders())
        if path.startswith('/_thumb/'):
            shot = thumbnail(path[len('/_thumb/'):].strip('/'))
            if not shot:
                return self.send_error(HTTPStatus.NOT_FOUND)
            return self.send_file(shot, 'image/png', 'max-age=31536000' if url.query else 'no-store')
        if path.startswith('/_gallery/.cache'):
            return self.send_error(HTTPStatus.NOT_FOUND)
        self.static = True
        return super().do_GET()

    def allowed(self):
        """Writes only from the gallery page itself: right Host (no DNS rebinding), same Origin, custom header (forces
        a CORS preflight that this server never answers, so other websites can't post here)."""
        hosts = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
        origin = self.headers.get('Origin')
        return (self.headers.get('Host') in hosts
                and (origin is None or origin in {f'http://{h}' for h in hosts})
                and self.headers.get('X-Agent-Artifacts') == '1'
                and (self.headers.get('Content-Type') or '').startswith('application/json'))

    def do_POST(self):
        action = urllib.parse.urlsplit(self.path).path
        if action not in ('/api/rename', '/api/move', '/api/delete'):
            return self.send_error(HTTPStatus.NOT_FOUND)
        if not self.allowed():
            return self.send_error(HTTPStatus.FORBIDDEN)
        try:
            length = int(self.headers.get('Content-Length') or 0)
            body = json.loads(self.rfile.read(min(length, 65536)) or b'{}')
            if action == '/api/rename':
                result = ops.rename(body.get('path'), body.get('title'))
            elif action == '/api/move':
                result = ops.move(body.get('path'), body.get('dest'))
            else:
                result = ops.delete(body.get('path'))
        except ops.OpsError as err:
            return self.send_json({'error': str(err)}, HTTPStatus.BAD_REQUEST)
        except (ValueError, OSError) as err:
            return self.send_json({'error': f'failed: {err}'}, HTTPStatus.INTERNAL_SERVER_ERROR)
        return self.send_json({'ok': True, **result})

    def end_headers(self):
        if getattr(self, 'static', False):
            self.send_header('Cache-Control', 'no-cache')   # artifacts change while you work on them
        super().end_headers()

    def guess_type(self, path):
        if str(path).endswith('.md'):
            return 'text/plain; charset=utf-8'
        return super().guess_type(path)


def main():
    global PORT
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, default=PORT)
    PORT = p.parse_args().port
    server = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Handler, directory=str(ROOT)))
    print(f'Artifacts gallery: http://127.0.0.1:{PORT}/  (serving {ROOT})', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()

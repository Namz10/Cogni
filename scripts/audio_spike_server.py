"""Serve the browser audio spike on localhost and save its recordings to scratch/."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"browser_worklet.wav", "browser_recorder.webm", "browser_recorder.mp4"}


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        files = {"/": ("scripts/audio_spike.html", "text/html; charset=utf-8"), "/speech.wav": ("scratch/codemix_v4.wav", "audio/wav")}
        if self.path not in files:
            return self.send_error(404)
        path, mime = files[self.path]
        body = (ROOT / path).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_PUT(self) -> None:
        name, size = self.path.lstrip("/"), int(self.headers.get("Content-Length", 0))
        if name not in ALLOWED or size > 4_000_000:
            return self.send_error(400)
        (ROOT / "scratch" / name).write_bytes(self.rfile.read(size))
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8123), Handler).serve_forever()

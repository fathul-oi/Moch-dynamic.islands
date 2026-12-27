"""Temporary LAN server for phone <-> PC transfers, guarded by a random token."""
import html, secrets, shutil, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Moch Drop</title><style>body{font:16px sans-serif;max-width:30em;margin:auto;padding:1em}
input,textarea,button{width:100%;box-sizing:border-box;margin:.4em 0;padding:.8em}</style>
<h2>Moch Drop</h2><input type=file id=f multiple><textarea id=t placeholder="Teks untuk PC"></textarea>
<button onclick=go()>Kirim</button><p id=s></p>LINKS<script>
async function send(u,b){let r=await fetch(location.pathname+u,{method:'POST',body:b});if(!r.ok)throw 0}
async function go(){try{for(let x of f.files){s.textContent='Mengirim '+x.name;
await send('/file?name='+encodeURIComponent(x.name),x)}if(t.value)await send('/text',t.value);
s.textContent='Terkirim'}catch(e){s.textContent='Gagal, buka ulang QR di PC'}}</script>"""


class FileDrop:
    def __init__(self, cfg, events):
        self.cfg, self.events, self.server, self.url = cfg, events, None, ""
        self.shared, self.last = [], 0.0

    def start(self):
        if self.server:
            return
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))        # no packet is sent
            ip = s.getsockname()[0]
        token, drop = secrets.token_urlsafe(12), self

        class Handler(BaseHTTPRequestHandler):
            timeout = 60

            def log_message(self, *args):
                pass

            def reply(self, code, body=b""):
                self.send_response(code)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                drop.last = time.monotonic()
                parts = self.path.strip("/").split("/")
                if parts[0] != token:
                    return self.reply(404)
                if len(parts) == 1:
                    links = "".join(
                        f'<p><a href="/{token}/{i}">{html.escape(p.name)}</a></p>'
                        for i, p in enumerate(drop.shared))
                    return self.reply(200, PAGE.replace("LINKS", links).encode())
                try:
                    path = drop.shared[int(parts[1])]
                    with path.open("rb") as src:
                        self.send_response(200)
                        self.send_header("Content-Disposition",
                                         f"attachment; filename*=UTF-8''{quote(path.name)}")
                        self.send_header("Content-Length", str(path.stat().st_size))
                        self.end_headers()
                        shutil.copyfileobj(src, self.wfile)
                except (ValueError, IndexError, OSError):
                    self.reply(404)

            def do_POST(self):
                url = urlsplit(self.path)
                size = int(self.headers.get("Content-Length") or 0)
                if url.path == f"/{token}/text" and 0 < size <= 100_000:
                    text = self.rfile.read(size).decode(errors="replace")
                    drop.events.put(("text", text))
                    return self.reply(200)
                if url.path != f"/{token}/file" or not 0 <= size <= 2 * 1024**3:
                    return self.reply(404)
                name = Path(parse_qs(url.query).get("name", ["file"])[0]).name
                name = name.lstrip(".")[-120:] or "file"
                try:
                    folder = Path(drop.cfg["drop_dir"]).expanduser()
                    folder.mkdir(parents=True, exist_ok=True)
                    target, n = folder / name, 1
                    while target.exists():
                        target, n = folder / f"{n}_{name}", n + 1
                    part, left = target.with_name(target.name + ".part"), size
                    with part.open("xb") as out:
                        while left:
                            chunk = self.rfile.read(min(left, 65536))
                            if not chunk:
                                part.unlink()
                                return
                            out.write(chunk)
                            left -= len(chunk)
                            drop.last = time.monotonic()
                            drop.events.put(("progress", (name, 100 - left * 100 // size)))
                    part.rename(target)
                except OSError:
                    return self.reply(500)
                drop.events.put(("file", target.name))
                self.reply(200)

        self.server = ThreadingHTTPServer((ip, self.cfg["drop_port"]), Handler)
        self.url = f"http://{ip}:{self.server.server_port}/{token}"
        self.last = time.monotonic()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server, self.shared = None, []

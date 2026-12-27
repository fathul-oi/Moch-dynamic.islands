"""MPRIS (playerctl), LRCLIB lyrics and a monitor-source spectrum."""
import array, hashlib, json, math, re, shutil, subprocess, threading, time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CACHE = Path.home() / ".cache" / "moch-island"
SEP = "\x1f"
KEYS = ("status", "title", "artist", "album", "mpris:artUrl", "mpris:length", "position")


def http(url: str) -> bytes:
    req = Request(url, headers={"User-Agent": "moch-island/0.2"})
    with urlopen(req, timeout=8) as res:
        return res.read(5_000_000)


class Media:
    def __init__(self, cfg):
        self.cfg, self.info, self.lyrics, self.art = cfg, {}, [], b""
        self.stamp, self.bands, self.track = 0.0, [0.0] * 12, None
        for job in (self._poll, self._spectrum):
            threading.Thread(target=job, daemon=True).start()

    @property
    def playing(self):
        return self.info.get("status") == "Playing"

    def control(self, action):
        if shutil.which("playerctl"):
            subprocess.Popen(["playerctl", action])

    def lyric(self) -> str:
        pos = int(self.info.get("position") or 0) / 1e6
        if self.playing:
            pos += time.monotonic() - self.stamp
        return next((s for t, s in reversed(self.lyrics) if t <= pos), "")

    def _poll(self):
        fmt = SEP.join("{{%s}}" % k for k in KEYS)
        while shutil.which("playerctl"):
            try:
                out = subprocess.run(["playerctl", "metadata", "--format", fmt],
                                     capture_output=True, text=True, timeout=3).stdout
                parts = out.rstrip("\n").split(SEP)
                info = dict(zip(KEYS, parts)) if len(parts) == len(KEYS) else {}
                self.info, self.stamp = info, time.monotonic()
                track = (info.get("title"), info.get("artist"))
                if info and track != self.track:
                    self.track, self.lyrics, self.art = track, [], b""
                    threading.Thread(target=self._extras, args=(info,), daemon=True).start()
            except (OSError, subprocess.SubprocessError):
                pass
            time.sleep(1)

    def _extras(self, info):
        track, url = self.track, info["mpris:artUrl"]
        if url.startswith(("file:", "http:", "https:")):
            try:
                data = http(url)
                if track == self.track:
                    self.art = data
            except (OSError, ValueError):
                pass
        if not self.cfg["lyrics"]:
            return
        query = {"track_name": info["title"], "artist_name": info["artist"],
                 "album_name": info["album"],
                 "duration": int(info["mpris:length"] or 0) // 1_000_000}
        path = CACHE / (hashlib.sha1(json.dumps(query).encode()).hexdigest() + ".lrc")
        try:
            if path.exists():
                text = path.read_text()
            else:
                try:
                    body = http("https://lrclib.net/api/get?" + urlencode(query))
                    text = json.loads(body).get("syncedLyrics") or ""
                except HTTPError as exc:
                    if exc.code != 404:
                        return
                    text = ""
                CACHE.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
        except (OSError, ValueError):
            return
        lines = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)", text)
        if track == self.track:
            self.lyrics = [(int(m) * 60 + float(s), w.strip()) for m, s, w in lines]

    def _spectrum(self):
        cmd = ["parec", "-d", "@DEFAULT_MONITOR@", "--format=s16le",
               "--rate=8000", "--channels=1", "--latency-msec=30"]
        coeffs = [2 * math.cos(2 * math.pi * 80 * 1.42 ** i / 8000) for i in range(12)]
        proc = None
        while shutil.which("parec"):
            if not self.playing:
                if proc:
                    proc.kill()
                    proc.wait()
                    proc = None
                self.bands = [0.0] * 12
                time.sleep(0.5)
                continue
            proc = proc or subprocess.Popen(cmd, stdout=subprocess.PIPE)
            raw = proc.stdout.read(1024)
            if len(raw) < 1024:
                proc.wait()
                proc = None
                time.sleep(1)
                continue
            samples, bands = array.array("h", raw), []
            for c in coeffs:                      # Goertzel, one bin per bar
                a = b = 0.0
                for x in samples:
                    a, b = x + c * a - b, a
                power = math.sqrt(max(a * a + b * b - c * a * b, 0)) / 512
                bands.append(min(math.log10(1 + power) / 3.5, 1))
            self.bands = bands

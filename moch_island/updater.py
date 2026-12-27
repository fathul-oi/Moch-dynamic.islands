"""Check GitHub releases; update in place only when the user asks."""
import json, re, shutil, subprocess, sys, tempfile, threading, zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import __version__

ROOT = Path(__file__).resolve().parent.parent
FILES = ("pyproject.toml", "requirements.txt", "README.md", "LICENSE", "install.sh",
         "uninstall.sh", "config.example.json", ".gitignore")


def version(tag):
    found = re.match(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", tag.strip())
    return tuple(int(n or 0) for n in found.groups()) if found else (0, 0, 0)


def fetch(url, limit=100_000_000):
    req = Request(url, headers={"User-Agent": f"moch-island/{__version__}"})
    with urlopen(req, timeout=15) as res:
        data = res.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError("Unduhan terlalu besar")
    return data


def run(*cmd, timeout=120):
    done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if done.returncode:
        lines = (done.stderr or done.stdout).strip().splitlines()
        raise RuntimeError(lines[-1] if lines else f"{cmd[0]} gagal")
    return done.stdout


class Updater:
    def __init__(self, cfg, events):
        self.cfg, self.events, self.told = cfg, events, ""
        self.busy = threading.Lock()
        self.reset()

    def reset(self):
        self.release = None
        self.set("idle", "Belum diperiksa")

    def set(self, status, message):
        release = self.release or {}
        self.state = {"status": status, "message": message, "can": bool(self.release),
                      "notes": (release.get("body") or "")[:500]}

    def _start(self, job):
        if not self.busy.acquire(blocking=False):
            return

        def guarded():
            try:
                job()
            except HTTPError as exc:
                text = {404: "Repo atau rilis tidak ditemukan",
                        403: "Batas permintaan GitHub, coba lagi nanti",
                        429: "Batas permintaan GitHub, coba lagi nanti"}
                self.set("error", text.get(exc.code, f"GitHub error {exc.code}"))
            except (OSError, ValueError, KeyError, RuntimeError,
                    subprocess.SubprocessError, zipfile.BadZipFile) as exc:
                self.set("error", f"Gagal: {exc}")
            finally:
                self.busy.release()

        # Not a daemon: quitting must not cut a file swap in half.
        threading.Thread(target=guarded).start()

    def check(self):
        self._start(self._check)

    def update(self):
        if self.release and self.state["status"] != "done":
            self._start(self._update)

    def _check(self):
        repo = self.cfg["github_repo"].strip()
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            raise ValueError("isi GitHub Repo dengan format owner/repo")
        if self.state["status"] == "done":
            return
        self.set("checking", "Memeriksa...")
        data = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases/latest"))
        tag = data["tag_name"]
        if version(tag) <= version(__version__):
            self.release = None
            return self.set("current", "Sudah versi terbaru")
        self.release = data
        self.set("available", f"Versi baru tersedia: {tag}")
        if tag != self.told:
            self.told = tag
            self.events.put(("update", tag))

    def _pip(self, new_text, folder):
        old = ROOT / "requirements.txt"
        if old.exists() and old.read_text() == new_text:
            return
        if sys.prefix == sys.base_prefix:
            raise RuntimeError("dependensi berubah, tetapi aplikasi tidak berjalan di venv")
        self.set("updating", "Memasang dependensi...")
        target = Path(folder) / "new-requirements.txt"
        target.write_text(new_text)
        run(sys.executable, "-m", "pip", "install", "-r", str(target), timeout=900)

    def _update(self):
        if not (ROOT / "pyproject.toml").exists():
            raise RuntimeError("pasang lewat install.sh agar bisa diperbarui")
        tag = self.release["tag_name"]
        self.set("updating", "Mengunduh...")
        with tempfile.TemporaryDirectory() as tmp:
            if (ROOT / ".git").exists():
                self._git(tag, tmp)
            else:
                self._zip(Path(tmp))
        self.set("done", f"{tag} terpasang, silakan restart")

    def _git(self, tag, tmp):
        if run("git", "status", "--porcelain", "--untracked-files=no").strip():
            raise RuntimeError("ada perubahan lokal yang belum di-commit")
        url = f"https://github.com/{self.cfg['github_repo'].strip()}.git"
        run("git", "fetch", url, f"refs/tags/{tag}")
        self._pip(run("git", "show", "FETCH_HEAD:requirements.txt"), tmp)
        run("git", "merge", "--ff-only", "FETCH_HEAD")

    def _zip(self, tmp):
        assets = [a["browser_download_url"] for a in self.release.get("assets", [])
                  if a["name"].endswith(".zip")]
        archive = tmp / "release.zip"
        archive.write_bytes(fetch(assets[0] if assets else self.release["zipball_url"]))
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp / "x")
        roots = [p.parent.parent for p in (tmp / "x").rglob("moch_island/__init__.py")]
        if not roots:
            raise RuntimeError("arsip tidak berisi moch_island/")
        source = min(roots, key=lambda p: len(p.parts))
        init = (source / "moch_island" / "__init__.py").read_text()
        found = re.search(r'__version__\s*=\s*"([^"]+)"', init)
        if not found or version(found[1]) <= version(__version__):
            raise RuntimeError("__version__ di arsip belum dinaikkan")
        self._pip((source / "requirements.txt").read_text(), tmp)
        self.set("updating", "Memasang berkas...")
        live, new, old = (ROOT / n for n in ("moch_island", ".update-new", ".update-old"))
        for leftover in (new, old):
            shutil.rmtree(leftover, ignore_errors=True)
        shutil.copytree(source / "moch_island", new)
        live.rename(old)
        try:
            new.rename(live)
        except OSError:
            old.rename(live)
            raise
        for name in FILES:
            if (source / name).is_file():
                staged = ROOT / f".update-{name.lstrip('.')}"
                shutil.copy2(source / name, staged)
                staged.replace(ROOT / name)
        shutil.rmtree(old, ignore_errors=True)

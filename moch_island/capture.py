"""Global hotkey, snipping overlay and ffmpeg screen recording."""
import os, re, subprocess, time
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QPushButton, QWidget
from Xlib import X, XK, display
from Xlib.error import BadAccess, CatchError

from . import config

MODS = {"ctrl": X.ControlMask, "shift": X.ShiftMask, "alt": X.Mod1Mask, "super": X.Mod4Mask}
LOCKS = (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask)


def output(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def split(combo):
    *mods, key = [p.strip() for p in combo.split("+")]
    mods = {m.lower() for m in mods}
    if not mods <= MODS.keys() or not key or (not mods and key != "Print"):
        raise ValueError
    return mods, key.lower() if len(key) == 1 else key


def xfce_owner(mods, key):
    names = {"primary": "ctrl", "control": "ctrl"}
    listing = output("xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-lv")
    overridden = set(re.findall(r"^/(\w+)/custom/override\s+true", listing, re.M))
    for line in listing.splitlines():
        section = line.split("/")[1] if line.startswith("/") else ""
        if "/default/" in line and section in overridden:
            continue  # XFCE ignores defaults once a section is customised
        found = re.match(r"\S*/(?:custom|default)/((?:<\w+>)*)(\w+)\s+(.+)", line)
        if found:
            used = {names.get(m.lower(), m.lower()) for m in re.findall(r"\w+", found[1])}
            if used == mods and found[2].lower() == key.lower():
                return found[3].strip()


class Hotkey:
    def __init__(self):
        self.display = display.Display()
        self.root, self.current = self.display.screen().root, None

    def _ungrab(self, mask, code):
        for lock in LOCKS:
            self.root.ungrab_key(code, mask | lock)

    def set(self, combo):
        """Return an error message, or '' once the new combo is grabbed."""
        try:
            mods, key = split(combo)
            code = self.display.keysym_to_keycode(XK.string_to_keysym(key))
            if not code:
                raise ValueError
        except ValueError:
            return "Format tidak dikenal, contoh: Ctrl+Shift+S"
        owner = xfce_owner(mods, key)
        if owner:
            return f"Ditolak: dipakai xfce4-keyboard-shortcuts ({owner})"
        new = (sum(MODS[m] for m in mods), code)
        if new == self.current:
            return ""
        error = CatchError(BadAccess)
        for lock in LOCKS:
            self.root.grab_key(code, new[0] | lock, True, X.GrabModeAsync,
                               X.GrabModeAsync, onerror=error)
        self.display.sync()
        if error.get_error():
            self._ungrab(*new)
            self.display.sync()
            return "Ditolak: sudah digrab aplikasi lain"
        if self.current:
            self._ungrab(*self.current)
        self.current = new
        self.display.sync()
        return ""

    def pressed(self):
        hit = False
        while self.display.pending_events():
            hit |= self.display.next_event().type == X.KeyPress
        return hit


class Overlay(QWidget):
    """Frozen, dimmed copy of the screen with a floating toolbar."""
    def __init__(self, cfg, shot, geometry, window, finish):
        t = Qt.WindowType
        super().__init__(None, t.FramelessWindowHint | t.WindowStaysOnTopHint
                         | t.BypassWindowManagerHint)
        self.cfg, self.shot, self.window_rect, self.finish = cfg, shot, window, finish
        self.start, self.rect_ = None, QRect()
        self.setGeometry(geometry)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.bar = QFrame(self)
        self.bar.setCursor(Qt.CursorShape.ArrowCursor)
        self.bar.setStyleSheet(
            "QFrame{background:#101014;border-radius:22px}"
            "QPushButton{color:#ddd;border:0;border-radius:14px;padding:7px 11px}"
            "QPushButton:checked{background:#f1f3ff;color:#111}")
        row = QHBoxLayout(self.bar)
        self.segment(row, "capture_mode", image="Screenshot", video="Rekam")
        self.segment(row, "capture_area", region="Area", full="Layar penuh", window="Jendela")
        self.audio = self.segment(row, "audio_mode", mute="Mute", system="Sistem",
                                  both="Sistem + Mik")
        for label, action in (("Ambil", self.confirm), ("✕ Batal", lambda: self.done(None))):
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        self.layout_bar()

    def segment(self, row, key, **options):
        box = QWidget()
        inner = QHBoxLayout(box)
        inner.setContentsMargins(0, 0, 8, 0)
        for value, label in options.items():
            button = QPushButton(label)
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setChecked(self.cfg[key] == value)
            button.clicked.connect(lambda _, v=value: self.choose(key, v))
            inner.addWidget(button)
        row.addWidget(box)
        return box

    def choose(self, key, value):
        self.cfg[key] = value
        config.save(self.cfg)
        self.layout_bar()

    def layout_bar(self):
        self.audio.setVisible(self.cfg["capture_mode"] == "video")
        self.bar.layout().activate()
        self.bar.adjustSize()
        self.bar.move((self.width() - self.bar.width()) // 2, 24)
        self.update()

    def area(self):
        return {"full": self.rect(), "window": self.window_rect}.get(
            self.cfg["capture_area"], self.rect_)

    def confirm(self):
        if self.area().width() > 8 and self.area().height() > 8:
            self.done(self.area())

    def done(self, rect):
        self.releaseKeyboard()
        self.close()
        self.finish(rect)

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(self.rect(), self.shot)
        p.fillRect(self.rect(), QColor(0, 0, 0, 110))
        area = self.area()
        if not area.isEmpty():
            p.setClipRect(area)
            p.drawPixmap(self.rect(), self.shot)
            p.setPen(QPen(QColor("#7fa4f5"), 3))
            p.drawRect(area)

    def mousePressEvent(self, e):
        if self.cfg["capture_area"] == "region":
            self.start, self.rect_ = e.position().toPoint(), QRect()

    def mouseMoveEvent(self, e):
        if self.start is not None:
            self.rect_ = QRect(self.start, e.position().toPoint()).normalized() & self.rect()
            self.update()

    def mouseReleaseEvent(self, _):
        if self.start is not None:
            self.start = None
            self.confirm()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.done(None)
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.confirm()


class Capture:
    def __init__(self, cfg, say, view):
        self.cfg, self.say, self.view = cfg, say, view
        self.proc, self.overlay, self.file, self.since = None, None, None, 0.0
        self.busy, self.hotkey = False, Hotkey()
        QApplication.instance().aboutToQuit.connect(self.shutdown)

    def folder(self, kind):
        path = Path(self.cfg[f"capture_{kind}"]).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path

    def open(self):
        if self.proc:
            return self.stop()
        if self.busy:
            return
        self.busy = True
        self.view.hide()
        QTimer.singleShot(300, self._show)

    def _show(self):
        screen = QApplication.primaryScreen()
        geometry = screen.geometry()
        active = output("xprop", "-root", "_NET_ACTIVE_WINDOW").split()
        info = output("xwininfo", "-id", active[-1]) if active else ""
        nums = [re.search(rf"{k}:\s+(-?\d+)", info) for k in
                ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")]
        window = QRect()
        if all(nums):
            x, y, w, h = (int(n[1]) for n in nums)
            window = QRect(QPoint(x, y) - geometry.topLeft(), QRect(0, 0, w, h).size())
            window &= QRect(QPoint(), geometry.size())
        self.shot = screen.grabWindow(0)
        self.overlay = Overlay(self.cfg, self.shot, geometry, window, self._finish)
        self.overlay.show()
        self.overlay.activateWindow()
        self.overlay.grabKeyboard()

    def _finish(self, rect):
        origin = self.overlay.geometry().topLeft()
        self.busy = False
        self.view.show()
        if rect is None:
            return
        try:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            if self.cfg["capture_mode"] == "video":
                return self.record(rect.translated(origin), stamp)
            ratio = self.shot.devicePixelRatio()
            image = self.shot.copy(int(rect.x() * ratio), int(rect.y() * ratio),
                                   int(rect.width() * ratio), int(rect.height() * ratio))
            path = self.folder("pictures") / f"snap-{stamp}.png"
            QApplication.clipboard().setPixmap(image)
            saved = image.save(str(path))
            self.say("Screenshot tersimpan & disalin" if saved else "Gagal menyimpan",
                     path.name, "check", "happy", 6, "pictures")
        except OSError as exc:
            self.say("Tangkap layar gagal", str(exc))

    def record(self, rect, stamp):
        width, height = rect.width() // 2 * 2, rect.height() // 2 * 2
        cmd = ["ffmpeg", "-y", "-f", "x11grab", "-framerate", "30",
               "-video_size", f"{width}x{height}",
               "-i", f"{os.environ.get('DISPLAY', ':0')}+{rect.x()},{rect.y()}"]
        sounds = []
        if self.cfg["audio_mode"] != "mute":
            sink = output("pactl", "get-default-sink").strip()
            sounds += [sink + ".monitor"] if sink else []
        if self.cfg["audio_mode"] == "both":
            mic = output("pactl", "get-default-source").strip()
            sounds += [mic] if mic and not mic.endswith(".monitor") else []
        for name in sounds:
            cmd += ["-thread_queue_size", "1024", "-f", "pulse", "-i", name]
        if len(sounds) == 2:
            cmd += ["-filter_complex", "[1:a][2:a]amix=inputs=2:duration=longest[a]",
                    "-map", "0:v", "-map", "[a]"]
        self.file = self.folder("videos") / f"rec-{stamp}.mp4"
        cmd += ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-loglevel", "error", str(self.file)]
        self.log = self.folder("videos") / ".ffmpeg.log"
        with self.log.open("wb") as log:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
        self.since = time.monotonic()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write(b"q")
                self.proc.stdin.close()
            except (OSError, ValueError):
                pass

    def poll(self):
        """Called by the state loop. Returns elapsed seconds while recording."""
        if self.hotkey.pressed():
            self.open()
        if self.proc and self.proc.poll() is not None:
            if self.proc.returncode == 0:
                self.say("Rekaman tersimpan", self.file.name, "check", "happy", 6, "videos")
            else:
                error = self.log.read_text(errors="replace").strip().splitlines()
                self.say("Rekaman gagal", error[-1] if error else "ffmpeg berhenti")
            self.proc = None
        return int(time.monotonic() - self.since) if self.proc else None

    def shutdown(self):
        self.stop()
        if self.proc:
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.terminate()

"""Transparent WebEngine host and the Python <-> JavaScript bridge."""
import base64, json, queue, shutil, subprocess, time
from datetime import date, datetime, timedelta
from pathlib import Path

import qrcode
from PyQt6.QtCore import QObject, Qt, QTimer, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QCursor, QDesktopServices, QRegion
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication

from . import __version__, config, system
from .updater import Updater
from .capture import Capture
from .filedrop import FileDrop
from .media import Media
from .reminders import Reminders

USAGE = Path.home() / ".local/share/moch-island/usage.json"


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


class ScreenTime:
    """Seconds per focused app and per hour, sampled every 5 s."""
    def __init__(self):
        try:
            self.days = json.loads(USAGE.read_text())
        except (OSError, ValueError):
            self.days = {}
        self.saved = time.monotonic()

    def sample(self):
        if not shutil.which("xprop"):
            return
        win = run("xprop", "-root", "_NET_ACTIVE_WINDOW").split()
        names = run("xprop", "-id", win[-1], "WM_CLASS").split('"') if win else []
        if len(names) < 4:
            return
        day = self.days.setdefault(str(date.today()), {"apps": {}, "hours": {}})
        for key, name in (("apps", names[3]), ("hours", str(datetime.now().hour))):
            day[key][name] = day[key].get(name, 0) + 5
        if time.monotonic() - self.saved > 60:
            self.saved = time.monotonic()
            try:
                USAGE.parent.mkdir(parents=True, exist_ok=True)
                USAGE.write_text(json.dumps(self.days))
            except OSError:
                pass

    def stats(self):
        day = self.days.get(str(date.today()), {"apps": {}, "hours": {}})
        week = [str(date.today() - timedelta(days=i)) for i in range(7)]
        totals = [sum(self.days[d]["apps"].values()) for d in week if d in self.days]
        top = max(day["apps"].items(), key=lambda x: x[1], default=("-", 0))
        return {"today": sum(day["apps"].values()), "top": top,
                "avg": sum(totals) // max(len(totals), 1),
                "peak": max(day["hours"], key=day["hours"].get, default="-")}


class Bridge(QObject):
    state = pyqtSignal(str)

    def __init__(self, view):
        super().__init__()
        self.view, self.cfg, self.events = view, config.load(), queue.Queue()
        self.media = Media(self.cfg)
        self.drop = FileDrop(self.cfg, self.events)
        self.reminders = Reminders(self.cfg)
        self.screen = ScreenTime()
        self.toast, self.pomodoro, self.qr = None, 0.0, ""
        self.art, self.sys, self.ticks = None, {}, 0
        system.watch(self.cfg, self.events)
        self.grabbed, self.rev = False, 0
        self.capture = Capture(self.cfg, self.say, view)
        error = self.capture.hotkey.set(self.cfg["shortcut"])
        if error:
            self.say("Shortcut tidak aktif", error, seconds=8)
        if self.cfg["brightness_backend"] == "xrandr":
            system.set_brightness(self.cfg["brightness"], self.cfg)
        self.updater = Updater(self.cfg, self.events)
        self.next_check = time.time() + 15
        self.timer = QTimer(self, timeout=self.push)
        self.timer.start(100)

    def say(self, title, sub="", icon="bell", face="notify", seconds=4, folder=""):
        self.toast = {"title": title, "sub": sub, "icon": icon, "face": face, "folder": folder,
                      "until": time.time() + seconds if seconds else 0}

    def remind(self, item):
        text, face = item
        icon = {"drink": "drop", "prayer": "moon"}.get(face, "move")
        self.say(text, "Selesai atau tunda 5 menit", icon, face, 0)
        self.toast["item"] = item

    def push(self):
        while not self.events.empty():
            kind, data = self.events.get()
            if kind == "update":
                self.say(f"Versi baru tersedia: {data}", "Buka Pengaturan untuk memperbarui",
                         seconds=8)
            elif kind == "file":
                self.say("File diterima", data, "check", "happy")
            elif kind == "text":
                QApplication.clipboard().setText(data)
                self.say("Teks diterima", "Disalin ke clipboard", "check", "happy")
            elif kind == "progress":
                self.say("Menerima file", f"{data[1]}% · {data[0]}", "file")
            elif not (self.toast and "item" in self.toast):
                self.say(data, "Sistem")
        rec = self.capture.poll()
        now = time.time()
        if (now >= self.next_check and self.cfg["auto_check_updates"]
                and self.cfg["github_repo"]):
            self.next_check = now + 86400
            self.updater.check()
        if self.grabbed and not self.view.mask().contains(self.view.mapFromGlobal(QCursor.pos())):
            self.keyboard(False)
        if self.ticks % 10 == 0:
            for item in self.reminders.due():
                self.remind(item)
            self.sys = {"vol": system.volume(), "bright": system.brightness(),
                        "bat": system.battery()}
            if self.drop.server and time.monotonic() - self.drop.last > 300:
                self.drop.stop()
        if self.ticks % 50 == 0:
            self.screen.sample()
        self.ticks += 1
        if self.pomodoro and now >= self.pomodoro:
            self.pomodoro = 0
            self.remind(("Sesi fokus selesai", "stretch"))
        if self.toast and self.toast["until"] and now > self.toast["until"]:
            self.toast = None
        m, info = self.media, self.media.info
        pos = int(info.get("position") or 0) / 1e6
        if m.playing:
            pos += time.monotonic() - m.stamp
        index = sum(t <= pos for t, _ in m.lyrics) - 1
        lines = [m.lyrics[i][1] if 0 <= i < len(m.lyrics) else ""
                 for i in range(index - 2, index + 3)] if m.lyrics else []
        mouse = self.view.mapFromGlobal(QCursor.pos())
        data = {
            "cfg": self.cfg, "version": __version__, "update": self.updater.state, "rec": rec, "rev": self.rev, "bright": self.brightness(), "toast": self.toast, "sys": self.sys,
            "mouse": [mouse.x(), mouse.y()], "playing": m.playing,
            "media": {"title": info.get("title"), "artist": info.get("artist"),
                      "pos": pos, "len": int(info.get("mpris:length") or 0) / 1e6,
                      "lines": lines} if info else None,
            "bands": m.bands, "pomo": max(int(self.pomodoro - now), 0),
            "next": {k: max(int(v - now), 0) for k, v in self.reminders.next.items()},
            "prayers": self.reminders.times, "drop": self.qr if self.drop.server else "",
            "url": self.drop.url if self.drop.server else "",
            "stats": self.screen.stats(),
        }
        if m.art != self.art or self.ticks % 20 == 1:
            self.art = m.art
            data["art"] = base64.b64encode(m.art).decode()
        self.state.emit(json.dumps(data))

    def brightness(self):
        hardware = self.sys.get("bright")
        if hardware and self.cfg["brightness_backend"] != "xrandr":
            return int(hardware.split()[-1].rstrip("%"))
        return self.cfg["brightness"]

    def keyboard(self, grab):
        """Override-redirect windows never get focus, so grab explicitly."""
        target = self.view.focusProxy() or self.view
        if grab:
            target.setFocus()
            target.grabKeyboard()
        elif self.grabbed:
            target.releaseKeyboard()
        self.grabbed = grab

    @pyqtSlot(int, int, int, int)
    def shape(self, x, y, w, h):
        """Only the island receives input; the rest clicks through."""
        self.view.setMask(QRegion(x, y, max(w, 1), max(h, 1)))

    @pyqtSlot(str, str)
    def act(self, name, arg):
        if name == "media" and arg in ("previous", "play-pause", "next"):
            self.media.control(arg)
        elif name == "drop":
            try:
                self.drop.start()
            except OSError as exc:
                return self.say("File Drop gagal", str(exc))
            qr = qrcode.QRCode(border=2)
            qr.add_data(self.drop.url)
            grid = qr.get_matrix()
            path = "".join(f"M{x} {y}h1v1h-1z" for y, row in enumerate(grid)
                           for x, on in enumerate(row) if on)
            self.qr = (f'<svg viewBox="0 0 {len(grid)} {len(grid)}">'
                       f'<path d="{path}"/></svg>')
        elif name == "stop":
            self.drop.stop()
        elif name == "folder":
            if arg in ("pictures", "videos"):
                folder = self.capture.folder(arg)
            else:
                folder = Path(self.cfg["drop_dir"]).expanduser()
                folder.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        elif name == "snip":
            self.keyboard(False)
            self.capture.open()
        elif name == "rec_stop":
            self.capture.stop()
        elif name == "bright":
            system.quiet_until = time.monotonic() + 2
            system.set_brightness(arg, self.cfg)
            config.save(self.cfg)
        elif name == "pomo":
            self.pomodoro = time.time() + int(arg) * 60 if int(arg) else 0
        elif name == "vol":
            system.quiet_until = time.monotonic() + 2
            run("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{int(arg)}%")
        elif name == "done":
            self.toast = None
        elif name == "snooze" and self.toast and "item" in self.toast:
            self.reminders.snooze(self.toast["item"])
            self.toast = None
        elif name == "reset":
            self.reminders.reset()
        elif name == "set":
            for key, value in json.loads(arg).items():
                if key == "shortcut":
                    self.rev += 1
                    error = self.capture.hotkey.set(value)
                    if error:
                        self.say("Shortcut ditolak", error, seconds=8)
                        continue
                if key in config.DEFAULTS:
                    kind = type(config.DEFAULTS[key])
                    try:
                        self.cfg[key] = kind(value)
                    except ValueError:
                        continue
                    if key.endswith("_min"):
                        self.cfg[key] = max(self.cfg[key], 1)
                        self.reminders.reset()
            if "github_repo" in json.loads(arg):
                self.updater.reset()
                self.next_check = time.time() + 2
            config.save(self.cfg)
        elif name == "keyboard":
            self.keyboard(arg == "1")
        elif name == "check":
            self.updater.check()
        elif name == "upgrade":
            if self.capture.proc:
                self.say("Hentikan rekaman dulu", "Pembaruan belum dijalankan")
            else:
                self.updater.update()
        elif name == "restart":
            self.timer.stop()
            self.keyboard(False)
            self.drop.stop()
            self.capture.shutdown()
            self.capture.hotkey.display.close()  # releases the global grab
            QApplication.exit(75)
        elif name == "quit":
            QApplication.quit()


class Window(QWebEngineView):
    def __init__(self):
        super().__init__()
        t = Qt.WindowType
        self.setWindowFlags(t.FramelessWindowHint | t.WindowStaysOnTopHint
                            | t.Tool | t.BypassWindowManagerHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.page().setBackgroundColor(Qt.GlobalColor.transparent)
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen.x() + (screen.width() - 640) // 2, screen.y(), 640, 350)
        self.bridge = Bridge(self)
        channel = QWebChannel(self.page())
        channel.registerObject("bridge", self.bridge)
        self.page().setWebChannel(channel)
        self.load(QUrl.fromLocalFile(str(Path(__file__).parent / "ui" / "index.html")))

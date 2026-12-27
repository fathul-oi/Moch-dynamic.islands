"""Volume, brightness, battery and passive notification watching."""
import re, shutil, subprocess, threading, time
from pathlib import Path


def volume():
    try:
        out = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
                             capture_output=True, text=True, timeout=2).stdout
        return "Volume " + re.search(r"(\d+)%", out)[1] + "%"
    except (OSError, subprocess.SubprocessError, TypeError):
        return None


software = None  # xrandr percentage while brightnessctl is unused


def brightness():
    if software:
        return f"Kecerahan {software}%"
    try:
        d = next(Path("/sys/class/backlight").iterdir())
        now, top = (int((d / f).read_text()) for f in ("brightness", "max_brightness"))
        return f"Kecerahan {now * 100 // top}%"
    except (OSError, StopIteration, ValueError):
        return None


def battery():
    try:
        d = next(Path("/sys/class/power_supply").glob("BAT*"))
        status = (d / "status").read_text().strip()
        level = int((d / "capacity").read_text())
        if status == "Charging":
            return "Mengisi daya"
        return "Baterai lemah (di bawah 20%)" if level < 20 else "Memakai baterai"
    except (OSError, StopIteration, ValueError):
        return None


def watch(cfg, events):
    def levels():
        last = {}
        while True:
            for read in (volume, brightness, battery):
                value = read()
                if value and read in last and value != last[read] and time.monotonic() > quiet_until:
                    events.put(("status", value))
                last[read] = value
            time.sleep(1)

    def notifications():              # dbus-monitor only listens: notifyd keeps working
        if not shutil.which("dbus-monitor"):
            return
        rule = "interface='org.freedesktop.Notifications',member='Notify'"
        proc = subprocess.Popen(["dbus-monitor", rule], stdout=subprocess.PIPE,
                                text=True, errors="replace")
        strings = None
        for line in proc.stdout:
            if "member=Notify" in line:
                strings = []
            elif strings is not None and line.strip().startswith('string "'):
                strings.append(line.strip()[8:].rstrip('"'))
                if len(strings) == 3:          # app, icon, summary
                    if cfg["notifications"]:
                        events.put(("status", f"{strings[0]}: {strings[2]}"))
                    strings = None

    for job in (levels, notifications):
        threading.Thread(target=job, daemon=True).start()


quiet_until = 0.0  # no status toasts while a slider moves


def _ok(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, timeout=2).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def set_brightness(percent, cfg):
    """Hardware backlight first, xrandr software dimming second; floor 15%."""
    global software
    value = max(15, min(100, int(percent)))
    cfg["brightness"] = value
    if _ok("brightnessctl", "-q", "-c", "backlight", "set", f"{value}%"):
        cfg["brightness_backend"] = "brightnessctl"
        software = None
        return
    try:
        out = subprocess.run(["xrandr", "--query"], capture_output=True,
                             text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return
    found = (re.search(r"^(\S+) connected primary", out, re.M)
             or re.search(r"^(\S+) connected", out, re.M))
    if found and _ok("xrandr", "--output", found[1], "--brightness", f"{value / 100:.2f}"):
        cfg.update(brightness_backend="xrandr", brightness_output=found[1])
        software = value

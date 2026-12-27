"""Prayer times (Aladhan, cached) and water/movement timers."""
import hashlib, json, threading, time
from datetime import date, datetime
from urllib.parse import urlencode

from .media import CACHE, http

PRAYERS = {"Fajr": "Subuh", "Dhuhr": "Dzuhur", "Asr": "Ashar",
           "Maghrib": "Maghrib", "Isha": "Isya"}
WELLNESS = {"water": ("Waktunya minum air", "drink"),
            "move": ("Regangkan badan, istirahatkan mata", "stretch")}


class Reminders:
    def __init__(self, cfg):
        self.cfg, self.times, self.key, self.retry = cfg, {}, None, 0.0
        self.fired, self.later = set(), []
        self.reset()

    def reset(self):
        self.next = {k: time.time() + self.cfg[k + "_min"] * 60 for k in WELLNESS}

    def snooze(self, item):
        self.later.append((time.time() + 300, item))

    def due(self):
        cfg, now, out = self.cfg, time.time(), []
        out += [item for at, item in self.later if at <= now]
        self.later = [x for x in self.later if x[0] > now]
        for kind, item in WELLNESS.items():
            if cfg["wellness"] and now >= self.next[kind]:
                self.next[kind] = now + cfg[kind + "_min"] * 60
                out.append(item)
        if not (cfg["prayer"] and cfg["city"]):
            self.times, self.key = {}, None
            return out
        key = (str(date.today()), cfg["city"], cfg["country"], cfg["method"])
        if key != self.key or (not self.times and now > self.retry):
            self.key, self.retry = key, now + 600
            threading.Thread(target=self._fetch, args=key, daemon=True).start()
        clock = datetime.now().strftime("%H:%M")
        for name, at in self.times.items():
            if at == clock and (key[0], name) not in self.fired:
                self.fired.add((key[0], name))
                out.append((f"Waktunya sholat {name}", "prayer"))
        return out

    def _fetch(self, day, city, country, method):
        tag = hashlib.sha1(f"{city}|{country}|{method}".encode()).hexdigest()
        path = CACHE / f"prayer-{tag}.json"
        try:
            query = urlencode({"city": city, "country": country, "method": method})
            stamp = date.fromisoformat(day).strftime("%d-%m-%Y")
            data = json.loads(http(f"https://api.aladhan.com/v1/timingsByCity/{stamp}?{query}"))
            times = {v: data["data"]["timings"][k][:5] for k, v in PRAYERS.items()}
            CACHE.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(times))
        except (OSError, ValueError, KeyError, TypeError):
            try:                                  # offline: last known schedule
                times = json.loads(path.read_text())
            except (OSError, ValueError):
                return
        self.times = times

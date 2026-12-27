"""User settings stored in ~/.config/moch-island/config.json."""
import json
import logging
from pathlib import Path

PATH = Path.home() / ".config" / "moch-island" / "config.json"
DEFAULTS = {
    "mode": "capsule",        # bubble | capsule | notch
    "theme": "glass",         # glass | dark
    "opacity": 0.92,
    "autohide": True,
    "autohide_delay": 8,      # seconds
    "sleepy_after": 120,      # seconds
    "lyrics": True,
    "drop_dir": "~/Downloads/DynamicIslandDrop",
    "drop_port": 0,           # 0 = random
    "prayer": True,
    "city": "",               # empty = prayer reminders wait for a city
    "country": "Indonesia",
    "method": 20,             # Aladhan: Kemenag RI
    "wellness": True,
    "water_min": 45,
    "move_min": 60,
    "notifications": False,
    "github_repo": "",       # "owner/repo"
    "auto_check_updates": True,
    "brightness": 100,
    "brightness_backend": "",
    "brightness_output": "",
    "shortcut": "Ctrl+Shift+S",
    "capture_mode": "image",
    "capture_area": "region",
    "audio_mode": "system",
    "capture_pictures": "~/Pictures/MochSnaps",
    "capture_videos": "~/Videos/MochSnaps",
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(PATH.read_text()))
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError) as exc:
        logging.warning("Config ignored: %s", exc)
    cfg["github_repo"] = cfg["github_repo"] or DEFAULTS["github_repo"]
    return cfg


def save(cfg: dict) -> None:
    try:
        PATH.parent.mkdir(parents=True, exist_ok=True)
        PATH.write_text(json.dumps(cfg, indent=2))
    except OSError as exc:
        logging.warning("Cannot save config: %s", exc)

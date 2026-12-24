"""Persistent user settings (config.json): validation, change signals, debounced autosave."""
from __future__ import annotations

import copy
import json
import os
import sys

from PySide6.QtCore import QObject, QTimer, Signal

APP_NAME = "SnowGlass"

DEFAULTS = {
    "snow_enabled": True,
    "effect": "snow",          # snow | rain | sakura | leaves | fireflies
    "effect_mouse": True,      # particles drift away from the cursor
    "snow_intensity": 1,       # 0 = few, 1 = medium, 2 = many
    "snow_speed": 1.0,         # 0.3 .. 3.0
    "snow_size": 1.0,          # 0.5 .. 2.5
    "snow_fps": 30,            # 20 .. 60 (lower = less CPU)
    "ui_opacity": 0.70,        # glass tint opacity 0.3 .. 1.0
    "theme": "auto",           # auto | dark | light
    "language": "ru",          # ru | en
    "player_visible": True,
    "player_pos": None,
    "volume": 0.6,
    "playlist": [],
    "last_index": 0,
    "last_dir": "",
    "autostart": False,
    "minimize_to_tray": True,
    "duck_enabled": True,      # lower music while a messenger plays voice
    "duck_level": 0.25,        # music volume (x original) while voice plays
    "duck_apps": ["telegram", "whatsapp", "viber", "signal"],
    "player_style": "aura",        # glass | aura | solid | neon
    "player_accent": "cover",      # cover | blue | pink | green | orange | purple | white
    "player_radius": 22,           # 8 .. 28
    "compact_info": "full",        # full | title | cover
    "show_eq": True,
    "peek_on_track": True,
    "autohide_fullscreen": True,
    "hotkeys_enabled": True,
    "mac_mode": False,
    "popups": True,
}


def app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def config_path() -> str:
    folder = app_dir()
    path = os.path.join(folder, "config.json")
    try:
        writable = os.access(path, os.W_OK) if os.path.exists(path) else os.access(folder, os.W_OK)
    except OSError:
        writable = False
    if writable:
        return path
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    alt = os.path.join(base, APP_NAME)
    try:
        os.makedirs(alt, exist_ok=True)
    except OSError:
        pass
    return os.path.join(alt, "config.json")


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _num(lo, hi):
    return lambda v, d: min(hi, max(lo, float(v))) if _is_num(v) else d


def _int(lo, hi):
    return lambda v, d: min(hi, max(lo, int(v))) if _is_num(v) else d


def _bool(v, d):
    return v if isinstance(v, bool) else d


def _choice(*opts):
    return lambda v, d: v if v in opts else d


def _str(v, d):
    return v if isinstance(v, str) else d


def _pos(v, d):
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(_is_num(x) for x in v):
        return [int(v[0]), int(v[1])]
    return None


def _paths(v, d):
    if isinstance(v, list):
        return [x for x in v if isinstance(x, str)]
    return d


SCHEMA = {
    "mac_mode": _bool,
    "popups": _bool,
    "snow_enabled": _bool,
    "effect": _choice("snow", "rain", "sakura", "leaves", "fireflies"),
    "effect_mouse": _bool,
    "snow_intensity": _int(0, 2),
    "snow_speed": _num(0.3, 3.0),
    "snow_size": _num(0.5, 2.5),
    "snow_fps": _int(20, 60),
    "ui_opacity": _num(0.3, 1.0),
    "theme": _choice("auto", "dark", "light"),
    "language": _choice("ru", "en"),
    "player_visible": _bool,
    "player_pos": _pos,
    "volume": _num(0.0, 1.0),
    "playlist": _paths,
    "last_index": _int(0, 10_000_000),
    "last_dir": _str,
    "autostart": _bool,
    "minimize_to_tray": _bool,
    "duck_enabled": _bool,
    "duck_level": _num(0.05, 0.8),
    "duck_apps": _paths,
    "player_style": _choice("glass", "aura", "solid", "neon"),
    "player_accent": _choice("cover", "blue", "pink", "green", "orange", "purple", "white"),
    "player_radius": _int(8, 28),
    "compact_info": _choice("full", "title", "cover"),
    "show_eq": _bool,
    "peek_on_track": _bool,
    "autohide_fullscreen": _bool,
    "hotkeys_enabled": _bool,
}


class Settings(QObject):
    """Key/value store. `changed(key)` fires on every modification; saving is automatic."""

    changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.path = config_path()
        self.last_error = ""
        self._data = copy.deepcopy(DEFAULTS)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self.save)
        self.load()

    # ----------------------------------------------------------------- io
    def load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                raise ValueError("config root must be an object")
        except FileNotFoundError:
            raw = {}
            self._timer.start()  # create a fresh config.json
        except (OSError, ValueError) as exc:
            self.last_error = f"config.json is damaged ({exc}); defaults restored"
            raw = {}
            self._timer.start()
        for key, default in DEFAULTS.items():
            if key in raw:
                self._data[key] = SCHEMA[key](raw[key], default)

    def save(self) -> bool:
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
            return True
        except OSError as exc:
            self.last_error = str(exc)
            return False

    # --------------------------------------------------------------- access
    def get(self, key):
        return self._data[key]

    def set(self, key, value) -> None:
        if key not in DEFAULTS:
            raise KeyError(key)
        value = SCHEMA[key](value, self._data[key])
        if value == self._data[key]:
            return
        self._data[key] = value
        self.changed.emit(key)
        self._timer.start()

"""Unifies the local player and the system media session (Spotify, Yandex Music, Telegram...)
into one 'now playing' model for the mini player."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QImage

_GENERIC = {"music", "exe", "app", "windows", "microsoft", "media", "player", "desktop"}


@dataclass
class Info:
    title: str = ""
    artist: str = ""
    cover: Optional[QImage] = None
    playing: bool = False
    pos: int = 0
    dur: int = 0
    mode: str = "local"     # "local" | "system"
    app: str = ""


class NowPlaying(QObject):
    trackChanged = Signal()
    stateChanged = Signal()
    positionChanged = Signal(int, int)
    modeChanged = Signal(str)

    def __init__(self, local, system=None, parent=None):
        super().__init__(parent)
        self.local = local
        self.system = system
        self.info = Info()
        self._sys = None
        self._base_pos = 0
        self._base_t = 0.0
        self._cover_key = None
        self._cover_img = None
        self._prefer_local = False
        self._timer = QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._interp)
        local.trackChanged.connect(self._local_track)
        local.stateChanged.connect(self._local_state)
        local.positionChanged.connect(self._local_pos)
        local.durationChanged.connect(lambda _d: self._local_pos(local.position))
        if system is not None:
            system.updated.connect(self._on_system)
        self._rebuild()

    @property
    def mode(self) -> str:
        return self.info.mode

    # ------------------------------------------------------------ selection
    def _sys_ok(self) -> bool:
        s = self._sys
        return bool(s and (s["title"] or s["artist"]))

    def _choose(self) -> str:
        if self._prefer_local and self.local.current is not None and not (self._sys_ok() and self._sys["playing"]):
            return "local"
        if self._sys_ok() and self._sys["playing"]:
            return "system"
        if self.local.is_playing:
            return "local"
        cur = self.info.mode
        if cur == "system" and self._sys_ok():
            return "system"
        if cur == "local" and self.local.current is not None:
            return "local"
        return "system" if self._sys_ok() else "local"

    def _sys_pos(self) -> int:
        s = self._sys
        if not s:
            return 0
        pos = self._base_pos
        if s["playing"]:
            pos += int((time.monotonic() - self._base_t) * 1000)
        return min(pos, s["dur"]) if s["dur"] else pos

    def _rebuild(self) -> None:
        mode = self._choose()
        old = self.info
        if mode == "system":
            s = self._sys
            info = Info(s["title"], s["artist"], self._cover_img, s["playing"], self._sys_pos(), s["dur"],
                        "system", s["app"])
        else:
            tr = self.local.current
            info = Info(tr.title if tr else "", (tr.artist or tr.album) if tr else "", self.local.current_cover,
                        self.local.is_playing, self.local.position, self.local.duration, "local", "")
        track_changed = (old.mode, old.title, old.artist, old.app, id(old.cover)) != \
                        (info.mode, info.title, info.artist, info.app, id(info.cover))
        self.info = info
        if old.mode != info.mode:
            self.modeChanged.emit(info.mode)
        if track_changed:
            self.trackChanged.emit()
        if old.playing != info.playing:
            self.stateChanged.emit()
        self.positionChanged.emit(info.pos, info.dur)
        if info.mode == "system" and info.playing:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()

    # --------------------------------------------------------------- events
    def _on_system(self, d) -> None:
        prev_playing = bool(self._sys and self._sys["playing"])
        if d is not None:
            if d["cover_key"] != self._cover_key:
                self._cover_key = d["cover_key"]
                img = QImage.fromData(d["cover"]) if d.get("cover") else QImage()
                self._cover_img = None if img.isNull() else img
            self._base_pos = d["pos"]
            self._base_t = time.monotonic()
        else:
            self._cover_key = None
            self._cover_img = None
        self._sys = d
        if d and d["playing"] and not prev_playing:
            self._prefer_local = False
        if d and d["playing"] and not prev_playing and self.local.is_playing:
            self.local.toggle()               # an external app started: pause the local player
        self._rebuild()

    def _local_track(self, *_a) -> None:
        self._prefer_local = True      # the user just picked a local track
        self._rebuild()

    def _local_state(self, playing: bool) -> None:
        if playing:
            self._prefer_local = True
        if playing and self._sys and self._sys["playing"] and self.system is not None:
            self.system.command("pause")      # local playback started: pause the external one
        self._rebuild()

    def _local_pos(self, ms: int) -> None:
        if self.info.mode == "local":
            self.info.pos = ms
            self.info.dur = self.local.duration
            self.positionChanged.emit(ms, self.local.duration)

    def _interp(self) -> None:
        if self.info.mode == "system":
            self.info.pos = self._sys_pos()
            self.positionChanged.emit(self.info.pos, self.info.dur)

    # ------------------------------------------------------------- controls
    def toggle(self) -> None:
        if self.info.mode == "system" and self.system is not None:
            self.system.command("toggle")
        else:
            self.local.toggle()

    def next(self) -> None:
        if self.info.mode == "system" and self.system is not None:
            self.system.command("next")
        else:
            self.local.next()

    def prev(self) -> None:
        if self.info.mode == "system" and self.system is not None:
            self.system.command("prev")
        else:
            self.local.prev()

    def seek(self, ms: int) -> None:
        if self.info.mode == "system" and self.system is not None:
            self.system.command("seek", ms)
            self._base_pos, self._base_t = ms, time.monotonic()
        else:
            self.local.seek(ms)

    def source_tokens(self):
        s = self._sys
        if not s:
            return []
        toks = re.split(r"[^a-z0-9]+", (s.get("app_id") or "").lower())
        return [t for t in toks if len(t) >= 4 and t not in _GENERIC]

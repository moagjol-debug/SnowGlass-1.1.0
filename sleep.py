"""Sleep timer: after N minutes the music fades out (local player) and pauses."""
from __future__ import annotations

from PySide6.QtCore import QObject, QTimer, Signal


class SleepTimer(QObject):
    changed = Signal(int)     # remaining seconds, 0 = off
    FADE = 30                 # seconds of fade-out before pausing

    def __init__(self, now, player, parent=None):
        super().__init__(parent)
        self._now = now
        self._player = player
        self.remaining = 0
        self.minutes = 0
        self._vol = None
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

    def start(self, minutes: int) -> None:
        self.cancel(emit=False)
        if minutes <= 0:
            self.changed.emit(0)
            return
        self.minutes = minutes
        self.remaining = minutes * 60
        self._timer.start()
        self.changed.emit(self.remaining)

    def cancel(self, emit: bool = True) -> None:
        self._timer.stop()
        if self._vol is not None:
            self._player.set_volume(self._vol, save=False)
            self._vol = None
        self.remaining = 0
        self.minutes = 0
        if emit:
            self.changed.emit(0)

    def _tick(self) -> None:
        self.remaining -= 1
        if self.remaining <= self.FADE and self._now.info.mode == "local":
            if self._vol is None:
                self._vol = self._player.volume
            self._player.set_volume(self._vol * max(0, self.remaining) / self.FADE, save=False)
        if self.remaining <= 0:
            if self._now.info.playing:
                self._now.toggle()
            vol, self._vol = self._vol, None
            self._timer.stop()
            self.remaining = 0
            self.minutes = 0
            if vol is not None:
                QTimer.singleShot(700, lambda: self._player.set_volume(vol, save=False))
            self.changed.emit(0)
        else:
            self.changed.emit(self.remaining)

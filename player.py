"""Music player backend: QtMultimedia playback + tag/cover reading via mutagen."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional

from PySide6.QtCore import QObject, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QImage
from PySide6.QtMultimedia import QAudio, QAudioOutput, QMediaPlayer

try:
    from mutagen import File as MutagenFile
except Exception:  # mutagen is optional: without it we just show file names
    MutagenFile = None

AUDIO_EXTS = (".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".wma", ".aiff", ".aif")
FILE_FILTER = ("Audio files (" + " ".join("*" + e for e in AUDIO_EXTS) + ");;All files (*.*)")
COVER_NAMES = ("cover", "folder", "front", "album", "artwork")


@dataclass
class Track:
    path: str
    title: str
    artist: str = ""
    album: str = ""


def read_tags(path: str) -> Track:
    base = os.path.splitext(os.path.basename(path))[0]
    title, artist, album = base, "", ""
    if " - " in base:
        a, t = base.split(" - ", 1)
        if a.strip() and t.strip():
            artist, title = a.strip(), t.strip()
    if MutagenFile is not None:
        try:
            mf = MutagenFile(path, easy=True)
            if mf is not None and mf.tags:
                def first(key):
                    v = mf.tags.get(key)
                    return str(v[0]).strip() if v else ""
                title = first("title") or title
                artist = first("artist") or first("albumartist") or artist
                album = first("album")
        except Exception:
            pass
    return Track(path, title, artist, album)


def read_cover(path: str) -> Optional[QImage]:
    data = None
    if MutagenFile is not None:
        try:
            mf = MutagenFile(path)
            if mf is not None:
                pics = getattr(mf, "pictures", None)
                if pics:
                    data = pics[0].data
                tags = getattr(mf, "tags", None)
                if data is None and tags is not None:
                    try:
                        keys = list(tags.keys())
                    except Exception:
                        keys = []
                    for k in keys:
                        if str(k).startswith("APIC"):
                            data = tags[k].data
                            break
                    if data is None and "covr" in keys and tags["covr"]:
                        data = bytes(tags["covr"][0])
        except Exception:
            data = None
    img = QImage()
    if data and img.loadFromData(data) and not img.isNull():
        return _shrink(img)
    folder = os.path.dirname(path)
    for name in COVER_NAMES:
        for ext in (".jpg", ".jpeg", ".png"):
            candidate = os.path.join(folder, name + ext)
            if os.path.isfile(candidate) and img.load(candidate):
                return _shrink(img)
    return None


def _shrink(img: QImage, size: int = 512) -> QImage:
    if img.width() > size or img.height() > size:
        return img.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return img


class MusicPlayer(QObject):
    trackChanged = Signal(object, object)     # Track | None, QImage | None
    stateChanged = Signal(bool)               # True = playing
    positionChanged = Signal(int)
    durationChanged = Signal(int)
    playlistChanged = Signal()
    errorOccurred = Signal(str)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._s = settings
        self.tracks: List[Track] = []
        self.index = -1
        self.current_cover: Optional[QImage] = None
        self.volume = float(settings.get("volume"))
        self._errors = 0
        self.duration = 0
        self.position = 0

        self._audio = QAudioOutput(self)
        self._media = QMediaPlayer(self)
        self._media.setAudioOutput(self._audio)
        self._media.positionChanged.connect(self._on_position)
        self._media.durationChanged.connect(self._on_duration)
        self._media.playbackStateChanged.connect(self._on_state)
        self._media.mediaStatusChanged.connect(self._on_status)
        self._media.errorOccurred.connect(self._on_error)
        self.set_volume(self.volume, save=False)

        paths = [p for p in settings.get("playlist") if os.path.isfile(p)]
        self.tracks = [read_tags(p) for p in paths]
        if self.tracks:
            idx = min(int(settings.get("last_index")), len(self.tracks) - 1)
            self._load(idx, autoplay=False)

    # ------------------------------------------------------------ properties
    @property
    def current(self) -> Optional[Track]:
        return self.tracks[self.index] if 0 <= self.index < len(self.tracks) else None

    @property
    def is_playing(self) -> bool:
        return self._media.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    # --------------------------------------------------------------- loading
    def _load(self, index: int, autoplay: bool) -> None:
        self.index = index
        track = self.tracks[index]
        self.position = 0
        self.duration = 0
        self._media.setSource(QUrl.fromLocalFile(track.path))
        self.current_cover = read_cover(track.path)
        self._s.set("last_index", index)
        self.trackChanged.emit(track, self.current_cover)
        if autoplay:
            self._media.play()

    def add_files(self, paths, play: bool = False) -> int:
        existing = {os.path.normcase(t.path): i for i, t in enumerate(self.tracks)}
        first_new = len(self.tracks)
        first_valid_existing = None
        added = 0
        for p in paths:
            p = os.path.abspath(p)
            if not p.lower().endswith(AUDIO_EXTS) or not os.path.isfile(p):
                continue
            key = os.path.normcase(p)
            if key in existing:
                if first_valid_existing is None:
                    first_valid_existing = existing[key]
                continue
            self.tracks.append(read_tags(p))
            existing[key] = len(self.tracks) - 1
            added += 1
        if added:
            self._persist()
            self.playlistChanged.emit()
            if play or self.index < 0:
                self._load(first_new, autoplay=play)
        elif play and first_valid_existing is not None:
            self._load(first_valid_existing, autoplay=True)
        return added

    def add_folder(self, folder: str, play: bool = False) -> int:
        found = []
        for root, _dirs, files in os.walk(folder):
            for name in sorted(files):
                if name.lower().endswith(AUDIO_EXTS):
                    found.append(os.path.join(root, name))
            if len(found) > 5000:
                break
        return self.add_files(found[:5000], play=play)

    def clear(self) -> None:
        self._media.stop()
        self._media.setSource(QUrl())
        self.tracks = []
        self.index = -1
        self.current_cover = None
        self._persist()
        self._s.set("last_index", 0)
        self.trackChanged.emit(None, None)
        self.playlistChanged.emit()

    def _persist(self) -> None:
        self._s.set("playlist", [t.path for t in self.tracks])

    # --------------------------------------------------------------- control
    def play_index(self, index: int) -> None:
        if 0 <= index < len(self.tracks):
            self._load(index, autoplay=True)

    def toggle(self) -> None:
        if not self.tracks:
            return
        if self.is_playing:
            self._media.pause()
        else:
            if self.index < 0:
                self._load(0, autoplay=True)
            else:
                self._media.play()

    def next(self) -> None:
        if self.tracks:
            self._load((self.index + 1) % len(self.tracks), autoplay=True)

    def prev(self) -> None:
        if not self.tracks:
            return
        if self.position > 3000:
            self.seek(0)
        else:
            self._load((self.index - 1) % len(self.tracks), autoplay=True)

    def seek(self, ms: int) -> None:
        self._media.setPosition(max(0, int(ms)))

    def set_volume(self, value: float, save: bool = True) -> None:
        value = max(0.0, min(1.0, float(value)))
        self.volume = value
        try:
            linear = QAudio.convertVolume(value, QAudio.VolumeScale.LogarithmicVolumeScale,
                                          QAudio.VolumeScale.LinearVolumeScale)
        except Exception:
            linear = value * value
        self._audio.setVolume(linear)
        if save:
            self._s.set("volume", round(value, 3))

    def shutdown(self) -> None:
        self._media.stop()

    # ---------------------------------------------------------------- events
    def _on_position(self, ms: int) -> None:
        self.position = ms
        self.positionChanged.emit(ms)

    def _on_duration(self, ms: int) -> None:
        self.duration = ms
        self.durationChanged.emit(ms)

    def _on_state(self, state) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        if playing:
            self._errors = 0
        self.stateChanged.emit(playing)

    def _on_status(self, status) -> None:
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if len(self.tracks) == 1:
                self.seek(0)
                self._media.play()
            else:
                self.next()

    def _on_error(self, error, message: str = "") -> None:
        if error == QMediaPlayer.Error.NoError:
            return
        self._errors += 1
        self.errorOccurred.emit(message or "Playback error")
        if len(self.tracks) > 1 and self._errors < len(self.tracks):
            QTimer.singleShot(250, self.next)
        else:
            self._errors = 0

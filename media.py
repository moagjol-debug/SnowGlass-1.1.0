"""System media integration (Windows GSMTC): reads the current track of Spotify, Yandex Music,
Telegram, browsers, etc. and lets us control them. Needs the optional `winrt-*` packages."""
from __future__ import annotations

import asyncio
import re
import threading
from datetime import datetime, timezone

from PySide6.QtCore import QObject, Signal

import winutils

AVAILABLE = False
if winutils.IS_WINDOWS:
    try:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as _Manager,
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as _Status)
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        AVAILABLE = True
    except Exception:
        AVAILABLE = False

_FRIENDLY = (("spotify", "Spotify"), ("yandex", "Yandex Music"), ("telegram", "Telegram"),
             ("msedge", "Edge"), ("chrome", "Chrome"), ("firefox", "Firefox"), ("opera", "Opera"),
             ("brave", "Brave"), ("vlc", "VLC"), ("applemusic", "Apple Music"), ("itunes", "iTunes"),
             ("zunemusic", "Media Player"), ("mediaplayer", "Media Player"), ("deezer", "Deezer"),
             ("tidal", "TIDAL"), ("aimp", "AIMP"), ("soundcloud", "SoundCloud"), ("vk", "VK Music"))


def friendly_name(app_id: str) -> str:
    low = (app_id or "").lower()
    for key, name in _FRIENDLY:
        if key in low:
            return name
    s = (app_id or "").split("!")[0].split("_")[0]
    s = re.sub(r"\.exe$", "", s, flags=re.I)
    return s.replace(".", " ").strip() or "Media"


def _ms(value) -> int:
    try:
        if hasattr(value, "total_seconds"):
            return int(value.total_seconds() * 1000)
        return int(value / 10000)          # 100 ns ticks
    except Exception:
        return 0


async def _read_thumbnail(ref):
    stream = await ref.open_read_async()
    try:
        size = int(stream.size)
        if size <= 0 or size > 12_000_000:
            return None
        buf = Buffer(size)
        await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
        try:
            return bytes(memoryview(buf))
        except Exception:
            from winrt.windows.storage.streams import DataReader
            arr = bytearray(buf.length)
            DataReader.from_buffer(buf).read_bytes(arr)
            return bytes(arr)
    finally:
        try:
            stream.close()
        except Exception:
            pass


class MediaMonitor(QObject):
    """Polls Windows media sessions in a background thread.
    `updated(dict | None)`: title, artist, app, app_id, playing, pos, dur, cover_key, cover (bytes, once per track)."""

    updated = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.available = AVAILABLE
        self.error = ""
        self._loop = None
        self._thread = None
        self._stop = False
        self._wake = None
        self._manager = None
        self._chosen = None
        self._thumb_key = None

    # ------------------------------------------------------------ lifecycle
    def start(self) -> None:
        if not self.available or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._thread_main, name="media-monitor", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop = True
        if self._loop is not None and self._wake is not None:
            try:
                self._loop.call_soon_threadsafe(self._wake.set)
            except Exception:
                pass

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        try:
            loop.run_until_complete(self._main())
        except Exception as exc:
            self.error = str(exc)
            self.available = False
        finally:
            try:
                loop.close()
            except Exception:
                pass

    async def _main(self) -> None:
        self._manager = await _Manager.request_async()
        self._wake = asyncio.Event()
        last_sig = object()
        while not self._stop:
            try:
                info = await self._snapshot(self._manager)
            except Exception:
                info = None
            sig = None if info is None else (info["app_id"], info["title"], info["artist"], info["playing"],
                                             info["dur"], info["cover_key"])
            if sig != last_sig or (info is not None and info["playing"]):
                last_sig = sig
                self.updated.emit(info)
            try:
                await asyncio.wait_for(self._wake.wait(), 0.8)
            except asyncio.TimeoutError:
                pass
            self._wake.clear()

    # ------------------------------------------------------------- snapshot
    async def _snapshot(self, manager):
        sessions = list(manager.get_sessions())
        current = manager.get_current_session()
        cur_id = current.source_app_user_model_id if current else None
        playing = [s for s in sessions
                   if s.get_playback_info().playback_status == _Status.PLAYING]
        chosen = None
        for s in playing:
            if s.source_app_user_model_id == cur_id:
                chosen = s
                break
        if chosen is None and playing:
            chosen = playing[0]
        if chosen is None:
            chosen = current or (sessions[0] if sessions else None)
        if chosen is None:
            self._chosen = None
            return None

        app_id = chosen.source_app_user_model_id
        self._chosen = app_id
        props = await chosen.try_get_media_properties_async()
        title = (props.title or "").strip()
        artist = (props.artist or props.album_artist or "").strip()
        is_playing = chosen.get_playback_info().playback_status == _Status.PLAYING

        pos = dur = 0
        try:
            tl = chosen.get_timeline_properties()
            pos = _ms(tl.position)
            dur = max(0, _ms(tl.end_time) - _ms(tl.start_time))
            if is_playing:
                elapsed = (datetime.now(timezone.utc) - tl.last_updated_time).total_seconds()
                if 0 <= elapsed < 6 * 3600:
                    pos += int(elapsed * 1000)
            if dur:
                pos = min(pos, dur)
        except Exception:
            pass

        key = (app_id, title, artist)
        cover = None
        if key != self._thumb_key:
            self._thumb_key = key
            try:
                if props.thumbnail is not None:
                    cover = await _read_thumbnail(props.thumbnail)
            except Exception:
                cover = None
        return {"app_id": app_id, "app": friendly_name(app_id), "title": title, "artist": artist,
                "playing": is_playing, "pos": pos, "dur": dur, "cover_key": key, "cover": cover}

    # ------------------------------------------------------------- commands
    def command(self, name: str, arg=None) -> None:
        if not (self.available and self._loop and self._manager):
            return
        try:
            asyncio.run_coroutine_threadsafe(self._do(name, arg), self._loop)
        except Exception:
            pass

    async def _do(self, name: str, arg) -> None:
        target = None
        for s in self._manager.get_sessions():
            if s.source_app_user_model_id == self._chosen:
                target = s
                break
        target = target or self._manager.get_current_session()
        if target is None:
            return
        try:
            if name == "toggle":
                await target.try_toggle_play_pause_async()
            elif name == "pause":
                await target.try_pause_async()
            elif name == "next":
                await target.try_skip_next_async()
            elif name == "prev":
                await target.try_skip_previous_async()
            elif name == "seek":
                await target.try_change_playback_position_async(int(arg) * 10000)
        except Exception:
            pass
        if self._wake is not None:
            self._wake.set()

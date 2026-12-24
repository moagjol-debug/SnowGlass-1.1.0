"""Smart volume ("ducking"): while a messenger (Telegram...) plays a voice message / video circle,
the music (Spotify, Yandex Music, browsers, this app...) is smoothly lowered, then restored.
Uses Windows Core Audio through pycaw (optional dependency)."""
from __future__ import annotations

import json
import os
import threading
import time

import winutils
from settings import app_dir

AVAILABLE = False
if winutils.IS_WINDOWS:
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
        AVAILABLE = True
    except Exception:
        AVAILABLE = False

MUSIC_KEYS = ("spotify", "yandex", "яндекс", "music", "музык", "chrome", "msedge", "firefox", "opera",
              "brave", "vivaldi", "browser", "vlc", "aimp", "foobar", "itunes", "tidal", "deezer", "soundcloud",
              "winamp", "potplayer", "mpc-", "wmplayer", "groove", "zune", "mediaplayer")

PEAK_THRESHOLD = 0.015   # voice is "playing" when its audio meter exceeds this
ATTACK_TICKS = 2         # ~0.2 s of sound before ducking starts
HOLD_SECONDS = 1.1       # keep ducked this long after the voice stops


class DuckEngine:
    """Pure logic (testable): decides when to lower / restore volumes of `music` sessions."""

    def __init__(self):
        self.orig = {}          # session key -> original volume
        self.ducking = False
        self._hits = 0
        self._last_voice = -1e9
        self._sessions = {}

    def step(self, sessions, now, enabled, level, voice_keys, extra_tokens, own_pid):
        voice = False
        music = []
        for s in sessions:
            name = s.name.lower()
            if any(k in name for k in voice_keys):
                if s.active and s.peak() > PEAK_THRESHOLD:
                    voice = True
            elif s.pid == own_pid or any(k in name for k in MUSIC_KEYS) or any(t in name for t in extra_tokens):
                music.append(s)
        if not enabled:
            voice = False
            self._last_voice = -1e9
        if voice:
            self._hits += 1
            self._last_voice = now
        else:
            self._hits = 0
        if not self.ducking and self._hits >= ATTACK_TICKS:
            self.ducking = True
        elif self.ducking and not voice and now - self._last_voice > HOLD_SECONDS:
            self.ducking = False

        alive = set()
        for s in music:
            alive.add(s.key)
            self._sessions[s.key] = s
            cur = s.get_volume()
            if self.ducking:
                if s.key not in self.orig:
                    self.orig[s.key] = cur
                target = self.orig[s.key] * level
                if cur > target + 0.004:
                    s.set_volume(max(target, cur - max(0.08, (cur - target) * 0.45)))
            elif s.key in self.orig:
                target = self.orig[s.key]
                if cur < target - 0.004:
                    new = min(target, cur + 0.08)
                    s.set_volume(new)
                    if new >= target - 0.004:
                        del self.orig[s.key]
                else:
                    del self.orig[s.key]
        for k in list(self.orig):
            if k not in alive:
                del self.orig[k]
                self._sessions.pop(k, None)
        return self.ducking

    def release_all(self):
        for key, orig in list(self.orig.items()):
            s = self._sessions.get(key)
            if s is not None:
                try:
                    s.set_volume(orig)
                except Exception:
                    pass
        self.orig.clear()
        self.ducking = False


class _PycawSession:
    def __init__(self, session, name, pid):
        self._s = session
        self.name = name
        self.pid = pid
        self.key = (pid, name)
        self._meter = None

    @property
    def active(self) -> bool:
        try:
            return self._s.State == 1
        except Exception:
            return False

    def peak(self) -> float:
        try:
            if self._meter is None:
                self._meter = self._s._ctl.QueryInterface(IAudioMeterInformation)
            return float(self._meter.GetPeakValue())
        except Exception:
            return 0.0

    def get_volume(self) -> float:
        return float(self._s.SimpleAudioVolume.GetMasterVolume())

    def set_volume(self, v: float) -> None:
        self._s.SimpleAudioVolume.SetMasterVolume(max(0.0, min(1.0, float(v))), None)


class Ducker:
    def __init__(self, settings, tokens_fn=None):
        self._settings = settings
        self._tokens_fn = tokens_fn or (lambda: [])
        self.available = AVAILABLE
        self._stop = threading.Event()
        self._thread = None
        self._state_file = os.path.join(app_dir(), "duck_state.json")
        self._saved_keys = None

    def start(self) -> None:
        if not self.available or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="ducker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)

    # ----------------------------------------------------------------- core
    def _enumerate(self):
        out = []
        for s in AudioUtilities.GetAllSessions():
            try:
                proc = s.Process
                if proc is None:
                    continue
                out.append(_PycawSession(s, proc.name(), s.ProcessId))
            except Exception:
                continue
        return out

    def _run(self) -> None:
        try:
            comtypes.CoInitialize()
        except Exception:
            pass
        engine = DuckEngine()
        self._recover()
        try:
            while not self._stop.is_set():
                try:
                    st = self._settings
                    engine.step(self._enumerate(), time.monotonic(), st.get("duck_enabled"),
                                st.get("duck_level"), [k.lower() for k in st.get("duck_apps")],
                                self._tokens_fn(), os.getpid())
                    self._save_state(engine)
                except Exception:
                    self._stop.wait(1.0)
                self._stop.wait(0.1)
        finally:
            engine.release_all()
            self._save_state(engine)
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    # ------------------------------------------------- crash recovery state
    def _save_state(self, engine) -> None:
        keys = frozenset(engine.orig)
        if keys == self._saved_keys:
            return
        self._saved_keys = keys
        try:
            if keys:
                with open(self._state_file, "w", encoding="utf-8") as f:
                    json.dump({k[1]: v for k, v in engine.orig.items()}, f)
            elif os.path.exists(self._state_file):
                os.remove(self._state_file)
        except OSError:
            pass

    def _recover(self) -> None:
        """If the app crashed while ducking, put the original volumes back."""
        try:
            with open(self._state_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for s in self._enumerate():
                if s.name in saved:
                    s.set_volume(float(saved[s.name]))
            os.remove(self._state_file)
        except Exception:
            pass

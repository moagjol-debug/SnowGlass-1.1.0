"""Global hotkeys (Windows RegisterHotKey) delivered through a Qt native event filter."""
from __future__ import annotations

import winutils
from PySide6.QtCore import QAbstractNativeEventFilter, QTimer

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
WM_HOTKEY = 0x0312

if winutils.IS_WINDOWS:
    import ctypes
    from ctypes import wintypes
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    _user32.RegisterHotKey.restype = wintypes.BOOL
    _user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]


class HotkeyManager(QAbstractNativeEventFilter):
    def __init__(self):
        super().__init__()
        self._actions = {}
        self.registered = 0

    def register(self, hotkey_id: int, mods: int, vk: int, callback) -> bool:
        if not winutils.IS_WINDOWS:
            return False
        try:
            ok = bool(_user32.RegisterHotKey(None, hotkey_id, mods | MOD_NOREPEAT, vk))
        except Exception:
            ok = False
        if ok:
            self._actions[hotkey_id] = callback
            self.registered += 1
        return ok

    def unregister_all(self) -> None:
        if not winutils.IS_WINDOWS:
            return
        for hid in list(self._actions):
            try:
                _user32.UnregisterHotKey(None, hid)
            except Exception:
                pass
        self._actions.clear()
        self.registered = 0

    def nativeEventFilter(self, event_type, message):
        if winutils.IS_WINDOWS and bytes(event_type) == b"windows_generic_MSG":
            try:
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_HOTKEY:
                    cb = self._actions.get(int(msg.wParam))
                    if cb is not None:
                        QTimer.singleShot(0, cb)
                        return True, 0
            except Exception:
                pass
        return False, 0

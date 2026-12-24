"""Клавиша Win и оформление чужих окон."""
import ctypes
from ctypes import wintypes

from PySide6.QtCore import QTimer

user32 = ctypes.windll.user32


class KBD(ctypes.Structure):
    _fields_ = [("vk", wintypes.DWORD), ("scan", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


def hook_win_key(callback, on_spotlight, switcher):
    """Одиночное нажатие Win вызывает callback; сочетания Win+... работают как раньше."""
    proc_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallNextHookEx.restype = ctypes.c_ssize_t
    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, proc_type, ctypes.c_void_p, wintypes.DWORD]
    user32.SetWindowsHookExW.restype = ctypes.c_void_p
    alone = [False]

    def later(func, *args):
        QTimer.singleShot(0, lambda: func(*args))  # перехватчик должен отвечать сразу

    def proc(code, w, l):
        if code == 0:
            k = KBD.from_address(l)
            if not k.flags & 0x10:  # программные нажатия пропускаем
                down = w in (0x100, 0x104)
                alt = k.flags & 0x20 and not user32.GetAsyncKeyState(0x11) & 0x8000
                if k.vk == 0x09 and down and alt:  # Alt+Tab
                    alone[0] = False
                    switcher.active = True
                    later(switcher.tab, bool(user32.GetAsyncKeyState(0x10) & 0x8000))
                    return 1
                if switcher.active and k.vk == 0x1B and down:  # Esc: отмена
                    switcher.active = False
                    later(switcher.finish, False)
                    return 1
                if switcher.active and k.vk in (0x12, 0xA4, 0xA5) and not down:
                    switcher.active = False
                    user32.keybd_event(0xE8, 0, 0, 0)  # чтобы не открылось меню окна
                    user32.keybd_event(0xE8, 0, 2, 0)
                    later(switcher.finish)
                if k.vk in (0x5B, 0x5C):
                    if down:
                        alone[0] = True
                    elif alone[0]:
                        alone[0] = False
                        user32.keybd_event(0xE8, 0, 0, 0)  # пустая клавиша: «Пуск» не откроется
                        user32.keybd_event(0xE8, 0, 2, 0)
                        callback()
                elif down and k.vk == 0x20 and k.flags & 0x20 and not user32.GetAsyncKeyState(0x11) & 0x8000:
                    on_spotlight()  # Alt+Space
                    return 1
                elif down:
                    alone[0] = False
        return user32.CallNextHookEx(None, code, w, l)

    ref = proc_type(proc)
    handle = user32.SetWindowsHookExW(13, ref, None, 0)
    return handle, ref


def style_window(hwnd, on=True):
    """Windows 11: скруглённые углы и светлый заголовок, как на Mac."""
    def put(attr, value):
        v = wintypes.DWORD(value)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(hwnd), attr, ctypes.byref(v), 4)
    put(33, 2 if on else 0)
    put(35, 0x00EDEAEA if on else 0xFFFFFFFF)  # фон заголовка
    put(36, 0x00222222 if on else 0xFFFFFFFF)  # текст заголовка

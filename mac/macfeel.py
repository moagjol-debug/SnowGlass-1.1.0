"""Курсор, звуки, кнопки на чужих окнах и размытие панели. Всё рисуется и синтезируется здесь."""
import ctypes, math, os, random, struct, sys, wave
from ctypes import wintypes
from PySide6.QtCore import Qt, QPointF, QRectF, QTimer
from PySide6.QtGui import QPainter, QImage, QColor, QPen, QPainterPath
from PySide6.QtWidgets import QWidget, QApplication

DATA = os.path.join(os.environ.get("APPDATA", "."), "MacStyle")
enabled = {"sound": True}

# ---------- звуки ----------
SOUNDS = {  # (частоты по очереди, длина ноты, шум)
    "start": ((262, 330, 392, 523), 0.16, 0), "note": ((880, 1175), 0.09, 0),
    "charge": ((523, 784), 0.12, 0), "pop": ((620, 390), 0.05, 0), "trash": ((180, 140, 110), 0.07, 0.7),
}


def make_sound(name):
    path = os.path.join(DATA, name + ".wav")
    if not os.path.exists(path):
        notes, length, noise = SOUNDS[name]
        rate, data = 44100, bytearray()
        for f in notes:
            n = int(rate * length)
            for i in range(n):
                env = min(1, i / 200) * (1 - i / n) ** 2
                v = math.sin(2 * math.pi * f * i / rate) * (1 - noise) + random.uniform(-1, 1) * noise
                data += struct.pack("<h", int(v * env * 9000))
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(bytes(data))
    return path


def play(name):
    if enabled["sound"] and sys.platform == "win32":
        import winsound
        winsound.PlaySound(make_sound(name), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


# ---------- курсоры ----------
def draw(kind, size, angle=0):
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 32, size / 32)

    def shape(points):
        path = QPainterPath(QPointF(*points[0]))
        for pt in points[1:]:
            path.lineTo(*pt)
        path.closeSubpath()
        p.setPen(QPen(QColor("white"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(QColor("#0b0b0d"))
        p.drawPath(path)

    if kind == "arrow":
        shape([(2, 2), (2, 23), (7, 18.5), (10.5, 27), (15, 25), (11.5, 17), (18.5, 17)])
    elif kind == "hand":
        shape([(11, 3), (15, 3), (15, 13), (25, 15), (23, 28), (12, 28), (5, 19), (8, 16), (11, 19)])
    elif kind == "text":
        for color, width in (("white", 4), ("#0b0b0d", 1.8)):
            p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
            for a, b in (((16, 7), (16, 25)), ((12, 6), (20, 6)), ((12, 26), (20, 26))):
                p.drawLine(QPointF(*a), QPointF(*b))
    else:  # разноцветный круг загрузки
        p.setPen(Qt.NoPen)
        colors = ("#ff453a", "#ff9f0a", "#ffd60a", "#32d74b", "#0a84ff", "#bf5af2")
        for i, c in enumerate(colors):
            p.setBrush(QColor(c))
            p.drawPie(QRectF(4, 4, 24, 24), int((angle + i * 60) * 16), 60 * 16)
    p.end()
    return img


def cur_bytes(img, hot):
    s = img.width()
    rows = b"".join(bytes(img.constScanLine(y))[:s * 4] for y in reversed(range(s)))
    mask = bytes((s + 31) // 32 * 4 * s)
    bmp = struct.pack("<IiiHHIIiiII", 40, s, s * 2, 1, 32, 0, len(rows), 0, 0, 0, 0) + rows + mask
    x, y = (int(v * s / 32) for v in hot)
    return struct.pack("<HHHBBBBHHII", 0, 2, 1, s % 256, s % 256, 0, 0, x, y, len(bmp), 22) + bmp


def ani_bytes(frames):
    def chunk(tag, body):
        return tag + struct.pack("<I", len(body)) + body + b"\0" * (len(body) % 2)
    head = struct.pack("<9I", 36, len(frames), len(frames), 0, 0, 0, 0, 4, 1)
    icons = b"".join(chunk(b"icon", f) for f in frames)
    return chunk(b"RIFF", b"ACON" + chunk(b"anih", head) + chunk(b"LIST", b"fram" + icons))


def cursor_files(size):
    spin = ani_bytes([cur_bytes(draw("wait", size, -a), (16, 16)) for a in range(0, 360, 20)])
    files = {32512: ("arrow.cur", cur_bytes(draw("arrow", size), (2, 2))),
             32649: ("hand.cur", cur_bytes(draw("hand", size), (13, 3))),
             32513: ("text.cur", cur_bytes(draw("text", size), (16, 16))),
             32514: ("wait.ani", spin), 32650: ("busy.ani", spin)}
    out = {}
    for cid, (name, data) in files.items():
        out[cid] = os.path.join(DATA, name)
        with open(out[cid], "wb") as f:
            f.write(data)
    return out


def set_cursors():
    """Временная замена: реестр не трогаем, restore_cursors() всё возвращает."""
    u = ctypes.windll.user32
    u.LoadCursorFromFileW.restype = ctypes.c_void_p
    u.SetSystemCursor.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    size = int(32 * QApplication.primaryScreen().devicePixelRatio())
    for cid, path in cursor_files(size).items():
        handle = u.LoadCursorFromFileW(path)
        if handle:
            u.SetSystemCursor(handle, cid)


def restore_cursors():
    ctypes.windll.user32.SystemParametersInfoW(0x57, 0, None, 0)


# ---------- кнопки окна ----------
class Lights(QWidget):
    """Три кружка поверх левого верхнего угла активного чужого окна."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint |
                            Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(68, 22)
        self.target, self.on = None, True
        self.timer = QTimer(self, interval=80)
        self.timer.timeout.connect(self.follow)
        self.timer.start()

    def follow(self):
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = wintypes.HWND
        h, pid, r = u.GetForegroundWindow(), wintypes.DWORD(), wintypes.RECT()
        u.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(pid))
        ok = (self.on and h and pid.value != os.getpid() and not u.IsIconic(wintypes.HWND(h))
              and u.GetWindowLongW(wintypes.HWND(h), -16) & 0xC00000 == 0xC00000)
        if not ok:
            self.hide()
            return
        self.target = h
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(h), 9, ctypes.byref(r), ctypes.sizeof(r))
        k = self.devicePixelRatioF()
        x, y = int(r.left / k) + 6, int(r.top / k) + 5
        if (x, y) != (self.x(), self.y()):
            self.move(x, y)
        if not self.isVisible():
            self.show()

    def mousePressEvent(self, e):
        u, h = ctypes.windll.user32, wintypes.HWND(self.target)
        i = int(e.position().x() // 22)
        if i == 0:
            u.PostMessageW(h, 0x10, 0, 0)
        elif i == 1:
            play("pop")
            u.ShowWindow(h, 6)
        else:
            u.ShowWindow(h, 9 if u.IsZoomed(h) else 3)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(245, 245, 247, 235))
        p.drawRoundedRect(QRectF(self.rect()), 11, 11)
        for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
            p.setBrush(QColor(c))
            p.drawEllipse(QPointF(12 + i * 22, 11), 6.5, 6.5)


# ---------- размытие ----------
def blur(hwnd):
    class Accent(ctypes.Structure):
        _fields_ = [("state", ctypes.c_int), ("flags", ctypes.c_int),
                    ("color", ctypes.c_uint), ("anim", ctypes.c_int)]

    class Data(ctypes.Structure):
        _fields_ = [("attr", ctypes.c_int), ("data", ctypes.c_void_p), ("size", ctypes.c_size_t)]

    accent = Accent(3, 0, 0, 0)
    data = Data(19, ctypes.addressof(accent), ctypes.sizeof(accent))
    ctypes.windll.user32.SetWindowCompositionAttribute(wintypes.HWND(hwnd), ctypes.byref(data))

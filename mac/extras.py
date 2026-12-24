"""Остров, Mission Control, виджеты, Фокус и палитра живых обоев."""
import ctypes, json, os, threading, time, urllib.parse, urllib.request
from ctypes import wintypes
from PySide6.QtCore import Qt, QRect, QRectF, QTimer, QPoint
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import QWidget, QApplication
import fx


def palette():
    """(период, цвета обоев) по времени суток."""
    h = time.localtime().tm_hour
    if 6 <= h < 11:
        return "morning", ("#6fb7ff", "#a9d8ff", "#ffd9b0", "#fff0c9")
    if 11 <= h < 17:
        return "day", ("#1565d8", "#3b9cf0", "#7fd0f5", "#c8f0e8")
    if 17 <= h < 22:
        return "evening", ("#1b1f5e", "#5b3fa8", "#d9569b", "#ffb36b")
    return "night", ("#05061a", "#10143a", "#1d1f55", "#33285c")


class Float(QWidget):
    def __init__(self, flags=Qt.WindowStaysOnTopHint):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus | flags)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def card(self, radius, alpha):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 12, 18, alpha))
        p.drawRoundedRect(QRectF(self.rect()), radius, radius)
        p.setPen(QColor("white"))
        return p


class Island(Float):
    def __init__(self):
        super().__init__()
        self.text = ""
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.hide)

    def say(self, text, ms=3500):
        self.text = text
        g = QApplication.primaryScreen().geometry()
        end = QRect(g.center().x() - 180, g.y() + 36, 360, 40)
        if not self.isVisible():
            self.setGeometry(end)
            self.show()
            fx.animate(self, b"geometry", QRect(g.center().x() - 50, end.y(), 100, 40), end, 260)
        self.timer.start(ms)
        self.update()

    def paintEvent(self, e):
        p = self.card(20, 245)
        p.setFont(QFont("Segoe UI", 10))
        p.drawText(self.rect(), Qt.AlignCenter,
                   p.fontMetrics().elidedText(self.text, Qt.ElideMiddle, self.width() - 30))


class Widgets(Float):
    def __init__(self, cfg, save):
        super().__init__(Qt.WindowStaysOnBottomHint)
        self.cfg, self.save, self.weather, self.fetched, self.drag = cfg, save, "", 0, None
        self.resize(230, 150)
        self.move(*cfg.get("widget_pos", [40, 60]))

    def refresh(self):
        city = self.cfg.get("city")
        if city and time.time() - self.fetched > 900:
            self.fetched = time.time()
            threading.Thread(target=self.load, args=(city,), daemon=True).start()
        self.update()

    def load(self, city):
        try:
            def get(url):
                with urllib.request.urlopen(url, timeout=10) as r:
                    return json.load(r)
            c = get("https://geocoding-api.open-meteo.com/v1/search?count=1&language=ru&name="
                    + urllib.parse.quote(city))["results"][0]
            w = get(f"https://api.open-meteo.com/v1/forecast?latitude={c['latitude']}"
                    f"&longitude={c['longitude']}&current=temperature_2m")
            self.weather = f"{c['name']}: {w['current']['temperature_2m']:.0f}°C"
        except Exception:
            self.weather = "Погода недоступна"

    def paintEvent(self, e):
        p = self.card(22, 120)
        p.setFont(QFont("Segoe UI Light", 40))
        p.drawText(QRect(0, 8, 230, 70), Qt.AlignCenter, time.strftime("%H:%M"))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRect(0, 82, 230, 22), Qt.AlignCenter, time.strftime("%d.%m.%Y"))
        p.drawText(QRect(0, 112, 230, 22), Qt.AlignCenter, self.weather or "Город: меню ◉")

    def mousePressEvent(self, e):
        self.drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        self.move(e.globalPosition().toPoint() - self.drag)

    def mouseReleaseEvent(self, e):
        self.cfg["widget_pos"] = [self.x(), self.y()]
        self.save()


class THUMB(ctypes.Structure):
    _fields_ = [("flags", wintypes.DWORD), ("dest", wintypes.RECT), ("source", wintypes.RECT),
                ("opacity", ctypes.c_ubyte), ("visible", wintypes.BOOL), ("client", wintypes.BOOL)]


class Mission(QWidget):
    """Все окна живыми миниатюрами (их рисует сама Windows)."""

    def __init__(self, windows, activate):
        super().__init__()
        # без прозрачности: иначе Windows не нарисует миниатюры
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.windows, self.activate, self.cells, self.thumbs = windows, activate, [], []

    def toggle(self):
        if self.isVisible():
            self.close_all()
            return
        items = self.windows()[:12]
        if not items:
            return
        g = QApplication.primaryScreen().geometry()
        self.setGeometry(g)
        self.show()
        dwm, k = ctypes.windll.dwmapi, self.devicePixelRatioF()
        cols = min(4, max(1, round(len(items) ** 0.5 + 0.4)))
        rows = (len(items) + cols - 1) // cols
        w, h = (g.width() - 80) // cols, (g.height() - 100) // rows
        for i, (hwnd, _, title) in enumerate(items):
            r = QRect(40 + i % cols * w, 50 + i // cols * h, w, h).adjusted(14, 14, -14, -34)
            thumb = ctypes.c_void_p()
            if dwm.DwmRegisterThumbnail(wintypes.HWND(int(self.winId())), wintypes.HWND(hwnd),
                                        ctypes.byref(thumb)) == 0:
                size = wintypes.SIZE()
                dwm.DwmQueryThumbnailSourceSize(thumb, ctypes.byref(size))
                s = min(r.width() / max(size.cx, 1), r.height() / max(size.cy, 1))
                tw, th = int(size.cx * s), int(size.cy * s)
                x, y = r.center().x() - tw // 2, r.center().y() - th // 2
                rc = wintypes.RECT(int(x * k), int(y * k), int((x + tw) * k), int((y + th) * k))
                prop = THUMB(flags=0x1 | 0x4 | 0x8, dest=rc, opacity=255, visible=True)
                dwm.DwmUpdateThumbnailProperties(thumb, ctypes.byref(prop))
                self.thumbs.append(thumb)
            self.cells.append((r, hwnd, title))
        self.activate(int(self.winId()))
        self.update()

    def close_all(self):
        for t in self.thumbs:
            ctypes.windll.dwmapi.DwmUnregisterThumbnail(t)
        self.thumbs, self.cells = [], []
        self.hide()

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(24, 22, 42))
        p.setPen(QColor("white"))
        for r, _, title in self.cells:
            p.drawText(QRect(r.x(), r.bottom() + 6, r.width(), 22), Qt.AlignCenter,
                       p.fontMetrics().elidedText(title, Qt.ElideRight, r.width()))

    def mousePressEvent(self, e):
        hit = next((h for r, h, _ in self.cells if r.contains(e.position().toPoint())), None)
        self.close_all()
        if hit:
            self.activate(hit)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close_all()


class Focus(Float):
    """Затемняет всё, кроме активного окна, на 25 минут."""

    def __init__(self, island):
        super().__init__(Qt.WindowTransparentForInput)
        self.island, self.end = island, 0
        self.timer = QTimer(self, interval=300)
        self.timer.timeout.connect(self.follow)

    def toggle(self):
        if self.end:
            self.stop("Фокус выключен")
            return
        self.end = time.time() + 25 * 60
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.show()
        self.timer.start()
        self.island.say("Фокус: 25 минут")

    def stop(self, text):
        self.end = 0
        self.timer.stop()
        self.hide()
        self.island.say(text)

    def follow(self):
        if time.time() >= self.end:
            self.stop("Фокус окончен, отдохни")
            return
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = wintypes.HWND
        front, pid = u.GetForegroundWindow(), wintypes.DWORD()
        u.GetWindowThreadProcessId(wintypes.HWND(front), ctypes.byref(pid))
        if front and pid.value != os.getpid():  # слой сразу под активным окном
            u.SetWindowPos(wintypes.HWND(int(self.winId())), wintypes.HWND(front), 0, 0, 0, 0, 0x13)

    def paintEvent(self, e):
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 150))

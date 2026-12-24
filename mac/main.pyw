# -*- coding: utf-8 -*-
"""MacStyle: верхняя панель и Dock в стиле macOS для Windows 10/11.
Запуск: двойной клик. Выход: значок ◆ слева сверху -> «Выйти»."""
import atexit, ctypes, json, math, os, subprocess, sys, time, traceback
from ctypes import wintypes

if sys.platform != "win32":
    sys.exit("Программа только для Windows")

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32


def msg(text):
    user32.MessageBoxW(None, text, "MacStyle", 0x40)


try:
    from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QFileInfo, QDateTime, QLocale
    from PySide6.QtGui import (QPainter, QColor, QLinearGradient, QFont, QPixmap,
                               QPainterPath, QImage, QIcon, QCursor, QAction, QPen, QRadialGradient)
    from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QHBoxLayout,
                                   QPushButton, QLabel, QFileIconProvider,
                                   QLineEdit, QScrollArea, QGridLayout, QVBoxLayout,
                                   QToolButton, QInputDialog)
    from PySide6.QtCore import QSize
except ImportError:
    msg("Первый запуск: нажмите OK и подождите 1–3 минуты, установится PySide6. "
        "Нужен интернет. Программа откроется сама.")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "PySide6"],
                       creationflags=0x08000000)
    if r.returncode:
        msg("Не удалось установить PySide6. В командной строке выполните:\npy -m pip install PySide6")
    else:
        subprocess.Popen([sys.executable, os.path.abspath(__file__)])
    sys.exit()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apps, winapi, features, fx, switcher, extras, macfeel
from PySide6.QtCore import QSize

DATA = os.path.join(os.environ.get("APPDATA", "."), "MacStyle")
os.makedirs(DATA, exist_ok=True)
CFG = os.path.join(DATA, "config.json")


def load_cfg():
    try:
        with open(CFG, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


cfg = load_cfg()


def save_cfg():
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ---------- Windows: панель задач, резерв места, клавиши, обои ----------
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowExW.restype = wintypes.HWND
user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetForegroundWindow.restype = wintypes.HWND


def taskbar(show):
    cmd = 5 if show else 0
    h = user32.FindWindowW("Shell_TrayWnd", None)
    if h:
        user32.ShowWindow(h, cmd)
    h = None
    while True:
        h = user32.FindWindowExW(None, h, "Shell_SecondaryTrayWnd", None)
        if not h:
            break
        user32.ShowWindow(h, cmd)


class APPBARDATA(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND),
                ("uCallbackMessage", wintypes.UINT), ("uEdge", wintypes.UINT),
                ("rc", wintypes.RECT), ("lParam", wintypes.LPARAM)]


bars = {}


def reserve(widget, edge, height):
    """Резервирует место, чтобы развёрнутые окна не залезали под панели."""
    scr = QApplication.primaryScreen()
    k, g = scr.devicePixelRatio(), scr.geometry()
    d = APPBARDATA()
    d.cbSize = ctypes.sizeof(d)
    d.hWnd = int(widget.winId())
    d.uEdge = edge  # 1 = верх, 3 = низ
    if d.hWnd not in bars:
        shell32.SHAppBarMessage(0, ctypes.byref(d))
    w, h, px = int(g.width() * k), int(g.height() * k), int(height * k)
    d.rc = wintypes.RECT(0, 0, w, px) if edge == 1 else wintypes.RECT(0, h - px, w, h)
    shell32.SHAppBarMessage(3, ctypes.byref(d))
    bars[d.hWnd] = d


def taskbar_state(new=None):
    """Автоскрытие панели задач: без него под Dock остаётся пустая полоса."""
    d = APPBARDATA()
    d.cbSize = ctypes.sizeof(d)
    d.hWnd = user32.FindWindowW("Shell_TrayWnd", None)
    if new is None:
        return int(shell32.SHAppBarMessage(4, ctypes.byref(d)))
    d.lParam = new
    shell32.SHAppBarMessage(10, ctypes.byref(d))


styled = set()


def restore():
    macfeel.restore_cursors()
    for hwnd in styled:
        winapi.style_window(hwnd, False)
    styled.clear()
    for d in bars.values():
        shell32.SHAppBarMessage(1, ctypes.byref(d))
    bars.clear()
    state = cfg.pop("old_taskbar", None)
    if state is not None:
        taskbar_state(state)
    taskbar(True)
    old = cfg.pop("old_wallpaper", None)
    if old is not None:
        user32.SystemParametersInfoW(20, 0, old, 3)
    save_cfg()


def keys(*codes):
    for c in codes:
        user32.keybd_event(c, 0, 0, 0)
    for c in reversed(codes):
        user32.keybd_event(c, 0, 2, 0)


def set_wallpaper():
    g = QApplication.primaryScreen().geometry()
    k = QApplication.primaryScreen().devicePixelRatio()
    w, h = int(g.width() * k), int(g.height() * k)
    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    grad = QLinearGradient(0, 0, w, h)
    period, colors = extras.palette()
    for pos, col in zip((0, 0.4, 0.7, 1), colors):
        grad.setColorAt(pos, QColor(col))
    p.fillRect(img.rect(), grad)
    p.setPen(Qt.NoPen)
    for i, col in enumerate(("#40ff9ac1", "#406a5cff", "#50201a66")):
        path = QPainterPath(QPointF(0, h * (0.45 + i * 0.18)))
        path.cubicTo(w * 0.3, h * (0.2 + i * 0.2), w * 0.65, h * (0.9 + i * 0.05),
                     w, h * (0.35 + i * 0.2))
        path.lineTo(w, h)
        path.lineTo(0, h)
        p.setBrush(QColor(col))
        p.drawPath(path)
    if period == "night":
        p.setBrush(QColor(255, 255, 255, 190))
        for i in range(220):
            p.drawEllipse(QPointF(i * 7919 % w, i * 104729 % (h * 2 // 3)), 1 + i % 3 // 2, 1 + i % 3 // 2)
    p.end()
    file = os.path.join(DATA, "wallpaper.png")
    img.save(file)
    if cfg.get("old_wallpaper") is None:
        buf = ctypes.create_unicode_buffer(520)
        user32.SystemParametersInfoW(0x73, 520, buf, 0)
        cfg["old_wallpaper"] = buf.value
        save_cfg()
    user32.SystemParametersInfoW(20, 0, file, 3)


own = {}


def open_own(name):
    if name not in own:
        own[name] = (apps.Calculator() if name == "calc" else
                     features.Finder() if name == "finder" else apps.Notes(DATA))
        g = QApplication.primaryScreen().availableGeometry()
        own[name].move(g.center() - own[name].rect().center())
    if own[name].isMinimized():
        own[name].showNormal()
    own[name].show()
    activate(int(own[name].winId()))


def launch(target):
    if target.startswith("app:"):
        return open_own(target[4:])
    try:
        if target.startswith("shell:"):
            subprocess.Popen(["explorer.exe", target])
        else:
            os.startfile(target)
    except OSError:
        msg("Не удалось открыть: " + target)


def quit_app():
    restore()
    QApplication.quit()


# ---------- Окна других программ ----------
def exe_of(hwnd):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, pid.value)
    if not h:
        return ""
    buf, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    k32.CloseHandle(h)
    return buf.value


def title_of(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    return buf.value


_cache = [0.0, []]
_exes = {}


def list_windows():
    if time.time() - _cache[0] > 0.5:
        _cache[:] = [time.time(), scan_windows()]
    return _cache[1]


def scan_windows():
    """[(hwnd, exe, заголовок)] для всех окон, которые были бы на панели задач."""
    out = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():  # свои окна и меню не считаем
            return True
        if user32.GetWindowLongW(hwnd, -20) & 0x80:  # служебные окна
            return True
        cloaked = ctypes.c_int(0)
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 14,
                                                   ctypes.byref(cloaked), 4)
        title = title_of(hwnd)
        if title and not cloaked.value:
            key = (hwnd, pid.value)
            if not _exes.get(key):
                _exes[key] = exe_of(hwnd)
            exe = _exes[key]
            if exe:
                out.append((hwnd, exe, title))
        return True

    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb)
    user32.EnumWindows(proc, 0)
    return out


def activate(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    user32.keybd_event(0x12, 0, 0, 0)  # Alt разрешает переключить окно
    user32.SetForegroundWindow(hwnd)
    user32.keybd_event(0x12, 0, 2, 0)


# ---------- Значки (рисуются кодом) ----------
def draw_icon(kind, size=256):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100, size / 100)
    colors = {"files": ("#7fd4ff", "#0a6cf0"), "web": ("#ffffff", "#dfe6f2"),
              "notes": ("#ffffff", "#f1f1ee"), "calc": ("#55565b", "#1c1c1f"),
              "paint": ("#ff9ec4", "#b63fd6"), "term": ("#45474e", "#0d0e11"),
              "set": ("#d9dce2", "#7d828c"), "trash": ("#f7f9fc", "#c3ccd9"),
              "apps": ("#3b3f55", "#181a27")}
    g = QLinearGradient(0, 4, 0, 96)
    g.setColorAt(0, QColor(colors[kind][0]))
    g.setColorAt(1, QColor(colors[kind][1]))
    p.setPen(QPen(QColor(0, 0, 0, 35), 0.8))
    p.setBrush(g)
    p.drawRoundedRect(QRectF(4, 4, 92, 92), 22, 22)
    p.setPen(Qt.NoPen)

    def box(x, y, w, h, r, col):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(col))
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def line(x1, y1, x2, y2, col, width):
        p.setPen(QPen(QColor(col), width, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def circle(x, y, r, col):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(col))
        p.drawEllipse(QPointF(x, y), r, r)

    if kind == "files":
        box(20, 28, 26, 14, 5, "#d8f0ff")
        box(20, 35, 60, 40, 7, "#ffffff")
        line(30, 63, 70, 63, "#8cc4f5", 4)
    elif kind == "web":
        circle(50, 50, 33, "#1c86f2")
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#e8f4ff"), 3))
        p.drawEllipse(QPointF(50, 50), 33, 33)
        p.drawEllipse(QPointF(50, 50), 15, 33)
        line(18, 50, 82, 50, "#e8f4ff", 3)
        line(23, 33, 77, 33, "#e8f4ff", 3)
        line(23, 67, 77, 67, "#e8f4ff", 3)
    elif kind == "notes":
        box(22, 18, 48, 64, 7, "#ffd667")
        for y in (34, 46, 58, 70):
            line(31, y, 61, y, "#b98a18", 3)
        line(78, 24, 56, 68, "#4a4d55", 9)
        line(55, 70, 52, 77, "#e8a27c", 5)
    elif kind == "calc":
        box(18, 14, 64, 20, 6, "#d5dbd0")
        for row in range(3):
            for col in range(3):
                circle(28 + col * 22, 48 + row * 18, 7.5,
                       "#ff9f0a" if col == 2 else "#a5a5aa")
    elif kind == "paint":
        circle(50, 50, 32, "#ffffff")
        for x, y, col in ((38, 36, "#ff453a"), (57, 33, "#ffcc00"),
                          (68, 50, "#34c759"), (34, 56, "#0a84ff")):
            circle(x, y, 7.5, col)
        circle(57, 68, 8, "#d77ac9")
    elif kind == "term":
        line(20, 25, 33, 35, "#ffffff", 5)
        line(33, 35, 20, 45, "#ffffff", 5)
        line(40, 47, 58, 47, "#ffffff", 5)
    elif kind == "set":
        for i in range(10):
            a = i * math.pi / 5
            line(50 + 24 * math.cos(a), 50 + 24 * math.sin(a),
                 50 + 34 * math.cos(a), 50 + 34 * math.sin(a), "#43474f", 9)
        circle(50, 50, 28, "#43474f")
        circle(50, 50, 19, "#c9cdd4")
        circle(50, 50, 8, "#43474f")
    elif kind == "trash":
        box(27, 32, 46, 52, 9, "#9aa6b8")
        box(22, 24, 56, 8, 4, "#7f8b9e")
        box(40, 17, 20, 8, 3, "#7f8b9e")
        for x in (38, 50, 62):
            line(x, 42, x, 72, "#e7ecf3", 3.5)
    elif kind == "apps":
        cols = ("#ff453a", "#ff9f0a", "#ffd60a", "#32d74b", "#64d2ff",
                "#0a84ff", "#bf5af2", "#ff375f", "#a2a7b5")
        for i, col in enumerate(cols):
            box(19 + i % 3 * 22, 19 + i // 3 * 22, 18, 18, 5, col)
    p.end()
    return pm


DEFAULT = [
    ("Finder", "app:finder", "files"),
    ("Все приложения", "launchpad:", "apps"),
    ("Браузер", "https://www.google.com", "web"),
    ("Заметки", "app:notes", "notes"),
    ("Калькулятор", "app:calc", "calc"),
    ("Paint", "mspaint.exe", "paint"),
    ("Терминал", "cmd.exe", "term"),
    ("Настройки", "ms-settings:", "set"),
    ("Корзина", "shell:RecycleBinFolder", "trash"),
]


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)


# ---------- Все приложения и поиск ----------
class Launchpad(Window):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        box = QVBoxLayout(self)
        box.setContentsMargins(80, 60, 80, 60)
        self.search = QLineEdit(placeholderText="Поиск")
        self.search.setFixedWidth(320)
        self.search.setStyleSheet("background:rgba(255,255,255,40);color:white;border-radius:9px;"
                                  "border:1px solid rgba(255,255,255,70);padding:7px 12px;font:15px 'Segoe UI';")
        self.search.textChanged.connect(self.fill)
        self.search.returnPressed.connect(lambda: self.found and self.run(self.found[0][1]))
        box.addWidget(self.search, 0, Qt.AlignHCenter)
        area = QScrollArea(widgetResizable=True)
        area.setStyleSheet("QScrollArea,QWidget#grid{background:transparent;border:0;}")
        inner = QWidget(objectName="grid")
        self.grid = QGridLayout(inner)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.grid.setSpacing(18)
        area.setWidget(inner)
        area.viewport().setAutoFillBackground(False)
        box.addWidget(area)
        self.apps = None

    def scan(self):
        found, provider = {}, QFileIconProvider()
        for root in (os.environ.get("ProgramData"), os.environ.get("APPDATA")):
            if not root:
                continue
            base = os.path.join(root, "Microsoft", "Windows", "Start Menu", "Programs")
            for folder, _, files in os.walk(base):
                for f in files:
                    name, ext = os.path.splitext(f)
                    low = name.lower()
                    if ext.lower() == ".lnk" and "uninstall" not in low and "удал" not in low:
                        path = os.path.join(folder, f)
                        found[name] = (path, provider.icon(QFileInfo(path)))
        return sorted(((n, p, i) for n, (p, i) in found.items()), key=lambda a: a[0].lower())

    def fill(self, text=""):
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()
        self.found = [a for a in self.apps if text.lower() in a[0].lower()]
        columns = max(3, (self.width() - 160) // 140)
        for i, (name, path, icon) in enumerate(self.found):
            b = QToolButton()
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            b.setIcon(icon)
            b.setIconSize(QSize(64, 64))
            b.setText(name if len(name) <= 17 else name[:16] + "…")
            b.setFixedSize(122, 112)
            b.setStyleSheet("QToolButton{color:white;background:transparent;border:0;border-radius:14px;"
                            "font:12px 'Segoe UI';}QToolButton:hover{background:rgba(255,255,255,35);}")
            b.clicked.connect(lambda _=False, p=path: self.run(p))
            self.grid.addWidget(b, i // columns, i % columns)

    def toggle(self):
        if self.isVisible():
            self.hide()
            return
        self.setGeometry(QApplication.primaryScreen().geometry())
        if self.apps is None:
            self.apps = self.scan()
        self.search.clear()
        self.fill()
        self.show()
        fx.appear(self, 30)
        activate(int(self.winId()))
        self.search.setFocus()

    def run(self, path):
        self.hide()
        launch(path)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide()

    def mousePressEvent(self, e):
        self.hide()

    def paintEvent(self, e):
        QPainter(self).fillRect(self.rect(), QColor(22, 20, 42, 235))


# ---------- Dock ----------
class Dock(Window):
    BASE, BIG, GAP, H = 54, 92, 8, 150

    def __init__(self, pad):
        super().__init__()
        self.pad = pad
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.mouse_x = None
        self.windows, self.items, self.bounce, self.icons = [], [], {}, {}
        self.shift = self.H
        self.configure()
        self.refresh()
        self.gaps, self.paints = [], []
        self.last, self.k, self.small = time.perf_counter(), 0.28, {}
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.animate)
        self.timer.start(16)

    def configure(self):
        opts = cfg.get("dock", {})
        self.BASE = opts.get("size", 54)
        self.BIG = self.BASE + (38 if opts.get("zoom", True) else 0)
        self.autohide = opts.get("autohide", False)

    def set_option(self, key, value):
        cfg.setdefault("dock", {})[key] = value
        save_cfg()
        self.configure()
        self.refresh(True)
        hwnd = int(self.winId())
        if not self.autohide:
            reserve(self, 3, self.BASE + 32)
        elif hwnd in bars:
            shell32.SHAppBarMessage(1, ctypes.byref(bars.pop(hwnd)))

    def slide(self):
        g, c = QApplication.primaryScreen().geometry(), QCursor.pos()
        inside = self.x() <= c.x() <= self.x() + self.width()
        near = inside and c.y() >= (g.bottom() - self.BIG - 30 if self.shift < 60 else g.bottom() - 2)
        target = self.H - 2 if self.autohide and not near else 0
        self.shift += (target - self.shift) * self.k
        if abs(target - self.shift) < 1:
            self.shift = target
        y = g.y() + g.height() - self.H + int(self.shift)
        if y != self.y():
            self.move(self.x(), y)

    def file_icon(self, path):
        if path not in self.icons:
            self.icons[path] = QFileIconProvider().icon(QFileInfo(path)).pixmap(256, 256)
        return self.icons[path]

    def refresh(self, force=False):
        """Закреплённые значки плюс запущенные программы, как в Mac."""
        self.windows = list_windows()
        running = {}
        for hwnd, exe, title in self.windows:
            name = os.path.basename(exe).lower()
            if name == "applicationframehost.exe":
                name = title.lower()
            running.setdefault(name, []).append((hwnd, exe, title))
        aliases = {"calc.exe": ("calculatorapp.exe", "калькулятор", "calculator"),
                   "ms-settings:": ("параметры", "settings"),
                   "cmd.exe": ("cmd.exe", "windowsterminal.exe"),
                   "https://www.google.com": ("chrome.exe", "msedge.exe", "firefox.exe",
                                              "browser.exe", "opera.exe", "brave.exe")}
        items = []
        for name, target, kind in DEFAULT:
            if kind not in self.icons:
                self.icons[kind] = draw_icon(kind)
            wins = []
            for key in aliases.get(target, (target,)):
                wins += running.pop(key, [])
            mine = own.get(target[4:]) if target.startswith("app:") else None
            if mine and mine.isVisible():  # свёрнутые тоже считаются видимыми
                wins.append((int(mine.winId()), "", mine.windowTitle()))
            items.append(dict(name=name, target=target, pm=self.icons[kind], wins=wins))
        for path in cfg.get("apps", []):
            stem = os.path.splitext(os.path.basename(path))[0]
            items.append(dict(name=stem, target=path, pm=self.file_icon(path), pinned=True,
                              wins=running.pop(stem.lower() + ".exe", [])))
        trash = items.pop(len(DEFAULT) - 1)
        for key, wins in running.items():
            exe = wins[0][1]
            uwp = os.path.basename(exe).lower() == "applicationframehost.exe"
            stem = wins[0][2] if uwp else os.path.splitext(os.path.basename(exe))[0]
            items.append(dict(name=stem, target=exe, pm=self.file_icon(exe), wins=wins))
        items.append(trash)
        same = [i["target"] for i in items] == [i["target"] for i in self.items]
        self.items = items
        if force or not same:
            self.layout_window()
        self.update()

    def layout_window(self):
        g = QApplication.primaryScreen().geometry()
        n = len(self.items)
        self.base = min(self.BASE, max(24, (g.width() - 260) // n - self.GAP))
        self.sizes = [float(self.base)] * n
        width = min(g.width(), n * (self.base + self.GAP) + 240)
        self.setGeometry(g.x() + (g.width() - width) // 2,
                         g.y() + g.height() - self.H, width, self.H)

    def rects(self):
        total = sum(self.sizes) + self.GAP * (len(self.sizes) - 1)
        x = (self.width() - total) / 2
        out = []
        for i, s in enumerate(self.sizes):
            t = time.time() - self.bounce.get(self.items[i]["target"], 0)
            jump = abs(math.sin(t * math.pi / 0.45)) * 18 if t < 1.35 else 0
            out.append(QRectF(x, self.H - 18 - s - jump, s, s))
            x += s + self.GAP
        return out

    def track_mouse(self):
        """Курсор читаем сами: над прозрачными щелями Qt присылает ложные leave/enter."""
        c, rs = QCursor.pos(), self.rects()
        x, y = c.x() - self.x(), c.y() - self.y()
        height = self.base + 34 if self.mouse_x is None else self.BIG + 34
        inside = (self.isVisible() and self.shift < 20 and self.H - height <= y <= self.H
                  and rs[0].left() - 12 <= x <= rs[-1].right() + 12)
        new = x if inside else None
        moved, self.mouse_x = new != self.mouse_x, new
        return moved

    def animate(self):
        now = time.perf_counter()
        if self.mouse_x is not None and now - self.last < 0.5:
            self.gaps.append((now - self.last) * 1000)
        elif len(self.gaps) > 20:
            self.report()
        self.k = 1 - math.exp(-min(now - self.last, 0.05) * 20)
        self.last = now
        self.slide()
        changed = self.track_mouse()
        n = len(self.items)
        step = self.base + self.GAP
        start = (self.width() - n * step + self.GAP) / 2
        changed |= any(time.time() - t < 1.4 for t in self.bounce.values())
        for i in range(n):
            target = self.base
            if self.mouse_x is not None:
                dist = abs(self.mouse_x - (start + i * step + self.base / 2))
                if dist < 160:
                    target += (self.BIG - self.BASE) * (math.cos(dist / 160 * math.pi) + 1) / 2
            diff = target - self.sizes[i]
            if diff:
                self.sizes[i] = target if abs(diff) < 0.3 else self.sizes[i] + diff * self.k
                changed = True
        if changed:
            self.update()
        busy = changed or self.mouse_x is not None or self.shift not in (0, self.H - 2)
        interval = 10 if busy else 60
        if self.timer.interval() != interval:
            self.timer.setInterval(interval)

    def report(self):
        g, pt = sorted(self.gaps), sorted(self.paints) or [0]
        scr = QApplication.primaryScreen()
        with open(os.path.join(DATA, "perf.log"), "a", encoding="utf-8") as f:
            f.write(f"frames={len(g)} gap_mid={g[len(g) // 2]:.0f}ms gap_95={g[len(g) * 95 // 100]:.0f}ms "
                    f"paint_mid={pt[len(pt) // 2]:.1f}ms paint_max={pt[-1]:.1f}ms "
                    f"screen={scr.size().width()}x{scr.size().height()} scale={scr.devicePixelRatio()} "
                    f"hz={scr.refreshRate():.0f}\n")
        self.gaps, self.paints = [], []

    def scaled(self, pm):
        """Уменьшенная копия значка готовится один раз, а не в каждом кадре."""
        key = (pm.cacheKey(), self.BIG)
        if key not in self.small:
            px = int(self.BIG * self.devicePixelRatioF())
            self.small[key] = pm.scaled(px, px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return self.small[key]

    def paintEvent(self, e):
        start = time.perf_counter()
        self.draw()
        if self.mouse_x is not None:
            self.paints.append((time.perf_counter() - start) * 1000)

    def draw(self):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        rs = self.rects()
        top = self.H - 28 - self.base
        back = QRectF(rs[0].left() - 10, top, rs[-1].right() - rs[0].left() + 20, self.base + 22)
        p.setPen(Qt.NoPen)
        for k in (5, 2):
            p.setBrush(QColor(0, 0, 0, 18))
            p.drawRoundedRect(back.adjusted(-k, -k + 3, k, k + 3), 22 + k, 22 + k)
        glass = QLinearGradient(0, back.top(), 0, back.bottom())
        glass.setColorAt(0, QColor(255, 255, 255, 135))
        glass.setColorAt(1, QColor(225, 225, 240, 105))
        p.setPen(QPen(QColor(255, 255, 255, 120), 1))
        p.setBrush(glass)
        p.drawRoundedRect(back, 22, 22)
        p.setPen(QPen(QColor(255, 255, 255, 190), 1.2))
        p.drawLine(QPointF(back.left() + 22, back.top() + 1.5), QPointF(back.right() - 22, back.top() + 1.5))
        x = rs[-1].left() - self.GAP / 2  # разделитель перед корзиной
        p.setPen(QPen(QColor(60, 60, 70, 90), 1))
        p.drawLine(QPointF(x, back.top() + 12), QPointF(x, back.bottom() - 12))
        for item, r in zip(self.items, rs):
            pm = self.scaled(item["pm"])
            p.drawPixmap(r, pm, QRectF(pm.rect()))
            if item["wins"]:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(25, 25, 30, 210))
                p.drawEllipse(QPointF(r.center().x(), self.H - 11), 2.2, 2.2)
        i = None if self.mouse_x is None else next(
            (k for k, r in enumerate(rs) if r.left() <= self.mouse_x < r.right()), None)
        if i is not None:
            p.setFont(QFont("Segoe UI", 10))
            name = p.fontMetrics().elidedText(self.items[i]["name"], Qt.ElideRight, 220)
            tw = p.fontMetrics().horizontalAdvance(name) + 22
            left = max(0, min(self.width() - tw, rs[i].center().x() - tw / 2))
            tip = QRectF(left, max(0, rs[i].top() - 30), tw, 24)
            p.setPen(QPen(QColor(255, 255, 255, 60), 1))
            p.setBrush(QColor(40, 40, 46, 225))
            p.drawRoundedRect(tip, 7, 7)
            p.setPen(QColor("white"))
            p.drawText(tip, Qt.AlignCenter, name)

    def index_at(self, pos):
        return next((i for i, r in enumerate(self.rects()) if r.contains(pos)), None)

    def enterEvent(self, e):
        self.timer.setInterval(10)

    def mousePressEvent(self, e):
        i = self.index_at(e.position())
        if e.button() != Qt.LeftButton or i is None:
            return
        item = self.items[i]
        wins = [w[0] for w in item["wins"]]
        if item["target"] == "launchpad:":
            self.pad.toggle()
        elif wins:
            front = user32.GetForegroundWindow()
            if front in wins and len(wins) == 1:
                user32.ShowWindow(front, 6)  # повторный клик сворачивает
            else:
                activate(wins[(wins.index(front) + 1) % len(wins)] if front in wins else wins[0])
        else:
            self.bounce[item["target"]] = time.time()
            launch(item["target"])

    def contextMenuEvent(self, e):
        i = self.index_at(QPointF(e.pos()))
        menu = QMenu()
        if i is not None:
            item = self.items[i]
            for hwnd, _, title in item["wins"][:8]:
                menu.addAction(title[:50], lambda h=hwnd: activate(h))
            if item["wins"]:
                menu.addSeparator()
                menu.addAction("Открыть новое окно", lambda: launch(item["target"]))
                menu.addAction("Закрыть", lambda: [user32.PostMessageW(w[0], 0x10, 0, 0)
                                                   for w in item["wins"]])
            if item.get("pinned"):
                menu.addAction("Убрать из Dock", lambda: self.remove(item["target"]))
            menu.addSeparator()
        sizes = menu.addMenu("Размер Dock")
        for text, size in (("Маленький", 42), ("Средний", 54), ("Большой", 64)):
            sizes.addAction(("✓ " if self.BASE == size else "") + text,
                            lambda s=size: self.set_option("size", s))
        zoom = self.BIG > self.BASE
        menu.addAction(("✓ " if zoom else "") + "Увеличение", lambda: self.set_option("zoom", not zoom))
        menu.addAction(("✓ " if self.autohide else "") + "Автоскрытие",
                       lambda: self.set_option("autohide", not self.autohide))
        menu.addSeparator()
        menu.addAction("Выйти из MacStyle", quit_app)
        menu.exec(e.globalPos())

    def remove(self, path):
        cfg["apps"].remove(path)
        save_cfg()
        self.refresh(True)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for url in e.mimeData().urls():
            path = url.toLocalFile()
            if path and path not in cfg.setdefault("apps", []):
                cfg["apps"].append(path)
        save_cfg()
        self.refresh(True)


# ---------- Верхняя панель ----------
def bar_icon(kind):
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("white"), 5, Qt.SolidLine, Qt.RoundCap))
    if kind == "logo":
        p.drawEllipse(QRectF(10, 10, 44, 44))
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(24, 24, 16, 16))
    elif kind == "wifi":
        for r in (28, 17):
            p.drawArc(QRectF(32 - r, 46 - r, 2 * r, 2 * r), 45 * 16, 90 * 16)
        p.drawPoint(32, 46)
    elif kind == "search":
        p.drawEllipse(QRectF(12, 12, 30, 30))
        p.drawLine(39, 39, 52, 52)
    elif kind == "control":
        for y, x in ((14, 38), (36, 12)):
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(8, y, 48, 16), 8, 8)
            p.setBrush(QColor("white"))
            p.drawEllipse(QRectF(x, y + 2, 12, 12))
    p.end()
    return QIcon(pm)


class TopBar(Window):
    H = 30

    def __init__(self):
        super().__init__()
        g = QApplication.primaryScreen().geometry()
        self.setGeometry(g.x(), g.y(), g.width(), self.H)
        self.setStyleSheet(
            "QPushButton,QLabel{color:white;background:transparent;border:0;"
            "font:500 13px 'Segoe UI';padding:3px 10px;}"
            "QPushButton:hover{background:rgba(255,255,255,45);border-radius:5px;}")
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 0, 8, 0)
        row.setSpacing(2)

        self.pad, self.target = None, None

        def button(text, action):
            b = QPushButton(text)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(action)
            row.addWidget(b)
            return b

        def menu_button(text, entries):
            menu = QMenu(self)
            for entry in entries:
                if entry is None:
                    menu.addSeparator()
                else:
                    menu.addAction(*entry)
            b = button(text, lambda: menu.exec(b.mapToGlobal(b.rect().bottomLeft())))
            b.m = menu
            return b

        def send(*codes):
            def run():
                if self.target:
                    activate(self.target)
                    keys(*codes)
            return run

        def window(cmd):
            return lambda: self.target and user32.ShowWindow(self.target, cmd)

        first = menu_button("", [("Параметры Windows", lambda: launch("ms-settings:")),
                          ("Диспетчер задач", lambda: launch("taskmgr.exe")), None,
                          ("Спящий режим", lambda: ctypes.windll.powrprof.SetSuspendState(0, 0, 0)),
                          ("Заблокировать экран", lambda: user32.LockWorkStation()), None,
                          ("Выйти из MacStyle (вернуть всё)", quit_app)])
        first.setIcon(bar_icon("logo"))
        self.logo = first.m
        first.setIconSize(QSize(15, 15))
        self.app_name = button("Рабочий стол", lambda: None)
        self.app_name.setStyleSheet("font-weight:800;")
        menu_button("Файл", [("Новое окно", send(0x11, 0x4E)), ("Открыть…", send(0x11, 0x4F)),
                             ("Сохранить", send(0x11, 0x53)), None,
                             ("Закрыть", lambda: self.target and user32.PostMessageW(self.target, 0x10, 0, 0))])
        menu_button("Правка", [("Отменить", send(0x11, 0x5A)), None, ("Вырезать", send(0x11, 0x58)),
                               ("Копировать", send(0x11, 0x43)), ("Вставить", send(0x11, 0x56)),
                               ("Выделить всё", send(0x11, 0x41))])
        menu_button("Окно", [("Свернуть", window(6)), ("Развернуть", window(3)),
                             ("Восстановить", window(9)), None,
                             ("Все окна", lambda: keys(0x5B, 0x09)),
                             ("Показать рабочий стол", lambda: keys(0x5B, 0x44))])
        row.addStretch()
        def icon_button(kind, action):
            b = button("", action)
            b.setIcon(bar_icon(kind))
            b.setIconSize(QSize(17, 17))
            return b

        self.center = apps.ControlCenter([
            ("Wi-Fi", lambda: launch("ms-settings:network-wifi")),
            ("Bluetooth", lambda: launch("ms-settings:bluetooth")),
            ("Тише", lambda: keys(0xAE)), ("Громче", lambda: keys(0xAF)),
            ("Без звука", lambda: keys(0xAD)), ("Экран", lambda: launch("ms-settings:display")),
        ])

        def show_center():
            self.center.adjustSize()
            g = self.geometry()
            self.center.move(g.right() - self.center.width() - 8, g.bottom() + 6)
            self.center.show()

        icon_button("wifi", lambda: launch("ms-settings:network-wifi"))
        icon_button("search", lambda: self.pad.toggle())
        icon_button("control", show_center)
        self.battery = QLabel()
        row.addWidget(self.battery)
        self.calendar = features.calendar()
        self.clock = QPushButton()
        self.clock.clicked.connect(self.show_calendar)
        row.addWidget(self.clock)
        self.tick()

    def show_calendar(self):
        g = self.geometry()
        self.calendar.move(g.right() - 328, g.bottom() + 6)
        self.calendar.show()
        fx.appear(self.calendar, -10)

    def tick(self):
        front = user32.GetForegroundWindow()
        for hwnd, exe, title in list_windows():
            if hwnd == front and hwnd != int(self.winId()):
                self.target = hwnd
                name = os.path.splitext(os.path.basename(exe))[0]
                if name.lower() == "applicationframehost":
                    name = title
                self.app_name.setText({"explorer": "Проводник", "pythonw": "MacStyle"}.get(
                    name.lower(), name[:1].upper() + name[1:])[:30])
        if self.target and not user32.IsWindow(self.target):
            self.target = None
            self.app_name.setText("Рабочий стол")
        now = QDateTime.currentDateTime()
        self.clock.setText(QLocale(QLocale.Russian).toString(now, "ddd d MMM  HH:mm"))

        class POWER(ctypes.Structure):
            _fields_ = [("ac", ctypes.c_byte), ("flag", ctypes.c_ubyte),
                        ("percent", ctypes.c_ubyte), ("r", ctypes.c_byte),
                        ("life", wintypes.DWORD), ("full", wintypes.DWORD)]
        s = POWER()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
        has = s.percent <= 100 and not s.flag & 128
        self.battery.setText(f"{s.percent}%" if has else "")

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(24, 22, 40, 150))


def fullscreen_app():
    h = user32.GetForegroundWindow()
    if not h:
        return False
    name = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(h, name, 64)
    if name.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
        return False
    if user32.MonitorFromWindow(h, 0) != user32.MonitorFromWindow(user32.FindWindowW("Shell_TrayWnd", None), 1):
        return False
    r = wintypes.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    return (r.left <= 0 and r.top <= 0 and r.right >= user32.GetSystemMetrics(0)
            and r.bottom >= user32.GetSystemMetrics(1))


def main():
    ctypes.windll.kernel32.CreateMutexW(None, False, "MacStyleSingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:
        msg("MacStyle уже запущен")
        return
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet("QMenu{background:#2a2a33;color:white;border:1px solid #55555f;border-radius:8px;padding:6px;}"
                      "QMenu::item{padding:5px 18px;border-radius:5px;}"
                      "QMenu::item:selected{background:#2f7cf6;color:white;}")
    atexit.register(restore)
    app.aboutToQuit.connect(restore)
    app.commitDataRequest.connect(lambda *_: restore())

    pad = Launchpad()
    top, dock = TopBar(), Dock(pad)
    top.pad = pad
    if "old_taskbar" not in cfg:
        cfg["old_taskbar"] = taskbar_state()
        save_cfg()
    taskbar_state(1)
    taskbar(False)
    top.show()
    dock.show()

    def place(*_):
        g = QApplication.primaryScreen().geometry()
        top.setGeometry(g.x(), g.y(), g.width(), TopBar.H)
        dock.layout_window()
        reserve(top, 1, TopBar.H)
        if not dock.autohide:
            reserve(dock, 3, dock.BASE + 32)

    spot = features.Spotlight(pad.scan, launch)

    def spotlight():
        if spot.isVisible():
            spot.hide()
            return
        if spot.apps is None:
            spot.apps = pad.scan()
        g = app.primaryScreen().geometry()
        spot.move(g.center().x() - spot.width() // 2, g.y() + g.height() // 5)
        spot.edit.clear()
        spot.show()
        fx.appear(spot)
        activate(int(spot.winId()))
        spot.edit.setFocus()

    def collect():
        """Программы в порядке последнего использования, по одному значку."""
        dock.refresh()
        info = {w[0]: (i["pm"], i["name"]) for i in dock.items for w in i["wins"]}
        front = user32.GetForegroundWindow()
        order = [w[0] for w in scan_windows()]
        order += [h for h in info if h not in order]  # свои окна
        order.sort(key=lambda h: h != front)
        out, seen = [], set()
        for h in order:
            if h in info and info[h][1] not in seen:
                seen.add(info[h][1])
                out.append((*info[h], h))
        return out

    switch = switcher.Switcher(collect, activate)
    hook = winapi.hook_win_key(lambda: QTimer.singleShot(0, pad.toggle),
                               lambda: QTimer.singleShot(0, spotlight), switch)

    island, widgets = extras.Island(), extras.Widgets(cfg, save_cfg)
    focus = extras.Focus(island)
    mission = extras.Mission(scan_windows, activate)

    def set_city():
        city, ok = QInputDialog.getText(None, "Погода", "Город:", text=cfg.get("city", ""))
        if ok:
            cfg["city"], widgets.fetched, widgets.weather = city.strip(), 0, ""
            save_cfg()

    def toggle_widgets():
        cfg["widgets"] = not cfg.get("widgets", True)
        save_cfg()
        widgets.setVisible(cfg["widgets"])

    first = top.logo.actions()[0]
    for text, action in (("Mission Control", mission.toggle), ("Фокус 25 минут (вкл/выкл)", focus.toggle),
                         ("Виджеты (вкл/выкл)", toggle_widgets), ("Город для погоды…", set_city)):
        item = QAction(text, top.logo)
        item.triggered.connect(action)
        top.logo.insertAction(first, item)
    widgets.setVisible(cfg.get("widgets", True))

    seen = {"ac": None, "low": False, "files": None, "period": extras.palette()[0]}
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")

    def events():
        """Раз в 3 секунды: зарядка, новые загрузки, смена обоев."""
        widgets.refresh()
        power = (ctypes.c_ubyte * 12)()
        ctypes.windll.kernel32.GetSystemPowerStatus(power)
        ac, percent = power[0], power[2]
        if percent <= 100 and not power[1] & 128:
            if seen["ac"] is not None and ac != seen["ac"]:
                island.say(f"{'Зарядка подключена' if ac == 1 else 'Работа от батареи'} · {percent}%")
            if percent <= 15 and ac != 1 and not seen["low"]:
                island.say(f"Низкий заряд: {percent}%", 6000)
            seen["ac"], seen["low"] = ac, percent <= 15
        try:
            files = {f for f in os.listdir(downloads)
                     if not f.endswith((".tmp", ".crdownload", ".part"))}
        except OSError:
            files = set()
        if seen["files"] is not None and files - seen["files"]:
            island.say("Скачано: " + sorted(files - seen["files"])[0])
        seen["files"] = files
        if extras.palette()[0] != seen["period"]:
            seen["period"] = extras.palette()[0]
            set_wallpaper()

    event_timer = QTimer()
    event_timer.timeout.connect(events)
    event_timer.start(3000)

    say = island.say

    def say_with_sound(text, ms=3500):
        macfeel.play("charge" if "Зарядка" in text else "note")
        say(text, ms)

    island.say = say_with_sound
    lights = macfeel.Lights()
    lights.on = cfg.get("lights", True)
    macfeel.enabled["sound"] = cfg.get("sound", True)

    def flip(key):
        cfg[key] = not cfg.get(key, True)
        save_cfg()
        lights.on = cfg.get("lights", True)
        macfeel.enabled["sound"] = cfg.get("sound", True)
        macfeel.set_cursors() if cfg.get("cursor", True) else macfeel.restore_cursors()

    for text, key in (("Звуки (вкл/выкл)", "sound"), ("Курсор Mac (вкл/выкл)", "cursor"),
                      ("Кнопки на окнах (вкл/выкл)", "lights")):
        item = QAction(text, top.logo)
        item.triggered.connect(lambda _=False, k=key: flip(k))
        top.logo.insertAction(first, item)
    if cfg.get("cursor", True):
        macfeel.set_cursors()
    macfeel.blur(int(top.winId()))
    macfeel.play("start")

    stop = os.path.join(DATA, "stop")
    if os.path.exists(stop):
        os.remove(stop)
    last = [None]

    def corners():
        """Активные углы: справа сверху все окна, справа снизу рабочий стол."""
        if os.path.exists(stop):
            os.remove(stop)
            quit_app()
            return
        g, c = app.primaryScreen().geometry(), QCursor.pos()
        right = c.x() >= g.right() - 1
        now = 0x09 if right and c.y() <= g.top() + 1 else 0x44 if right and c.y() >= g.bottom() - 1 else None
        if now and now != last[0] and not fullscreen_app():
            mission.toggle() if now == 0x09 else keys(0x5B, now)
        last[0] = now

    corner_timer = QTimer()
    corner_timer.timeout.connect(corners)
    corner_timer.start(150)
    app.aboutToQuit.connect(lambda: user32.UnhookWindowsHookEx(ctypes.c_void_p(hook[0])))
    place()
    app.primaryScreen().geometryChanged.connect(place)
    set_wallpaper()

    def watch():
        if dock.mouse_x is not None:
            return
        full = fullscreen_app() and not pad.isVisible()
        for w in (top, dock):
            w.setVisible(not full)
        taskbar(False)
        dock.refresh()
        for hwnd, _, _ in dock.windows:
            if hwnd not in styled:
                winapi.style_window(hwnd)
                styled.add(hwnd)
        top.tick()

    t = QTimer()
    t.timeout.connect(watch)
    t.start(1000)
    app.exec()


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        with open(os.path.join(DATA, "error.log"), "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        restore()
        msg(f"Ошибка: {ex}")

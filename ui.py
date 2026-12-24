"""All visual components: theme, glass windows, custom controls, mini player, settings window."""
from __future__ import annotations

import math
import sys
import time

from PySide6.QtCore import (QEasingCurve, QObject, QPoint, QPointF, QRect, QRectF, QSize, QStandardPaths,
                            Qt, QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import (QColor, QConicalGradient, QCursor, QFont, QFontMetrics, QGuiApplication, QIcon, QImage, QLinearGradient, QRadialGradient,
                           QPainter, QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import (QAbstractButton, QFileDialog, QGraphicsOpacityEffect, QHBoxLayout, QListWidget, QListWidgetItem,
                               QStackedWidget, QVBoxLayout, QWidget)

import winutils
from player import FILE_FILTER

# =============================================================== i18n
_LANG = "ru"

STR = {
    "appearance": ("Appearance", "Appearance"),
    "player": ("Player", "Player"),
    "general": ("General", "General"),
    "snow": ("SNOW", "СНЕГ"),
    "snow_effect": ("Desktop effect", "Эффект на рабочем столе"),
    "snow_effect_sub": ("Particles over your desktop, clicks pass through", "Частицы поверх рабочего стола, клики проходят сквозь"),
    "intensity": ("Intensity", "Интенсивность"),
    "few": ("Few", "Мало"), "medium": ("Medium", "Средне"), "many": ("Many", "Много"),
    "speed": ("Speed", "Скорость"),
    "size": ("Particle size", "Размер частиц"),
    "interface": ("INTERFACE", "ИНТЕРФЕЙС"),
    "theme": ("Theme", "Тема"),
    "auto": ("Auto", "Авто"), "dark": ("Dark", "Тёмная"), "light": ("Light", "Светлая"),
    "opacity": ("Interface transparency", "Прозрачность интерфейса"),
    "opacity_sub": ("Opacity of the glass panels", "Непрозрачность стеклянных панелей"),
    "mini_player": ("MINI PLAYER", "МИНИ-ПЛЕЕР"),
    "show_player": ("Show mini player", "Показывать мини-плеер"),
    "show_player_sub": ("Floating player on your desktop", "Плавающий плеер на рабочем столе"),
    "volume": ("Volume", "Громкость"),
    "library": ("LIBRARY", "МЕДИАТЕКА"),
    "tracks": ("Tracks in playlist", "Треков в плейлисте"),
    "add_files": ("Add files…", "Добавить файлы…"),
    "add_folder": ("Add folder…", "Добавить папку…"),
    "clear": ("Clear", "Очистить"),
    "startup": ("STARTUP", "ЗАПУСК"),
    "autostart": ("Launch at Windows startup", "Запускать вместе с Windows"),
    "tray": ("Minimize to tray", "Сворачивать в системный трей"),
    "tray_sub": ("Closing the window keeps the app running", "Закрытие окна оставляет приложение работать"),
    "language": ("Language", "Язык"),
    "app": ("APP", "ПРИЛОЖЕНИЕ"),
    "quit": ("Quit SnowGlass", "Выйти из SnowGlass"),
    "quit_btn": ("Quit", "Выйти"),
    "autosave": ("Settings are saved automatically", "Настройки сохраняются автоматически"),
    "nothing": ("Not playing", "Ничего не играет"),
    "choose": ("Choose music to start", "Выберите музыку, чтобы начать"),
    "queue": ("Up next", "Очередь"),
    "empty": ("Playlist is empty", "Плейлист пуст"),
    "add_tip": ("Add music", "Добавить музыку"),
    "hide_tip": ("Hide player", "Скрыть плеер"),
    "prev_tip": ("Previous", "Назад"), "next_tip": ("Next", "Вперёд"),
    "play_tip": ("Play / Pause", "Играть / Пауза"),
    "mute_tip": ("Mute", "Выключить звук"),
    "pick_files": ("Choose music files", "Выберите музыкальные файлы"),
    "pick_folder": ("Choose a music folder", "Выберите папку с музыкой"),
    "design": ("Design", "Design"),
    "effect_cap": ("DESKTOP EFFECT", "ЭФФЕКТ НА РАБОЧЕМ СТОЛЕ"),
    "effect_kind": ("Effect", "Эффект"),
    "fx_snow": ("Snow", "Снег"), "fx_rain": ("Rain", "Дождь"), "fx_sakura": ("Sakura", "Сакура"),
    "fx_leaves": ("Leaves", "Листья"), "fx_fireflies": ("Fireflies", "Светлячки"),
    "mouse": ("Reacts to mouse", "Реагирует на мышь"),
    "mouse_sub": ("Particles drift away from the cursor", "Частицы разлетаются от курсора"),
    "sleep": ("Sleep timer", "Таймер сна"),
    "sleep_off": ("Off", "Выкл"), "sleep_min": ("{} min", "{} мин"),
    "sleep_sub": ("Music fades out and pauses", "Музыка затихает и ставится на паузу"),
    "sleep_left": ("Pauses in {}", "Пауза через {}"),
    "look": ("LOOK", "ВИД"),
    "pstyle": ("Style", "Стиль"),
    "st_glass": ("Glass", "Стекло"), "st_aura": ("Aura", "Аура"), "st_solid": ("Solid", "Плотный"),
    "st_neon": ("Neon", "Неон"),
    "paccent": ("Accent color", "Акцентный цвет"),
    "paccent_sub": ("First circle: taken from the cover", "Первый круг — цвет из обложки"),
    "pradius": ("Corner radius", "Скругление углов"),
    "pill": ("COLLAPSED PILL", "СВЁРНУТАЯ КАПСУЛА"),
    "pill_info": ("Show", "Показывать"),
    "info_full": ("Track + artist", "Трек и артист"), "info_title": ("Track", "Трек"), "info_cover": ("Cover", "Обложка"),
    "show_eq": ("Equalizer", "Эквалайзер"),
    "peek": ("Peek on new track", "Раскрывать при новом треке"),
    "peek_sub": ("Expands for a few seconds", "Раскрывается на пару секунд"),
    "mac": ("Mac style", "Режим Mac"),
    "mac_sub": ("Dock, top bar, Finder, Spotlight (Alt+Space)", "Dock, верхняя панель, Finder, Spotlight (Alt+Space)"),
    "behavior": ("BEHAVIOR", "ПОВЕДЕНИЕ"),
    "autohide": ("Hide in fullscreen apps", "Скрывать в полноэкранных приложениях"),
    "autohide_sub": ("Games, videos, presentations", "Игры, видео, презентации"),
    "hotkeys": ("Global hotkeys", "Глобальные клавиши"),
    "hotkeys_sub": ("Ctrl+Alt+Space play · ←/→ tracks · ↑ island · S snow",
                    "Ctrl+Alt+Space пауза · ←/→ треки · ↑ остров · S снег"),
    "smart": ("SMART MEDIA", "УМНЫЙ ЗВУК"),
    "sys_media": ("System media control", "Системный медиа-контроль"),
    "sys_media_sub": ("Spotify, Yandex Music, Telegram, browsers…", "Spotify, Яндекс Музыка, Telegram, браузеры…"),
    "connected": ("Connected", "Подключено"),
    "unavailable": ("Unavailable", "Недоступно"),
    "duck": ("Lower music during voice", "Приглушать музыку при голосовых"),
    "duck_sub": ("Telegram voice messages & video circles", "Голосовые и кружки в Telegram"),
    "duck_unavail": ("Needs optional packages (run run.bat)", "Нужны доп. пакеты (запустите run.bat)"),
    "duck_level": ("Music level while voice plays", "Громкость музыки во время голоса"),
    "library_row": ("Library", "Медиатека"),
    "files_btn": ("Files…", "Файлы…"),
    "folder_btn": ("Folder…", "Папка…"),
}


def set_language(code: str) -> None:
    global _LANG
    _LANG = code if code in ("ru", "en") else "en"


def T(key: str) -> str:
    v = STR.get(key)
    if v is None:
        return key
    return v[1] if _LANG == "ru" else v[0]


# =============================================================== theme / helpers
FAMILIES = ["Segoe UI Variable Display", "Segoe UI Variable Text", "Segoe UI", "SF Pro Display",
            "Helvetica Neue", "Arial"]


def make_font(px: int, weight=QFont.Weight.Normal) -> QFont:
    f = QFont()
    f.setFamilies(FAMILIES)
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return f


def mix(a: QColor, b: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t), int(a.alpha() + (b.alpha() - a.alpha()) * t))


def rgba(c: QColor) -> str:
    return f"rgba({c.red()},{c.green()},{c.blue()},{c.alpha()})"


def fmt_time(ms: int) -> str:
    s = max(0, int(ms // 1000))
    return f"{s // 60}:{s % 60:02d}"


class Theme(QObject):
    changed = Signal()
    ACCENT = QColor(10, 132, 255)
    GREEN = QColor(52, 199, 89)
    RED = QColor(255, 69, 58)

    _PAL = {
        "dark": dict(text=(255, 255, 255, 235), text2=(235, 235, 245, 150), tint=(28, 28, 32, 255),
                     border=(255, 255, 255, 46), card=(255, 255, 255, 18), hair=(255, 255, 255, 24),
                     hover=(255, 255, 255, 34), track=(255, 255, 255, 52), side=(0, 0, 0, 40),
                     sheen=(255, 255, 255, 24), shadow=(0, 0, 0, 85)),
        "light": dict(text=(0, 0, 0, 225), text2=(60, 60, 67, 155), tint=(246, 246, 250, 255),
                      border=(0, 0, 0, 26), card=(255, 255, 255, 150), hair=(0, 0, 0, 20),
                      hover=(0, 0, 0, 22), track=(0, 0, 0, 40), side=(0, 0, 0, 12),
                      sheen=(255, 255, 255, 120), shadow=(0, 0, 0, 48)),
    }

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._s = settings
        self.mode = self._resolve()
        settings.changed.connect(self._on_setting)
        self._timer = QTimer(self)
        self._timer.setInterval(5000)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()

    def _resolve(self) -> str:
        t = self._s.get("theme")
        if t == "auto":
            return "light" if winutils.system_uses_light_theme() else "dark"
        return t

    def _on_setting(self, key: str) -> None:
        if key in ("theme", "ui_opacity"):
            self.refresh(force=True)

    def refresh(self, force: bool = False) -> None:
        mode = self._resolve()
        if mode != self.mode or force:
            self.mode = mode
            self.changed.emit()

    def c(self, key: str, mul: float = 1.0) -> QColor:
        r, g, b, a = self._PAL[self.mode][key]
        return QColor(r, g, b, max(0, min(255, int(a * mul))))

    @property
    def dark(self) -> bool:
        return self.mode == "dark"

    @property
    def opacity(self) -> float:
        return float(self._s.get("ui_opacity"))


class Hover:
    """Tiny animated 0..1 value driven by enter/leave events."""

    def __init__(self, widget: QWidget, duration: int = 150):
        self.value = 0.0
        self._w = widget
        self._a = QVariantAnimation(widget)
        self._a.setDuration(duration)
        self._a.setEasingCurve(QEasingCurve.OutCubic)
        self._a.valueChanged.connect(self._set)

    def _set(self, v) -> None:
        self.value = float(v)
        self._w.update()

    def to(self, target: float) -> None:
        self._a.stop()
        self._a.setStartValue(self.value)
        self._a.setEndValue(float(target))
        self._a.start()


# =============================================================== icons
def draw_icon(p: QPainter, kind: str, rect: QRectF, color: QColor, level: float = 1.0) -> None:
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    s = min(rect.width(), rect.height())
    x0 = rect.center().x() - s / 2
    y0 = rect.center().y() - s / 2

    def P(a, b):
        return QPointF(x0 + a * s, y0 + b * s)

    line = QPen(color, max(1.3, s * 0.085), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    soft = QPen(color, s * 0.09, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    def poly(points):
        path = QPainterPath(P(*points[0]))
        for pt in points[1:]:
            path.lineTo(P(*pt))
        path.closeSubpath()
        return path

    if kind == "play":
        p.setPen(soft); p.setBrush(color)
        p.drawPath(poly([(.36, .22), (.36, .78), (.78, .5)]))
    elif kind == "pause":
        p.setPen(Qt.NoPen); p.setBrush(color)
        p.drawRoundedRect(QRectF(x0 + .27 * s, y0 + .2 * s, .16 * s, .6 * s), .06 * s, .06 * s)
        p.drawRoundedRect(QRectF(x0 + .57 * s, y0 + .2 * s, .16 * s, .6 * s), .06 * s, .06 * s)
    elif kind in ("next", "prev"):
        m = 1 if kind == "next" else -1

        def X(v):
            return v if m == 1 else 1 - v
        p.setPen(soft); p.setBrush(color)
        p.drawPath(poly([(X(.2), .26), (X(.2), .74), (X(.6), .5)]))
        p.setPen(Qt.NoPen)
        bx = .67 if m == 1 else .23
        p.drawRoundedRect(QRectF(x0 + bx * s, y0 + .25 * s, .1 * s, .5 * s), .04 * s, .04 * s)
    elif kind == "volume":
        p.setPen(QPen(color, s * .06, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(color)
        p.drawPath(poly([(.14, .4), (.3, .4), (.5, .24), (.5, .76), (.3, .6), (.14, .6)]))
        p.setBrush(Qt.NoBrush); p.setPen(line)
        if level <= 0:
            p.drawLine(P(.62, .4), P(.84, .6)); p.drawLine(P(.84, .4), P(.62, .6))
        else:
            p.drawArc(QRectF(x0 + .3 * s, y0 + .3 * s, .4 * s, .4 * s), -45 * 16, 90 * 16)
            if level > .5:
                p.drawArc(QRectF(x0 + .16 * s, y0 + .16 * s, .68 * s, .68 * s), -45 * 16, 90 * 16)
    elif kind == "plus":
        p.setPen(line)
        p.drawLine(P(.25, .5), P(.75, .5)); p.drawLine(P(.5, .25), P(.5, .75))
    elif kind == "list":
        p.setPen(line)
        for y in (.3, .5, .7):
            p.drawLine(P(.4, y), P(.82, y))
        p.setPen(Qt.NoPen); p.setBrush(color)
        for y in (.3, .5, .7):
            p.drawEllipse(P(.2, y), .045 * s, .045 * s)
    elif kind == "close":
        p.setPen(line)
        p.drawLine(P(.3, .3), P(.7, .7)); p.drawLine(P(.7, .3), P(.3, .7))
    elif kind == "snow":
        p.setPen(QPen(color, max(1.2, s * 0.07), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        r = .38
        for k in range(6):
            a = k * math.pi / 3
            ex, ey = .5 + r * math.cos(a), .5 + r * math.sin(a)
            p.drawLine(P(.5, .5), P(ex, ey))
            bx, by = .5 + .22 * math.cos(a), .5 + .22 * math.sin(a)
            for sign in (-1, 1):
                a2 = a + sign * .85
                p.drawLine(P(bx, by), P(bx + .13 * math.cos(a2), by + .13 * math.sin(a2)))
    elif kind == "note":
        p.setPen(Qt.NoPen); p.setBrush(color)
        p.drawEllipse(QRectF(x0 + .2 * s, y0 + .6 * s, .27 * s, .21 * s))
        p.setBrush(Qt.NoBrush); p.setPen(QPen(color, s * .075, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(P(.44, .72), P(.44, .22))
        path = QPainterPath(P(.44, .22))
        path.cubicTo(P(.62, .3), P(.76, .34), P(.72, .52))
        p.drawPath(path)
    elif kind == "spark":
        p.setPen(soft); p.setBrush(color)
        p.drawPath(poly([(.5, .1), (.6, .4), (.9, .5), (.6, .6), (.5, .9), (.4, .6), (.1, .5), (.4, .4)]))
    elif kind in ("gear", "sun"):
        p.setBrush(Qt.NoBrush); p.setPen(line)
        r = .17 if kind == "sun" else .2
        p.drawEllipse(P(.5, .5), r * s, r * s)
        n = 8
        r1, r2 = (.29, .4) if kind == "sun" else (.3, .39)
        pen = QPen(color, max(1.3, s * (.085 if kind == "sun" else .13)), Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        for k in range(n):
            a = k * math.tau / n
            p.drawLine(P(.5 + r1 * math.cos(a), .5 + r1 * math.sin(a)),
                       P(.5 + r2 * math.cos(a), .5 + r2 * math.sin(a)))
    p.restore()


def default_cover_pixmap(px: int, dpr: float) -> QPixmap:
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    g = QLinearGradient(0, 0, px, px)
    g.setColorAt(0, QColor(255, 105, 135))
    g.setColorAt(0.55, QColor(178, 92, 226))
    g.setColorAt(1, QColor(88, 86, 230))
    p.fillRect(0, 0, px, px, g)
    draw_icon(p, "note", QRectF(px * .28, px * .28, px * .44, px * .44), QColor(255, 255, 255, 215))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def make_app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        g = QLinearGradient(0, 0, size, size)
        g.setColorAt(0, QColor(90, 200, 250))
        g.setColorAt(0.6, QColor(10, 132, 255))
        g.setColorAt(1, QColor(94, 92, 230))
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, size, size), size * .225, size * .225)
        p.fillPath(path, g)
        draw_icon(p, "snow", QRectF(size * .16, size * .16, size * .68, size * .68), QColor(255, 255, 255))
        p.end()
        icon.addPixmap(pm)
    return icon


def dominant_color(img):
    """Vivid dominant colour of a cover image (None if there is no image)."""
    if img is None or img.isNull():
        return None
    small = img.scaled(24, 24, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGB32)
    r = g = b = wt = 0.0
    for y in range(24):
        for x in range(24):
            c = QColor(small.pixel(x, y))
            _h, sat, val, _a = c.getHsvF()
            w = (sat * sat + 0.05) * (0.3 + val) * (1.0 if 0.15 < val < 0.98 else 0.1)
            r += c.redF() * w
            g += c.greenF() * w
            b += c.blueF() * w
            wt += w
    if wt <= 0:
        return None
    col = QColor.fromRgbF(r / wt, g / wt, b / wt)
    h, sat, val, _a = col.getHsvF()
    return QColor.fromHsvF(max(h, 0.0), max(sat, 0.5), min(max(val, 0.68), 0.96))


# =============================================================== basic widgets
class TextLabel(QWidget):
    def __init__(self, theme, text="", px=13, weight=QFont.Weight.Normal, role="text", elide=True,
                 align=Qt.AlignLeft, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._text = text
        self._font = make_font(px, weight)
        self._role = role
        self._elide = elide
        self._align = align
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setFixedHeight(QFontMetrics(self._font).height() + 2)
        if not elide:
            self.setMinimumWidth(QFontMetrics(self._font).horizontalAdvance(text) + 2)
        theme.changed.connect(self.update)

    def setText(self, text: str) -> None:
        if text != self._text:
            self._text = text
            if not self._elide:
                self.setMinimumWidth(QFontMetrics(self._font).horizontalAdvance(text) + 2)
            self.update()

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self._font)
        return QSize(fm.horizontalAdvance(self._text) + 2, fm.height() + 2)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setFont(self._font)
        p.setPen(self._theme.c(self._role))
        text = p.fontMetrics().elidedText(self._text, Qt.ElideRight, self.width()) if self._elide else self._text
        p.drawText(self.rect(), int(self._align | Qt.AlignVCenter), text)


class IconButton(QAbstractButton):
    def __init__(self, theme, kind, size=34, icon_px=18, tip="", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._kind = kind
        self._level = 1.0
        self._icon_px = icon_px
        self._fill = None
        self._fill_icon = None
        self._hv = Hover(self)
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tip)
        self.setFocusPolicy(Qt.NoFocus)
        theme.changed.connect(self.update)

    def set_kind(self, kind: str, level: float = 1.0) -> None:
        if kind != self._kind or level != self._level:
            self._kind, self._level = kind, level
            self.update()

    def set_fill(self, color, icon_color) -> None:
        self._fill, self._fill_icon = color, icon_color
        self.update()

    def enterEvent(self, e):
        self._hv.to(1)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hv.to(0)
        super().leaveEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        h = self._hv.value
        p.setPen(Qt.NoPen)
        if self._fill is not None:
            p.setBrush(mix(self._fill, QColor(255, 255, 255), 0.18 * h))
        else:
            p.setBrush(self._theme.c("hover", h))
        p.drawRoundedRect(QRectF(self.rect()), self.width() / 2, self.height() / 2)
        scale = 0.88 if self.isDown() else 1.0
        px = self._icon_px * scale
        c = QRectF(self.width() / 2 - px / 2, self.height() / 2 - px / 2, px, px)
        icon_col = self._fill_icon if self._fill is not None else self._theme.c("text", 0.78 + 0.22 * h)
        draw_icon(p, self._kind, c, icon_col, self._level)


class GlassSlider(QWidget):
    valueChanged = Signal(int)   # only emitted for user interaction
    pressed = Signal()
    released = Signal()

    def __init__(self, theme, minimum=0, maximum=100, value=0, accent=False, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._min, self._max, self._value = minimum, maximum, value
        self._accent = accent
        self.fill_override = None
        self._dragging = False
        self._hv = Hover(self)
        self.setFixedHeight(20)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        theme.changed.connect(self.update)

    def value(self) -> int:
        return self._value

    def isDragging(self) -> bool:
        return self._dragging

    def setValue(self, v: int) -> None:
        v = max(self._min, min(self._max, int(v)))
        if v != self._value:
            self._value = v
            self.update()

    def _from_x(self, x: float) -> int:
        span = max(1, self.width() - 16)
        ratio = max(0.0, min(1.0, (x - 8) / span))
        return int(round(self._min + ratio * (self._max - self._min)))

    def _user_set(self, x: float) -> None:
        v = self._from_x(x)
        if v != self._value:
            self._value = v
            self.valueChanged.emit(v)
            self.update()

    def enterEvent(self, e):
        self._hv.to(1)

    def leaveEvent(self, e):
        if not self._dragging:
            self._hv.to(0)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._dragging = True
            self._hv.to(1)
            self.pressed.emit()
            self._user_set(e.position().x())
            e.accept()

    def mouseMoveEvent(self, e):
        if self._dragging:
            self._user_set(e.position().x())

    def mouseReleaseEvent(self, e):
        if self._dragging:
            self._dragging = False
            self.released.emit()
            if not self.underMouse():
                self._hv.to(0)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        h = self._hv.value
        th = 4 + 2 * h
        track = QRectF(8, self.height() / 2 - th / 2, self.width() - 16, th)
        p.setPen(Qt.NoPen)
        p.setBrush(self._theme.c("track"))
        p.drawRoundedRect(track, th / 2, th / 2)
        span = max(1, self._max - self._min)
        ratio = (self._value - self._min) / span
        fill = QRectF(track.left(), track.top(), track.width() * ratio, th)
        p.setBrush(self.fill_override or (Theme.ACCENT if self._accent else self._theme.c("text", 0.85)))
        p.drawRoundedRect(fill, th / 2, th / 2)
        if h > 0.01:
            r = 6.5 * h
            cx = track.left() + track.width() * ratio
            p.setBrush(QColor(0, 0, 0, int(45 * h)))
            p.drawEllipse(QPointF(cx, self.height() / 2 + 1), r + 1, r + 1)
            p.setBrush(QColor(255, 255, 255, int(255 * min(1.0, h * 1.5))))
            p.drawEllipse(QPointF(cx, self.height() / 2), r, r)


class Toggle(QAbstractButton):
    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._pos = 0.0
        self.setCheckable(True)
        self.setFixedSize(46, 28)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self._a = QVariantAnimation(self)
        self._a.setDuration(190)
        self._a.setEasingCurve(QEasingCurve.OutCubic)
        self._a.valueChanged.connect(self._set)
        self.toggled.connect(self._animate)
        theme.changed.connect(self.update)

    def _set(self, v) -> None:
        self._pos = float(v)
        self.update()

    def _animate(self, on: bool) -> None:
        self._a.stop()
        self._a.setStartValue(self._pos)
        self._a.setEndValue(1.0 if on else 0.0)
        self._a.start()

    def set_checked_silent(self, on: bool) -> None:
        if self.isChecked() != on:
            self.blockSignals(True)
            self.setChecked(on)
            self.blockSignals(False)
            if self.isVisible():
                self._animate(on)
            else:
                self._pos = 1.0 if on else 0.0
                self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(mix(self._theme.c("track"), Theme.GREEN, self._pos))
        p.drawRoundedRect(QRectF(self.rect()), 14, 14)
        x = 2 + self._pos * 18
        p.setBrush(QColor(0, 0, 0, 45))
        p.drawEllipse(QRectF(x, 3.2, 24, 24))
        p.setBrush(QColor(255, 255, 255))
        p.drawEllipse(QRectF(x, 2, 24, 24))


class Segmented(QWidget):
    changed = Signal(int)

    def __init__(self, theme, labels, index=0, parent=None, pad=26):
        super().__init__(parent)
        self._theme = theme
        self._labels = list(labels)
        self._font = make_font(12, QFont.Weight.Medium)
        fm = QFontMetrics(self._font)
        self._seg_w = max(56, max(fm.horizontalAdvance(t) for t in self._labels) + pad)
        self._index = index
        self._pos = float(index)
        self.setFixedSize(self._seg_w * len(self._labels) + 4, 30)
        self.setCursor(Qt.PointingHandCursor)
        self._a = QVariantAnimation(self)
        self._a.setDuration(220)
        self._a.setEasingCurve(QEasingCurve.OutCubic)
        self._a.valueChanged.connect(self._set)
        theme.changed.connect(self.update)

    def _set(self, v) -> None:
        self._pos = float(v)
        self.update()

    def set_index(self, i: int, silent: bool = True) -> None:
        if i == self._index:
            return
        self._index = i
        self._a.stop()
        self._a.setStartValue(self._pos)
        self._a.setEndValue(float(i))
        self._a.start()
        if not silent:
            self.changed.emit(i)

    def mousePressEvent(self, e):
        i = int((e.position().x() - 2) // self._seg_w)
        i = max(0, min(len(self._labels) - 1, i))
        self.set_index(i, silent=False)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(self._theme.c("track", 0.55))
        p.drawRoundedRect(QRectF(self.rect()), 9, 9)
        pill = QRectF(2 + self._pos * self._seg_w, 2, self._seg_w, self.height() - 4)
        if self._theme.dark:
            p.setBrush(QColor(255, 255, 255, 62))
        else:
            p.setBrush(QColor(255, 255, 255, 255))
        p.drawRoundedRect(pill, 7, 7)
        p.setFont(self._font)
        for i, label in enumerate(self._labels):
            near = max(0.0, 1.0 - abs(self._pos - i))
            p.setPen(self._theme.c("text", 0.6 + 0.4 * near))
            p.drawText(QRectF(2 + i * self._seg_w, 0, self._seg_w, self.height()), int(Qt.AlignCenter), label)


class PillButton(QAbstractButton):
    def __init__(self, theme, text, danger=False, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._danger = danger
        self._font = make_font(12, QFont.Weight.Medium)
        self._hv = Hover(self)
        self.setText(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self._fit()
        theme.changed.connect(self.update)

    def _fit(self) -> None:
        self.setFixedSize(QFontMetrics(self._font).horizontalAdvance(self.text()) + 30, 30)

    def enterEvent(self, e):
        self._hv.to(1)

    def leaveEvent(self, e):
        self._hv.to(0)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        base = self._theme.c("track", 0.6)
        accent = Theme.RED if self._danger else Theme.ACCENT
        bg = mix(base, accent, 0.0)
        p.setPen(Qt.NoPen)
        p.setBrush(mix(bg, self._theme.c("track", 1.0), self._hv.value))
        if self.isDown():
            p.setBrush(self._theme.c("track", 1.3))
        p.drawRoundedRect(QRectF(self.rect()), 15, 15)
        p.setFont(self._font)
        p.setPen(accent if self._danger else self._theme.c("text"))
        p.drawText(QRectF(self.rect()), int(Qt.AlignCenter), self.text())


class NavButton(QAbstractButton):
    def __init__(self, theme, icon, text, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._icon = icon
        self._font = make_font(14, QFont.Weight.Medium)
        self._hv = Hover(self)
        self.setText(text)
        self.setCheckable(True)
        self.setFixedHeight(38)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        theme.changed.connect(self.update)
        self.toggled.connect(lambda _v: self.update())

    def enterEvent(self, e):
        self._hv.to(1)

    def leaveEvent(self, e):
        self._hv.to(0)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        on = self.isChecked()
        if on:
            p.setBrush(Theme.ACCENT)
        else:
            p.setBrush(self._theme.c("hover", self._hv.value))
        p.drawRoundedRect(QRectF(self.rect()), 10, 10)
        col = QColor(255, 255, 255) if on else self._theme.c("text")
        draw_icon(p, self._icon, QRectF(12, 9, 20, 20), col)
        p.setFont(self._font)
        p.setPen(col)
        p.drawText(QRectF(42, 0, self.width() - 48, self.height()), int(Qt.AlignLeft | Qt.AlignVCenter), self.text())


class TrafficLights(QWidget):
    close_clicked = Signal()
    minimize_clicked = Signal()

    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._over = False
        self.setFixedSize(62, 16)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self, e):
        self._over = True
        self.update()

    def leaveEvent(self, e):
        self._over = False
        self.update()

    def mousePressEvent(self, e):
        x = e.position().x()
        if x < 16:
            self.close_clicked.emit()
        elif x < 36:
            self.minimize_clicked.emit()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cols = [QColor(255, 95, 87), QColor(254, 188, 46), self._theme.c("track", 1.2)]
        p.setPen(Qt.NoPen)
        for i, c in enumerate(cols):
            p.setBrush(c)
            p.drawEllipse(QPointF(8 + i * 20, 8), 6.5, 6.5)
        if self._over:
            p.setPen(QPen(QColor(80, 20, 15, 200), 1.4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(5.6, 5.6), QPointF(10.4, 10.4))
            p.drawLine(QPointF(10.4, 5.6), QPointF(5.6, 10.4))
            p.setPen(QPen(QColor(90, 60, 0, 200), 1.4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(24.5, 8), QPointF(31.5, 8))


class Swatches(QWidget):
    changed = Signal(str)
    KEYS = ("cover", "blue", "pink", "green", "orange", "purple", "white")

    def __init__(self, theme, key="cover", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._key = key
        self.setFixedSize(7 * 24 + 6 * 8, 30)
        self.setCursor(Qt.PointingHandCursor)
        theme.changed.connect(self.update)

    def set_key(self, key: str) -> None:
        if key != self._key:
            self._key = key
            self.update()

    def mousePressEvent(self, e):
        i = int(e.position().x() // 32)
        if 0 <= i < len(self.KEYS) and e.position().x() - i * 32 <= 24:
            key = self.KEYS[i]
            if key != self._key:
                self._key = key
                self.update()
                self.changed.emit(key)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for i, key in enumerate(self.KEYS):
            cx, cy = i * 32 + 12, 15
            if key == "cover":
                g = QConicalGradient(QPointF(cx, cy), 0)
                for k in range(7):
                    g.setColorAt(k / 6, QColor.fromHsvF((k % 6) / 6, 0.75, 1.0))
                p.setBrush(g)
            else:
                p.setBrush(QColor(*ACCENTS[key]))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, cy), 9.5, 9.5)
            if key == self._key:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(self._theme.c("text", 0.9), 2))
                p.drawEllipse(QPointF(cx, cy), 12, 12)


class Card(QWidget):
    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._rows = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(0)
        theme.changed.connect(self.update)

    def add_row(self, widget: QWidget) -> None:
        self._rows.append(widget)
        self.layout().addWidget(widget)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(self._theme.c("card"))
        p.drawRoundedRect(QRectF(self.rect()), 14, 14)
        p.setPen(QPen(self._theme.c("hair"), 1))
        for w in self._rows[:-1]:
            y = w.geometry().bottom() + 0.5
            p.drawLine(QPointF(16, y), QPointF(self.width() - 16, y))


class SettingRow(QWidget):
    def __init__(self, theme, title, subtitle=None, control=None, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 8)
        lay.setSpacing(12)
        col = QVBoxLayout()
        col.setSpacing(1)
        self.title = TextLabel(theme, title, 14)
        col.addWidget(self.title)
        self.sub = None
        if subtitle:
            self.sub = TextLabel(theme, subtitle, 12, role="text2")
            col.addWidget(self.sub)
        lay.addLayout(col, 1)
        if control is not None:
            lay.addWidget(control, 0, Qt.AlignVCenter)
        self.setMinimumHeight(54)


class SliderControl(QWidget):
    def __init__(self, theme, minimum, maximum, value, fmt, accent=True, parent=None):
        super().__init__(parent)
        self._fmt = fmt
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.slider = GlassSlider(theme, minimum, maximum, value, accent)
        self.slider.setFixedWidth(190)
        self.label = TextLabel(theme, fmt(value), 12, QFont.Weight.Medium, "text2", elide=False, align=Qt.AlignRight)
        self.label.setFixedWidth(46)
        lay.addWidget(self.slider)
        lay.addWidget(self.label)
        self.slider.valueChanged.connect(lambda v: self.label.setText(self._fmt(v)))

    def set_value(self, v: int) -> None:
        self.slider.setValue(v)
        self.label.setText(self._fmt(self.slider.value()))


# =============================================================== glass window base
class GlassWindow(QWidget):
    MARGIN = 24
    RADIUS = 22
    moveFinished = Signal()

    def __init__(self, theme, settings, flags, draggable=True):
        super().__init__(None, flags | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._theme = theme
        self._settings = settings
        self._draggable = draggable
        self._drag = None
        self._blur = None
        self._last_small = None
        self._shadow = None
        self._shadow_key = None
        self._excluded = False
        self._native_done = False
        self._cap_pending = False
        self.radius = float(self.RADIUS)
        self._fade_anim = None
        self._cap_timer = QTimer(self)
        self._cap_timer.setInterval(400)
        self._cap_timer.timeout.connect(self.capture_background)
        theme.changed.connect(self.update)
        settings.changed.connect(self._on_setting)

    def _on_setting(self, key: str) -> None:
        if key == "ui_opacity":
            self.update()

    def inner_rect(self) -> QRectF:
        m = self.MARGIN
        return QRectF(self.rect()).adjusted(m, m, -m, -m)

    # --------------------------------------------------------------- native
    def showEvent(self, e) -> None:
        super().showEvent(e)
        if not self._native_done:
            self._excluded = winutils.exclude_from_capture(int(self.winId()))
            self._native_done = True
        self.capture_background()
        self._cap_timer.start()

    def hideEvent(self, e) -> None:
        self._cap_timer.stop()
        super().hideEvent(e)

    def moveEvent(self, e) -> None:
        super().moveEvent(e)
        if not self._cap_pending and self._excluded:
            self._cap_pending = True
            QTimer.singleShot(45, self._deferred_capture)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if not self._cap_pending and self._excluded and self.isVisible():
            self._cap_pending = True
            QTimer.singleShot(90, self._deferred_capture)

    def _deferred_capture(self) -> None:
        self._cap_pending = False
        self.capture_background()

    # ------------------------------------------------- frosted glass backdrop
    def capture_background(self) -> None:
        """Grab what is behind the window, blur it and use it as the glass backdrop."""
        if not (winutils.IS_WINDOWS and self._excluded and self.isVisible()):
            return
        try:
            screen = self.screen()
            inner = self.inner_rect().toRect()
            tl = self.mapToGlobal(inner.topLeft())
            g = screen.geometry()
            pm = screen.grabWindow(0, tl.x() - g.x(), tl.y() - g.y(), inner.width(), inner.height())
            if pm.isNull():
                self._blur = None
                return
            img = pm.toImage().convertToFormat(QImage.Format_RGB32)
            w, h = img.width(), img.height()
            small = img.scaled(max(2, w // 8), max(2, h // 8), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            small = small.scaled(max(2, w // 22), max(2, h // 22), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            if self._last_small is not None and small == self._last_small and self._blur is not None:
                return
            self._last_small = small
            dpr = self.devicePixelRatioF()
            big = small.scaled(int(inner.width() * dpr), int(inner.height() * dpr),
                               Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            out = QPixmap.fromImage(big)
            out.setDevicePixelRatio(dpr)
            self._blur = out
            self.update()
        except Exception:
            self._blur = None

    # ---------------------------------------------------------------- paint
    def _get_shadow(self) -> QPixmap:
        dpr = self.devicePixelRatioF()
        glow = self.look().get("glow")
        glow_key = glow.rgb() if glow is not None else None
        key = (self.size().width(), self.size().height(), self._theme.mode, dpr, round(self.radius, 1), glow_key)
        if self._shadow is not None and self._shadow_key == key:
            return self._shadow
        m, r = self.MARGIN, self.radius
        pm = QPixmap(int(self.width() * dpr), int(self.height() * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        inner = self.inner_rect()
        outside = QPainterPath()
        outside.addRect(QRectF(self.rect()))
        hole = QPainterPath()
        hole.addRoundedRect(inner, r, r)
        p.setClipPath(outside.subtracted(hole))
        amax = self._theme.c("shadow").alpha() if glow is None else 120
        base = QColor(0, 0, 0) if glow is None else QColor(glow.red(), glow.green(), glow.blue())
        p.setBrush(Qt.NoBrush)
        for i in range(m):
            a = amax * (1 - i / m) ** 2.3
            base.setAlpha(int(a))
            p.setPen(QPen(base, 1.6))
            p.drawRoundedRect(inner.translated(0, 6).adjusted(-i, -i, i, i), r + i, r + i)
        p.end()
        self._shadow, self._shadow_key = pm, key
        return pm

    def look(self) -> dict:
        """Optional style overrides: blur, alpha, sheen, aura, border, border_w, glow."""
        return {}

    def paint_overlay(self, p: QPainter, inner: QRectF) -> None:
        """Hook for subclasses (called inside the rounded clip)."""

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        th = self._theme
        r = self.radius
        inner = self.inner_rect()
        p.drawPixmap(0, 0, self._get_shadow())
        path = QPainterPath()
        path.addRoundedRect(inner, r, r)
        p.setClipPath(path)
        look = self.look()
        have_blur = self._blur is not None and look.get("blur", True)
        if have_blur:
            p.drawPixmap(inner, self._blur, QRectF(self._blur.rect()))
        alpha = look.get("alpha", th.opacity if have_blur else max(th.opacity, 0.9))
        tint = th.c("tint")
        tint.setAlpha(int(255 * alpha))
        p.fillPath(path, tint)
        aura = look.get("aura")
        if aura is not None:
            a1 = QColor(aura)
            a1.setAlpha(120 if th.dark else 95)
            a0 = QColor(aura)
            a0.setAlpha(0)
            g1 = QRadialGradient(QPointF(inner.left() + inner.width() * 0.22, inner.top() + inner.height() * 0.1),
                                 max(inner.width(), inner.height()) * 0.95)
            g1.setColorAt(0, a1)
            g1.setColorAt(1, a0)
            p.fillRect(inner, g1)
            a2 = QColor(aura)
            a2.setAlpha(55 if th.dark else 45)
            g2 = QRadialGradient(QPointF(inner.right(), inner.bottom()), max(inner.width(), inner.height()) * 0.7)
            g2.setColorAt(0, a2)
            g2.setColorAt(1, a0)
            p.fillRect(inner, g2)
        if look.get("sheen", True):
            sheen = QLinearGradient(inner.topLeft(), QPointF(inner.left(), inner.top() + inner.height() * 0.55))
            sheen.setColorAt(0, th.c("sheen"))
            sheen.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillRect(inner, sheen)
        self.paint_overlay(p, inner)
        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(look.get("border", th.c("border")), look.get("border_w", 1)))
        p.drawRoundedRect(inner.adjusted(.5, .5, -.5, -.5), r, r)

    # ----------------------------------------------------------- drag & fade
    def mousePressEvent(self, e) -> None:
        if self._draggable and e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e) -> None:
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e) -> None:
        if self._drag is not None:
            self._drag = None
            self.moveFinished.emit()

    def _fade(self, target: float, show: bool) -> None:
        if self._fade_anim is not None:
            self._fade_anim.stop()
        if show and not self.isVisible():
            self.setWindowOpacity(0.0)
            self.show()
        anim = QVariantAnimation(self)
        anim.setDuration(190)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.setStartValue(self.windowOpacity())
        anim.setEndValue(target)
        anim.valueChanged.connect(lambda v: self.setWindowOpacity(float(v)))
        if target <= 0.0:
            anim.finished.connect(self._finish_hide)
        self._fade_anim = anim
        anim.start()

    def _finish_hide(self) -> None:
        self.hide()
        self.setWindowOpacity(1.0)

    def present(self) -> None:
        self._fade(1.0, show=True)
        self.raise_()

    def dismiss(self) -> None:
        if self.isVisible():
            self._fade(0.0, show=False)


# =============================================================== mini player
class CoverView(QWidget):
    def __init__(self, theme, size=112, radius=16, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._size = size
        self._radius = radius
        self._cur = None
        self._old = None
        self._t = 1.0
        self._a = QVariantAnimation(self)
        self._a.setDuration(280)
        self._a.setStartValue(0.0)
        self._a.setEndValue(1.0)
        self._a.valueChanged.connect(self._tick)
        self.setFixedSize(size, size)
        self.set_image(None)
        theme.changed.connect(self.update)

    def _tick(self, v) -> None:
        self._t = float(v)
        self.update()

    def _fit(self, img) -> QPixmap:
        dpr = self.devicePixelRatioF()
        px = int(self._size * dpr)
        if img is None or img.isNull():
            return default_cover_pixmap(px, dpr)
        pm = QPixmap.fromImage(img.scaled(px, px, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        pm = pm.copy((pm.width() - px) // 2, (pm.height() - px) // 2, px, px)
        pm.setDevicePixelRatio(dpr)
        return pm

    def set_image(self, img) -> None:
        self._old = self._cur
        self._cur = self._fit(img)
        if self._old is None:
            self._t = 1.0
            self.update()
        else:
            self._a.stop()
            self._t = 0.0
            self._a.start()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), self._radius, self._radius)
        p.setClipPath(path)
        if self._old is not None and self._t < 1.0:
            p.drawPixmap(0, 0, self._old)
        p.setOpacity(self._t)
        p.drawPixmap(0, 0, self._cur)
        p.setOpacity(1.0)
        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 38) if self._theme.dark else QColor(0, 0, 0, 30), 1))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), self._radius, self._radius)


class QueuePopup(GlassWindow):
    def __init__(self, theme, settings, player):
        super().__init__(theme, settings, Qt.Popup, draggable=False)
        m = self.MARGIN
        self.player = player
        self.setFixedSize(360 + 2 * m, 316 + 2 * m)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(m + 14, m + 16, m + 14, m + 12)
        lay.setSpacing(8)
        lay.addWidget(TextLabel(theme, T("queue"), 15, QFont.Weight.DemiBold))
        self.list = QListWidget()
        self.list.setFrameShape(QListWidget.NoFrame)
        self.list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.itemClicked.connect(self._pick)
        lay.addWidget(self.list, 1)
        self.empty = TextLabel(theme, T("empty"), 13, role="text2", elide=False, align=Qt.AlignCenter)
        lay.addWidget(self.empty)
        theme.changed.connect(self._style)
        self._style()
        self._fill()

    def _style(self) -> None:
        th = self._theme
        self.list.setStyleSheet(
            "QListWidget{background:transparent;border:none;outline:0;}"
            f"QListWidget::item{{padding:9px 10px;border-radius:10px;color:{rgba(th.c('text'))};}}"
            f"QListWidget::item:hover{{background:{rgba(th.c('hover'))};}}"
            f"QListWidget::item:selected{{background:{rgba(Theme.ACCENT)};color:white;}}"
            "QScrollBar:vertical{width:8px;background:transparent;margin:2px;}"
            f"QScrollBar::handle:vertical{{background:{rgba(th.c('track'))};border-radius:3px;min-height:24px;}}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
            "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}")
        self.list.setFont(make_font(13))

    def _fill(self) -> None:
        self.list.clear()
        for t in self.player.tracks:
            text = t.title + (f"  —  {t.artist}" if t.artist else "")
            self.list.addItem(QListWidgetItem(text))
        if 0 <= self.player.index < self.list.count():
            self.list.setCurrentRow(self.player.index)
            self.list.scrollToItem(self.list.currentItem(), QListWidget.PositionAtCenter)
        self.empty.setVisible(self.list.count() == 0)
        self.list.setVisible(self.list.count() > 0)

    def _pick(self, item) -> None:
        self.player.play_index(self.list.row(item))
        self.close()

    def popup_near(self, anchor: QWidget) -> None:
        self._fill()
        m = self.MARGIN
        geo = anchor.frameGeometry()
        scr = anchor.screen().availableGeometry()
        x = geo.right() - self.width() + m - 8
        y = geo.top() + m - self.height() + m - 6
        if y < scr.top():
            y = geo.bottom() - m - m + 6
        x = max(scr.left() - m, min(scr.right() - self.width() + m, x))
        self.move(x, y)
        self.show()


class EqBars(QWidget):
    """Tiny animated equalizer shown in the collapsed pill while music plays."""

    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._playing = False
        self._ph = 0.0
        self.color_override = None
        self.setFixedSize(18, 16)
        self._timer = QTimer(self)
        self._timer.setInterval(70)
        self._timer.timeout.connect(self._tick)
        theme.changed.connect(self.update)

    def set_playing(self, on: bool) -> None:
        self._playing = on
        if on and self.isVisible():
            self._timer.start()
        elif not on:
            self._timer.stop()
        self.update()

    def showEvent(self, e):
        if self._playing:
            self._timer.start()

    def hideEvent(self, e):
        self._timer.stop()

    def _tick(self) -> None:
        self._ph += 0.55
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(self.color_override or self._theme.c("text", 0.85))
        for i in range(3):
            h = 4 + (10 * (0.5 + 0.5 * math.sin(self._ph + i * 1.9)) if self._playing else 0)
            p.drawRoundedRect(QRectF(1 + i * 6, 16 - h, 3.4, h), 1.7, 1.7)


ACCENTS = {"blue": (10, 132, 255), "pink": (255, 55, 95), "green": (48, 209, 88),
           "orange": (255, 159, 10), "purple": (191, 90, 242), "white": (245, 245, 247)}


class MiniPlayer(GlassWindow):
    """Dynamic-island style player docked at the top centre of the screen.
    Collapsed: a small pill. Hover: expands into the full player. Fully themeable."""

    CH = 50
    FW, FH = 428, 172
    TOP_GAP = 8

    def __init__(self, theme, settings, now, player):
        super().__init__(theme, settings, Qt.Tool | Qt.WindowStaysOnTopHint, draggable=False)
        m = self.MARGIN
        self.now = now
        self.player = player
        self._queue = None
        self._premute = 0.6
        self._t = 0.0
        self._cw = 300
        self._iw, self._ih = float(self._cw), float(self.CH)
        self._expanded = False
        self._modal = False
        self._pin = False
        self._peek_until = 0.0
        self._last_sig = None
        self._enter_at = None
        self._leave_at = None
        self._cover_color = None
        self._accent = QColor(10, 132, 255)
        self._screen = QGuiApplication.primaryScreen()
        self._screen_geo = self._screen.geometry()
        self.radius = self.CH / 2

        # ---- collapsed content
        self.compact = QWidget(self)
        self.c_cover = CoverView(theme, 34, 10, self.compact)
        self.c_title = TextLabel(theme, "", 13, QFont.Weight.DemiBold, parent=self.compact)
        self.c_artist = TextLabel(theme, "", 11, role="text2", parent=self.compact)
        self.eq = EqBars(theme, self.compact)

        # ---- expanded content
        self.full = QWidget(self)
        self.full.resize(self.FW, self.FH)
        root = QHBoxLayout(self.full)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)
        self.cover = CoverView(theme, 112, 16)
        root.addWidget(self.cover, 0, Qt.AlignVCenter)
        col = QVBoxLayout()
        col.setSpacing(0)
        root.addLayout(col, 1)

        top = QHBoxLayout()
        top.setSpacing(0)
        self.title = TextLabel(theme, "", 16, QFont.Weight.DemiBold)
        self.btn_queue = IconButton(theme, "list", 26, 15)
        self.btn_add = IconButton(theme, "plus", 26, 15)
        self.btn_close = IconButton(theme, "close", 26, 12)
        top.addWidget(self.title, 1)
        top.addWidget(self.btn_queue)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_close)
        col.addLayout(top)
        self.artist = TextLabel(theme, "", 13, role="text2")
        col.addWidget(self.artist)
        col.addSpacing(6)
        self.progress = GlassSlider(theme, 0, 1000, 0)
        col.addWidget(self.progress)
        times = QHBoxLayout()
        times.setContentsMargins(8, 0, 8, 0)
        self.t_cur = TextLabel(theme, "0:00", 11, role="text2", elide=False)
        self.t_len = TextLabel(theme, "-0:00", 11, role="text2", elide=False, align=Qt.AlignRight)
        times.addWidget(self.t_cur)
        times.addStretch(1)
        times.addWidget(self.t_len)
        col.addLayout(times)
        col.addSpacing(2)

        ctl = QHBoxLayout()
        ctl.setSpacing(4)
        self.btn_prev = IconButton(theme, "prev", 38, 20)
        self.btn_play = IconButton(theme, "play", 46, 22)
        self.btn_next = IconButton(theme, "next", 38, 20)
        self.btn_vol = IconButton(theme, "volume", 28, 16)
        self.vol = GlassSlider(theme, 0, 100, int(player.volume * 100))
        self.vol.setFixedWidth(68)
        self.src = TextLabel(theme, "", 12, QFont.Weight.Medium, "text2", align=Qt.AlignRight)
        self.src.setFixedWidth(100)
        ctl.addStretch(1)
        ctl.addWidget(self.btn_prev)
        ctl.addWidget(self.btn_play)
        ctl.addWidget(self.btn_next)
        ctl.addStretch(1)
        ctl.addWidget(self.btn_vol)
        ctl.addWidget(self.vol)
        ctl.addWidget(self.src)
        col.addLayout(ctl)

        self.btn_play.clicked.connect(self._toggle_play)
        self.btn_prev.clicked.connect(now.prev)
        self.btn_next.clicked.connect(now.next)
        self.btn_add.clicked.connect(self.add_files_dialog)
        self.btn_queue.clicked.connect(self._show_queue)
        self.btn_close.clicked.connect(lambda: settings.set("player_visible", False))
        self.btn_vol.clicked.connect(self._toggle_mute)
        self.vol.valueChanged.connect(self._on_volume_user)
        self.progress.valueChanged.connect(self._on_seek_preview)
        self.progress.released.connect(self._on_seek_release)

        now.trackChanged.connect(lambda: self._apply_track(peek=True))
        now.stateChanged.connect(self._apply_state)
        now.positionChanged.connect(self._on_position)
        now.modeChanged.connect(lambda _m: self._apply_mode())
        settings.changed.connect(self._on_player_setting)

        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(80)
        self._hover_timer.timeout.connect(self._poll)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(340)
        self._anim.valueChanged.connect(lambda v: self._set_t(float(v)))
        self._acc_anim = QVariantAnimation(self)
        self._acc_anim.setDuration(450)
        self._acc_anim.valueChanged.connect(lambda c: self._apply_accent(QColor(c)))

        self.retranslate()
        self._apply_design(animate=False)

    # ------------------------------------------------------------- appearance
    def look(self) -> dict:
        style = self._settings.get("player_style")
        acc = self._accent
        if style == "aura":
            return {"aura": acc}
        if style == "solid":
            return {"blur": False, "alpha": 0.97, "sheen": False}
        if style == "neon":
            return {"border": QColor(acc.red(), acc.green(), acc.blue(), 215), "border_w": 1.6, "glow": acc}
        return {}

    def _accent_target(self) -> QColor:
        mode = self._settings.get("player_accent")
        if mode == "cover":
            return self._cover_color or QColor(*ACCENTS["blue"])
        return QColor(*ACCENTS[mode])

    def _update_accent(self, animate: bool = True) -> None:
        target = self._accent_target()
        self._acc_anim.stop()
        if animate and self.isVisible() and target != self._accent:
            self._acc_anim.setStartValue(self._accent)
            self._acc_anim.setEndValue(target)
            self._acc_anim.start()
        else:
            self._apply_accent(target)

    def _apply_accent(self, c: QColor) -> None:
        self._accent = c
        self.progress.fill_override = c
        self.vol.fill_override = c
        self.eq.color_override = c
        lum = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
        self.btn_play.set_fill(c, QColor(20, 20, 24) if lum > 170 else QColor(255, 255, 255))
        self.progress.update()
        self.vol.update()
        self.eq.update()
        self.update()

    def _apply_design(self, animate: bool = True) -> None:
        self._layout_compact()
        self._update_accent(animate)
        self._set_t(self._t)
        self.update()

    def _layout_compact(self) -> None:
        mode = self._settings.get("compact_info")
        eq = self._settings.get("show_eq")
        if mode == "cover":
            cw = 54 + (28 if eq else 0)
        elif mode == "title":
            cw = 250
        else:
            cw = 300
        self._cw = cw
        self.compact.resize(cw, self.CH)
        self.c_cover.move(10, (self.CH - 34) // 2)
        th_, ah_ = self.c_title.height(), self.c_artist.height()
        text_w = max(10, cw - 54 - (40 if eq else 14))
        if mode == "full":
            y0 = (self.CH - th_ - ah_) // 2
            self.c_title.setGeometry(54, y0, text_w, th_)
            self.c_artist.setGeometry(54, y0 + th_, text_w, ah_)
            self.c_title.show()
            self.c_artist.show()
        elif mode == "title":
            self.c_title.setGeometry(54, (self.CH - th_) // 2, text_w, th_)
            self.c_title.show()
            self.c_artist.hide()
        else:
            self.c_title.hide()
            self.c_artist.hide()
        self.eq.move(cw - 28, (self.CH - 16) // 2)
        self.eq.setVisible(bool(eq))

    # ---------------------------------------------------------------- state
    def retranslate(self) -> None:
        self.btn_queue.setToolTip(T("queue"))
        self.btn_add.setToolTip(T("add_tip"))
        self.btn_close.setToolTip(T("hide_tip"))
        self.btn_prev.setToolTip(T("prev_tip"))
        self.btn_next.setToolTip(T("next_tip"))
        self.btn_play.setToolTip(T("play_tip"))
        self.btn_vol.setToolTip(T("mute_tip"))
        self._apply_track(peek=False)
        self._apply_state()
        self._apply_mode()

    def _apply_track(self, peek: bool = False) -> None:
        i = self.now.info
        title = i.title or T("nothing")
        artist = i.artist or (T("choose") if not i.title else "—")
        for lbl in (self.c_title, self.title):
            lbl.setText(title)
        for lbl in (self.c_artist, self.artist):
            lbl.setText(artist)
        self.src.setText(i.app)
        self.cover.set_image(i.cover)
        self.c_cover.set_image(i.cover)
        self._cover_color = dominant_color(i.cover)
        self._update_accent()
        self._apply_mode()
        sig = (i.title, i.artist)
        if peek and i.title and sig != self._last_sig and self._settings.get("peek_on_track") \
                and self.isVisible() and self._last_sig is not None:
            self._peek_until = time.monotonic() + 3.5
            self._go(True)
        self._last_sig = sig

    def _apply_state(self) -> None:
        playing = self.now.info.playing
        self.btn_play.set_kind("pause" if playing else "play")
        self.eq.set_playing(playing)

    def _apply_mode(self) -> None:
        local = self.now.info.mode == "local"
        self.btn_queue.setVisible(local)
        self.btn_vol.setVisible(local)
        self.vol.setVisible(local)
        self.src.setVisible(not local)
        self._update_volume_icon()

    def _on_position(self, ms: int, dur: int) -> None:
        if not self.progress.isDragging():
            self.progress.setValue(int(ms * 1000 / dur) if dur else 0)
            self.t_cur.setText(fmt_time(ms))
            self.t_len.setText("-" + fmt_time(max(0, dur - ms)) if dur else "-0:00")

    def _on_seek_preview(self, v: int) -> None:
        dur = self.now.info.dur
        ms = int(v / 1000 * dur)
        self.t_cur.setText(fmt_time(ms))
        self.t_len.setText("-" + fmt_time(max(0, dur - ms)))

    def _on_seek_release(self) -> None:
        dur = self.now.info.dur
        if dur:
            self.now.seek(int(self.progress.value() / 1000 * dur))

    def _toggle_play(self) -> None:
        if self.now.info.mode == "local" and not self.player.tracks:
            self.add_files_dialog()
        else:
            self.now.toggle()

    # --------------------------------------------------------------- volume
    def _update_volume_icon(self) -> None:
        v = self.player.volume
        self.btn_vol.set_kind("volume", 0.0 if v <= 0.001 else (0.4 if v < 0.5 else 1.0))

    def _on_volume_user(self, v: int) -> None:
        self.player.set_volume(v / 100)
        self._update_volume_icon()

    def _toggle_mute(self) -> None:
        if self.player.volume > 0.001:
            self._premute = self.player.volume
            self.player.set_volume(0.0)
        else:
            self.player.set_volume(self._premute or 0.6)
        self.vol.setValue(int(self.player.volume * 100))
        self._update_volume_icon()

    def _on_player_setting(self, key: str) -> None:
        if key == "volume":
            self.vol.setValue(int(self.player.volume * 100))
            self._update_volume_icon()
        elif key in ("player_style", "player_accent", "player_radius", "compact_info", "show_eq", "ui_opacity"):
            self._apply_design()

    def wheelEvent(self, e) -> None:
        if self.now.info.mode != "local":
            return
        step = 5 if e.angleDelta().y() > 0 else -5
        self.player.set_volume(max(0.0, min(1.0, self.player.volume + step / 100)))
        self.vol.setValue(int(self.player.volume * 100))
        self._update_volume_icon()

    # ------------------------------------------------------------- file picking
    def add_files_dialog(self) -> None:
        import os
        start = self._settings.get("last_dir") or QStandardPaths.writableLocation(QStandardPaths.MusicLocation)
        self._modal = True
        try:
            paths, _ = QFileDialog.getOpenFileNames(self, T("pick_files"), start, FILE_FILTER)
        finally:
            self._modal = False
        if paths:
            self._settings.set("last_dir", os.path.dirname(paths[0]))
            self.player.add_files(paths, play=True)

    def _show_queue(self) -> None:
        if self._queue is None:
            self._queue = QueuePopup(self._theme, self._settings, self.player)
        self._queue.popup_near(self)

    # --------------------------------------------------- docking & animation
    def anchor(self) -> None:
        self._screen = QGuiApplication.primaryScreen()
        self._screen_geo = self._screen.geometry()
        self._set_t(self._t)

    restore_position = anchor

    def toggle_pin(self) -> None:
        """Hotkey: keep the island expanded (or release it)."""
        self._pin = not self._pin
        self._go(True if self._pin else False)

    def _opacity(self, widget, value: float) -> None:
        value = max(0.0, min(1.0, value))
        if value <= 0.002:
            widget.hide()
            return
        widget.show()
        if value >= 0.998:
            if widget.graphicsEffect() is not None:
                widget.setGraphicsEffect(None)
            return
        eff = widget.graphicsEffect()
        if eff is None:
            eff = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(eff)
        eff.setOpacity(value)

    def _set_t(self, t: float) -> None:
        self._t = t
        m = self.MARGIN
        iw = self._cw + (self.FW - self._cw) * t
        ih = self.CH + (self.FH - self.CH) * t
        self._iw, self._ih = iw, ih
        rs = float(self._settings.get("player_radius"))
        rc = min(self.CH / 2, rs + 3)
        self.radius = rc + (rs - rc) * t
        geo = self._screen.geometry()
        w, h = int(round(iw)) + 2 * m, int(round(ih)) + 2 * m
        x = int(round(geo.x() + geo.width() / 2 - w / 2))
        y = geo.top() + self.TOP_GAP - m
        self.setGeometry(x, y, w, h)
        self.compact.setGeometry(m + int((iw - self._cw) / 2), m, self._cw, self.CH)
        self.full.setGeometry(m + int((iw - self.FW) / 2), m, self.FW, self.FH)
        self._opacity(self.compact, 1.0 - t * 1.8)
        self._opacity(self.full, (t - 0.35) / 0.65)
        self.update()

    def _go(self, expanded: bool) -> None:
        if expanded == self._expanded:
            return
        self._expanded = expanded
        self._anim.stop()
        self._anim.setEasingCurve(QEasingCurve.OutCubic if expanded else QEasingCurve.InOutCubic)
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(1.0 if expanded else 0.0)
        self._anim.start()
        if not expanded:
            self.capture_background()

    def _pinned(self) -> bool:
        if self._pin or self._modal or self.progress.isDragging() or self.vol.isDragging():
            return True
        return self._queue is not None and self._queue.isVisible()

    def _poll(self) -> None:
        if not self.isVisible():
            return
        screen = QGuiApplication.primaryScreen()
        if screen is not self._screen or screen.geometry() != self._screen_geo:
            self.anchor()
        now = time.monotonic()
        m = self.MARGIN
        origin = self.mapToGlobal(QPoint(m, m))
        rect = QRect(origin, QSize(int(self._iw), int(self._ih))).adjusted(-10, -80, 10, 8)
        inside = rect.contains(QCursor.pos())
        if inside:
            self._leave_at = None
            if not self._expanded:
                if self._enter_at is None:
                    self._enter_at = now
                elif now - self._enter_at >= 0.12:
                    self._go(True)
        else:
            self._enter_at = None
            if self._expanded and not self._pinned() and now > self._peek_until:
                if self._leave_at is None:
                    self._leave_at = now
                elif now - self._leave_at > 0.5:
                    self._leave_at = None
                    self._go(False)
            else:
                self._leave_at = None

    def mousePressEvent(self, e) -> None:
        if not self._expanded:
            self._go(True)
        super().mousePressEvent(e)

    def showEvent(self, e) -> None:
        self.anchor()
        super().showEvent(e)
        self._hover_timer.start()

    def hideEvent(self, e) -> None:
        self._hover_timer.stop()
        super().hideEvent(e)


# =============================================================== settings window
class SettingsWindow(GlassWindow):
    quitRequested = Signal()
    INNER_W = 820
    INNER_H = 690
    SIDE_W = 210

    def __init__(self, theme, settings, player, tray_available=True, system_ok=False, duck_ok=False, sleep=None):
        super().__init__(theme, settings, Qt.Window)
        m = self.MARGIN
        self.player = player
        self._sleep = sleep
        self._system_ok = system_ok
        self._duck_ok = duck_ok
        self._tray_available = tray_available
        self.force_close = False
        self.setFixedSize(self.INNER_W + 2 * m, self.INNER_H + 2 * m)
        self.setWindowTitle("SnowGlass")
        self.setWindowIcon(make_app_icon())

        self.traffic = TrafficLights(theme, self)
        self.traffic.move(m + 20, m + 20)
        self.traffic.close_clicked.connect(self._request_close)
        self.traffic.minimize_clicked.connect(self.showMinimized)

        root = QHBoxLayout(self)
        root.setContentsMargins(m, m, m, m)
        root.setSpacing(0)

        side = QWidget()
        side.setFixedWidth(self.SIDE_W)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 62, 14, 18)
        sl.setSpacing(4)
        self.navs = [NavButton(theme, "sun", T("appearance")),
                     NavButton(theme, "note", T("player")),
                     NavButton(theme, "spark", T("design")),
                     NavButton(theme, "gear", T("general"))]
        for i, b in enumerate(self.navs):
            b.clicked.connect(lambda _c=False, idx=i: self._select(idx))
            sl.addWidget(b)
        sl.addStretch(1)
        sl.addWidget(TextLabel(theme, "SnowGlass 1.0", 11, role="text2"))
        root.addWidget(side)

        self.stack = QStackedWidget()
        wrap = QVBoxLayout()
        wrap.setContentsMargins(30, 30, 30, 22)
        wrap.addWidget(self.stack)
        root.addLayout(wrap, 1)

        self.stack.addWidget(self._page_appearance())
        self.stack.addWidget(self._page_player())
        self.stack.addWidget(self._page_design())
        self.stack.addWidget(self._page_general())
        self._select(0)
        self._sync()
        settings.changed.connect(lambda _k: self._sync())
        player.playlistChanged.connect(self._sync)

    # ------------------------------------------------------------ plumbing
    def paint_overlay(self, p: QPainter, inner: QRectF) -> None:
        side = QRectF(inner.left(), inner.top(), self.SIDE_W, inner.height())
        p.fillRect(side, self._theme.c("side"))
        p.setPen(QPen(self._theme.c("hair"), 1))
        x = side.right() + 0.5
        p.drawLine(QPointF(x, inner.top()), QPointF(x, inner.bottom()))

    def _select(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        for i, b in enumerate(self.navs):
            b.setChecked(i == idx)

    def _page(self, title: str):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(TextLabel(self._theme, title, 28, QFont.Weight.Bold))
        lay.addSpacing(8)
        return page, lay

    def _caption(self, lay, text: str) -> None:
        lbl = TextLabel(self._theme, text, 11, QFont.Weight.DemiBold, "text2")
        lay.addSpacing(6)
        lay.addWidget(lbl)

    def _request_close(self) -> None:
        if self._settings.get("minimize_to_tray") and self._tray_available:
            self.dismiss()
        else:
            self.quitRequested.emit()

    def closeEvent(self, e) -> None:
        if self.force_close:
            e.accept()
        else:
            e.ignore()
            self._request_close()

    def present_centered(self) -> None:
        scr = QGuiApplication.primaryScreen().availableGeometry()
        if not self.isVisible():
            self.move(scr.center().x() - self.width() // 2, scr.center().y() - self.height() // 2)
        if self.isMinimized():
            self.showNormal()
        self.present()
        self.activateWindow()

    # --------------------------------------------------------------- pages
    def _page_appearance(self) -> QWidget:
        th, s = self._theme, self._settings
        page, lay = self._page(T("appearance"))

        self._caption(lay, T("effect_cap"))
        card = Card(th)
        self.t_snow = Toggle(th)
        self.t_snow.toggled.connect(lambda v: s.set("snow_enabled", v))
        card.add_row(SettingRow(th, T("snow_effect"), T("snow_effect_sub"), self.t_snow))
        self.seg_fx = Segmented(th, [T("fx_snow"), T("fx_rain"), T("fx_sakura"), T("fx_leaves"), T("fx_fireflies")],
                                pad=14)
        self.seg_fx.changed.connect(lambda i: s.set("effect", ("snow", "rain", "sakura", "leaves", "fireflies")[i]))
        card.add_row(SettingRow(th, T("effect_kind"), None, self.seg_fx))
        self.seg_int = Segmented(th, [T("few"), T("medium"), T("many")])
        self.seg_int.changed.connect(lambda i: s.set("snow_intensity", i))
        card.add_row(SettingRow(th, T("intensity"), None, self.seg_int))
        self.sc_speed = SliderControl(th, 30, 300, 100, lambda v: f"{v / 100:.1f}×")
        self.sc_speed.slider.valueChanged.connect(lambda v: s.set("snow_speed", v / 100))
        card.add_row(SettingRow(th, T("speed"), None, self.sc_speed))
        self.sc_size = SliderControl(th, 50, 250, 100, lambda v: f"{v / 100:.1f}×")
        self.sc_size.slider.valueChanged.connect(lambda v: s.set("snow_size", v / 100))
        card.add_row(SettingRow(th, T("size"), None, self.sc_size))
        self.t_mouse = Toggle(th)
        self.t_mouse.toggled.connect(lambda v: s.set("effect_mouse", v))
        card.add_row(SettingRow(th, T("mouse"), T("mouse_sub"), self.t_mouse))
        lay.addWidget(card)

        self._caption(lay, T("interface"))
        card2 = Card(th)
        self.seg_theme = Segmented(th, [T("auto"), T("dark"), T("light")])
        self.seg_theme.changed.connect(lambda i: s.set("theme", ("auto", "dark", "light")[i]))
        card2.add_row(SettingRow(th, T("theme"), None, self.seg_theme))
        self.sc_opacity = SliderControl(th, 30, 100, 70, lambda v: f"{v}%")
        self.sc_opacity.slider.valueChanged.connect(lambda v: s.set("ui_opacity", v / 100))
        card2.add_row(SettingRow(th, T("opacity"), T("opacity_sub"), self.sc_opacity))
        lay.addWidget(card2)
        lay.addStretch(1)
        return page

    def _page_player(self) -> QWidget:
        th, s = self._theme, self._settings
        page, lay = self._page(T("player"))

        self._caption(lay, T("mini_player"))
        card = Card(th)
        self.t_player = Toggle(th)
        self.t_player.toggled.connect(lambda v: s.set("player_visible", v))
        card.add_row(SettingRow(th, T("show_player"), T("show_player_sub"), self.t_player))
        self.sc_vol = SliderControl(th, 0, 100, 60, lambda v: f"{v}%")
        self.sc_vol.slider.valueChanged.connect(lambda v: self.player.set_volume(v / 100))
        card.add_row(SettingRow(th, T("volume"), None, self.sc_vol))
        lay.addWidget(card)

        self._caption(lay, T("smart"))
        card2 = Card(th)
        status = TextLabel(th, T("connected") if self._system_ok else T("unavailable"), 13,
                           QFont.Weight.Medium, "text2", elide=False, align=Qt.AlignRight)
        card2.add_row(SettingRow(th, T("sys_media"), T("sys_media_sub"), status))
        self.t_duck = Toggle(th)
        self.t_duck.toggled.connect(lambda v: s.set("duck_enabled", v))
        card2.add_row(SettingRow(th, T("duck"), T("duck_sub") if self._duck_ok else T("duck_unavail"), self.t_duck))
        self.sc_duck = SliderControl(th, 5, 80, 25, lambda v: f"{v}%")
        self.sc_duck.slider.valueChanged.connect(lambda v: s.set("duck_level", v / 100))
        card2.add_row(SettingRow(th, T("duck_level"), None, self.sc_duck))
        self.seg_sleep = Segmented(th, [T("sleep_off"), T("sleep_min").format(15), T("sleep_min").format(30),
                                        T("sleep_min").format(60)], pad=14)
        self.seg_sleep.changed.connect(lambda i: self._sleep and self._sleep.start((0, 15, 30, 60)[i]))
        self.row_sleep = SettingRow(th, T("sleep"), T("sleep_sub"), self.seg_sleep)
        card2.add_row(self.row_sleep)
        if self._sleep is not None:
            self._sleep.changed.connect(self._on_sleep)
        lay.addWidget(card2)

        self._caption(lay, T("library"))
        card3 = Card(th)
        box = QWidget()
        hl = QHBoxLayout(box)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(8)
        b1 = PillButton(th, T("files_btn"))
        b1.clicked.connect(self._add_files)
        b2 = PillButton(th, T("folder_btn"))
        b2.clicked.connect(self._add_folder)
        b3 = PillButton(th, T("clear"), danger=True)
        b3.clicked.connect(self.player.clear)
        for b in (b1, b2, b3):
            hl.addWidget(b)
        self.row_lib = SettingRow(th, T("library_row"), None, box)
        card3.add_row(self.row_lib)
        lay.addWidget(card3)
        lay.addStretch(1)
        return page

    def _page_design(self) -> QWidget:
        th, s = self._theme, self._settings
        page, lay = self._page(T("design"))

        self._caption(lay, T("look"))
        card = Card(th)
        self.seg_style = Segmented(th, [T("st_glass"), T("st_aura"), T("st_solid"), T("st_neon")])
        self.seg_style.changed.connect(lambda i: s.set("player_style", ("glass", "aura", "solid", "neon")[i]))
        card.add_row(SettingRow(th, T("pstyle"), None, self.seg_style))
        self.swatches = Swatches(th)
        self.swatches.changed.connect(lambda k: s.set("player_accent", k))
        card.add_row(SettingRow(th, T("paccent"), T("paccent_sub"), self.swatches))
        self.sc_radius = SliderControl(th, 8, 28, 22, lambda v: f"{v}px")
        self.sc_radius.slider.valueChanged.connect(lambda v: s.set("player_radius", v))
        card.add_row(SettingRow(th, T("pradius"), None, self.sc_radius))
        lay.addWidget(card)

        self._caption(lay, T("pill"))
        card2 = Card(th)
        self.seg_info = Segmented(th, [T("info_full"), T("info_title"), T("info_cover")])
        self.seg_info.changed.connect(lambda i: s.set("compact_info", ("full", "title", "cover")[i]))
        card2.add_row(SettingRow(th, T("pill_info"), None, self.seg_info))
        self.t_eq = Toggle(th)
        self.t_eq.toggled.connect(lambda v: s.set("show_eq", v))
        card2.add_row(SettingRow(th, T("show_eq"), None, self.t_eq))
        self.t_peek = Toggle(th)
        self.t_peek.toggled.connect(lambda v: s.set("peek_on_track", v))
        card2.add_row(SettingRow(th, T("peek"), T("peek_sub"), self.t_peek))
        lay.addWidget(card2)
        lay.addStretch(1)
        return page

    def _page_general(self) -> QWidget:
        th, s = self._theme, self._settings
        page, lay = self._page(T("general"))

        self._caption(lay, T("startup"))
        card = Card(th)
        self.t_auto = Toggle(th)
        self.t_auto.toggled.connect(lambda v: s.set("autostart", v))
        card.add_row(SettingRow(th, T("autostart"), None, self.t_auto))
        self.t_tray = Toggle(th)
        self.t_tray.toggled.connect(lambda v: s.set("minimize_to_tray", v))
        card.add_row(SettingRow(th, T("tray"), T("tray_sub"), self.t_tray))
        self.seg_lang = Segmented(th, ["Русский", "English"])
        self.seg_lang.changed.connect(lambda i: s.set("language", ("ru", "en")[i]))
        card.add_row(SettingRow(th, T("language"), None, self.seg_lang))
        lay.addWidget(card)

        self._caption(lay, T("behavior"))
        card_b = Card(th)
        self.t_mac = Toggle(th)
        self.t_mac.toggled.connect(lambda v: s.set("mac_mode", v))
        card_b.add_row(SettingRow(th, T("mac"), T("mac_sub"), self.t_mac))
        self.t_fs = Toggle(th)
        self.t_fs.toggled.connect(lambda v: s.set("autohide_fullscreen", v))
        card_b.add_row(SettingRow(th, T("autohide"), T("autohide_sub"), self.t_fs))
        self.t_hk = Toggle(th)
        self.t_hk.toggled.connect(lambda v: s.set("hotkeys_enabled", v))
        card_b.add_row(SettingRow(th, T("hotkeys"), T("hotkeys_sub"), self.t_hk))
        lay.addWidget(card_b)

        self._caption(lay, T("app"))
        card2 = Card(th)
        q = PillButton(th, T("quit_btn"), danger=True)
        q.clicked.connect(self.quitRequested.emit)
        card2.add_row(SettingRow(th, T("quit"), T("autosave"), q))
        lay.addWidget(card2)
        lay.addStretch(1)
        return page

    # ------------------------------------------------------------ callbacks
    def _add_files(self) -> None:
        import os
        start = self._settings.get("last_dir") or QStandardPaths.writableLocation(QStandardPaths.MusicLocation)
        paths, _ = QFileDialog.getOpenFileNames(self, T("pick_files"), start, FILE_FILTER)
        if paths:
            self._settings.set("last_dir", os.path.dirname(paths[0]))
            self.player.add_files(paths, play=not self.player.is_playing)

    def _add_folder(self) -> None:
        start = self._settings.get("last_dir") or QStandardPaths.writableLocation(QStandardPaths.MusicLocation)
        folder = QFileDialog.getExistingDirectory(self, T("pick_folder"), start)
        if folder:
            self._settings.set("last_dir", folder)
            self.player.add_folder(folder, play=not self.player.is_playing)

    def _on_sleep(self, remaining: int) -> None:
        idx = {0: 0, 15: 1, 30: 2, 60: 3}.get(self._sleep.minutes, 0) if remaining else 0
        self.seg_sleep.set_index(idx)
        if remaining:
            self.row_sleep.sub.setText(T("sleep_left").format(fmt_time(remaining * 1000)))
        else:
            self.row_sleep.sub.setText(T("sleep_sub"))

    def _sync(self) -> None:
        s = self._settings
        self.t_snow.set_checked_silent(s.get("snow_enabled"))
        self.seg_int.set_index(s.get("snow_intensity"))
        self.sc_speed.set_value(int(round(s.get("snow_speed") * 100)))
        self.sc_size.set_value(int(round(s.get("snow_size") * 100)))
        self.seg_theme.set_index(("auto", "dark", "light").index(s.get("theme")))
        self.sc_opacity.set_value(int(round(s.get("ui_opacity") * 100)))
        self.t_player.set_checked_silent(s.get("player_visible"))
        self.sc_vol.set_value(int(round(s.get("volume") * 100)))
        self.row_lib.title.setText(f"{T('library_row')} · {len(self.player.tracks)}")
        self.t_duck.set_checked_silent(s.get("duck_enabled"))
        self.sc_duck.set_value(int(round(s.get("duck_level") * 100)))
        self.t_auto.set_checked_silent(s.get("autostart"))
        self.t_tray.set_checked_silent(s.get("minimize_to_tray"))
        self.seg_lang.set_index(("ru", "en").index(s.get("language")))
        self.seg_fx.set_index(("snow", "rain", "sakura", "leaves", "fireflies").index(s.get("effect")))
        self.t_mouse.set_checked_silent(s.get("effect_mouse"))
        self.seg_style.set_index(("glass", "aura", "solid", "neon").index(s.get("player_style")))
        self.swatches.set_key(s.get("player_accent"))
        self.sc_radius.set_value(int(s.get("player_radius")))
        self.seg_info.set_index(("full", "title", "cover").index(s.get("compact_info")))
        self.t_eq.set_checked_silent(s.get("show_eq"))
        self.t_peek.set_checked_silent(s.get("peek_on_track"))
        self.t_fs.set_checked_silent(s.get("autohide_fullscreen"))
        self.t_mac.set_checked_silent(s.get("mac_mode"))
        self.t_hk.set_checked_silent(s.get("hotkeys_enabled"))

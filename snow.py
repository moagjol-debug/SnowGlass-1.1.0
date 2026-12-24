"""Click-through particle overlay (snow, rain, sakura, leaves, fireflies) that covers every monitor."""
from __future__ import annotations

import bisect
import math
import random
import time

from PySide6.QtCore import QEasingCurve, QObject, QPointF, QTimer, QVariantAnimation, Qt
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

import winutils

EFFECTS = ("snow", "rain", "sakura", "leaves", "fireflies")
FLAKES_FULL_HD = (70, 170, 340)   # few / medium / many on a 1920x1080 screen
COUNT_MUL = {"snow": 1.0, "rain": 1.7, "sakura": 0.45, "leaves": 0.4, "fireflies": 0.3}
DIAMETERS = (2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 17, 20, 24, 28, 34, 40, 48, 60, 72)
PETALS = ((255, 183, 197), (255, 160, 188), (255, 208, 218))
LEAVES = ((224, 110, 30), (196, 62, 40), (232, 172, 40))
MOUSE_RADIUS = 120.0


class SpriteCache:
    """Pre-rendered sprites per effect, so painting is just a pixmap blit."""

    def __init__(self, dpr: float, effect: str):
        self.dpr = dpr
        self.effect = effect
        self.variants = 3 if effect in ("sakura", "leaves") else 1
        self.table = []
        for v in range(self.variants):
            row = []
            for d in DIAMETERS:
                row.append(self._make(d, v))
            self.table.append(row)

    def _canvas(self, logical: float):
        px = max(2, int(math.ceil(logical * self.dpr)))
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        pm.setDevicePixelRatio(self.dpr)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        return pm, p

    def _make(self, d: int, variant: int):
        e = self.effect
        if e == "rain":
            return (None, d)
        if e in ("snow", "fireflies"):
            logical = d + 2
            pm, p = self._canvas(logical)
            g = QRadialGradient(QPointF(logical / 2, logical / 2), logical / 2)
            if e == "snow":
                g.setColorAt(0.0, QColor(255, 255, 255, 255))
                g.setColorAt(0.45, QColor(244, 250, 255, 225))
                g.setColorAt(1.0, QColor(225, 238, 255, 0))
            else:
                g.setColorAt(0.0, QColor(255, 252, 180, 255))
                g.setColorAt(0.25, QColor(225, 255, 130, 190))
                g.setColorAt(1.0, QColor(170, 255, 90, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(QPointF(logical / 2, logical / 2), logical / 2, logical / 2)
            p.end()
            return (pm, logical)
        # petals / leaves: drawn pointing up inside a square canvas, rotated at paint time
        logical = d * 1.35 + 2
        pm, p = self._canvas(logical)
        p.translate(logical / 2, logical / 2)
        r = d / 2
        path = QPainterPath()
        if e == "sakura":
            col = QColor(*PETALS[variant])
            path.moveTo(0, -r)
            path.cubicTo(r * 0.95, -r * 0.55, r * 0.75, r * 0.5, 0, r)
            path.cubicTo(-r * 0.75, r * 0.5, -r * 0.95, -r * 0.55, 0, -r)
            g = QRadialGradient(QPointF(0, r * 0.2), r)
            g.setColorAt(0, col.lighter(125))
            g.setColorAt(1, col)
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawPath(path)
            p.setPen(QPen(QColor(255, 255, 255, 90), max(0.6, d * 0.04)))
            p.drawLine(QPointF(0, -r * 0.15), QPointF(0, r * 0.7))
        else:
            col = QColor(*LEAVES[variant])
            path.moveTo(0, -r)
            path.quadTo(r * 0.95, -r * 0.1, 0, r)
            path.quadTo(-r * 0.95, -r * 0.1, 0, -r)
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawPath(path)
            p.setPen(QPen(col.darker(150), max(0.7, d * 0.06)))
            p.drawLine(QPointF(0, -r * 0.9), QPointF(0, r * 1.15))
        p.end()
        return (pm, logical)

    def get(self, diameter: float, variant: int = 0):
        i = min(bisect.bisect_left(DIAMETERS, diameter), len(DIAMETERS) - 1)
        return self.table[variant % self.variants][i]


class Flake:
    __slots__ = ("x", "y", "d", "size", "vy", "vx", "phase", "freq", "amp", "alpha", "fade",
                 "rot", "spin", "var", "ux", "uy")


class SnowOverlay(QWidget):
    """Frameless, fully transparent, always-on-top window that ignores the mouse."""

    def __init__(self, screen, settings):
        flags = (Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                 | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
                 | Qt.NoDropShadowWindowHint)
        super().__init__(None, flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.NoFocus)
        self._settings = settings
        self._screen = screen
        self.setScreen(screen)
        # 1 px shorter than the monitor so Windows never treats it as a fullscreen app
        self.setGeometry(screen.geometry().adjusted(0, 0, 0, -1))
        self._effect = settings.get("effect")
        self._sprites = SpriteCache(screen.devicePixelRatio(), self._effect)
        self._flakes: list[Flake] = []
        self._t = random.random() * 100
        self._last = time.perf_counter()
        self._alpha = 0.0
        self._speed = settings.get("snow_speed")
        self._size = settings.get("snow_size")
        self._mouse = settings.get("effect_mouse")
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._fade = QVariantAnimation(self)
        self._fade.setEasingCurve(QEasingCurve.InOutQuad)
        self._fade.valueChanged.connect(self._set_alpha)
        self._fade.finished.connect(self._fade_done)
        self._native_done = False

    # ------------------------------------------------------------ lifecycle
    def start(self) -> None:
        self._sync_count(initial=True)
        self._last = time.perf_counter()
        self._timer.setInterval(int(1000 / self._settings.get("snow_fps")))
        if not self.isVisible():
            self.show()
        if not self._native_done:
            winutils.set_click_through(int(self.winId()))
            self._native_done = True
        self._timer.start()
        self._animate(1.0, 700)

    def stop(self) -> None:
        if self.isVisible():
            self._animate(0.0, 500)

    def _animate(self, target: float, ms: int) -> None:
        self._fade.stop()
        self._fade.setDuration(ms)
        self._fade.setStartValue(self._alpha)
        self._fade.setEndValue(target)
        self._fade.start()

    def _set_alpha(self, v) -> None:
        self._alpha = float(v)

    def _fade_done(self) -> None:
        if self._alpha <= 0.001:
            self._timer.stop()
            self.hide()

    # -------------------------------------------------------------- settings
    def apply_setting(self, key: str) -> None:
        if key == "snow_speed":
            self._speed = self._settings.get("snow_speed")
        elif key == "snow_size":
            self._size = self._settings.get("snow_size")
        elif key == "snow_intensity":
            self._sync_count()
        elif key == "snow_fps":
            self._timer.setInterval(int(1000 / self._settings.get("snow_fps")))
        elif key == "effect_mouse":
            self._mouse = self._settings.get("effect_mouse")
        elif key == "effect":
            self._effect = self._settings.get("effect")
            self._sprites = SpriteCache(self._screen.devicePixelRatio(), self._effect)
            self._flakes.clear()
            self._sync_count(initial=False)

    def _target_count(self) -> int:
        base = FLAKES_FULL_HD[self._settings.get("snow_intensity")] * COUNT_MUL[self._effect]
        area = (self.width() * self.height()) / (1920 * 1080)
        return max(18, int(base * area))

    def _sync_count(self, initial: bool = False) -> None:
        target = self._target_count()
        while len(self._flakes) < target:
            self._flakes.append(self._spawn(random_y=True, fade_in=not initial))
        if len(self._flakes) > target:
            del self._flakes[target:]

    def _spawn(self, random_y: bool, fade_in: bool = False) -> Flake:
        e = self._effect
        w, h = self.width(), self.height()
        f = Flake()
        d = random.random() ** 1.8
        f.d = d
        f.phase = random.random() * math.tau
        f.freq = random.uniform(0.4, 1.3)
        f.amp = random.uniform(6, 26)
        f.rot = random.uniform(0, 360)
        f.spin = 0.0
        f.var = random.randint(0, 2)
        f.vx = 0.0
        f.ux = f.uy = 0.0
        f.x = random.random() * w
        f.fade = 0.0 if fade_in else 1.0
        if e == "snow":
            f.size = 2.2 + 8.5 * d
            f.vy = (26 + 78 * d) * random.uniform(0.85, 1.15)
            f.alpha = max(0.15, min(1.0, 0.30 + 0.60 * d + random.uniform(-0.05, 0.1)))
        elif e == "rain":
            f.size = 10 + 18 * d
            f.vy = (650 + 550 * d) * random.uniform(0.9, 1.1)
            f.vx = 110 + 70 * d
            n = math.hypot(f.vx, f.vy)
            f.ux, f.uy = -f.vx / n, -f.vy / n
            f.alpha = 0.18 + 0.32 * d
        elif e == "sakura":
            f.size = 13 + 10 * d
            f.vy = random.uniform(28, 70)
            f.amp = random.uniform(24, 56)
            f.spin = random.uniform(-70, 70)
            f.alpha = random.uniform(0.7, 1.0)
        elif e == "leaves":
            f.size = 18 + 12 * d
            f.vy = random.uniform(45, 105)
            f.amp = random.uniform(30, 75)
            f.spin = random.uniform(-110, 110)
            f.alpha = random.uniform(0.85, 1.0)
        else:  # fireflies
            f.size = 5 + 5 * d
            f.vy = 0.0
            f.amp = random.uniform(14, 40)
            f.alpha = 1.0
            f.y = h * (0.25 + 0.75 * random.random())
            return f
        f.y = random.random() * h if random_y else -f.size * self._size - 4
        return f

    # ------------------------------------------------------------------ loop
    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(now - self._last, 0.1)
        self._last = now
        self._t += dt
        t = self._t
        spd = self._speed
        w, h = self.width(), self.height()
        pad = 60
        e = self._effect
        sin, cos = math.sin, math.cos
        wind = 8.0 * sin(t * 0.2)
        # mouse repulsion (cursor position in overlay coordinates)
        mx = my = None
        if self._mouse and e != "rain":
            c = QCursor.pos()
            lx, ly = c.x() - self.x(), c.y() - self.y()
            if -MOUSE_RADIUS < lx < w + MOUSE_RADIUS and -MOUSE_RADIUS < ly < h + MOUSE_RADIUS:
                mx, my = lx, ly
        R2 = MOUSE_RADIUS * MOUSE_RADIUS
        for f in self._flakes:
            if f.fade < 1.0:
                f.fade = min(1.0, f.fade + dt * 1.5)
            if e == "fireflies":
                f.x += sin(t * f.freq * 0.7 + f.phase) * f.amp * spd * dt
                f.y += cos(t * f.freq * 0.5 + f.phase * 1.7) * f.amp * 0.6 * spd * dt
            elif e == "rain":
                f.y += f.vy * spd * dt
                f.x += f.vx * spd * dt
                if f.y > h + pad:
                    f.y = -f.size - 4
                    f.x = random.random() * (w + 200) - 200
            else:
                f.y += f.vy * spd * dt
                f.x += (sin(t * f.freq + f.phase) * f.amp + wind * (0.4 + f.d)) * dt
                if f.spin:
                    f.rot += f.spin * dt
                if f.y > h + pad:
                    f.y = -f.size * self._size - 4
                    f.x = random.random() * w
            if mx is not None:
                dx, dy = f.x - mx, f.y - my
                d2 = dx * dx + dy * dy
                if d2 < R2:
                    dist = math.sqrt(d2) or 1.0
                    k = (1.0 - dist / MOUSE_RADIUS)
                    push = k * k * 420.0 * dt
                    f.x += dx / dist * push
                    f.y += dy / dist * push * 0.7
            if f.x < -pad:
                f.x += w + 2 * pad
            elif f.x > w + pad:
                f.x -= w + 2 * pad
            if e == "fireflies":
                f.y = min(max(f.y, 10.0), h - 10.0)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        glob = self._alpha
        sz = self._size
        e = self._effect
        sprites = self._sprites
        flakes = self._flakes
        if e == "rain":
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setPen(QPen(QColor(205, 225, 255), 1.3, Qt.SolidLine, Qt.RoundCap))
            for f in flakes:
                p.setOpacity(f.alpha * glob * f.fade)
                ln = f.size * sz
                p.drawLine(QPointF(f.x, f.y), QPointF(f.x + f.ux * ln, f.y + f.uy * ln))
        elif e in ("snow", "fireflies"):
            t = self._t
            for f in flakes:
                scale = sz * (2.4 if e == "fireflies" else 1.0)
                pm, logical = sprites.get(f.size * scale)
                a = f.alpha
                if e == "fireflies":
                    a = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * f.freq * 2.2 + f.phase))
                p.setOpacity(a * glob * f.fade)
                half = logical / 2
                p.drawPixmap(QPointF(f.x - half, f.y - half), pm)
        else:  # sakura / leaves: rotating, fluttering sprites
            t = self._t
            for f in flakes:
                pm, logical = sprites.get(f.size * sz, f.var)
                p.setOpacity(f.alpha * glob * f.fade)
                p.save()
                p.translate(f.x, f.y)
                p.rotate(f.rot)
                p.scale(0.35 + 0.65 * abs(math.cos(t * f.freq * 1.4 + f.phase)), 1.0)
                p.drawPixmap(QPointF(-logical / 2, -logical / 2), pm)
                p.restore()
        p.end()


class SnowManager(QObject):
    """Owns one overlay per monitor and reacts to settings / monitor changes."""

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._overlays: list[SnowOverlay] = []
        self._suspended = False
        settings.changed.connect(self._on_setting)
        app = QGuiApplication.instance()
        app.screenAdded.connect(self._rebuild)
        app.screenRemoved.connect(self._rebuild)

    def set_suspended(self, value: bool) -> None:
        if value != self._suspended:
            self._suspended = value
            self.apply()

    def apply(self) -> None:
        if self._settings.get("snow_enabled") and not self._suspended:
            if not self._overlays:
                self._build()
            for o in self._overlays:
                o.start()
        else:
            for o in self._overlays:
                o.stop()

    def _build(self) -> None:
        for s in QGuiApplication.screens():
            self._overlays.append(SnowOverlay(s, self._settings))

    def _rebuild(self, *_args) -> None:
        for o in self._overlays:
            o._timer.stop()
            o.hide()
            o.deleteLater()
        self._overlays = []
        QTimer.singleShot(300, self.apply)

    def _on_setting(self, key: str) -> None:
        if key == "snow_enabled":
            self.apply()
        elif key.startswith("snow_") or key in ("effect", "effect_mouse"):
            for o in self._overlays:
                o.apply_setting(key)

    def shutdown(self) -> None:
        for o in self._overlays:
            o._timer.stop()
            o.hide()

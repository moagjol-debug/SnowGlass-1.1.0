"""Анимации: плавное появление и «джинн» при сворачивании."""
from PySide6.QtCore import Qt, QPoint, QRect, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import QApplication, QLabel
import macfeel


def animate(widget, prop, start, end, ms=180, curve=QEasingCurve.OutCubic):
    a = QPropertyAnimation(widget, prop, widget)
    a.setDuration(ms)
    a.setStartValue(start)
    a.setEndValue(end)
    a.setEasingCurve(curve)
    a.start(QPropertyAnimation.DeleteWhenStopped)
    return a


def appear(widget, rise=14):
    """Окно проявляется и чуть всплывает."""
    animate(widget, b"windowOpacity", 0.0, 1.0)
    if not widget.isMaximized() and rise:
        end = widget.pos()
        animate(widget, b"pos", end + QPoint(0, rise), end)


def genie(window):
    """Снимок окна «втягивается» в Dock, само окно сворачивается."""
    macfeel.play("pop")
    ghost = QLabel(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
    ghost.setAttribute(Qt.WA_TranslucentBackground)
    ghost.setPixmap(window.grab())
    ghost.setScaledContents(True)
    start = window.geometry()
    ghost.setGeometry(start)
    ghost.show()
    window.showMinimized()
    screen = QApplication.primaryScreen().geometry()
    end = QRect(screen.center().x() - 20, screen.bottom() - 50, 40, 30)
    a = animate(ghost, b"geometry", start, end, 320, QEasingCurve.InCubic)
    animate(ghost, b"windowOpacity", 1.0, 0.2, 320, QEasingCurve.InCubic)
    a.finished.connect(ghost.deleteLater)

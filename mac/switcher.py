"""Alt+Tab в стиле Mac: значки программ по центру экрана."""
from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QCursor
from PySide6.QtWidgets import QWidget, QApplication


class Switcher(QWidget):
    PAD = 18

    def __init__(self, collect, activate):
        """collect() -> [(значок, название, hwnd)], самые свежие первыми."""
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.collect, self.activate = collect, activate
        self.items, self.index, self.cell, self.active = [], 0, 104, False

    def tab(self, back=False):
        if not self.isVisible():
            self.items = self.collect()
            if not self.items:
                return
            self.index = 0
            g = (QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()).geometry()
            self.cell = min(104, (g.width() - 80) // len(self.items))
            w, h = self.cell * len(self.items) + 2 * self.PAD, self.cell + 2 * self.PAD + 24
            self.setGeometry(g.center().x() - w // 2, g.center().y() - h // 2, w, h)
            self.show()
        self.index = (self.index + (-1 if back else 1)) % len(self.items)
        self.update()

    def finish(self, ok=True):
        if not self.isVisible():
            return
        self.hide()
        if ok:
            self.activate(self.items[self.index][2])

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        p.setBrush(QColor(38, 36, 48, 225))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 24, 24)
        for i, (pm, name, _) in enumerate(self.items):
            box = QRectF(self.PAD + i * self.cell, self.PAD, self.cell, self.cell)
            if i == self.index:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 45))
                p.drawRoundedRect(box, 16, 16)
            m = self.cell * 0.1
            p.drawPixmap(box.adjusted(m, m, -m, -m), pm, QRectF(pm.rect()))
            if i == self.index:
                p.setPen(QColor("white"))
                p.setFont(QFont("Segoe UI", 10))
                text = p.fontMetrics().elidedText(name, Qt.ElideRight, 220)
                tw = p.fontMetrics().horizontalAdvance(text) + 8
                x = max(8, min(self.width() - tw - 8, box.center().x() - tw / 2))
                p.drawText(QRectF(x, box.bottom() + 4, tw, 22), Qt.AlignCenter, text)

"""Уведомления Windows (Telegram и др.) в виде анимированных карточек."""
import os, sqlite3, sys, threading, time
import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtCore import Qt, QObject, Signal, QPoint, QRectF, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QFont, QPen
from PySide6.QtWidgets import QWidget, QApplication


DB = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Notifications", "wpndatabase.db")
LOG = os.path.join(os.environ.get("APPDATA", "."), "SnowGlass_notify.log")


def log(text):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%d.%m %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def read_toasts(path):
    """[(ключ, программа, [строки])], старые первыми."""
    con = sqlite3.connect(Path(path).as_uri() + "?mode=ro", uri=True, timeout=2)
    try:
        rows = con.execute(
            "SELECT n.ArrivalTime, n.Id, h.PrimaryId, n.Payload FROM Notification n "
            "JOIN NotificationHandler h ON h.RecordId = n.HandlerId "
            "WHERE n.Type = 'toast' ORDER BY n.ArrivalTime").fetchall()
    finally:
        con.close()
    out = []
    for arrived, nid, app, payload in rows:
        try:
            lines = [t.text for t in ET.fromstring(payload).iter("text") if t.text]
        except (ET.ParseError, TypeError, ValueError):
            continue
        if lines:
            name = "Telegram" if "telegram" in app.lower() else app.split("!")[-1].split("\\")[-1]
            out.append(((arrived, nid), name, lines))
    return out


class Card(QWidget):
    closed = Signal(object)

    def __init__(self, app, title, text):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint |
                            Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.app, self.title, self.text, self.leaving = app, title, text, False
        self.resize(340, 86)
        self.anim = QPropertyAnimation(self, b"pos", self)
        QTimer.singleShot(6000, self.leave)

    def move_to(self, end, curve=QEasingCurve.OutBack):
        self.anim.stop()
        self.anim.setDuration(420)
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(end)
        self.anim.setEasingCurve(curve)
        self.anim.start()

    def leave(self):
        if self.leaving:
            return
        self.leaving = True
        self.move_to(QPoint(self.x() + 380, self.y()), QEasingCurve.InBack)
        self.anim.finished.connect(lambda: self.closed.emit(self))

    def mousePressEvent(self, e):
        self.leave()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 55), 1))
        p.setBrush(QColor(32, 34, 48, 238))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 18, 18)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#2aabee" if "telegram" in self.app.lower() else "#6a4cff"))
        p.drawEllipse(14, 21, 44, 44)
        p.setPen(QColor("white"))
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.drawText(14, 21, 44, 44, Qt.AlignCenter, (self.app[:1] or "•").upper())
        for y, text, size, bold, color in ((8, self.app, 8, False, "#9ea3c0"),
                                           (28, self.title, 11, True, "white"),
                                           (52, self.text.replace("\n", " "), 10, False, "#d5d7e6")):
            p.setFont(QFont("Segoe UI", size, QFont.Bold if bold else QFont.Normal))
            p.setPen(QColor(color))
            p.drawText(72, y, 254, 22, Qt.AlignVCenter,
                       p.fontMetrics().elidedText(text, Qt.ElideRight, 254))


class Notifications(QObject):
    received = Signal(str, str, str)

    def __init__(self, enabled):
        """enabled() -> включена ли функция."""
        super().__init__()
        self.enabled, self.cards = enabled, []
        self.received.connect(self.show_card)
        if sys.platform == "win32":
            threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        """Читает базу уведомлений Windows: разрешения и библиотеки не нужны."""
        seen = None  # уже накопившиеся при запуске не показываем
        last_error = ""
        while True:
            try:
                items = read_toasts(DB)
                for key, app, lines in items:
                    if seen is not None and key not in seen and self.enabled():
                        self.received.emit(app, lines[0], " ".join(lines[1:]))
                if seen is None:
                    log(f"база открыта, уведомлений в ней: {len(items)}")
                seen = {key for key, _, _ in items}
            except Exception as ex:
                if str(ex) != last_error:
                    last_error = str(ex)
                    log("ошибка: " + last_error)
            time.sleep(1)

    def test(self):
        self.show_card("Telegram", "Проверка SnowGlass", "Так будут выглядеть новые сообщения")

    def show_card(self, app, title, text):
        if len(self.cards) >= 3:
            self.remove(self.cards[0])
        card = Card(app, title, text)
        card.closed.connect(self.remove)
        g = QApplication.primaryScreen().availableGeometry()
        y = g.y() + 12 + len(self.cards) * 96
        card.move(g.right() + 10, y)
        card.show()
        card.move_to(QPoint(g.right() - card.width() - 12, y))
        self.cards.append(card)

    def remove(self, card):
        if card not in self.cards:
            return
        self.cards.remove(card)
        card.hide()
        card.deleteLater()
        g = QApplication.primaryScreen().availableGeometry()
        for i, c in enumerate(self.cards):
            if not c.leaving:
                c.move_to(QPoint(g.right() - c.width() - 12, g.y() + 12 + i * 96), QEasingCurve.OutCubic)

"""Свои окна в стиле Mac: калькулятор, заметки, пункт управления."""
import os
import fx
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                               QPushButton, QLabel, QPlainTextEdit)


class MacWindow(QWidget):
    bg = "#f6f6f8"

    def __init__(self, title, w, h, fg="#333"):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window |
                            Qt.WindowMinimizeButtonHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.resize(w, h)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(12, 10, 12, 12)
        bar = QHBoxLayout()
        bar.setSpacing(8)
        for color, action in (("#ff5f57", self.hide), ("#febc2e", lambda: fx.genie(self)),
                              ("#28c840", self.zoom)):
            b = QPushButton()
            b.setFixedSize(13, 13)
            b.setStyleSheet(f"background:{color};border:0;border-radius:6px;")
            b.clicked.connect(action)
            bar.addWidget(b)
        label = QLabel(title, alignment=Qt.AlignCenter)
        label.setStyleSheet(f"color:{fg};font:bold 13px 'Segoe UI';")
        bar.addWidget(label, 1)
        bar.addSpacing(55)
        self.box.addLayout(bar)
        self.drag = None

    def showEvent(self, e):
        fx.appear(self)

    def zoom(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(128, 128, 128, 90), 1))
        p.setBrush(QColor(self.bg))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 14, 14)

    def mousePressEvent(self, e):
        self.drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.drag and not self.isMaximized():
            self.move(e.globalPosition().toPoint() - self.drag)


class Calculator(MacWindow):
    bg = "#2c2c2e"
    OPS = {"+": lambda a, b: a + b, "−": lambda a, b: a - b,
           "×": lambda a, b: a * b, "÷": lambda a, b: a / b}

    def __init__(self):
        super().__init__("Калькулятор", 270, 420, "#ddd")
        self.screen_label = QLabel("0", alignment=Qt.AlignRight | Qt.AlignBottom)
        self.screen_label.setStyleSheet("color:white;font:300 44px 'Segoe UI';")
        self.box.addWidget(self.screen_label, 1)
        grid = QGridLayout()
        grid.setSpacing(8)
        for r, row in enumerate(("C ± % ÷", "7 8 9 ×", "4 5 6 −", "1 2 3 +", "0 , =")):
            col = 0
            for key in row.split():
                span = 2 if key == "0" else 1
                color = "#ff9f0a" if key in "÷×−+=" else "#636366" if key in "C±%" else "#48484a"
                b = QPushButton(key)
                b.setFixedSize(54 * span + 8 * (span - 1), 54)
                b.setStyleSheet(f"QPushButton{{background:{color};color:white;border:0;border-radius:27px;"
                                "font:21px 'Segoe UI';}QPushButton:pressed{background:#aaa;}")
                b.setFocusPolicy(Qt.NoFocus)
                b.clicked.connect(lambda _=False, k=key: self.press(k))
                grid.addWidget(b, r, col, 1, span)
                col += span
        self.box.addLayout(grid)
        self.press("C")

    def press(self, k):
        value = float(self.text.replace(",", ".")) if hasattr(self, "text") else 0
        if k == "C":
            self.text, self.acc, self.op, self.new = "0", None, None, True
        elif k.isdigit():
            self.text = k if self.new or self.text == "0" else (self.text + k)[:14]
            self.new = False
        elif k == ",":
            if self.new:
                self.text, self.new = "0,", False
            elif "," not in self.text:
                self.text += ","
        elif k in ("±", "%"):
            self.show_value(-value if k == "±" else value / 100)
            self.new = False
        else:
            if self.op and (not self.new or k == "="):
                try:
                    value = self.OPS[self.op](self.acc, value)
                    self.show_value(value)
                except ZeroDivisionError:
                    self.press("C")
                    self.screen_label.setText("Ошибка")
                    return
            self.acc, self.op, self.new = value, None if k == "=" else k, True
        self.screen_label.setText(self.text)

    def show_value(self, v):
        self.text = f"{v:.10g}".replace(".", ",")

    def keyPressEvent(self, e):
        keys = {"*": "×", "/": "÷", "-": "−", ".": ",", "\r": "="}
        k = keys.get(e.text(), e.text())
        if e.key() == Qt.Key_Escape:
            k = "C"
        if k and k in "0123456789,+−×÷=%C":
            self.press(k)


class Notes(MacWindow):
    bg = "#fffdf4"

    def __init__(self, folder):
        super().__init__("Заметки", 520, 420)
        self.path = os.path.join(folder, "notes.txt")
        self.edit = QPlainTextEdit()
        self.edit.setStyleSheet("background:transparent;color:#222;border:0;font:15px 'Segoe UI';")
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.edit.setPlainText(f.read())
        self.edit.textChanged.connect(self.save)
        self.box.addWidget(self.edit)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(self.edit.toPlainText())


class ControlCenter(QWidget):
    def __init__(self, tiles):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Popup)
        self.setAttribute(Qt.WA_TranslucentBackground)
        grid = QGridLayout(self)
        grid.setContentsMargins(12, 12, 12, 12)
        for i, (text, action) in enumerate(tiles):
            b = QPushButton(text)
            b.setFixedSize(130, 54)
            b.setStyleSheet("QPushButton{background:rgba(255,255,255,28);color:white;border:0;"
                            "border-radius:12px;font:13px 'Segoe UI';}"
                            "QPushButton:hover{background:#0a84ff;}")
            b.clicked.connect(action)
            grid.addWidget(b, i // 2, i % 2)

    def showEvent(self, e):
        fx.appear(self, -10)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 50), 1))
        p.setBrush(QColor(36, 36, 44, 238))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 18, 18)

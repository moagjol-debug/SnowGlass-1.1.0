"""Мастер установки SnowGlass в стиле Mac."""
import json, os, shutil, subprocess, sys, threading, webbrowser
from PySide6.QtCore import Qt, Signal, QRectF, QTimer
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QPen
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QCheckBox, QVBoxLayout,
                               QHBoxLayout, QTextBrowser, QProgressBar)

SOURCE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Programs", "SnowGlass")
CHANNEL = "https://t.me/SnowGlassNEW"
NOWIN = 0x08000000 if sys.platform == "win32" else 0

SECTIONS = [
 ("О программе и соглашении", "SnowGlass — бесплатная программа для оформления рабочего стола: снег, мини-плеер и режим Mac. Это соглашение между вами и автором SnowGlass (далее — «Автор»). Устанавливая или используя программу, вы принимаете его целиком. Если не согласны, не устанавливайте программу и удалите её файлы."),
 ("Кто может пользоваться", "Если по законам вашей страны вы не можете сами принимать такие соглашения, пользуйтесь программой с согласия родителя или законного представителя."),
 ("Право использования", "Вы можете бесплатно устанавливать программу для личного использования. Запрещено продавать её, выдавать за свою, встраивать в неё вредоносный код и распространять изменённые копии под именем SnowGlass без согласия Автора. Это не ограничивает права по лицензиям сторонних компонентов."),
 ("Без гарантий", "Программа предоставляется «как есть». Автор не обещает, что она будет работать без ошибок, подойдёт под ваши задачи или будет совместима с вашим компьютером, версией Windows, играми, античитами, антивирусом и другими программами."),
 ("Ограничение ответственности", "В пределах, разрешённых законом, Автор не отвечает за потерю данных, сбои системы, простой, упущенную выгоду и другие убытки, связанные с использованием или невозможностью использования программы. Ничто здесь не отменяет права, которые закон не позволяет ограничить."),
 ("Что программа меняет в системе", "Режим Mac на время работы скрывает панель задач, резервирует место под свои панели, меняет обои, курсор и оформление заголовков окон, добавляет кнопки на окна, перехватывает клавиши Win, Alt+Tab и Alt+Space. При обычном выходе изменения возвращаются. После сбоя или принудительного завершения запустите программу снова и выйдите через меню."),
 ("Ваши файлы", "Встроенный Finder позволяет копировать, перемещать, переименовывать и удалять файлы в Корзину. Эти действия выполняются по вашей команде и на вашу ответственность. Делайте резервные копии важных данных."),
 ("Данные и конфиденциальность", "Настройки и заметки хранятся на вашем компьютере. Программа читает названия открытых окон, имена новых файлов в «Загрузках» и сведения о играющей музыке, чтобы показывать их вам. Если включены анимированные уведомления и вы дали Windows разрешение, программа читает текст уведомлений (в том числе из Telegram), показывает его на экране и никуда не отправляет и не сохраняет. Функцию можно отключить в меню значка в трее."),
 ("Интернет и сторонние сервисы", "Интернет нужен для скачивания библиотек, погоды (название города передаётся сервису open-meteo.com) и открытия ваших поисковых запросов и ссылок. У этих сервисов свои правила."),
 ("Музыка и контент", "Вы сами отвечаете за то, что имеете право слушать и использовать файлы, которые открываете в программе."),
 ("Версии программы", "Функции в новых версиях могут меняться или исчезать. Скачивайте программу только из источников Автора: за чужие копии Автор не отвечает."),
 ("Сторонние компоненты и товарные знаки", "Программа использует Python, Qt (PySide6) и другие библиотеки на условиях их лицензий. SnowGlass не связан с Apple или Microsoft и не одобрен ими. Названия Mac, macOS и Windows принадлежат их владельцам."),
 ("Удаление и изменения", "Чтобы удалить программу, выйдите из неё, выключите автозапуск и удалите папку установки и ярлык. Автор может обновлять соглашение в новых версиях."),
 ("Связь", "Вопросы и сообщения об ошибках: Telegram-канал t.me/SnowGlassNEW."),
]

STYLE = """QWidget{color:#1d1d1f;font:13px 'Segoe UI';}
QLabel#title{font:bold 24px 'Segoe UI';} QLabel#dim{color:#6e6e73;}
QPushButton{background:#fff;border:1px solid #d2d2d7;border-radius:8px;padding:7px 20px;}
QPushButton#blue{background:#0a7aff;color:white;border:0;font-weight:bold;}
QPushButton:disabled,QPushButton#blue:disabled{background:#e5e5ea;color:#a1a1a6;}
QTextBrowser{background:#fff;border:1px solid #d2d2d7;border-radius:10px;padding:8px;}
QProgressBar{background:#e5e5ea;border:0;border-radius:4px;max-height:8px;}
QProgressBar::chunk{background:#0a7aff;border-radius:4px;}"""


def copy_app(source, target):
    """Копирует программу; личные настройки при переустановке не трогает."""
    if os.path.abspath(source) == os.path.abspath(target):
        return
    skip = shutil.ignore_patterns(".venv", "__pycache__", "dist", "build", "*.log")
    keep = os.path.join(target, "config.json")
    old = None
    if os.path.exists(keep):
        with open(keep, "rb") as f:
            old = f.read()
    shutil.copytree(source, target, ignore=skip, dirs_exist_ok=True)
    if old is not None:
        with open(keep, "wb") as f:
            f.write(old)


def run(*cmd):
    subprocess.run(cmd, check=True, cwd=TARGET, creationflags=NOWIN, capture_output=True)


class Banner(QPushButton):
    """Реклама канала: градиент, самолётик и кнопка."""
    def __init__(self, big=False):
        super().__init__()
        self.big = big
        self.setFixedHeight(150 if big else 86)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(lambda: webbrowser.open(CHANNEL))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), self.height())
        g.setColorAt(0, QColor("#2aabee"))
        g.setColorAt(1, QColor("#6a4cff"))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(QRectF(self.rect()), 16, 16)
        p.setBrush(QColor(255, 255, 255, 35))
        p.drawEllipse(self.width() - 130, -40, 180, 180)
        x, y = self.width() - 84, self.height() // 2 - 30
        p.setPen(QPen(QColor("white"), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for a, b, c, d in ((0, 26, 56, 2), (56, 2, 42, 52), (42, 52, 24, 36), (24, 36, 0, 26), (24, 36, 56, 2)):
            p.drawLine(x + a, y + b, x + c, y + d)
        p.setPen(QColor("white"))
        lines = [("Подпишись на SnowGlass NEW", 17, True), ("Новости проекта и свежие версии первым", 11, False)]
        if self.big:
            lines += [("✦ новые фичи   ✦ обновления   ✦ связь с автором", 11, False),
                      ("Открыть t.me/SnowGlassNEW  →", 13, True)]
        top = 14
        for text, size, bold in lines:
            f = p.font()
            f.setPointSize(size)
            f.setBold(bold)
            p.setFont(f)
            p.drawText(22, top, self.width() - 40, size + 16, Qt.AlignVCenter, text)
            top += size + 18


class Wizard(QWidget):
    progress = Signal(int, str)
    STEPS = ("Введение", "Соглашение", "Параметры", "Установка", "Готово")

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Установка SnowGlass")
        self.setFixedSize(780, 540)
        self.setStyleSheet(STYLE)
        self.step, self.busy, self.drag, self.accepted = 0, False, None, False
        self.mac, self.shortcut = True, True
        for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
            b = QPushButton(self)
            b.setGeometry(18 + i * 21, 17, 13, 13)
            b.setStyleSheet(f"background:{c};border:0;border-radius:6px;padding:0;")
            if i < 2:
                b.clicked.connect(self.showMinimized if i else self.close)
        self.body = QWidget(self)
        self.body.setGeometry(210, 16, 550, 506)
        self.box = QVBoxLayout(self.body)
        self.progress.connect(self.on_progress)
        self.welcome()

    def closeEvent(self, e):
        e.ignore() if self.busy else e.accept()

    def mousePressEvent(self, e):
        self.drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.drag:
            self.move(e.globalPosition().toPoint() - self.drag)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(0, 0, 0, 50), 1))
        p.setBrush(QColor("#f5f5f7"))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 14, 14)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e8e9f0"))
        p.drawRoundedRect(8, 8, 190, 524, 10, 10)
        for i, name in enumerate(self.STEPS):
            y = 74 + i * 36
            p.setBrush(QColor("#0a7aff" if i <= self.step else "#c4c4cc"))
            p.setPen(Qt.NoPen)
            p.drawEllipse(24, y + 6, 9, 9)
            p.setPen(QColor("#1d1d1f" if i <= self.step else "#8e8e93"))
            f = p.font()
            f.setPointSize(10)
            f.setBold(i == self.step)
            p.setFont(f)
            p.drawText(44, y, 140, 22, Qt.AlignVCenter, name)
        p.setPen(QColor("#0a7aff"))
        f.setPointSize(30)
        p.setFont(f)
        p.drawText(8, 440, 190, 60, Qt.AlignCenter, "❄")

    def page(self, step, title):
        self.step = step
        while self.box.count():
            item = self.box.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        self.foot = None
        self.text(title, "title")
        self.update()

    def text(self, text, name="dim"):
        w = QLabel(text, objectName=name, wordWrap=True)
        self.box.addWidget(w)
        return w

    def add(self, w):
        self.box.addWidget(w)
        return w

    def buttons(self, *items):
        self.box.addStretch()
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addStretch()
        made = []
        for text, action, blue in items:
            b = QPushButton(text, objectName="blue" if blue else "")
            b.clicked.connect(action)
            lay.addWidget(b)
            made.append(b)
        self.box.addWidget(row)
        return made

    def welcome(self):
        self.page(0, "Добро пожаловать в SnowGlass")
        self.text("Снег на рабочем столе, стеклянный мини-плеер и режим Mac: Dock, Finder, "
                  "свой курсор и звуки. Всё устанавливается за несколько минут.")
        self.add(Banner(big=True))
        self.buttons(("Продолжить", self.license, True))

    def license(self):
        self.page(1, "Пользовательское соглашение")
        view = self.add(QTextBrowser())
        view.setHtml("".join(f"<h4>{i}. {h}</h4><p>{t}</p>" for i, (h, t) in enumerate(SECTIONS, 1)))
        box = self.add(QCheckBox("Я прочитал(а) и принимаю соглашение"))
        box.setEnabled(self.accepted)
        box.setChecked(self.accepted)
        hint = self.text("Пролистайте до конца, чтобы поставить галочку.")
        nxt = self.buttons(("Назад", self.welcome, False), ("Принимаю", self.options, True))[1]
        nxt.setEnabled(self.accepted)
        bar = view.verticalScrollBar()
        bar.valueChanged.connect(lambda v: v >= bar.maximum() - 4 and box.setEnabled(True))

        def toggle(on):
            self.accepted = on
            nxt.setEnabled(on)
        box.toggled.connect(toggle)

    def options(self):
        self.page(2, "Параметры")
        self.text("Папка установки:\n" + TARGET)
        for attr, label in (("mac", "Включить режим Mac"), ("shortcut", "Ярлык на рабочем столе")):
            box = self.add(QCheckBox(label))
            box.setChecked(getattr(self, attr))
            box.toggled.connect(lambda on, a=attr: setattr(self, a, on))
        self.add(Banner())
        self.buttons(("Назад", self.license, False), ("Установить", self.install, True))

    def install(self):
        self.page(3, "Установка")
        self.busy = True
        self.status = self.text("Подготовка…")
        self.bar = self.add(QProgressBar(textVisible=False))
        self.text("Пока идёт установка, загляни в наш канал 👇")
        self.add(Banner(big=True))
        self.box.addStretch()
        threading.Thread(target=self.work, args=(self.mac, self.shortcut), daemon=True).start()

    def work(self, mac, shortcut):
        say = self.progress.emit
        try:
            say(10, "Копирую файлы…")
            copy_app(SOURCE, TARGET)
            python = os.path.join(TARGET, ".venv", "Scripts", "python.exe")
            say(25, "Создаю окружение…")
            if not os.path.exists(python):
                run(sys.executable.replace("pythonw.exe", "python.exe"), "-m", "venv", ".venv")
            say(40, "Скачиваю библиотеки, это несколько минут…")
            run(python, "-m", "pip", "install", "-r", "requirements.txt")
            say(80, "Подключаю плеер к музыке…")
            try:
                run(python, "-m", "pip", "install", "-r", "requirements-optional.txt")
            except subprocess.CalledProcessError:
                pass  # без этого работают локальные файлы
            with open(os.path.join(TARGET, ".venv", ".deps2"), "w") as f:
                f.write("ok")
            say(92, "Настраиваю…")
            config = os.path.join(TARGET, "config.json")
            try:
                with open(config, encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                data = {}
            data["mac_mode"] = mac
            with open(config, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            if shortcut:
                q = lambda s: s.replace("'", "''")
                pyw = os.path.join(TARGET, ".venv", "Scripts", "pythonw.exe")
                run("powershell", "-NoProfile", "-Command",
                    "$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
                    "[Environment]::GetFolderPath('Desktop')+'\\SnowGlass.lnk');"
                    f"$s.TargetPath='{q(pyw)}';$s.Arguments='main.py';$s.WorkingDirectory='{q(TARGET)}';$s.Save()")
            say(100, "Готово")
        except Exception as ex:
            detail = getattr(ex, "stderr", b"") or str(ex).encode()
            say(-1, "Не получилось: " + detail.decode(errors="replace")[-300:])

    def on_progress(self, percent, text):
        if percent < 0:
            self.busy = False
            self.status.setText(text)
            self.buttons(("Повторить", self.install, True))
            return
        self.bar.setValue(percent)
        self.status.setText(text)
        if percent == 100:
            self.busy = False
            self.done()

    def done(self):
        self.page(4, "Установка завершена 🎉")
        self.text("SnowGlass готов к работе. Подпишись, чтобы не пропустить следующую версию.")
        self.add(Banner(big=True))
        self.buttons(("Закрыть", self.close, False), ("Запустить SnowGlass", self.launch, True))

    def launch(self):
        pyw = os.path.join(TARGET, ".venv", "Scripts", "pythonw.exe")
        subprocess.Popen([pyw, "main.py"], cwd=TARGET)
        self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = Wizard()
    w.show()
    app.exec()

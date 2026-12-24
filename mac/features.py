"""Finder, Spotlight и календарь."""
import ast, operator, os, shutil, threading, urllib.parse
from PySide6.QtCore import Qt, QDir, QSize, QFile, QMimeData, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QListView, QFileSystemModel,
                               QCalendarWidget, QMenu, QApplication, QAbstractItemView)
from apps import MacWindow
import macfeel

LIST = ("QListView{background:transparent;border:0;color:#222;font:13px 'Segoe UI';}"
        "QListView::item:selected{background:#0a63ff;color:white;border-radius:7px;}")


class Finder(MacWindow):
    def __init__(self):
        super().__init__("Finder", 760, 480)
        body = QHBoxLayout()
        side = QVBoxLayout()
        home = os.path.expanduser("~")
        places = [("‹  Назад", None), ("Домой", home)]
        for ru, en in (("Рабочий стол", "Desktop"), ("Документы", "Documents"), ("Загрузки", "Downloads"),
                       ("Изображения", "Pictures"), ("Музыка", "Music"), ("Видео", "Videos")):
            places.append((ru, os.path.join(home, en)))
        places += [(d.path(), d.path()) for d in QDir.drives()]
        for text, path in places:
            b = QPushButton(text)
            b.setStyleSheet("QPushButton{text-align:left;border:0;padding:6px 10px;border-radius:7px;"
                            "color:#333;font:13px 'Segoe UI';}QPushButton:hover{background:#e2e2e8;}")
            b.clicked.connect(lambda _=False, p=path: self.go(p) if p else self.back())
            side.addWidget(b)
        side.addStretch()
        body.addLayout(side)
        self.model = QFileSystemModel()
        self.model.setRootPath("")
        self.view = QListView()
        self.view.setModel(self.model)
        self.view.setViewMode(QListView.IconMode)
        self.view.setIconSize(QSize(54, 54))
        self.view.setGridSize(QSize(108, 98))
        self.view.setResizeMode(QListView.Adjust)
        self.view.setMovement(QListView.Static)
        self.view.setWordWrap(True)
        self.view.setEditTriggers(QListView.NoEditTriggers)
        self.view.setStyleSheet(LIST)
        self.view.doubleClicked.connect(self.open)
        self.view.installEventFilter(self)
        self.model.setReadOnly(False)  # переименование и перетаскивание
        self.view.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.view.setDragDropMode(QAbstractItemView.DragDrop)
        self.view.setDefaultDropAction(Qt.MoveAction)
        self.view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self.menu)
        body.addWidget(self.view, 1)
        self.box.addLayout(body)
        self.history = []
        self.preview = QLabel(None, Qt.Popup, alignment=Qt.AlignCenter)
        self.preview.setStyleSheet("background:#222;color:white;padding:16px;")
        self.path = None
        self.go(home)

    def go(self, path, remember=True):
        if os.path.isdir(path):
            if remember and self.path:
                self.history.append(self.path)
            self.path = path
            self.view.setRootIndex(self.model.index(path))

    def back(self):
        if self.history:
            self.go(self.history.pop(), False)

    def open(self, index):
        path = self.model.filePath(index)
        if os.path.isdir(path):
            self.go(path)
        else:
            try:
                os.startfile(path)
            except OSError:
                pass

    def eventFilter(self, obj, e):
        if e.type() != e.Type.KeyPress:
            return False
        ctrl, key = bool(e.modifiers() & Qt.ControlModifier), e.key()
        if key == Qt.Key_Space:
            self.quick_look(self.model.filePath(self.view.currentIndex()))
        elif ctrl and key == Qt.Key_C:
            self.copy()
        elif ctrl and key == Qt.Key_V:
            self.paste()
        elif ctrl and e.modifiers() & Qt.ShiftModifier and key == Qt.Key_N:
            self.new_folder()
        elif key == Qt.Key_Delete:
            self.trash()
        elif key == Qt.Key_F2:
            self.rename()
        elif key == Qt.Key_Backspace:
            self.back()
        else:
            return False
        return True

    def selected(self):
        return [self.model.filePath(i) for i in self.view.selectedIndexes()]

    def copy(self):
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(p) for p in self.selected()])
        QApplication.clipboard().setMimeData(data)

    def paste(self):
        sources = [u.toLocalFile() for u in QApplication.clipboard().mimeData().urls() if u.isLocalFile()]
        # в отдельном потоке, чтобы большие файлы не подвешивали окно
        threading.Thread(target=copy_into, args=(sources, self.path)).start()

    def trash(self):
        macfeel.play("trash")
        for path in self.selected():
            QFile.moveToTrash(path)

    def rename(self):
        if self.view.currentIndex().isValid():
            self.view.edit(self.view.currentIndex())

    def new_folder(self):
        path = free_name(os.path.join(self.path, "Новая папка"))
        try:
            os.mkdir(path)
        except OSError:
            return
        index = self.model.index(path)
        self.view.setCurrentIndex(index)
        self.view.edit(index)

    def menu(self, pos):
        menu = QMenu(self)
        index = self.view.indexAt(pos)
        if index.isValid():
            self.view.setCurrentIndex(index) if index not in self.view.selectedIndexes() else None
            menu.addAction("Открыть", lambda: self.open(index))
            menu.addAction("Скопировать", self.copy)
            menu.addAction("Переименовать", self.rename)
            menu.addAction("Переместить в Корзину", self.trash)
        else:
            menu.addAction("Новая папка", self.new_folder)
            menu.addAction("Вставить", self.paste)
        menu.exec(self.view.viewport().mapToGlobal(pos))

    def quick_look(self, path):
        """Быстрый просмотр по пробелу: картинки и текст."""
        if not os.path.isfile(path):
            return
        pm = QPixmap(path)
        if not pm.isNull():
            self.preview.setPixmap(pm.scaled(800, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            with open(path, "rb") as f:
                data = f.read(1500)
            self.preview.setText(os.path.basename(path) if b"\0" in data else data.decode("utf-8", "replace"))
        self.preview.setTextFormat(Qt.PlainText)
        self.preview.adjustSize()
        self.preview.move(self.geometry().center() - self.preview.rect().center())
        self.preview.show()


def free_name(path):
    """Свободное имя, чтобы ничего не перезаписать."""
    stem, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(path):
        path, n = f"{stem} {n}{ext}", n + 1
    return path


def copy_into(sources, folder):
    for src in sources:
        real = os.path.abspath(src)
        inside = os.path.abspath(folder) + os.sep
        if inside.startswith(real + os.sep):  # папку в саму себя нельзя
            continue
        target = free_name(os.path.join(folder, os.path.basename(real)))
        try:
            (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, target)
        except OSError:
            pass


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.USub: operator.neg}


def calc(text):
    def walk(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.BinOp):
            return OPS[type(n.op)](walk(n.left), walk(n.right))
        if isinstance(n, ast.UnaryOp):
            return OPS[type(n.op)](walk(n.operand))
        raise ValueError
    try:
        return f"{walk(ast.parse(text.replace(',', '.'), mode='eval').body):.10g}"
    except (SyntaxError, ValueError, KeyError, ArithmeticError, RecursionError):
        return None


class Spotlight(QWidget):
    def __init__(self, scan, launch):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.scan, self.launch, self.apps = scan, launch, None
        self.resize(620, 360)
        box = QVBoxLayout(self)
        self.edit = QLineEdit(placeholderText="Поиск Spotlight")
        self.edit.setStyleSheet("background:transparent;border:0;color:#111;font:24px 'Segoe UI';padding:10px;")
        self.list = QListWidget()
        self.list.setStyleSheet(LIST)
        self.list.setIconSize(QSize(28, 28))
        box.addWidget(self.edit)
        box.addWidget(self.list)
        self.edit.textChanged.connect(self.search)
        self.edit.returnPressed.connect(lambda: self.run(self.list.currentItem()))
        self.list.itemClicked.connect(self.run)
        self.setStyleSheet("Spotlight{background:#f2f2f6;}")
        self.setAttribute(Qt.WA_StyledBackground)

    def search(self, text):
        self.list.clear()
        if not text:
            return
        value = calc(text)
        if value is not None:
            self.list.addItem(f"= {value}")
        for name, path, icon in [a for a in self.apps if text.lower() in a[0].lower()][:7]:
            item = QListWidgetItem(icon, name)
            item.setData(Qt.UserRole, path)
            self.list.addItem(item)
        web = QListWidgetItem(f"Искать в интернете: {text}")
        web.setData(Qt.UserRole, "https://www.google.com/search?q=" + urllib.parse.quote(text))
        self.list.addItem(web)
        self.list.setCurrentRow(0)

    def run(self, item):
        if item and item.data(Qt.UserRole):
            self.hide()
            self.launch(item.data(Qt.UserRole))

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide()
        elif e.key() in (Qt.Key_Up, Qt.Key_Down) and self.list.count():
            step = 1 if e.key() == Qt.Key_Down else -1
            self.list.setCurrentRow((self.list.currentRow() + step) % self.list.count())


def calendar():
    w = QCalendarWidget()
    w.setWindowFlags(Qt.Popup)
    w.resize(320, 250)
    w.setStyleSheet("QWidget{background:#2a2a33;color:white;selection-background-color:#0a84ff;}")
    return w

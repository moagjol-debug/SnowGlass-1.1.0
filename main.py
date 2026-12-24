"""SnowGlass - entry point. Run with:  python main.py   (or double-click run.bat)"""
from __future__ import annotations

import datetime
import os
import sys
import tempfile
import traceback


def _app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _log_exception(exc_type, exc, tb) -> None:
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        with open(os.path.join(_app_dir(), "error.log"), "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}]\n{text}\n")
    except OSError:
        pass
    sys.__stderr__ and sys.__stderr__.write(text)


sys.excepthook = _log_exception

try:
    from PySide6.QtCore import QLockFile, QObject, QTimer, Qt
    from PySide6.QtGui import QAction, QFont
    from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon
except ImportError as _exc:  # pragma: no cover
    msg = f"PySide6 is not installed ({_exc}).\n\nRun run.bat or: pip install -r requirements.txt"
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, msg, "SnowGlass", 0x10)
    else:
        print(msg)
    raise SystemExit(1)

import ui
import winutils
from notify import Notifications
from audio import Ducker
from hotkeys import HotkeyManager, MOD_ALT, MOD_CONTROL
from macmode import MacMode
from media import MediaMonitor
from nowplaying import NowPlaying
from player import MusicPlayer
from sleep import SleepTimer
from settings import Settings
from snow import SnowManager
from ui import MiniPlayer, SettingsWindow, T, Theme, make_app_icon


class AppController(QObject):
    def __init__(self, app: QApplication, start_minimized: bool):
        super().__init__()
        self.app = app
        self.settings = Settings()
        ui.set_language(self.settings.get("language"))
        if winutils.IS_WINDOWS:   # reflect the real registry state
            self.settings.set("autostart", winutils.is_autostart())

        self.theme = Theme(self.settings)
        self.player = MusicPlayer(self.settings)
        self.media = MediaMonitor()
        self.now = NowPlaying(self.player, self.media if self.media.available else None)
        self.ducker = Ducker(self.settings, self.now.source_tokens)
        self.sleep = SleepTimer(self.now, self.player)
        self.snow = SnowManager(self.settings)
        self.mini = MiniPlayer(self.theme, self.settings, self.now, self.player)
        self.settings_win = None
        self.tray = None
        self.tray_ok = QSystemTrayIcon.isSystemTrayAvailable()
        if self.tray_ok:
            self._setup_tray()

        self.settings.changed.connect(self._on_setting)
        self.player.errorOccurred.connect(self._on_player_error)

        self._fs = False
        self._fs_timer = QTimer(self)
        self._fs_timer.setInterval(1500)
        self._fs_timer.timeout.connect(self._check_fullscreen)
        self._fs_timer.start()
        self.hotkeys = HotkeyManager()
        app.installNativeEventFilter(self.hotkeys)
        self._apply_hotkeys()

        self.media.start()
        self.ducker.start()
        self.snow.apply()
        self.mac = MacMode()
        self.notes = Notifications(lambda: self.settings.get("popups"))
        if self.settings.get("mac_mode"):
            self.mac.start()
        self.mini.anchor()
        if self.settings.get("player_visible"):
            self.mini.present()
        if not start_minimized or not self.tray_ok:
            self.open_settings()
        if self.settings.last_error:
            self._notify("SnowGlass", self.settings.last_error)

    # ---------------------------------------------------------------- tray
    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(make_app_icon(), self.app)
        self.tray.setToolTip("SnowGlass")
        self.menu = QMenu()
        self.menu.setStyleSheet(
            "QMenu{background:#1e1e22;color:#f2f2f7;border:1px solid #3a3a40;border-radius:10px;padding:6px;}"
            "QMenu::item{padding:7px 22px;border-radius:6px;}"
            "QMenu::item:selected{background:#0a84ff;color:white;}"
            "QMenu::separator{height:1px;background:#3a3a40;margin:5px 8px;}")
        self.act_settings = QAction(self.menu)
        self.act_player = QAction(self.menu)
        self.act_player.setCheckable(True)
        self.act_snow = QAction(self.menu)
        self.act_snow.setCheckable(True)
        self.act_play = QAction(self.menu)
        self.act_next = QAction(self.menu)
        self.act_prev = QAction(self.menu)
        self.act_quit = QAction(self.menu)
        self.menu_sleep = QMenu(self.menu)
        self.sleep_actions = []
        for minutes in (0, 15, 30, 60):
            a = QAction(self.menu_sleep)
            a.triggered.connect(lambda _c=False, mm=minutes: self.sleep.start(mm))
            self.menu_sleep.addAction(a)
            self.sleep_actions.append((minutes, a))
        self.act_settings.triggered.connect(self.open_settings)
        self.act_player.triggered.connect(lambda v: self.settings.set("player_visible", bool(v)))
        self.act_snow.triggered.connect(lambda v: self.settings.set("snow_enabled", bool(v)))
        self.act_play.triggered.connect(self._tray_play)
        self.act_next.triggered.connect(self.now.next)
        self.act_prev.triggered.connect(self.now.prev)
        self.act_quit.triggered.connect(self.quit)
        for a in (self.act_settings, None, self.act_player, self.act_snow, None,
                  self.act_play, self.act_next, self.act_prev, "sleep", None, self.act_quit):
            if a is None:
                self.menu.addSeparator()
            elif a == "sleep":
                self.menu.addMenu(self.menu_sleep)
            else:
                self.menu.addAction(a)
        pop = self.menu.addAction("Анимированные уведомления")
        pop.setCheckable(True)
        pop.setChecked(self.settings.get("popups"))
        pop.toggled.connect(lambda v: self.settings.set("popups", v))
        self.menu.insertAction(self.act_quit, pop)
        test = self.menu.addAction("Проверить уведомление")
        self.menu.insertAction(self.act_quit, test)
        test.triggered.connect(lambda: self.notes.test())
        news = self.menu.addAction("Новости проекта (Telegram)")
        self.menu.insertAction(self.act_quit, news)
        news.triggered.connect(lambda: __import__("webbrowser").open("https://t.me/SnowGlassNEW"))
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)
        self._retranslate_tray()
        self.tray.show()

    def _retranslate_tray(self) -> None:
        if not self.tray:
            return
        ru = ui._LANG == "ru"
        self.act_settings.setText("Настройки…" if ru else "Settings…")
        self.act_player.setText("Мини-плеер" if ru else "Mini player")
        self.act_snow.setText("Эффект на рабочем столе" if ru else "Desktop effect")
        self.menu_sleep.setTitle("Таймер сна" if ru else "Sleep timer")
        for minutes, a in self.sleep_actions:
            a.setText(("Выкл" if ru else "Off") if minutes == 0 else (f"{minutes} мин" if ru else f"{minutes} min"))
        self.act_play.setText("Играть / Пауза" if ru else "Play / Pause")
        self.act_next.setText("Следующий трек" if ru else "Next track")
        self.act_prev.setText("Предыдущий трек" if ru else "Previous track")
        self.act_quit.setText("Выйти" if ru else "Quit")
        self.act_player.setChecked(self.settings.get("player_visible"))
        self.act_snow.setChecked(self.settings.get("snow_enabled"))

    def _on_tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.open_settings()

    def _tray_play(self) -> None:
        if self.now.mode == "local" and not self.player.tracks:
            self.mini.add_files_dialog()
        else:
            self.now.toggle()

    def _notify(self, title: str, text: str) -> None:
        if self.tray:
            self.tray.showMessage(title, text, QSystemTrayIcon.MessageIcon.Warning, 5000)

    # ------------------------------------------------------------- windows
    def open_settings(self) -> None:
        if self.settings_win is None:
            self.settings_win = SettingsWindow(self.theme, self.settings, self.player, self.tray_ok,
                                              system_ok=self.media.available, duck_ok=self.ducker.available,
                                              sleep=self.sleep)
            self.settings_win.quitRequested.connect(self.quit)
        self.settings_win.present_centered()

    def _on_setting(self, key: str) -> None:
        if key == "player_visible":
            self._apply_player_visibility()
            self._retranslate_tray()
        elif key == "autohide_fullscreen":
            self._check_fullscreen()
        elif key == "hotkeys_enabled":
            self._apply_hotkeys()
        elif key == "mac_mode":
            self.mac.start() if self.settings.get(key) else self.mac.stop()
        elif key == "snow_enabled":
            self._retranslate_tray()
        elif key == "autostart":
            want = self.settings.get(key)
            if not winutils.set_autostart(want):
                self._notify("SnowGlass", "Не удалось изменить автозапуск / Could not change autostart")
                self.settings.set("autostart", winutils.is_autostart())
        elif key == "language":
            ui.set_language(self.settings.get(key))
            self.mini.retranslate()
            self._retranslate_tray()
            self._rebuild_settings_window()

    def _apply_player_visibility(self) -> None:
        if self.settings.get("player_visible") and not self._fs:
            self.mini.present()
        else:
            self.mini.dismiss()

    def _check_fullscreen(self) -> None:
        if self.settings.get("mac_mode") and self.mac.exited():
            self.settings.set("mac_mode", False)  # вышли из меню самой оболочки
        fs = bool(self.settings.get("autohide_fullscreen")) and winutils.foreground_is_fullscreen(os.getpid())
        if fs != self._fs:
            self._fs = fs
            self.snow.set_suspended(fs)
            self._apply_player_visibility()

    def _apply_hotkeys(self) -> None:
        self.hotkeys.unregister_all()
        if not self.settings.get("hotkeys_enabled"):
            return
        mods = MOD_CONTROL | MOD_ALT
        self.hotkeys.register(1, mods, 0x20, self._tray_play)                       # Space: play / pause
        self.hotkeys.register(2, mods, 0x27, self.now.next)                         # Right: next
        self.hotkeys.register(3, mods, 0x25, self.now.prev)                         # Left: previous
        self.hotkeys.register(4, mods, 0x26, self.mini.toggle_pin)                  # Up: pin island open
        self.hotkeys.register(5, mods, 0x53,                                        # S: snow on / off
                              lambda: self.settings.set("snow_enabled", not self.settings.get("snow_enabled")))

    def _rebuild_settings_window(self) -> None:
        old = self.settings_win
        if old is None:
            return
        was_visible = old.isVisible()
        pos = old.pos()
        self.settings_win = None
        old.force_close = True
        old.hide()
        old.deleteLater()
        if was_visible:
            self.open_settings()
            self.settings_win.move(pos)

    def _on_player_error(self, message: str) -> None:
        self._notify("SnowGlass", message)

    # ---------------------------------------------------------------- quit
    def quit(self) -> None:
        self.settings.save()
        self.sleep.cancel(emit=False)
        self.hotkeys.unregister_all()
        self.snow.shutdown()
        self.mac.stop()
        self.media.stop()
        self.ducker.stop()
        self.player.shutdown()
        if self.settings_win is not None:
            self.settings_win.force_close = True
        if self.tray:
            self.tray.hide()
        self.app.quit()


def main() -> int:
    if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("SnowGlass")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(make_app_icon())
    f = QFont()
    f.setFamilies(ui.FAMILIES)
    f.setPixelSize(13)
    app.setFont(f)

    lock = QLockFile(os.path.join(tempfile.gettempdir(), "SnowGlass.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(150):
        QMessageBox.information(None, "SnowGlass",
                                "SnowGlass уже запущен — ищите значок в системном трее.\n"
                                "SnowGlass is already running — look for the tray icon.")
        return 0

    controller = AppController(app, start_minimized="--minimized" in sys.argv)
    app.aboutToQuit.connect(controller.settings.save)
    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())

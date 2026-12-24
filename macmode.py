"""Запуск и остановка Mac-оболочки из SnowGlass (отдельный процесс)."""
import os
import subprocess
import sys


class MacMode:
    def __init__(self):
        self.proc = None
        base = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
        self.script = os.path.join(base, "mac", "main.pyw")
        self.stop_file = os.path.join(os.environ.get("APPDATA", "."), "MacStyle", "stop")

    def start(self):
        if sys.platform != "win32" or getattr(sys, "frozen", False):
            return
        if self.proc is None or self.proc.poll() is not None:
            self.proc = subprocess.Popen([sys.executable, self.script])

    def stop(self):
        if self.proc is None or self.proc.poll() is not None:
            return
        os.makedirs(os.path.dirname(self.stop_file), exist_ok=True)
        open(self.stop_file, "w").close()
        try:
            self.proc.wait(5)  # оболочка сама вернёт панель задач и обои
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.proc = None

    def exited(self):
        return self.proc is not None and self.proc.poll() is not None

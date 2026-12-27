import os
import signal
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PyQt6.QtCore import QDir, QLockFile
from PyQt6.QtWidgets import QApplication

from .web import Window


def main() -> int:
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv)
    lock = QLockFile(f"{QDir.tempPath()}/moch-island-{os.getuid()}.lock")
    if not lock.tryLock(100):
        print("Moch Island sudah berjalan.")
        return 0
    app.setQuitOnLastWindowClosed(False)
    island = Window()
    island.show()
    code = app.exec()
    if code == 75:  # restart requested after an update
        lock.unlock()
        subprocess.Popen([sys.executable, "-m", "moch_island"], start_new_session=True)
        return 0
    return code


if __name__ == "__main__":
    sys.exit(main())

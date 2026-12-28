"""Döner Köşesi Anons - giriş noktası.

Çalıştırma:   python main.py
Kendi kendini dene (kurulum doğrulaması):   DonerAnons.exe --self-test C:\\klasor
"""
from __future__ import annotations

import sys


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "--self-test":
        from doner_anons.announcer import self_test

        return self_test(sys.argv[2])

    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DonerKosesi.Anons")
        except Exception:
            pass

    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication

    from doner_anons import theme
    from doner_anons.ui import MainWindow, resource

    app = QApplication(sys.argv)
    app.setApplicationName("Döner Köşesi Anons")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(theme.stylesheet(resource))
    icon = resource("icon.png")
    if icon:
        app.setWindowIcon(QIcon(icon))
    win = MainWindow()
    win.show()
    if "--screenshot" in sys.argv:  # yalnız geliştirme: ekran görüntüsü alıp çık
        from PySide6.QtCore import QTimer

        out = sys.argv[sys.argv.index("--screenshot") + 1]
        page = int(sys.argv[sys.argv.index("--screenshot") + 2]) if len(sys.argv) > sys.argv.index("--screenshot") + 2 else 0
        win.go(page)
        QTimer.singleShot(700, lambda: (win.grab().save(out), app.quit()))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

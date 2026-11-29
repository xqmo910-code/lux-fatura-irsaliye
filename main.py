"""Lux Fatura + İrsaliye - giriş noktası."""
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from core import db
from core.paths import ensure_dirs
from ui.ayarlar import FirmaDialog
from ui.main_window import MainWindow


def main():
    ensure_dirs()
    db.init_db()
    app = QApplication(sys.argv)
    app.setApplicationName("LuxFaturaIrsaliye")
    app.setStyleSheet("QMainWindow, QWidget { font-family:'Liberation Sans'; font-size:11pt; }")
    # İlk açılış sihirbazı: firma kaydı yoksa Kaydetmeden devam edilemez.
    while not db.firma_complete():
        dlg = FirmaDialog()
        dlg.exec()
        if not db.firma_complete():
            QMessageBox.information(None, "Firma Bilgileri", "Devam etmek için firma bilgilerini kaydetmelisin.")
    pencere = MainWindow()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

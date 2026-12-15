"""Lux Fatura + İrsaliye - giriş noktası."""
import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox

from core import db, lisans
from core.paths import ensure_dirs
from ui.ayarlar import FirmaDialog
from ui.lisans_pencere import LisansDialog
from ui.main_window import MainWindow, STIL


def main():
    ensure_dirs()
    db.init_db()
    app = QApplication(sys.argv)
    app.setApplicationName("LuxFaturaIrsaliye")
    icon = Path(__file__).resolve().parent / "assets" / "icon.ico"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    app.setStyleSheet(STIL)  # sihirbaz da mavi butonlu görünsün
    # 1) Lisans: ilk girişte sorulur, sonra önbellekten (süre bitince tekrar sorulur)
    while True:
        izin, mesaj = lisans.giris_kontrolu()
        if izin:
            break
        dlg = LisansDialog()
        if dlg.exec() != QDialog.DialogCode.Accepted:
            sys.exit(0)  # kullanıcı Kapat'a bastı: programdan çık
        if not lisans.lisans_gecerli_mi():
            QMessageBox.information(None, "Lisans", mesaj or "Devam etmek için geçerli bir lisans anahtarı kaydetmelisin.")
    # 2) Firma sihirbazı: firma kaydı yoksa Kaydetmeden devam edilemez.
    while not db.firma_complete():
        dlg = FirmaDialog()
        if dlg.exec() != QDialog.DialogCode.Accepted:
            sys.exit(0)  # kullanıcı Kapat'a bastı: programdan çık
        if not db.firma_complete():
            QMessageBox.information(None, "Firma Bilgileri", "Devam etmek için firma bilgilerini kaydetmelisin.")
    pencere = MainWindow()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

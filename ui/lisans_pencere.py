"""Lisans penceresi: ilk girişte anahtar sorulur, doğrulanır, kaydedilir."""
from PyQt6.QtWidgets import (QDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout)

from core import lisans


class LisansDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lisans")
        self.setMinimumSize(520, 300)
        layout = QVBoxLayout()
        baslik = QLabel("Lisans Anahtarı")
        baslik.setStyleSheet("font-size:16pt; font-weight:bold;")
        layout.addWidget(baslik)
        layout.addWidget(QLabel("Devam etmek için lisans anahtarını yaz."))
        self.anahtar = QLineEdit()
        self.anahtar.setPlaceholderText("XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX")
        self.anahtar.setMinimumHeight(48)
        layout.addWidget(self.anahtar)
        self.durum = QLabel("")
        self.durum.setStyleSheet("color:#B91C1C;")
        layout.addWidget(self.durum)
        btn = QPushButton("Doğrula ve Kaydet")
        btn.setMinimumHeight(48)
        btn.clicked.connect(self._dogrula)
        layout.addWidget(btn)
        self.setLayout(layout)

    def _dogrula(self):
        anahtar = self.anahtar.text().strip().upper()
        if not lisans.lisans_format_ok(anahtar):
            self.durum.setText("Anahtar biçimi yanlış. Örnek: ABCD1234-EFGH5678-ABCD1234-EFGH5678")
            return
        self.durum.setText("Doğrulanıyor...")
        sonuc = lisans.validate(anahtar)
        if sonuc["sonuc"] != "valid":
            self.durum.setText(sonuc["mesaj"])
            return
        lisans.lisans_kaydet(anahtar, sonuc["bitis"])
        self.accept()

"""Lisans penceresi: ilk girişte anahtar sorulur, doğrulanır, kaydedilir.
Doğrulama arka planda (QThread) yapılır; pencere donmaz. Kapat butonu ile
programdan çıkılabilir (sonsuz döngü yok)."""
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout)

from core import lisans


class _Dogrulayici(QObject):
    bitti = pyqtSignal(dict)

    def __init__(self, anahtar):
        super().__init__()
        self.anahtar = anahtar

    def calistir(self):
        self.bitti.emit(lisans.validate(self.anahtar))
        self.deleteLater()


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
        sutun = QHBoxLayout()
        btn = QPushButton("Doğrula ve Kaydet")
        btn.setMinimumHeight(48)
        btn.clicked.connect(self._dogrula)
        kapat = QPushButton("Kapat")
        kapat.setMinimumHeight(48)
        kapat.clicked.connect(self.reject)
        sutun.addWidget(btn)
        sutun.addWidget(kapat)
        layout.addLayout(sutun)
        self.setLayout(layout)
        self._thread = None
        self._dogrulaniyor = False

    def _dogrula(self):
        if self._dogrulaniyor:
            return  # art arda basınca eski thread'i ezme (çökme koruması)
        anahtar = self.anahtar.text().strip().upper()
        if not lisans.lisans_format_ok(anahtar):
            self.durum.setText("Anahtar biçimi yanlış. Örnek: ABCD1234-EFGH5678-ABCD1234-EFGH5678")
            return
        self._dogrulaniyor = True
        self.durum.setText("Doğrulanıyor... (internet bekleniyor)")
        self._thread = QThread(self)
        self._is = _Dogrulayici(anahtar)
        self._is.moveToThread(self._thread)
        self._thread.started.connect(self._is.calistir)
        self._is.bitti.connect(self._sonuc)
        self._is.bitti.connect(self._thread.quit)
        self._thread.start()

    def _sonuc(self, sonuc):
        self._dogrulaniyor = False
        if sonuc.get("sonuc") != "valid":
            self.durum.setText(sonuc.get("mesaj", "Doğrulama başarısız."))
            return
        lisans.lisans_kaydet(self.anahtar.text().strip().upper(), sonuc.get("bitis"))
        self.accept()

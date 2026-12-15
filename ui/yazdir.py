"""Yazdırma penceresi: yazıcı seçimi + basılacak PDF'ler + Yazdır butonu."""
from pathlib import Path

from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                             QMessageBox, QPushButton, QVBoxLayout)

from core import db
from core.yazdir import pdf_yazdir, yazicilari_listele


class YazdirPencere(QDialog):
    """BAS işleminde üretilen Fatura/İrsaliye PDF'lerini yazıcıya gönderir."""

    def __init__(self, pdf_yollari, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Yazdırma")
        self.setMinimumSize(520, 420)
        self.pdf_yollari = [str(p) for p in pdf_yollari]
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Yazıcı:"))
        self.yazici_liste = QListWidget()
        self.yazici_liste.setMinimumHeight(120)
        self.yazicilar = yazicilari_listele()
        kayitli = db.get_ayar("varsayilan_yazici", "")
        for ad in self.yazicilar:
            item = QListWidgetItem(ad)
            self.yazici_liste.addItem(item)
            if ad == kayitli:
                self.yazici_liste.setCurrentItem(item)
        if not self.yazicilar:
            layout.addWidget(QLabel("Yazıcı bulunamadı — Windows'ta kontrol edin"))
        layout.addWidget(self.yazici_liste)

        layout.addWidget(QLabel("Basılacak belgeler:"))
        self.pdf_liste = QListWidget()
        self.pdf_liste.setMinimumHeight(120)
        for yol in self.pdf_yollari:
            self.pdf_liste.addItem(Path(yol).name)
        layout.addWidget(self.pdf_liste)

        satir = QHBoxLayout()
        vazgec = QPushButton("Vazgeç")
        vazgec.setMinimumHeight(48)
        vazgec.clicked.connect(self.reject)
        yazdir_btn = QPushButton("Yazdır")
        yazdir_btn.setMinimumHeight(48)
        yazdir_btn.setEnabled(bool(self.yazicilar))
        yazdir_btn.clicked.connect(self._yazdir)
        satir.addWidget(vazgec)
        satir.addWidget(yazdir_btn)
        layout.addLayout(satir)
        self.setLayout(layout)

    def _yazdir(self):
        secili = self.yazici_liste.currentItem()
        if secili is None:
            QMessageBox.warning(self, "Yazıcı Yok", "Yazıcı bulunamadı — Windows'ta kontrol edin")
            return
        db.set_ayar("varsayilan_yazici", secili.text())
        basarili = 0
        for yol in self.pdf_yollari:
            if pdf_yazdir(yol, secili.text()):
                basarili += 1
        if basarili:
            QMessageBox.information(
                self, "Yazdırma",
                f"{basarili}/{len(self.pdf_yollari)} belge yazıcıya gönderildi.")
            self.accept()
        else:
            QMessageBox.warning(
                self, "Yazdırılamadı",
                "Belgeler yazıcıya gönderilemedi.\n"
                "PDF'leri açıp Ctrl+P ile yazdırabilirsiniz.")

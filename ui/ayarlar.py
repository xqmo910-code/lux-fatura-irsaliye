"""Firma Bilgileri: ilk açılış sihirbazı + Ayarlar sekmesi (aynı form)."""
import os
import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QTextEdit, QVBoxLayout, QWidget)

from core import db


class FirmaForm(QWidget):
    """Firma bilgileri giriş formu. Sihirbaz ve Ayarlar sekmesi bunu ortak kullanır."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.logo_yolu = ""
        form = QFormLayout()
        self.unvan = QLineEdit()
        self.vergi_no = QLineEdit()
        self.vergi_no.setPlaceholderText("10 haneli vergi numarası")
        self.vergi_dairesi = QLineEdit()
        self.adres = QTextEdit()
        self.adres.setFixedHeight(70)
        self.telefon = QLineEdit()
        self.email = QLineEdit()
        self.iban = QLineEdit()
        self.iban.setPlaceholderText("TR ile başlamalı")
        form.addRow("Firma Unvanı:", self.unvan)
        form.addRow("Vergi No:", self.vergi_no)
        form.addRow("Vergi Dairesi:", self.vergi_dairesi)
        form.addRow("Adres:", self.adres)
        form.addRow("Telefon:", self.telefon)
        form.addRow("E-posta:", self.email)
        form.addRow("IBAN:", self.iban)
        self.logo_preview = QLabel()
        self.logo_preview.setFixedSize(120, 60)
        self.logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_preview.setStyleSheet("border:1px solid #D1D5DB;")
        logo_btn = QPushButton("Logo Seç (PNG/JPG)")
        logo_btn.setMinimumHeight(48)
        logo_btn.clicked.connect(self._logo_sec)
        logo_row = QHBoxLayout()
        logo_row.addWidget(self.logo_preview)
        logo_row.addWidget(logo_btn)
        form.addRow("Logo:", logo_row)
        self.setLayout(form)
        self.yukle()

    def yukle(self):
        firma = db.get_firma()
        self.unvan.setText(firma.get("unvan", ""))
        self.vergi_no.setText(firma.get("vergi_no", ""))
        self.vergi_dairesi.setText(firma.get("vergi_dairesi", ""))
        self.adres.setPlainText(firma.get("adres", ""))
        self.telefon.setText(firma.get("telefon", ""))
        self.email.setText(firma.get("email", ""))
        self.iban.setText(firma.get("iban", ""))
        self.logo_yolu = firma.get("logo_yolu", "") or ""
        self._logo_goster()

    def _logo_sec(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Logo Seç", "", "Resim (*.png *.jpg *.jpeg)")
        if yol:
            self.logo_yolu = yol
            self._logo_goster()

    def _logo_goster(self):
        if self.logo_yolu and os.path.exists(self.logo_yolu):
            pix = QPixmap(self.logo_yolu)
            if not pix.isNull():
                self.logo_preview.setPixmap(pix.scaled(120, 60, Qt.AspectRatioMode.KeepAspectRatio))
                return
        self.logo_preview.setText("Logo yok")

    def degerler(self):
        return {
            "unvan": self.unvan.text().strip(),
            "vergi_no": self.vergi_no.text().strip(),
            "vergi_dairesi": self.vergi_dairesi.text().strip(),
            "adres": self.adres.toPlainText().strip(),
            "telefon": self.telefon.text().strip(),
            "email": self.email.text().strip(),
            "iban": self.iban.text().strip().replace(" ", ""),
            "logo_yolu": self.logo_yolu,
        }

    def dogrula(self, degerler):
        """(ok, hata) döner. Vergi No SADECE 10 hane rakam olabilir."""
        if not degerler["unvan"]:
            return False, "Firma unvanı boş olamaz."
        if not re.fullmatch(r"\d{10}", degerler["vergi_no"]):
            return False, "Vergi No sadece 10 haneli rakam olmalı."
        iban = degerler["iban"]
        if iban and not iban.upper().startswith("TR"):
            return False, "IBAN TR ile başlamalı."
        return True, ""

    def kaydet(self):
        degerler = self.degerler()
        ok, hata = self.dogrula(degerler)
        if not ok:
            QMessageBox.warning(self, "Bilgi Eksik", hata)
            return False
        db.set_firma(degerler)
        return True


class FirmaDialog(QDialog):
    """İlk açılış sihirbazı: Kaydetmeden kapanmaz (main.py döngüsüyle kilitlenir)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Firma Bilgileri")
        self.setMinimumSize(560, 480)
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Başlamak için firma bilgilerini yaz."))
        self.form = FirmaForm()
        layout.addWidget(self.form)
        btn = QPushButton("Kaydet")
        btn.setMinimumHeight(48)
        btn.clicked.connect(self._kaydet)
        layout.addWidget(btn)
        self.setLayout(layout)

    def _kaydet(self):
        if self.form.kaydet():
            self.accept()


class AyarlarWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Firma Bilgileri", objectName="sekme_baslik"))
        self.form = FirmaForm()
        layout.addWidget(self.form)
        self.kdv_dahil = QCheckBox("Birim fiyatlar KDV dahildir")
        self.kdv_dahil.setMinimumHeight(48)
        layout.addWidget(self.kdv_dahil)
        layout.addWidget(QLabel("Varsayılan yazıcı:"))
        self.yazici_kutu = QComboBox()
        self.yazici_kutu.setMinimumHeight(48)
        layout.addWidget(self.yazici_kutu)
        self.lisans_bilgi = QLabel("")
        layout.addWidget(self.lisans_bilgi)
        lisans_btn = QPushButton("Lisansı Değiştir")
        lisans_btn.setMinimumHeight(48)
        lisans_btn.clicked.connect(self._lisans_degisti)
        layout.addWidget(lisans_btn)
        btn = QPushButton("Kaydet")
        btn.setMinimumHeight(48)
        btn.clicked.connect(self._kaydet)
        layout.addWidget(btn)
        self.setLayout(layout)

    def _kaydet(self):
        if self.form.kaydet():
            db.set_ayar("kdv_dahil", "1" if self.kdv_dahil.isChecked() else "0")
            secili = self.yazici_kutu.currentData()
            if secili:
                db.set_ayar("varsayilan_yazici", secili)
            QMessageBox.information(self, "Kaydedildi", "Firma bilgileri kaydedildi.")

    def _lisans_degisti(self):
        from ui.lisans_pencere import LisansDialog
        if LisansDialog(self).exec() == QDialog.DialogCode.Accepted:
            self.tazele()

    def tazele(self):
        self.form.yukle()
        self.kdv_dahil.setChecked(db.get_ayar("kdv_dahil", "0") == "1")
        from core.yazdir import yazicilari_listele
        self.yazici_kutu.clear()
        kayitli = db.get_ayar("varsayilan_yazici", "")
        for ad in yazicilari_listele():
            self.yazici_kutu.addItem(ad, ad)
            if ad == kayitli:
                self.yazici_kutu.setCurrentIndex(self.yazici_kutu.count() - 1)
        from core import lisans as _lisans
        cache = _lisans.lisans_cache()
        self.lisans_bilgi.setText(f"Lisans bitişi: {cache['bitis'] or '-'}")

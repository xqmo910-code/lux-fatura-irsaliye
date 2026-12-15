"""Belge Bas ekranı: tek panel, 2 kart (Fatura / İrsaliye), dev BAS butonu.

Not: Yazdırma, BAS sonrası açılan "Yazıcıya Gönder" butonuyla yapılır
(Windows sistem yazdırması). Program PDF üretir; yazıcıya gönderim
sistem üzerinden olur."""
import os
import re
from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QVBoxLayout, QWidget)

from core import db
from core.paths import PDF_OUTPUT
from core.pdf.fatura import uret_fatura
from core.pdf.irsaliye import uret_irsaliye
from core.pdf.ubl import uret_ubl


class SecimKarti(QFrame):
    """Tıklanınca kenarı mavi olan büyük kart."""

    def __init__(self, baslik, parent=None):
        super().__init__(parent)
        self.secili = False
        self.setMinimumHeight(120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout()
        label = QLabel(baslik)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size:18pt; font-weight:bold;")
        layout.addWidget(label)
        self.setLayout(layout)
        self._stil()

    def _stil(self):
        if self.secili:
            self.setStyleSheet("border:3px solid #2563EB; border-radius:8px; background:#EFF6FF;")
        else:
            self.setStyleSheet("border:1px solid #D1D5DB; border-radius:8px; background:#FFFFFF;")

    def mousePressEvent(self, event):
        self.secili = not self.secili
        self._stil()
        if hasattr(self.parent(), "_kart_degisti"):
            self.parent()._kart_degisti()
        super().mousePressEvent(event)


def _dosya_adi(siparis_no):
    return re.sub(r"[^0-9A-Za-zçÇğĞıİöÖşŞüÜ\-_]", "_", str(siparis_no))


def _bos_yol(yol):
    """Dosya varsa üzerine yazma: _2, _3... ekler."""
    if not yol.exists():
        return yol
    stem, suf = yol.stem, yol.suffix
    i = 2
    while (yol.parent / f"{stem}_{i}{suf}").exists():
        i += 1
    return yol.parent / f"{stem}_{i}{suf}"


def _klasor_ac(yol):
    """Windows: Explorer ile klasörü açar."""
    os.startfile(str(yol))


class BelgeBasWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.siparisler = []
        layout = QVBoxLayout()
        self.sayac = QLabel("0 sipariş seçildi")
        self.sayac.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sayac.setStyleSheet("font-size:14pt;")
        layout.addWidget(self.sayac)
        kartlar = QHBoxLayout()
        self.kart_fatura = SecimKarti("Fatura")
        self.kart_irsaliye = SecimKarti("İrsaliye")
        kartlar.addWidget(self.kart_fatura)
        kartlar.addWidget(self.kart_irsaliye)
        layout.addLayout(kartlar)
        self.bas_btn = QPushButton("BAS")
        self.bas_btn.setMinimumHeight(64)
        self.bas_btn.setStyleSheet("font-size:16pt; font-weight:bold;")
        self.bas_btn.clicked.connect(self.bas)
        layout.addWidget(self.bas_btn)
        self.ozet = QLabel("")
        self.ozet.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.ozet)
        self.setLayout(layout)
        self._guncelle()

    def set_siparisler(self, siparisler):
        self.siparisler = list(siparisler)
        self._guncelle()

    def _kart_degisti(self):
        self._guncelle()

    def _guncelle(self):
        n = len(self.siparisler)
        self.sayac.setText(f"{n} sipariş seçildi")
        f = n if self.kart_fatura.secili else 0
        i = n if self.kart_irsaliye.secili else 0
        self.ozet.setText(f"{n} sipariş için {f} fatura + {i} irsaliye PDF'i oluşturulacak")

    def bas(self):
        if not db.firma_complete():
            QMessageBox.warning(self, "Firma Bilgisi", "Önce firma bilgini bir kere yaz")
            return
        if not self.siparisler:
            QMessageBox.information(self, "Sipariş Yok", "Önce Siparişler ekranından sipariş seç.")
            return
        if not (self.kart_fatura.secili or self.kart_irsaliye.secili):
            QMessageBox.information(self, "Belge Seç", "Fatura veya İrsaliye kartlarından birini seç.")
            return
        firma = db.get_firma()
        simdi = datetime.now()
        hedef_klasor = PDF_OUTPUT / f"{simdi.year:04d}" / f"{simdi.month:02d}"
        hedef_klasor.mkdir(parents=True, exist_ok=True)
        olusan = []
        hatalar = []
        for s in self.siparisler:
            try:
                ad = _dosya_adi(s.get("siparis_no", "siparis"))
                if self.kart_fatura.secili:
                    belge_no = db.next_belge_no("FTR", simdi.year)
                    yol = _bos_yol(hedef_klasor / f"{ad}_fatura.pdf")
                    uret_fatura(s, firma, yol, belge_no=belge_no)
                    db.add_belge_log(s.get("siparis_no", ""), "Fatura", belge_no, yol)
                    olusan.append(str(yol))
                    xml_yol = _bos_yol(hedef_klasor / f"{ad}_fatura.xml")
                    uret_ubl(s, firma, xml_yol, belge_no=belge_no)
                    db.add_belge_log(s.get("siparis_no", ""), "Fatura XML", belge_no, xml_yol)
                if self.kart_irsaliye.secili:
                    belge_no = db.next_belge_no("IRS", simdi.year)
                    yol = _bos_yol(hedef_klasor / f"{ad}_irsaliye.pdf")
                    uret_irsaliye(s, firma, yol, belge_no=belge_no)
                    db.add_belge_log(s.get("siparis_no", ""), "İrsaliye", belge_no, yol)
                    olusan.append(str(yol))
                if s.get("id"):
                    db.update_durum(s["id"], "Basıldı")
            except Exception as e:
                hatalar.append(f"{s.get('siparis_no', '?')}: {e}")
        if hatalar:
            QMessageBox.warning(self, "Bazı Belgeler Oluşmadı",
                                "\n".join(hatalar[:5]) + (f"\n... (+{len(hatalar)-5} daha)" if len(hatalar) > 5 else ""))
        self._basari_dialog(len(olusan), hedef_klasor, olusan)

    def _basari_dialog(self, adet, klasor, pdf_yollari):
        dlg = QDialog(self)
        dlg.setWindowTitle("Hazır")
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Tamam, {adet} belge hazır."))
        layout.addWidget(QLabel("Yazdırmak için 'Yazıcıya Gönder'e basabilir veya PDF'yi açıp Ctrl+P'ye basabilirsiniz."))
        satir = QHBoxLayout()
        klasor_btn = QPushButton("Klasörü Aç")
        klasor_btn.setMinimumHeight(48)
        klasor_btn.clicked.connect(lambda: _klasor_ac(klasor))
        yazici_btn = QPushButton("Yazıcıya Gönder")
        yazici_btn.setMinimumHeight(48)
        yazici_btn.clicked.connect(lambda: self._yazdirma_ac(pdf_yollari))
        kapat = QPushButton("Kapat")
        kapat.setMinimumHeight(48)
        kapat.clicked.connect(dlg.accept)
        satir.addWidget(klasor_btn)
        satir.addWidget(yazici_btn)
        satir.addWidget(kapat)
        layout.addLayout(satir)
        dlg.setLayout(layout)
        dlg.exec()

    def _yazdirma_ac(self, pdf_yollari):
        from ui.yazdir import YazdirPencere
        YazdirPencere(pdf_yollari, self).exec()

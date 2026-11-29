"""Belge Bas ekranı: tek panel, 2 kart (Fatura / İrsaliye), dev BAS butonu."""
import ctypes
import os
import re
from datetime import datetime

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
from PyQt6.QtWidgets import (QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)

from core import db
from core.paths import PDF_OUTPUT
from core.pdf.fatura import uret_fatura
from core.pdf.irsaliye import uret_irsaliye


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


def _shell_print(yol):
    """Windows: PDF'yi varsayılan yazıcıya gönderir. Dönüş: ShellExecuteW sonucu (>32 = OK)."""
    import ctypes
    return int(ctypes.windll.shell32.ShellExecuteW(None, "print", str(yol), None, None, 0))


def _shell_printto(yol, yazici):
    """Windows: belirli yazıcıya gönderir ('printto' fiili). Dönüş: ShellExecuteW sonucu."""
    import ctypes
    return int(ctypes.windll.shell32.ShellExecuteW(None, "printto", str(yol), str(yazici), None, 0))


class _PRINTER_INFO_5W(ctypes.Structure):
    _fields_ = [("pPrinterName", ctypes.c_wchar_p), ("pPortName", ctypes.c_wchar_p),
                ("Attributes", ctypes.c_ulong)]


def _yazicilar_api():
    """Windows API ile kurulu yazıcıları listeler (EnumPrintersW, seviye 5)."""
    try:
        from ctypes import wintypes
        fn = ctypes.windll.winspool.EnumPrintersW
        fn.argtypes = [wintypes.DWORD, wintypes.LPWSTR, wintypes.DWORD,
                       wintypes.LPBYTE, wintypes.DWORD, wintypes.LPDWORD, wintypes.LPDWORD]
        fn.restype = wintypes.BOOL
        bayrak = 0x00000002 | 0x00000008  # LOCAL | CONNECTIONS
        bayt = wintypes.DWORD(0)
        donus = wintypes.DWORD(0)
        fn(bayrak, None, 5, None, 0, ctypes.byref(bayt), ctypes.byref(donus))
        if not bayt.value:
            return []
        buf = ctypes.create_string_buffer(bayt.value)
        if not fn(bayrak, None, 5, buf, bayt.value, ctypes.byref(bayt), ctypes.byref(donus)):
            return []
        sayi = donus.value or (bayt.value // ctypes.sizeof(_PRINTER_INFO_5W))
        dizi = (_PRINTER_INFO_5W * sayi).from_buffer(buf)
        return [dizi[i].pPrinterName for i in range(sayi) if dizi[i].pPrinterName]
    except Exception:
        return []


def _yazicilar_kayit():
    """Yedek yöntem: kayıt defterinden yazıcı adlarını okur."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Print\Printers") as anahtar:
            adlar = []
            i = 0
            while True:
                try:
                    adlar.append(winreg.EnumKey(anahtar, i))
                except OSError:
                    break
                i += 1
            return [a for a in adlar if a]
    except Exception:
        return []


def _yazicilar():
    """Kurulu yazıcılar: API + kayıt defteri birleşimi (tekrarlar temizlenir)."""
    gorulen = []
    for ad in _yazicilar_api() + _yazicilar_kayit():
        if ad and ad not in gorulen:
            gorulen.append(ad)
    return gorulen


def _varsayilan_yazici():
    """Varsayılan yazıcının adı, yoksa None."""
    try:
        from ctypes import wintypes
        fn = ctypes.windll.winspool.GetDefaultPrinterW
        fn.argtypes = [wintypes.LPWSTR, wintypes.LPDWORD]
        fn.restype = wintypes.BOOL
        boyut = wintypes.DWORD(0)
        fn(None, ctypes.byref(boyut))
        if not boyut.value:
            return None
        buf = ctypes.create_unicode_buffer(boyut.value)
        if fn(buf, ctypes.byref(boyut)):
            return buf.value or None
    except Exception:
        pass
    return None


class KopyaDialog(QDialog):
    """'Kaç kopya?' sorusu. Kağıt boyutu otomatik (A4), sayfa seçimi yok."""

    def __init__(self, belge_sayisi, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Yazdırma")
        self.setMinimumSize(420, 220)
        self.belge_sayisi = belge_sayisi
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"{belge_sayisi} belge yazdırılacak."))
        layout.addWidget(QLabel("Kağıt boyutu otomatik (A4)."))
        form = QFormLayout()
        self.kopya = QSpinBox()
        self.kopya.setRange(1, 99)
        self.kopya.setValue(1)
        self.kopya.setMinimumHeight(48)
        form.addRow("Kaç kopya?", self.kopya)
        layout.addLayout(form)
        layout.addWidget(QLabel("Yazıcıyı sonraki pencereden seçin."))
        self.toplam = QLabel("")
        layout.addWidget(self.toplam)
        self.kopya.valueChanged.connect(self._toplam_guncelle)
        self._toplam_guncelle()
        satir = QHBoxLayout()
        vazgec = QPushButton("Vazgeç")
        vazgec.setMinimumHeight(48)
        vazgec.clicked.connect(self.reject)
        basla = QPushButton("Yazdır")
        basla.setMinimumHeight(48)
        basla.clicked.connect(self.accept)
        satir.addWidget(vazgec)
        satir.addWidget(basla)
        layout.addLayout(satir)
        self.setLayout(layout)

    def _toplam_guncelle(self):
        self.toplam.setText(f"Toplam {self.belge_sayisi * self.kopya.value()} sayfa basılacak.")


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
        for s in self.siparisler:
            ad = _dosya_adi(s.get("siparis_no", "siparis"))
            if self.kart_fatura.secili:
                belge_no = db.next_belge_no("FTR", simdi.year)
                yol = hedef_klasor / f"{ad}_fatura.pdf"
                uret_fatura(s, firma, yol, belge_no=belge_no)
                db.add_belge_log(s.get("siparis_no", ""), "Fatura", belge_no, yol)
                olusan.append(str(yol))
            if self.kart_irsaliye.secili:
                belge_no = db.next_belge_no("IRS", simdi.year)
                yol = hedef_klasor / f"{ad}_irsaliye.pdf"
                uret_irsaliye(s, firma, yol, belge_no=belge_no)
                db.add_belge_log(s.get("siparis_no", ""), "İrsaliye", belge_no, yol)
                olusan.append(str(yol))
            if s.get("id"):
                db.update_durum(s["id"], "Basıldı")
        self._basari_dialog(len(olusan), hedef_klasor, olusan)

    def _basari_dialog(self, adet, klasor, pdf_yollar):
        dlg = QDialog(self)
        dlg.setWindowTitle("Hazır")
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Tamam, {adet} belge hazır."))
        satir = QHBoxLayout()
        klasor_btn = QPushButton("Klasörü Aç")
        klasor_btn.setMinimumHeight(48)
        klasor_btn.clicked.connect(lambda: _klasor_ac(klasor))
        yazici_btn = QPushButton("Yazıcıya Gönder")
        yazici_btn.setMinimumHeight(48)
        yazici_btn.clicked.connect(lambda: self._kopya_sor_ve_yazdir(pdf_yollar))
        kapat = QPushButton("Kapat")
        kapat.setMinimumHeight(48)
        kapat.clicked.connect(dlg.accept)
        satir.addWidget(klasor_btn)
        satir.addWidget(yazici_btn)
        satir.addWidget(kapat)
        layout.addLayout(satir)
        dlg.setLayout(layout)
        dlg.exec()

    def _kopya_sor_ve_yazdir(self, pdf_yollar):
        dlg = KopyaDialog(len(pdf_yollar), self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        self._yazdir(pdf_yollar, dlg.kopya.value())

    def _yazdir_qt(self, pdf_yollar, kopya):
        """Gerçek yazdırma: Windows yazdırma diyaloğu + PDF sayfalarını yazıcıya çizme.
        Dönüş: True = yazdırıldı, False = kullanıcı vazgeçti."""
        import pymupdf
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dlg = QPrintDialog(printer, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False
        painter = QPainter()
        if not painter.begin(printer):
            raise RuntimeError("Windows yazdırma başlatılamadı")
        try:
            ilk = True
            for yol in pdf_yollar:
                for _ in range(kopya):
                    doc = pymupdf.open(str(yol))
                    for sayfa in doc:
                        pix = sayfa.get_pixmap(dpi=200)
                        img = QImage.fromData(pix.tobytes("png"))
                        if img.isNull():
                            continue
                        if not ilk:
                            printer.newPage()
                        ilk = False
                        painter.drawImage(QRectF(printer.pageRect(QPrinter.Unit.Point)), img,
                                          QRectF(img.rect()),
                                          Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation)
                    doc.close()
        finally:
            painter.end()
        return True

    def _yazdir(self, pdf_yollar, kopya=1, yazici=None):
        """Önce Windows yazdırma diyaloğu (QPrintDialog) ile yazdırır.
        Olmazsa ShellExecute yedeğine düşer, en son PDF'yi açar (Ctrl+P)."""
        kopya = max(1, int(kopya))
        try:
            if self._yazdir_qt(pdf_yollar, kopya):
                return
            return  # kullanıcı vazgeçti
        except Exception as hata:
            QMessageBox.warning(self, "Yazdırılamadı",
                                f"Yazdırma başarısız: {hata}\n"
                                "PDF açılıyor; oradan Ctrl+P ile yazdırabilirsiniz.")
            try:
                os.startfile(str(pdf_yollar[0]))
            except Exception:
                pass
            return

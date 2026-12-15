"""Windows yazdırma: yazıcı listeleme + ShellExecute ile PDF yazdırma.

Yeni bağımlılık yok; sadece PyQt6 + Windows yerel API'leri kullanılır.
Not: QPdfDocument/QPrinter ile uygulama içinden göndermek yerine sistem
yazdırma (ShellExecute) kullanılıyor — sebep: PyQt6 pip paketinde QtPdf
modülü yok, PDF render için harici kütüphane gerektirmemek için sistem
yazdırma tercih edildi.
"""
import os
from pathlib import Path


def yazicilari_listele():
    """Windows'ta kurulu yazıcıların adlarını döner.

    QPrinterInfo.availablePrinters() GUI uygulaması açıkken çağrılmalı;
    uygulama yoksa / yazıcı yoksa boş liste döner.
    """
    try:
        from PyQt6.QtPrintSupport import QPrinterInfo
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None:
            return []
        return [p.printerName() for p in QPrinterInfo.availablePrinters()]
    except Exception:
        return []


def pdf_yazdir(pdf_yolu, yazici=None):
    """PDF'yi yazıcıya gönderir (yazici verilirse o yazıcıya 'printto').

    Dönüş: True = gönderildi, False = gönderilemedi / dosya yok.
    Crash vermez.
    """
    try:
        if not Path(str(pdf_yolu)).exists():
            return False
        import ctypes
        if yazici:
            h = ctypes.windll.shell32.ShellExecuteW(
                None, "printto", str(pdf_yolu), str(yazici), None, 0)
            if int(h) > 32:
                return True
        h = ctypes.windll.shell32.ShellExecuteW(
            None, "print", str(pdf_yolu), None, None, 0)
        if int(h) > 32:
            return True
        # Fallback: os.startfile ile "print" işlemi
        try:
            os.startfile(str(pdf_yolu), "print")
            return True
        except Exception:
            return False
    except Exception:
        return False

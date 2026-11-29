#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UI ekran görüntüleri: sahte firma + siparişlerle 4 pencereyi PNG olarak kaydeder.
Çıktı: ui_goruntuleri/*.png (proje kökünde). Gerçek veriye dokunmaz (sandbox HOME).
Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/ekran_goruntusu.py
"""
import os
import shutil
import sys
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
SANDBOX = PROJE / "test" / f"sandbox_{Path(__file__).stem}"
CIKTI = PROJE / "ui_goruntuleri"

os.environ["LOCALAPPDATA"] = str(SANDBOX / "AppData" / "Local")
os.environ["APPDATA"] = str(SANDBOX / "AppData" / "Roaming")
os.environ["USERPROFILE"] = str(SANDBOX)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(PROJE))

from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from core import db  # noqa: E402
from core.paths import ensure_dirs  # noqa: E402

if SANDBOX.exists():
    shutil.rmtree(SANDBOX)
SANDBOX.mkdir(parents=True)
CIKTI.mkdir(exist_ok=True)
ensure_dirs()
db.init_db()

db.set_firma({
    "unvan": "Örnek Ticaret Ltd. Şti.",
    "vergi_no": "1234567890",
    "vergi_dairesi": "Kadıköy Vergi Dairesi",
    "adres": "Örnek Cad. No:12\nKadıköy / İstanbul",
    "telefon": "0216 000 00 00",
    "email": "info@ornek.com",
    "iban": "TR33000000000000000000000000",
    "logo_yolu": "",
})
ornekler = [
    ("SIP-001", "2026-11-29", "Kahve 500g", 10, 250.0, "Ayşe Yılmaz", "1234567890"),
    ("SIP-002", "2026-11-29", "Kuru Fasulye 1kg", 5, 89.9, "Mehmet Demir", "0987654321"),
    ("SIP-003", "2026-11-30", "Zeytinyağı 1L", 20, 420.0, "Fatma Kaya", "1112223334"),
    ("SIP-004", "2026-11-30", "Bal 750g", 3, 310.5, "Ali Veli", "5554443332"),
    ("SIP-005", "2026-12-01", "Reçel 380g", 8, 120.0, "Zeynep Arslan", "9998887776"),
]
for no, tarih, urun, adet, fiyat, musteri, vergi in ornekler:
    db.add_siparis({"siparis_no": no, "tarih": tarih, "urun_adi": urun, "adet": adet,
                    "birim_fiyat": fiyat, "musteri_ad": musteri, "vergi_no": vergi,
                    "musteri_adres": "Örnek Mah. No:1", "musteri_telefon": "0500 000 00 00"})


def kaydet(widget, ad):
    widget.show()
    app.processEvents()
    yol = CIKTI / ad
    widget.grab().save(str(yol))
    print("kaydedildi:", yol, yol.stat().st_size, "bayt")


# 0) Lisans penceresi
from ui.lisans_pencere import LisansDialog  # noqa: E402
from ui.main_window import MainWindow, STIL  # noqa: E402

app.setStyleSheet(STIL)
ldlg = LisansDialog()
kaydet(ldlg, "0_lisans.png")
ldlg.close()

# 1) Firma sihirbazı (boş form gibi görünsün diye geçici temizle)
from ui.ayarlar import FirmaDialog  # noqa: E402

dlg = FirmaDialog()
kaydet(dlg, "1_firma_bilgileri.png")
dlg.close()

# 2-4) Ana pencere sekmeleri
pencere = MainWindow()
pencere.siparisler.tazele()
kaydet(pencere, "2_siparisler.png")

pencere.siparisler._secim_degisti(True)
pencere.belge_bas.set_siparisler(pencere.siparisler.secili_siparisler())
pencere.belge_bas.kart_fatura.secili = True
pencere.belge_bas.kart_irsaliye.secili = True
pencere.belge_bas.kart_fatura._stil()
pencere.belge_bas.kart_irsaliye._stil()
pencere.belge_bas._guncelle()
pencere.sekmeler.setCurrentIndex(1)
kaydet(pencere, "3_belge_bas.png")

pencere.sekmeler.setCurrentIndex(2)
kaydet(pencere, "4_ayarlar.png")

pencere.close()
print("BİTTİ:", sorted(p.name for p in CIKTI.glob("*.png")))

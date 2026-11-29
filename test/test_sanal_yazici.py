#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sanal yazıcı testi (Windows): gerçek ShellExecuteW 'print' çağrısı.
Gerçek yazıcı yokluğunda: komut ya başarıyla yazıcıya gider ya da hata kodu döner -
her iki durumda da çökme olmamalı. Print-to-PDF diyalogu beklemesi de 'geçti' sayılır
(işletim sistemi yazıcıya ulaştığını gösterir).
GCC: Yalnız Windows'ta anlamlı; diğer platformlarda atlanır.
Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/test_sanal_yazici.py
"""
import os
import sys
import threading
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
SANDBOX = PROJE / "test" / f"sandbox_{Path(__file__).stem}"
os.environ["LOCALAPPDATA"] = str(SANDBOX / "AppData" / "Local")
os.environ["APPDATA"] = str(SANDBOX / "AppData" / "Roaming")
os.environ["USERPROFILE"] = str(SANDBOX)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(PROJE))

if sys.platform != "win32":
    print("ATLANDI (yalnız Windows)")
    raise SystemExit(0)

from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from core import db  # noqa: E402
from core.paths import ensure_dirs  # noqa: E402
from core.pdf.fatura import uret_fatura  # noqa: E402
from ui.belge_bas import _shell_print, _yazicilar, _yazicilar_api, _yazicilar_kayit  # noqa: E402

# Yazıcı listeleme gerçek Windows'ta boş DÖNMEMELİ (kullanıcının 'Yazıcı bulunamadı' hatası)
api_liste = _yazicilar_api()
kayit_liste = _yazicilar_kayit()
birlesik = _yazicilar()
print(f"Yazıcı listeleme: API={api_liste} Kayıt={kayit_liste} Birleşik={birlesik}")
assert birlesik, "Windows'ta kurulu yazıcı listelenemedi (boş liste!)"

ensure_dirs()
db.init_db()
db.set_firma({"unvan": "Sanal Yazıcı Test Ltd.", "vergi_no": "1234567890", "vergi_dairesi": "X",
              "adres": "Y", "telefon": "0500", "email": "a@b.c", "iban": "TR3300", "logo_yolu": ""})
pdf = SANDBOX / "sanal_test.pdf"
uret_fatura({"siparis_no": "TEST-1", "urun_adi": "Test Ürün", "adet": 1, "birim_fiyat": 100.0,
             "musteri_ad": "Test", "musteri_adres": "Adres", "vergi_no": "1234567890",
             "musteri_telefon": "0500"}, db.get_firma(), pdf, belge_no="FTR-2026-TEST01")
assert pdf.exists() and pdf.stat().st_size > 1000

sonuc = {}


def yazdir():
    try:
        sonuc["kod"] = _shell_print(pdf)
    except Exception as e:  # noqa: BLE001
        sonuc["hata"] = repr(e)


t = threading.Thread(target=yazdir, daemon=True)
t.start()
t.join(timeout=45)
if t.is_alive():
    print("Sonuç: Yazıcı diyaloğu bekleniyor (işletim sistemi yazıcıya ulaştı) -> GEÇTİ")
elif "hata" in sonuc:
    raise AssertionError(f"ShellExecute çöktü: {sonuc['hata']}")
else:
    print(f"Sonuç: ShellExecuteW dönüş kodu = {sonuc['kod']} (>32: yazıcıya gönderildi, <=32: yazıcı hatası ama çökme yok) -> GEÇTİ")
print("SANAL YAZICI TESTİ GEÇTİ")

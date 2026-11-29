#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Düzenle/Sil testleri (DB + diyalog akışı, sunucuya gitmez).
Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/test_duzenle_sil.py
"""
import os
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

PROJE = Path(__file__).resolve().parent.parent
SANDBOX = PROJE / "test" / f"sandbox_{Path(__file__).stem}"
os.environ["LOCALAPPDATA"] = str(SANDBOX / "AppData" / "Local")
os.environ["APPDATA"] = str(SANDBOX / "AppData" / "Roaming")
os.environ["USERPROFILE"] = str(SANDBOX)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(PROJE))

if SANDBOX.exists():
    shutil.rmtree(SANDBOX)
SANDBOX.mkdir(parents=True)

from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

app = QApplication(sys.argv)
from core import db  # noqa: E402
from core.paths import ensure_dirs  # noqa: E402
from ui.siparisler import ManuelEkleDialog, SiparislerWidget  # noqa: E402

ensure_dirs()
db.init_db()

sid = db.add_siparis({"siparis_no": "T-001", "tarih": "2026-11-29", "urun_adi": "Eski Ürün",
                      "adet": 2, "birim_fiyat": 100.0, "musteri_ad": "Ali"})
sid2 = db.add_siparis({"siparis_no": "T-002", "tarih": "2026-11-29", "urun_adi": "Ürün 2",
                       "adet": 1, "birim_fiyat": 50.0, "musteri_ad": "Veli"})
assert sid and sid2

# 1) DB güncelle
assert db.update_siparis(sid, {"siparis_no": "T-001", "tarih": "2026-11-30", "urun_adi": "Yeni Ürün",
                               "adet": 5, "birim_fiyat": 200.0, "musteri_ad": "Ali"})
s = db.get_siparis(sid)
assert s["urun_adi"] == "Yeni Ürün" and s["adet"] == 5 and s["birim_fiyat"] == 200.0, s
print("DB güncelle OK")

# 2) Aynı Sipariş No'ya güncelleme reddedilir (çökme yok)
ok = db.update_siparis(sid, {"siparis_no": "T-002", "urun_adi": "X", "adet": 1, "birim_fiyat": 1.0})
assert ok is False
print("Çakışan No reddi OK")

# 3) Düzenle diyaloğu önceden doldurur
dlg = ManuelEkleDialog(siparis=db.get_siparis(sid))
assert dlg.inputs["urun_adi"].text() == "Yeni Ürün"
assert dlg.inputs["adet"].text() == "5"
print("Diyalog ön-doldurma OK")

# 4) Widget: Sil (onaylı) -> kayıt gider
w = SiparislerWidget()
w.tablo.setCurrentCell(1, 1)  # T-002 satırı (id sırasına göre ikinci)
with patch("ui.siparisler.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
    w._sil(w._aktif_id())
assert db.get_siparis(sid2) is None
assert len(db.list_siparisler()) == 1
print("Sil (onaylı) OK")

# 5) Widget: Sil (red) -> kayıt kalır
with patch("ui.siparisler.QMessageBox.question", return_value=QMessageBox.StandardButton.No):
    w._sil(w._aktif_id())
assert len(db.list_siparisler()) == 1
print("Sil (red) OK")

# 6) Düzenle akışı: diyalogu kabul edip kaydet
s = db.get_siparis(sid)
dlg = ManuelEkleDialog(siparis=s)
dlg.inputs["urun_adi"].setText("Düzenlenmiş Ürün")
with patch.object(ManuelEkleDialog, "accept", return_value=None):
    dlg._kaydet()
assert db.get_siparis(sid)["urun_adi"] == "Düzenlenmiş Ürün"
print("Düzenle akışı OK")

print("DÜZENLE/SİL TESTLERİ GEÇTİ")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lisans testleri (sunucuya gitmez: requests.post mock'lanır).
Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/test_lisans.py
"""
import os
import shutil
import sys
from datetime import datetime, timedelta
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

from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from core import db, lisans  # noqa: E402
from core.paths import ensure_dirs  # noqa: E402

ensure_dirs()
db.init_db()

GECERLI = "ABCD1234-EFGH5678-ABCD1234-EFGH5678"
GELECEK = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
GECMIS = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")


class SahteResp:
    def __init__(self, status_code, json_data):
        self.status_code = status_code
        self._json = json_data

    def json(self):
        return self._json


# 1) Biçim doğrulama
assert lisans.lisans_format_ok(GECERLI)
assert lisans.lisans_format_ok(GECERLI.lower())
assert not lisans.lisans_format_ok("1234")
assert not lisans.lisans_format_ok("ABCD1234-EFGH5678-ABCD1234")  # eksik grup
print("Biçim OK")

# 2) HWID sabit mi?
assert lisans.hwid_uret() == lisans.hwid_uret() and len(lisans.hwid_uret()) >= 10
print("HWID OK:", lisans.hwid_uret()[:20], "...")

# 3) Sunucu 'valid'
with patch("core.lisans.requests.post", return_value=SahteResp(200, {"status": "valid", "data": {"expiryend": GELECEK}})):
    s = lisans.validate(GECERLI)
assert s["sonuc"] == "valid" and s["bitis"] == GELECEK, s
print("validate(valid) OK")

# 4) Sunucu 'invalid'
with patch("core.lisans.requests.post", return_value=SahteResp(200, {"status": "invalid"})):
    s = lisans.validate(GECERLI)
assert s["sonuc"] == "invalid", s
print("validate(invalid) OK")

# 5) Ağ yok
import requests as _rq  # noqa: E402
with patch("core.lisans.requests.post", side_effect=_rq.ConnectionError("yok")):
    s = lisans.validate(GECERLI)
assert s["sonuc"] == "cevrimdisi", s
print("validate(cevrimdisi) OK")

# 6) Önbellek yok -> giriş yok
db.set_ayar("lisans_anahtar", "")
izin, _m = lisans.giris_kontrolu()
assert izin is False
print("Önbellek yok -> giriş YOK OK")

# 7) Önbellek geçerli + çevrimiçi geçerli -> giriş var
lisans.lisans_kaydet(GECERLI, GELECEK)
with patch("core.lisans.requests.post", return_value=SahteResp(200, {"status": "valid", "data": {"expiryend": GELECEK}})):
    izin, _m = lisans.giris_kontrolu()
assert izin is True
print("Önbellek + çevrimiçi geçerli -> giriş VAR OK")

# 8) Önbellek geçerli + çevrimdışı -> giriş var (süre dolmadı)
with patch("core.lisans.requests.post", side_effect=_rq.ConnectionError("yok")):
    izin, m = lisans.giris_kontrolu()
assert izin is True, m
print("Çevrimdışı + süre dolmadı -> giriş VAR OK")

# 9) Önbellek süresi dolmuş -> giriş yok (ağa gitmeden)
lisans.lisans_kaydet(GECERLI, GECMIS)
izin, _m = lisans.giris_kontrolu()
assert izin is False
print("Süre dolmuş -> giriş YOK OK")

# 10) Sunucu geçersiz derse -> giriş yok
lisans.lisans_kaydet(GECERLI, GELECEK)
with patch("core.lisans.requests.post", return_value=SahteResp(200, {"status": "invalid"})):
    izin, _m = lisans.giris_kontrolu()
assert izin is False
print("Sunucu invalid -> giriş YOK OK")

# 11) Pencere: hatalı biçim + geçerli akış (mock ile)
from ui.lisans_pencere import LisansDialog  # noqa: E402

dlg = LisansDialog()
dlg.anahtar.setText("kisa")
dlg._dogrula()
assert "biçimi yanlış" in dlg.durum.text(), dlg.durum.text()
dlg.anahtar.setText(GECERLI)
with patch("core.lisans.requests.post", return_value=SahteResp(200, {"status": "valid", "data": {"expiryend": GELECEK}})):
    dlg._dogrula()
assert lisans.lisans_cache()["anahtar"] == GECERLI
print("Lisans penceresi OK")

print("LİSANS TESTLERİ GEÇTİ")

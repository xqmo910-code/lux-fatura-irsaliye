#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KARMAŞIK + SINIR TESTİ: 20.000 satır, karman çorman Excel.

Karmaşıklıklar:
  - Sütunlar karışık sırada + alışılmadık başlıklar + çöp sütunlar (Açıklama/Kargo)
  - Fiyatlar metin: "1.250,00" / sayısal / "₺250,50" karışık
  - Adet metin "3" veya sayı
  - Tarih: datetime objesi / "2026-11-29" metni / tarih objesi
  - Vergi No sayı hücresi (1234567890.0 float)
  - Tekrar eden Sipariş No (ikincisi atılmalı), boş satırlar, Sipariş No'suz satır
  - Bozuk adet ("abc") -> atlanan satır
  - 500 karakterlik Türkçe/unicode ürün adı, emoji'li müşteri adı

Ölçülenler: Excel üretim süresi, import süresi (DB+tablo), arama, Tümünü Seç (20k),
tek sorgulu toplu seçim süresi, 500 siparişe 1000 PDF süresi, DB/PDF boyutu.

Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/test_karmasik.py
"""
import os
import shutil
import sys
import time
from datetime import date, datetime
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
TEST = PROJE / "test"
SANDBOX = PROJE / "test" / f"sandbox_{Path(__file__).stem}"
VERI = TEST / "verileri"
EXCEL = VERI / "karmasik_20000.xlsx"
SONUC = TEST / "sonuc_karmasik.json"

os.environ["LOCALAPPDATA"] = str(SANDBOX / "AppData" / "Local")
os.environ["APPDATA"] = str(SANDBOX / "AppData" / "Roaming")
os.environ["USERPROFILE"] = str(SANDBOX)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(PROJE))

if SANDBOX.exists():
    shutil.rmtree(SANDBOX)
SANDBOX.mkdir(parents=True)
VERI.mkdir(parents=True, exist_ok=True)

from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox, QDialog  # noqa: E402

app = QApplication(sys.argv)
from core import db  # noqa: E402
from core.paths import PDF_OUTPUT, VERITABANI, ensure_dirs  # noqa: E402

ensure_dirs()
db.init_db()
db.set_firma({"unvan": "Karmaşık Test Ltd.", "vergi_no": "1234567890", "vergi_dairesi": "X",
              "adres": "Y", "telefon": "0500", "email": "a@b.c", "iban": "TR3300", "logo_yolu": ""})

# --- 1) Karmaşık Excel üret ---
from openpyxl import Workbook  # noqa: E402

BASLIKLAR = ["Tel", "Fiyat", "Siparis No", "Aciklama", "Musteri", "Urun", "Miktar", "Kargo", "Tarih", "Vergi", "Adres"]
# sütun indeksleri (0-bazlı): Tel=0 Fiyat=1 SiparisNo=2 Aciklama=3 Musteri=4 Urun=5 Miktar=6 Kargo=7 Tarih=8 Vergi=9 Adres=10
N = 20000
t0 = time.time()
wb = Workbook()
ws = wb.active
ws.append(BASLIKLAR)
UZUN_URUN = ("Ürün ğüşöçıİ " * 40)[:500]
for i in range(1, N + 1):
    fiyat_sec = i % 4
    fiyat = ["1.250,00", 899.9, "₺250,50", 150][fiyat_sec]  # metin/sayı karışık
    tarih_sec = i % 3
    tarih = [datetime(2026, 11, 29), "2026-11-30", date(2026, 12, 1)][tarih_sec]
    urun = UZUN_URUN if i == 42 else f"Ürün {i}"
    musteri = f"Müşteri 🎉 {i}" if i == 7 else f"Müşteri {i}"
    ws.append(["0500 000 00 00", fiyat, f"KARMA-{i:05d}", "çöp açıklama", musteri, urun,
               str(i % 5 + 1) if i % 2 else i % 5 + 1, "KargoX", tarih, 1234567890, "Adres"])
    if i == 100:  # tekrar: aynı sipariş no bir daha
        ws.append(["0500", 10, "KARMA-00100", "tekrar", "Kopya", "Kopya Ürün", 1, "K", "2026-11-29", "1", "A"])
    if i == 200:  # boş satır
        ws.append([None] * 11)
    if i == 300:  # sipariş no yok
        ws.append(["0500", 10, None, "yok", "İsimsiz", "Ürün", 1, "K", "2026-11-29", "1", "A"])
    if i == 400:  # bozuk adet
        ws.append(["0500", 10, "KARMA-BOZUK", "bozuk", "Bozuk", "Ürün", "abc", "K", "2026-11-29", "1", "A"])
wb.save(EXCEL)
print(f"[1] Karmaşık Excel: {N} satır + 4 özel satır, {time.time()-t0:.1f} sn, {EXCEL.stat().st_size/1024:.0f} KB")

# --- 2) Import (eşleme elle doğru sütunlara) ---
from ui.siparisler import SiparislerWidget, SutunEslemeDialog  # noqa: E402

ESLEME = {"siparis_no": 2, "tarih": 8, "urun_adi": 5, "adet": 6, "birim_fiyat": 1,
          "musteri_ad": 4, "vergi_no": 9, "musteri_adres": 10, "musteri_telefon": 0}


def sahte_exec(self):
    for alan, idx in ESLEME.items():
        self.combolar[alan].setCurrentIndex(idx + 1)
    return QDialog.DialogCode.Accepted


SutunEslemeDialog.exec = sahte_exec
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(EXCEL), ""))
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
w = SiparislerWidget()
t0 = time.time()
w._excel_yukle()
sure_import = time.time() - t0
kayit = db.list_siparisler()
# beklenen: 20000 ana kayıt (tekrar+boş+noluk+bozuk = 4 özel satır atlanır, toplam 20004 satırdan)
print(f"[2] Import: {len(kayit)} kayıt, {sure_import:.1f} sn (DB+20k tablo çizimi)")
assert len(kayit) == N, f"beklenen {N}, got {len(kayit)}"
assert not [k for k in kayit if k["siparis_no"] == "KARMA-BOZUK"], "bozuk satır atlanmalıydı"

# --- 3) Karmaşık alan doğrulama ---
k1 = [k for k in kayit if k["siparis_no"] == "KARMA-00004"][0]
assert k1["birim_fiyat"] == 1250.0, k1  # "1.250,00" metni (i%4==0)
k3 = [k for k in kayit if k["siparis_no"] == "KARMA-00002"][0]
assert k3["birim_fiyat"] == 250.5, k3  # "₺250,50" (i%4==2)
k1b = [k for k in kayit if k["siparis_no"] == "KARMA-00001"][0]
assert k1b["tarih"] == "2026-11-30", k1b  # metin tarih
assert k1b["vergi_no"] == "1234567890", k1b  # float hücre -> metin
k42 = [k for k in kayit if k["siparis_no"] == "KARMA-00042"][0]
assert len(k42["urun_adi"]) == 500, len(k42["urun_adi"])
assert "🎉" in [k for k in kayit if k["siparis_no"] == "KARMA-00007"][0]["musteri_ad"]
print("[3] Karmaşık alanlar OK (metin fiyat, datetime, float vergi, 500 karakt. ürün, emoji)")

# --- 4) Sınır: arama + Tümünü Seç (20k) + toplu seçim sorgusu ---
t0 = time.time()
assert len(db.list_siparisler("KARMA-19999")) == 1
print(f"[4a] Arama: {time.time()-t0:.2f} sn")
t0 = time.time()
w._secim_degisti(True)
secili = w.secili_siparisler()
sure_secim = time.time() - t0
assert len(secili) == N, len(secili)
print(f"[4b] Tümünü Seç + toplu sorgu (20k): {sure_secim:.1f} sn")

# --- 5) 500 siparişe 1000 PDF ---
from ui.belge_bas import BelgeBasWidget  # noqa: E402
bb = BelgeBasWidget()
bb.set_siparisler(secili[:500])
bb.kart_fatura.secili = True
bb.kart_irsaliye.secili = True
bb._guncelle()
bb._basari_dialog = lambda adet, klasor, yollar: None
t0 = time.time()
bb.bas()
sure_pdf = time.time() - t0
import glob as _glob  # noqa: E402
pdfs = _glob.glob(str(PDF_OUTPUT / "**" / "*.pdf"), recursive=True)
assert len(pdfs) == 1000, len(pdfs)
print(f"[5] 1000 PDF: {sure_pdf:.1f} sn ({sure_pdf:.0f} ms/PDF), toplam {sum(os.path.getsize(p) for p in pdfs)/1024:.0f} KB")

# --- 6) Boyutlar + örnek PDF metni ---
from pypdf import PdfReader  # noqa: E402
metin = "".join(p.extract_text() or "" for p in PdfReader(sorted(pdfs)[0]).pages)
assert "₺" in metin and "Ürün" in metin, metin[:300]
db_kb = VERITABANI.stat().st_size / 1024
ozet = {"excel_satir": N, "import_sure_sn": round(sure_import, 1), "kayit": len(kayit),
        "secim_sure_sn": round(sure_secim, 1), "pdf_sayisi": len(pdfs), "pdf_sure_sn": round(sure_pdf, 1),
        "db_kb": round(db_kb), "durum": "GEÇTİ"}
SONUC.write_text(__import__("json").dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")
print("[6] DB boyutu:", round(db_kb), "KB | Özet:", ozet)
shutil.rmtree(PDF_OUTPUT, ignore_errors=True)
print("KARMAŞIK + SINIR TESTİ GEÇTİ")

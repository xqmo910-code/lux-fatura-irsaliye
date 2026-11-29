#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEVASA SAHTE VERİ + YÜK TESTİ (tamamı hayali veridir, gerçek veriye dokunmaz).

Çalıştırma:
    source .venv/bin/activate
    python test/test_dev_veri.py            # 5000 Excel + 1000 siparişe 2000 PDF
    python test/test_dev_veri.py --keep     # PDF'leri test/sandbox_home altında bırak

Ne yapar:
  1. Gerçek kullanıcı klasörüne dokunmaz: HOME/XDG, test/sandbox_home altına yönlendirilir.
  2. Hayali firma + Pillow ile hayali logo üretir, DB'ye kaydeder.
  3. test/verileri/fake_siparisler.xlsx: 5000 satır sahte sipariş (Türkçe karakterli).
  4. Gerçek Excel yükleme akışını (SiparislerWidget._excel_yukle) kullanır -> 5000 sipariş.
  5. Aynısını tekrar yükler -> 0 yeni (UNIQUE siparis_no koruması).
  6. Arama filtresi + "Tümünü Seç" (5000) test edilir.
  7. İlk 1000 siparişe Fatura+İrsaliye basılır -> 2000 PDF, süre ölçülür.
  8. PDF sayısı, boyut, belge_log, belge_no tekilliği/sırası, örnek PDF metni (₺/Türkçe/yazıyla toplam) doğrulanır.
  9. Özet test/sonuc.json'a yazılır. --keep verilmezse PDF'ler silinir (yer kaplamasın diye).
"""
import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

# Windows konsolu cp1252'dir; Türkçe yazdırma patlar -> UTF-8'e zorla
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# --- ÖNCE ortamı sandbox'a çevir (core.paths importundan ÖNCE şart) ---
PROJE = Path(__file__).resolve().parent.parent
TEST = PROJE / "test"
SANDBOX = TEST / "sandbox_home"
VERI = TEST / "verileri"
EXCEL = VERI / "fake_siparisler.xlsx"
LOGO = VERI / "fake_logo.png"
SONUC = TEST / "sonuc.json"

parser = argparse.ArgumentParser()
parser.add_argument("--keep", action="store_true", help="Üretilen PDF'leri silme")
parser.add_argument("--excel-sayisi", type=int, default=5000)
parser.add_argument("--pdf-siparis", type=int, default=1000)
args = parser.parse_args()

os.environ["HOME"] = str(SANDBOX)
os.environ["XDG_DATA_HOME"] = str(SANDBOX / ".local/share")
os.environ["XDG_CONFIG_HOME"] = str(SANDBOX / ".config")
# Windows sandbox'ı: platformdirs Windows'ta bu değişkenleri okur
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
from core.paths import PDF_OUTPUT, ensure_dirs  # noqa: E402
from core.pdf.sablonlar import sayi_yaziya  # noqa: E402

ensure_dirs()
db.init_db()

sonuc = {"baslangic": time.strftime("%Y-%m-%d %H:%M:%S")}

# --- 1) Hayali firma + logo ---
from PIL import Image, ImageDraw  # noqa: E402
img = Image.new("RGB", (400, 200), "#2563EB")
d = ImageDraw.Draw(img)
d.text((20, 80), "SAHTE FIRMA", fill="white")
img.save(LOGO)
db.set_firma({
    "unvan": "Hayali Ticaret ğüşöçıİ Ltd. Şti.",
    "vergi_no": "1234567890",
    "vergi_dairesi": "Hayali Vergi Dairesi",
    "adres": "Hayali Cad. No:1\n12345 Hayali/İstanbul",
    "telefon": "0500 000 00 00",
    "email": "sahte@ornek.com",
    "iban": "TR33000000000000000000000000",
    "logo_yolu": str(LOGO),
})
assert db.firma_complete()
print("[1/8] Hayali firma kaydedildi (logo:", LOGO.name, ")")

# --- 2) 5000 satır sahte Excel ---
from openpyxl import Workbook  # noqa: E402
t0 = time.time()
wb = Workbook()
ws = wb.active
ws.append(["Sipariş No", "Tarih", "Ürün Adı", "Adet", "Birim Fiyat", "Müşteri Ad", "Vergi No", "Adres", "Telefon"])
urunler = ["Kahve ğüşöçıİ", "Çay", "Şeker", "Zeytinyağı", "Peynir", "Bal", "Reçel", "Makarna", "Un", "Kuru Fasulye"]
for i in range(1, args.excel_sayisi + 1):
    ws.append([f"FAKE-{i:05d}", "2026-11-29", f"{urunler[i % len(urunler)]} {i}", (i % 9) + 1,
               round(49.9 + (i % 500), 2), f"Hayali Müşteri ğüşöçıİ {i}", "1234567890",
               f"Hayali Mah. No:{i}", "0500 000 00 00"])
wb.save(EXCEL)
sonuc["excel_satir"] = args.excel_sayisi
sonuc["excel_sure_sn"] = round(time.time() - t0, 2)
print(f"[2/8] Sahte Excel üretildi: {args.excel_sayisi} satır ({sonuc['excel_sure_sn']} sn) -> {EXCEL}")

# --- 3) Gerçek Excel yükleme akışı ---
from ui.siparisler import SiparislerWidget, SutunEslemeDialog  # noqa: E402
SutunEslemeDialog.exec = lambda self: QDialog.DialogCode.Accepted  # diyalogu otomatik onayla
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(EXCEL), ""))
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
w = SiparislerWidget()
t0 = time.time()
w._excel_yukle()
sonuc["excel_yukleme_sure_sn"] = round(time.time() - t0, 2)
kayit = db.list_siparisler()
assert len(kayit) == args.excel_sayisi, len(kayit)
print(f"[3/8] Excel -> DB: {len(kayit)} sipariş ({sonuc['excel_yukleme_sure_sn']} sn)")

# --- 4) Aynı Excel'i tekrar yükle -> 0 yeni ---
w._excel_yukle()
assert len(db.list_siparisler()) == args.excel_sayisi
print("[4/8] Tekrar yükleme: 0 yeni sipariş (UNIQUE koruması OK)")

# --- 5) Arama + Tümünü Seç ---
bulunan = db.list_siparisler("FAKE-04999")
assert len(bulunan) == 1 and bulunan[0]["siparis_no"] == "FAKE-04999", bulunan
w._secim_degisti(True)
secili = w.secili_siparisler()
assert len(secili) == args.excel_sayisi, len(secili)
print(f"[5/8] Arama filtresi OK, Tümünü Seç: {len(secili)} sipariş")

# --- 6) 1000 siparişe Fatura+İrsaliye = 2000 PDF ---
from ui.belge_bas import BelgeBasWidget  # noqa: E402
bb = BelgeBasWidget()
bb.set_siparisler(secili[: args.pdf_siparis])
bb.kart_fatura.secili = True
bb.kart_irsaliye.secili = True
bb._guncelle()
print("     özet:", bb.ozet.text())
if "2000" not in bb.ozet.text() and args.pdf_siparis == 1000:
    # özet: "1000 sipariş için 1000 fatura + 1000 irsaliye ..."
    assert "1000 fatura + 1000 irsaliye" in bb.ozet.text(), bb.ozet.text()
bb._basari_dialog = lambda adet, klasor, yollar: None
t0 = time.time()
bb.bas()
sonuc["pdf_sure_sn"] = round(time.time() - t0, 2)
sonuc["pdf_sayisi_beklenen"] = args.pdf_siparis * 2
import glob as _glob  # noqa: E402
pdfs = _glob.glob(str(PDF_OUTPUT / "**" / "*.pdf"), recursive=True)
assert len(pdfs) == sonuc["pdf_sayisi_beklenen"], len(pdfs)
toplam_kb = sum(os.path.getsize(p) for p in pdfs) / 1024
sonuc["pdf_toplam_kb"] = round(toplam_kb, 1)
print(f"[6/8] PDF üretimi: {len(pdfs)} adet, {toplam_kb:.0f} KB, {sonuc['pdf_sure_sn']} sn "
      f"({sonuc['pdf_sure_sn']/len(pdfs)*1000:.0f} ms/PDF)")

# --- 7) Sayaç/log/tekillik ---
loglar = db.list_belge_log()
assert len(loglar) == sonuc["pdf_sayisi_beklenen"], len(loglar)
ftr = sorted(l["belge_no"] for l in loglar if l["belge_tipi"] == "Fatura")
irs = sorted(l["belge_no"] for l in loglar if l["belge_tipi"] == "İrsaliye")
assert ftr[0].endswith("000001") and ftr[-1].endswith(f"{args.pdf_siparis:06d}"), (ftr[0], ftr[-1])
assert len(set(ftr)) == len(ftr) and len(set(irs)) == len(irs)
sonuc["ftr_ilk_son"] = [ftr[0], ftr[-1]]
sonuc["irs_ilk_son"] = [irs[0], irs[-1]]
print(f"[7/8] Belge No: {ftr[0]} .. {ftr[-1]} (tekil, sıralı OK), log: {len(loglar)}")

# --- 8) Örnek PDF metni: ₺ + Türkçe + yazıyla toplam ---
from pypdf import PdfReader  # noqa: E402
ornek = sorted(p for p in pdfs if p.endswith("_fatura.pdf"))[0]
metin = "".join(p.extract_text() or "" for p in PdfReader(ornek).pages)
for bek in ["E-ARŞİV FATURA", "₺", "ğ", "ş", "İ", "Kuruştur", "Bu belge Lux Fatura"]:
    assert bek in metin, f"PDF'te bulunamadı: {bek}"
# FAKE-00001: adet=(1%9)+1=2, fiyat=49.9+1=50.9 -> ara 101.80, KDV 20.36, toplam 122.16 -> kuruşlu yazıyla
assert "On Altı Kuruş" in metin, metin[:600]
print("[8/8] Örnek PDF metni OK (₺, Türkçe, yazıyla toplam)")

sonuc["bitis"] = time.strftime("%Y-%m-%d %H:%M:%S")
sonuc["durum"] = "GEÇTİ"
SONUC.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(sonuc, ensure_ascii=False, indent=2))
if not args.keep:
    shutil.rmtree(PDF_OUTPUT, ignore_errors=True)
    print("PDF'ler yer kaplamasın diye silindi (--keep ile bırakılabilir). Özet:", SONUC)
else:
    print("PDF'ler bırakıldı:", PDF_OUTPUT)
print("DEVASA TEST GEÇTİ")

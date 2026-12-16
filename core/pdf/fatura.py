"""E-Arşiv Fatura PDF'i (ReportLab)."""
from datetime import datetime
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core import db
from core.kdv import etkin_oran, hesapla
from core.pdf.sablonlar import (KENAR, altbilgi, kutu, metin_kacir, para_yaz, stiller, urun_tablosu,
                                ust_bilgi, yaziyle_toplam)


def _belge_tarihi(siparis):
    """Sipariş tarihi varsa onu kullan (geçmiş sipariş bugünden tarihlenmez), yoksa bugün."""
    ham = (siparis.get("tarih") or "").strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(ham, fmt).strftime("%d.%m.%Y")
        except ValueError:
            continue
    return datetime.now().strftime("%d.%m.%Y")


def uret_fatura(siparis, firma, pdf_yolu, belge_no=None):
    pdf_yolu = Path(pdf_yolu)
    pdf_yolu.parent.mkdir(parents=True, exist_ok=True)
    belge_no = belge_no or db.next_belge_no("FTR")
    st = stiller()
    doc = SimpleDocTemplate(str(pdf_yolu), pagesize=A4, leftMargin=KENAR, rightMargin=KENAR,
                            topMargin=KENAR, bottomMargin=18 * mm)
    story = []
    story += ust_bilgi(firma, "E-ARŞİV FATURA", st)
    story.append(Paragraph(f"Belge No: <b>{metin_kacir(belge_no)}</b>", st["normal"]))
    story.append(Paragraph(f"Tarih: {_belge_tarihi(siparis)}", st["normal"]))
    story.append(Paragraph(f"Sipariş No: {metin_kacir(siparis.get('siparis_no',''))}", st["normal"]))
    story.append(Spacer(1, 4 * mm))
    alici = kutu("Alıcı", [siparis.get("musteri_ad", ""), siparis.get("musteri_adres", ""),
                            (f"Vergi No: {siparis.get('vergi_no','')}" if siparis.get("vergi_no") else ""),
                            (f"Telefon: {siparis.get('musteri_telefon','')}" if siparis.get("musteri_telefon") else "")], st)
    story.append(alici)
    story.append(Spacer(1, 4 * mm))
    tablo, ara_toplam = urun_tablosu(siparis, st)
    story.append(tablo)
    story.append(Spacer(1, 3 * mm))
    # KDV oranı: Sabit KDV doluysa hepsi onunla, yoksa satırın kendi oranı (eksikse %1)
    oran = etkin_oran(siparis, db.get_ayar("sabit_kdv", ""))
    genel = ara_toplam  # tutar = adet * birim fiyat (KDV dahil)
    ara_toplam, kdv = hesapla(genel, oran)  # net = tutar/(1+oran/100), kdv = tutar - net
    oran_yazi = str(int(oran)) if float(oran).is_integer() else str(oran).replace(".", ",")
    ozet = Table([
        [Paragraph("Ara Toplam (KDV Hariç)", st["normal"]), Paragraph(para_yaz(ara_toplam), st["normal"])],
        [Paragraph(f"KDV (%{oran_yazi})", st["normal"]), Paragraph(para_yaz(kdv), st["normal"])],
        [Paragraph("<b>Genel Toplam (KDV Dahil)</b>", st["toplam"]), Paragraph(f"<b>{para_yaz(genel)}</b>", st["toplam"])],
    ], colWidths=[110 * mm, 70 * mm])
    ozet.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, HexColor("#1A1A1A")),
    ]))
    story.append(ozet)
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(yaziyle_toplam(genel), st["normal"]))
    doc.build(story, onFirstPage=altbilgi, onLaterPages=altbilgi)
    return str(pdf_yolu), belge_no

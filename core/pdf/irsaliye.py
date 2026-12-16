"""E-İrsaliye PDF'i (ReportLab)."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

from core import db
from core.pdf.sablonlar import KENAR, altbilgi, kutu, metin_kacir, stiller, urun_tablosu, ust_bilgi


def _belge_tarihi(siparis):
    """Sipariş tarihi varsa onu kullan, yoksa bugün."""
    from datetime import datetime as _dt
    ham = (siparis.get("tarih") or "").strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return _dt.strptime(ham, fmt).strftime("%d.%m.%Y")
        except ValueError:
            continue
    return _dt.now().strftime("%d.%m.%Y")


def uret_irsaliye(siparis, firma, pdf_yolu, belge_no=None):
    pdf_yolu = Path(pdf_yolu)
    pdf_yolu.parent.mkdir(parents=True, exist_ok=True)
    belge_no = belge_no or db.next_belge_no("IRS")
    st = stiller()
    doc = SimpleDocTemplate(str(pdf_yolu), pagesize=A4, leftMargin=KENAR, rightMargin=KENAR,
                            topMargin=KENAR, bottomMargin=18 * mm)
    story = []
    story += ust_bilgi(firma, "E-İRSALİYE", st)
    story.append(Paragraph(f"Belge No: <b>{metin_kacir(belge_no)}</b>", st["normal"]))
    story.append(Paragraph(f"Sevk Tarihi: {_belge_tarihi(siparis)}", st["normal"]))
    story.append(Paragraph(f"Sipariş No: {metin_kacir(siparis.get('siparis_no',''))}", st["normal"]))
    story.append(Spacer(1, 4 * mm))
    gonderici = kutu("Gönderici", [firma.get("unvan", ""), firma.get("adres", ""),
                                   (f"Vergi No: {firma.get('vergi_no','')}" if firma.get("vergi_no") else ""),
                                   (f"Telefon: {firma.get('telefon','')}" if firma.get("telefon") else "")], st)
    alici = kutu("Alıcı", [siparis.get("musteri_ad", ""), siparis.get("musteri_adres", ""),
                            (f"Vergi No: {siparis.get('vergi_no','')}" if siparis.get("vergi_no") else ""),
                            (f"Telefon: {siparis.get('musteri_telefon','')}" if siparis.get("musteri_telefon") else "")], st)
    story.append(Table([[gonderici, alici]], colWidths=[90 * mm, 90 * mm]))
    story.append(Spacer(1, 4 * mm))
    tablo, _tutar = urun_tablosu(siparis, st)
    story.append(tablo)
    story.append(Spacer(1, 14 * mm))
    imza = Table([[Paragraph("İrsaliye Eden", st["normal"])],
                  [Paragraph("___________________________", st["normal"])]], colWidths=[90 * mm])
    story.append(imza)
    doc.build(story, onFirstPage=altbilgi, onLaterPages=altbilgi)
    return str(pdf_yolu), belge_no

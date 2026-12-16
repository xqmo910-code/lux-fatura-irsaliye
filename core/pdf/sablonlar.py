"""PDF ortak parçaları: Türkçe sayı->yazı, font, başlık/altbilgi, tablo."""
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, Image as RLImage

MAVI = HexColor("#2563EB")
KOYU = HexColor("#1A1A1A")
GRI = HexColor("#6B7280")
ACIK_GRI = HexColor("#F3F4F6")

PAGE_W, PAGE_H = A4  # 210x297mm
KENAR = 15 * mm

# --- Türkçe sayı -> yazı ---
_BIRLER = ["", "Bir", "İki", "Üç", "Dört", "Beş", "Altı", "Yedi", "Sekiz", "Dokuz"]
_ONLAR = ["", "On", "Yirmi", "Otuz", "Kırk", "Elli", "Altmış", "Yetmiş", "Seksen", "Doksan"]


def _uc_basamak(n):
    parcalar = []
    yuz, kalan = divmod(n, 100)
    on, bir = divmod(kalan, 10)
    if yuz:
        parcalar.append("Yüz" if yuz == 1 else _BIRLER[yuz] + " Yüz")
    if on:
        parcalar.append(_ONLAR[on])
    if bir:
        parcalar.append(_BIRLER[bir])
    return " ".join(parcalar)


def sayi_yaziya(n):
    """Örn: 0 -> 'Sıfır', 1250 -> 'Bin İki Yüz Elli', 1000000 -> 'Bir Milyon',
    2500000000 -> 'İki Milyar Beş Yüz Milyon'"""
    try:
        n = int(round(float(n)))
    except (TypeError, ValueError):
        return "Sıfır"
    if n == 0:
        return "Sıfır"
    if n < 0:
        return "Eksi " + sayi_yaziya(-n)
    parcalar = []
    trilyon, kalan = divmod(n, 1000000000000)
    milyar, kalan = divmod(kalan, 1000000000)
    milyon, kalan = divmod(kalan, 1000000)
    binlik, kalan = divmod(kalan, 1000)
    if trilyon:
        parcalar.append(_uc_basamak(trilyon) + " Trilyon")
    if milyar:
        parcalar.append(_uc_basamak(milyar) + " Milyar")
    if milyon:
        parcalar.append(_uc_basamak(milyon) + " Milyon")
    if binlik:
        parcalar.append("Bin" if binlik == 1 else _uc_basamak(binlik) + " Bin")
    if kalan:
        parcalar.append(_uc_basamak(kalan))
    return " ".join(parcalar)


def yaziyle_toplam(tutar):
    """Örn: 'Yalnız Bin İki Yüz Elli Türk Lirasıdır'
    Kuruş varsa: 'Yalnız Yüz Yirmi İki Lira On Altı Kuruştur'"""
    try:
        tutar = float(tutar or 0)
    except (TypeError, ValueError):
        tutar = 0.0
    lira, kurus = divmod(round(abs(tutar) * 100), 100)
    if kurus:
        return f"Yalnız {sayi_yaziya(lira)} Lira {sayi_yaziya(kurus)} Kuruştur"
    return f"Yalnız {sayi_yaziya(lira)} Türk Lirasıdır"


def para_yaz(tutar):
    """Türkçe para biçimi: 1.250,00 ₺ (Decimal/float ikisini de anlar)"""
    from decimal import Decimal
    try:
        tutar = Decimal(str(tutar)) if tutar is not None else Decimal("0")
    except Exception:
        tutar = Decimal("0")
    s = f"{tutar:,.2f}"  # 1,250.00
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} ₺"


# --- Font sırası (Windows) ---
# 1) Projede gömülü font (assets/fonts) - işletim sisteminden bağımsız, ₺ destekli.
# 2) Windows Arial (hedef işletim sisteminde her zaman var).
_FONT_ADI = None
_FONT_KALIN = None
_ASSETS = Path(__file__).resolve().parents[2] / "assets" / "fonts"
_CANDIDATES = [
    (str(_ASSETS / "DejaVuSans.ttf"), str(_ASSETS / "DejaVuSans-Bold.ttf")),
    ("C:\\Windows\\Fonts\\arial.ttf", "C:\\Windows\\Fonts\\arialbd.ttf"),
]


def _font_destekliyor_mu(path, codepoint=0x20BA):
    """Font ₺ (U+20BA) harfini içeriyor mu? Liberation'da yok, DejaVu'da var."""
    try:
        from reportlab.pdfbase.ttfonts import TTFont as _TT
        face = _TT("tmp_check", path).face
        char_to_glyph = getattr(face, "charToGlyph", None)
        if char_to_glyph is not None:
            return char_to_glyph.get(codepoint, 0) != 0
    except Exception:
        pass
    return True  # kontrol edilemezse dosyayı kabul et


def font_kayit():
    global _FONT_ADI, _FONT_KALIN
    if _FONT_ADI:
        return _FONT_ADI, _FONT_KALIN
    for regular, bold in _CANDIDATES:
        if os.path.exists(regular) and _font_destekliyor_mu(regular):
            try:
                pdfmetrics.registerFont(TTFont("LuxSans", regular))
                if os.path.exists(bold):
                    pdfmetrics.registerFont(TTFont("LuxSans-Bold", bold))
                    pdfmetrics.registerFontFamily("LuxSans", normal="LuxSans", bold="LuxSans-Bold")
                else:
                    pdfmetrics.registerFontFamily("LuxSans", normal="LuxSans", bold="LuxSans")
                _FONT_ADI, _FONT_KALIN = "LuxSans", "LuxSans-Bold" if os.path.exists(bold) else "LuxSans"
                return _FONT_ADI, _FONT_KALIN
            except Exception:
                continue
    # Hiçbiri yoksa yerleşik Helvetica (son çare)
    _FONT_ADI, _FONT_KALIN = "Helvetica", "Helvetica-Bold"
    return _FONT_ADI, _FONT_KALIN


def stiller():
    ad, kalin = font_kayit()
    return {
        "normal": ParagraphStyle("normal", fontName=ad, fontSize=10, leading=14, textColor=KOYU),
        "kucuk": ParagraphStyle("kucuk", fontName=ad, fontSize=8, leading=11, textColor=GRI),
        "baslik": ParagraphStyle("baslik", fontName=kalin, fontSize=16, leading=20, textColor=MAVI),
        "kutu_baslik": ParagraphStyle("kutu_baslik", fontName=kalin, fontSize=10, leading=14, textColor=KOYU),
        "toplam": ParagraphStyle("toplam", fontName=kalin, fontSize=12, leading=16, textColor=KOYU),
    }


def altbilgi(canvas, doc):
    canvas.saveState()
    canvas.setFont(font_kayit()[0], 8)
    canvas.setFillColor(GRI)
    canvas.drawString(KENAR, 10 * mm, "Bu belge Lux Fatura + İrsaliye ile oluşturuldu")
    canvas.drawRightString(PAGE_W - KENAR, 10 * mm, f"Sayfa {doc.page}")
    canvas.restoreState()


def metin_kacir(metin):
    """Kullanıcı metnini ReportLab Paragraph için güvenli hale getirir.
    & < > kaçırılır, satır sonu <br/> olur. Kullanıcı <b> vb. yazamaz."""
    s = str(metin if metin is not None else "")
    _amp = chr(38)  # &
    s = s.replace(_amp, _amp + "amp;").replace("<", _amp + "lt;").replace(">", _amp + "gt;")
    return s.replace("\n", "<br/>")


def ust_bilgi(firma, belge_adi, st):
    """Üstte logo+firma (solda), belge adı (sağda). Flowable listesi döner."""
    sol = []
    logo_yolu = (firma.get("logo_yolu") or "").strip()
    if logo_yolu and os.path.exists(logo_yolu):
        try:
            sol.append(RLImage(logo_yolu, width=40 * mm, height=20 * mm, kind="proportional"))
        except Exception:
            pass
    unvan = firma.get("unvan") or ""
    sol.append(Paragraph(f"<b>{metin_kacir(unvan)}</b>", st["kutu_baslik"]))
    for key in ("adres", "telefon", "email"):
        val = (firma.get(key) or "").strip()
        if val:
            sol.append(Paragraph(metin_kacir(val), st["normal"]))
    tablo = Table([[sol, Paragraph(f"<b>{belge_adi}</b>", st["baslik"])]], colWidths=[120 * mm, 60 * mm])
    tablo.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
    ]))
    return [tablo, Spacer(1, 6 * mm)]


def urun_tablosu(siparis, st):
    adet = int(siparis.get("adet") or 0)
    fiyat = float(siparis.get("birim_fiyat") or 0)
    tutar = adet * fiyat
    veri = [
        [Paragraph("<b>Ürün Adı</b>", st["normal"]), Paragraph("<b>Adet</b>", st["normal"]),
         Paragraph("<b>Birim Fiyat</b>", st["normal"]), Paragraph("<b>Tutar</b>", st["normal"])],
        [Paragraph(metin_kacir(siparis.get("urun_adi")), st["normal"]),
         Paragraph(str(adet), st["normal"]),
         Paragraph(para_yaz(fiyat), st["normal"]),
         Paragraph(para_yaz(tutar), st["normal"])],
    ]
    tablo = Table(veri, colWidths=[80 * mm, 25 * mm, 35 * mm, 40 * mm], repeatRows=1)
    tablo.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACIK_GRI),
        ("GRID", (0, 0), (-1, -1), 0.5, GRI),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]))
    return tablo, tutar


def kutu(baslik, satirlar, st, genislik=85 * mm):
    icerik = [Paragraph(f"<b>{baslik}</b>", st["kutu_baslik"])]
    for s in satirlar:
        if s:
            icerik.append(Paragraph(metin_kacir(s), st["normal"]))
    tablo = Table([[icerik]], colWidths=[genislik])
    tablo.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, GRI),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#FFFFFF")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tablo

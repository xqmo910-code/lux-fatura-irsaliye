"""Satır bazlı KDV oranı: çözümleme, doğrulama ve hesap.

Kurallar:
- Excel'de "KDV Oranı" sütunu (Birim Fiyat ile Tarih arasında).
- Sütun boşsa / eksikse / hiç yoksa varsayılan %1 uygulanır (hata sayılmaz).
- Geçerli yazımlar: 20, 20.0, %20, "18,5" (Türkçe ondalık virgül).
- Oran 0-50 arasında olmalı; %0 (KDV muaf) geçerlidir.
- Anlaşılamazsa (harf vb.) veya aralık dışındaysa (örn. %60):
  "KDV oranı anlaşılamadı, kontrol et" hatası.
- Hesap: net = tutar / (1 + oran/100), kdv = tutar - net.
"""
from decimal import Decimal, ROUND_HALF_UP

VARSAYILAN_KDV = 1.0
KDV_HATA = "KDV oranı anlaşılamadı, kontrol et"
_KURUS = Decimal("0.01")


def kdv_coz(deger):
    """KDV hücresini çözer. Dönüş: (oran, hata_var_mi).

    Boş/eksik -> (1.0, False). Geçersiz -> (None, True).
    """
    if deger is None:
        return VARSAYILAN_KDV, False
    if isinstance(deger, (int, float)):
        oran = float(deger)
    else:
        s = str(deger).strip()
        if s == "":
            return VARSAYILAN_KDV, False
        s = s.replace("%", "").strip().replace(",", ".")
        try:
            oran = float(s)
        except ValueError:
            return None, True
    if oran < 0 or oran > 50:
        return None, True
    return oran, False


def etkin_oran(siparis, sabit_kdv=""):
    """Sabit KDV doluysa o (0-50 arasıysa), yoksa satırın kendi oranı (yoksa %1)."""
    sabit = (sabit_kdv or "").strip().replace("%", "").replace(",", ".")
    if sabit:
        try:
            oran = float(sabit)
            if 0 <= oran <= 50:
                return oran
        except ValueError:
            pass
    oran, hata = kdv_coz(siparis.get("kdv_orani"))
    return VARSAYILAN_KDV if hata else oran


def hesapla(tutar, oran):
    """(net, kdv) Decimal döner: net = tutar / (1 + oran/100), kdv = tutar - net.
    Oran 0-50 dışındaysa kırpılır (sıfıra bölme koruması). Para Decimal ile
    hesaplanır, kuruşa yuvarlanır (float birikim hatası yok)."""
    try:
        oran_d = Decimal(str(oran))
    except Exception:
        oran_d = Decimal(str(VARSAYILAN_KDV))
    oran_d = max(Decimal("0"), min(Decimal("50"), oran_d))
    tutar_d = Decimal(str(tutar))
    net = (tutar_d / (Decimal("1") + oran_d / Decimal("100"))).quantize(_KURUS, rounding=ROUND_HALF_UP)
    kdv = (tutar_d - net).quantize(_KURUS, rounding=ROUND_HALF_UP)
    return net, kdv

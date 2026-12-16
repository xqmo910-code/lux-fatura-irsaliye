"""Lisans doğrulama (Lisans Portalı - temel API, şifrelemesiz).

Akış: İlk girişte lisans anahtarı istenir, sunucuda doğrulanır, bitiş tarihiyle
birlikte kaydedilir. Sonraki girişlerde anahtar tekrar sorulmaz; süre bitince
program lisansı da biter (yeniden anahtar istenir).
"""
import re
import uuid
from datetime import datetime

import requests

from core import db
from core.lisans_config import API_TOKEN, API_URL, APP_NAME, USER_ID

_LISANS_RE = re.compile(r"^[A-Z0-9]{8}(-[A-Z0-9]{8}){3}$")


def hwid_uret():
    """Makine kimliği (HWID). Windows: kayıt defterindeki MachineId (sabit)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\SQMClient") as k:
            deger, _ = winreg.QueryValueEx(k, "MachineId")
        if deger:
            return str(deger).strip()
    except Exception:
        pass
    # Kayıt defteri okunamazsa sabit yedek kimlik (aynı makinede aynı kalır)
    return f"{uuid.getnode():012X}-{uuid.uuid5(uuid.NAMESPACE_DNS, 'lux-fatura').hex[:8]}"


def lisans_format_ok(anahtar):
    return bool(_LISANS_RE.match((anahtar or "").strip().upper()))


def validate(anahtar, hwid=None, timeout=10):
    """Sunucuda doğrular. Döner: {sonuc: valid|invalid|error|cevrimdisi, mesaj, bitis}
    sonuc 'cevrimdisi' ise ağ yok demektir (önbellek geçerli sayılabilir)."""
    hwid = hwid or hwid_uret()
    try:
        resp = requests.post(API_URL, json={
            "user_id": USER_ID,
            "api_token": API_TOKEN,
            "application_name": APP_NAME,
            "action": "validate",
            "license": (anahtar or "").strip().upper(),
            "hwid": hwid,
        }, timeout=timeout)
    except requests.RequestException as e:
        return {"sonuc": "cevrimdisi", "mesaj": f"Sunucuya ulaşılamadı: {e}", "bitis": None}
    try:
        data = resp.json()
    except ValueError:
        return {"sonuc": "error", "mesaj": f"Sunucu hatası (HTTP {resp.status_code})", "bitis": None}
    durum = data.get("status")
    if durum == "valid":
        veri = data.get("data") or {}
        return {"sonuc": "valid", "mesaj": "Lisans geçerli.", "bitis": veri.get("expiryend")}
    if durum == "invalid":
        return {"sonuc": "invalid", "mesaj": "Lisans geçersiz, süresi dolmuş veya bu bilgisayara kayıtlı değil.", "bitis": None}
    return {"sonuc": "error", "mesaj": data.get("message") or "Doğrulama başarısız.", "bitis": None}


def _bitis_tarihi(bitis):
    """Sunucunun tarih biçimlerini anla; anlaşılmazsa None."""
    if not bitis:
        return None
    s = str(bitis).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


# --- Önbellek (bir kez gir, sonra sorma) ---
OFFLINE_TOLERANS_GUN = 7  # çevrimdışıyken son başarılı kontrolden sonra izin


SINIRSIZ = "sinirsiz"  # bitiş tarihi olmayan lisans işareti


def lisans_kaydet(anahtar, bitis, hwid=None):
    db.set_ayar("lisans_anahtar", (anahtar or "").strip().upper())
    # Bitiş tarihi yoksa/okunamıyorsa lisans SınıRSIZ sayılır (sonsuz döngü önlenir)
    tarih = _bitis_tarihi(bitis)
    db.set_ayar("lisans_bitis", tarih.strftime("%Y-%m-%d %H:%M:%S") if tarih else SINIRSIZ)
    db.set_ayar("lisans_hwid", hwid or hwid_uret())
    db.set_ayar("lisans_son_kontrol", datetime.now().strftime("%Y-%m-%d"))


def lisans_cache():
    return {"anahtar": db.get_ayar("lisans_anahtar", ""), "bitis": db.get_ayar("lisans_bitis", ""),
            "hwid": db.get_ayar("lisans_hwid", "")}


def lisans_gecerli_mi():
    """Önbellekteki lisans var mı ve süresi dolmamış mı? (ağa gitmez)"""
    cache = lisans_cache()
    if not cache["anahtar"]:
        return False
    if cache["bitis"] == SINIRSIZ:
        return True  # süresiz lisans: her zaman geçerli
    bitis = _bitis_tarihi(cache["bitis"])
    if bitis is None:
        return True  # tarih okunamadı -> süresiz say (sonsuz döngü yerine gir)
    return bitis > datetime.now()


def giris_kontrolu():
    """Program açılışında çağrılır. (izin, mesaj) döner.
    - Önbellek yoksa/süresi dolmuşsa: izin yok (lisans penceresi açılır)
    - Çevrimiçi geçersizse: izin yok
    - Çevrimdışı/sunucu hatası: son başarılı kontrolden beri 7 günden az
      geçtiyse önbelleğe güven (izin), geçtti ise izin yok (fail-closed)."""
    if not lisans_gecerli_mi():
        return False, "Lisans gerekli."
    cache = lisans_cache()
    sonuc = validate(cache["anahtar"], cache["hwid"] or hwid_uret())
    if sonuc["sonuc"] == "valid":
        lisans_kaydet(cache["anahtar"], sonuc.get("bitis"), cache["hwid"])
        return True, "Lisans geçerli."
    if sonuc["sonuc"] == "invalid":
        return False, sonuc["mesaj"]
    # cevrimdisi / error: fail-closed (7 gün tolerans)
    son = db.get_ayar("lisans_son_kontrol", "")
    try:
        son_tarih = datetime.strptime(son, "%Y-%m-%d")
        if (datetime.now() - son_tarih).days <= OFFLINE_TOLERANS_GUN:
            return True, "Çevrimdışı; kayıtlı lisans süreniz dolmadı."
    except ValueError:
        pass
    return False, "Sunucuya ulaşılamadı ve son lisans kontrolü 7 günden eski. İnternet bağlantınızı kontrol edin."

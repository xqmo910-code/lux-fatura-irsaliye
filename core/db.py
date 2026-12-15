"""SQLite veritabanı: ayarlar, firma_bilgi, siparisler, belge_log, belge_sayac."""
import sqlite3
from datetime import datetime

from core.paths import VERITABANI, ensure_dirs

FIRMA_ANAHTARLARI = ["unvan", "vergi_no", "vergi_dairesi", "adres", "telefon", "email", "iban", "logo_yolu"]


def baglan():
    ensure_dirs()
    conn = sqlite3.connect(str(VERITABANI))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = baglan()
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS ayarlar (anahtar TEXT PRIMARY KEY, deger TEXT);
        CREATE TABLE IF NOT EXISTS firma_bilgi (anahtar TEXT PRIMARY KEY, deger TEXT);
        CREATE TABLE IF NOT EXISTS siparisler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_no TEXT UNIQUE,
            tarih TEXT,
            urun_adi TEXT,
            adet INTEGER,
            birim_fiyat REAL,
            kdv_orani REAL DEFAULT 1,
            kdv_hata TEXT DEFAULT '',
            musteri_ad TEXT,
            vergi_no TEXT,
            musteri_adres TEXT,
            musteri_telefon TEXT,
            durum TEXT DEFAULT 'Yeni'
        );
        CREATE TABLE IF NOT EXISTS belge_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_no TEXT,
            belge_tipi TEXT,
            belge_no TEXT,
            olusturma_tarihi TEXT,
            pdf_yolu TEXT
        );
        CREATE TABLE IF NOT EXISTS belge_sayac (tur TEXT PRIMARY KEY, son_no INTEGER DEFAULT 0);
        """)
        # Eski veritabanlarına kdv_orani/kdv_hata kolonlarını ekle (migration)
        kolonlar = [r[1] for r in conn.execute("PRAGMA table_info(siparisler)").fetchall()]
        if "kdv_orani" not in kolonlar:
            conn.execute("ALTER TABLE siparisler ADD COLUMN kdv_orani REAL DEFAULT 1")
        if "kdv_hata" not in kolonlar:
            conn.execute("ALTER TABLE siparisler ADD COLUMN kdv_hata TEXT DEFAULT ''")
        conn.commit()
    finally:
        conn.close()


# --- ayarlar tablosu ---
def get_ayar(anahtar, varsayilan=""):
    conn = baglan()
    try:
        row = conn.execute("SELECT deger FROM ayarlar WHERE anahtar=?", (anahtar,)).fetchone()
        return row["deger"] if row else varsayilan
    finally:
        conn.close()


def set_ayar(anahtar, deger):
    conn = baglan()
    try:
        conn.execute("INSERT INTO ayarlar(anahtar,deger) VALUES(?,?) "
                     "ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger", (anahtar, str(deger)))
        conn.commit()
    finally:
        conn.close()


# --- firma bilgisi ---
def get_firma():
    conn = baglan()
    try:
        firma = {k: "" for k in FIRMA_ANAHTARLARI}
        for row in conn.execute("SELECT anahtar,deger FROM firma_bilgi"):
            firma[row["anahtar"]] = row["deger"] or ""
        return firma
    finally:
        conn.close()


def set_firma(firma):
    conn = baglan()
    try:
        for k in FIRMA_ANAHTARLARI:
            conn.execute("INSERT INTO firma_bilgi(anahtar,deger) VALUES(?,?) "
                         "ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger",
                         (k, str(firma.get(k, "") or "")))
        conn.commit()
    finally:
        conn.close()


def firma_complete():
    firma = get_firma()
    return bool((firma.get("unvan") or "").strip()) and bool((firma.get("vergi_no") or "").strip())


# --- siparişler ---
def _kdv(siparis):
    try:
        v = siparis.get("kdv_orani")
        return float(v) if v not in (None, "") else 1.0
    except (TypeError, ValueError):
        return 1.0


def add_siparis(siparis):
    """Siparişi ekler, id döner. Aynı siparis_no varsa None döner (atla)."""
    conn = baglan()
    try:
        cur = conn.execute(
            "INSERT OR IGNORE INTO siparisler(siparis_no,tarih,urun_adi,adet,birim_fiyat,kdv_orani,kdv_hata,musteri_ad,vergi_no,musteri_adres,musteri_telefon,durum) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (siparis.get("siparis_no",""), siparis.get("tarih",""), siparis.get("urun_adi",""),
             int(siparis.get("adet") or 0), float(siparis.get("birim_fiyat") or 0), _kdv(siparis),
             str(siparis.get("kdv_hata") or ""),
             siparis.get("musteri_ad",""), siparis.get("vergi_no",""),
             siparis.get("musteri_adres",""), siparis.get("musteri_telefon",""),
             siparis.get("durum","Yeni")))
        conn.commit()
        return cur.lastrowid if cur.rowcount else None
    finally:
        conn.close()


def add_siparisler(siparisler):
    """Toplu ekleme: tek bağlantı/transaction. Eklenen sayısını döner."""
    conn = baglan()
    try:
        eklenen = 0
        for s in siparisler:
            cur = conn.execute(
                "INSERT OR IGNORE INTO siparisler(siparis_no,tarih,urun_adi,adet,birim_fiyat,kdv_orani,kdv_hata,musteri_ad,vergi_no,musteri_adres,musteri_telefon,durum) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (s.get("siparis_no", ""), s.get("tarih", ""), s.get("urun_adi", ""),
                 int(s.get("adet") or 0), float(s.get("birim_fiyat") or 0), _kdv(s),
                 str(s.get("kdv_hata") or ""),
                 s.get("musteri_ad", ""), s.get("vergi_no", ""),
                 s.get("musteri_adres", ""), s.get("musteri_telefon", ""),
                 s.get("durum", "Yeni")))
            eklenen += 1 if cur.rowcount else 0
        conn.commit()
        return eklenen
    finally:
        conn.close()


def list_siparisler(filtre=""):
    conn = baglan()
    try:
        if filtre:
            f = f"%{filtre}%"
            rows = conn.execute("SELECT * FROM siparisler WHERE siparis_no LIKE ? OR musteri_ad LIKE ? ORDER BY id", (f, f)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM siparisler ORDER BY id").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_siparisler(siparis_idleri):
    if not siparis_idleri:
        return []
    conn = baglan()
    try:
        yer = ",".join("?" for _ in siparis_idleri)
        rows = conn.execute("SELECT * FROM siparisler WHERE id IN (" + yer + ")", list(siparis_idleri)).fetchall()
        harita = {r["id"]: dict(r) for r in rows}
        return [harita[i] for i in siparis_idleri if i in harita]
    finally:
        conn.close()

def get_siparis(siparis_id):
    conn = baglan()
    try:
        row = conn.execute("SELECT * FROM siparisler WHERE id=?", (siparis_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_siparis(siparis_id, siparis):
    """Siparişi günceller. Başarılıysa True."""
    conn = baglan()
    try:
        try:
            cur = conn.execute(
                "UPDATE siparisler SET siparis_no=?,tarih=?,urun_adi=?,adet=?,birim_fiyat=?,kdv_orani=?,kdv_hata=?,musteri_ad=?,vergi_no=?,musteri_adres=?,musteri_telefon=? WHERE id=?",
            (siparis.get("siparis_no", ""), siparis.get("tarih", ""), siparis.get("urun_adi", ""),
             int(siparis.get("adet") or 0), float(siparis.get("birim_fiyat") or 0), _kdv(siparis),
             str(siparis.get("kdv_hata") or ""),
             siparis.get("musteri_ad", ""), siparis.get("vergi_no", ""),
             siparis.get("musteri_adres", ""), siparis.get("musteri_telefon", ""), siparis_id))
            conn.commit()
            return cur.rowcount > 0
        except sqlite3.IntegrityError:
            conn.rollback()
            return False  # örn. Sipariş No başka kayıtta var
    finally:
        conn.close()


def delete_siparis(siparis_id):
    conn = baglan()
    try:
        cur = conn.execute("DELETE FROM siparisler WHERE id=?", (siparis_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def update_durum(siparis_id, durum):
    conn = baglan()
    try:
        conn.execute("UPDATE siparisler SET durum=? WHERE id=?", (durum, siparis_id))
        conn.commit()
    finally:
        conn.close()


# --- belge sayacı ve log ---
def next_belge_no(tur, yil=None):
    """tur: 'FTR' veya 'IRS'. Örn: FTR-2026-000001. Sayaç her yıl sıfırlanır."""
    yil = yil or datetime.now().year
    anahtar = f"{tur}-{yil}"  # yıl bazlı sayaç
    conn = baglan()
    try:
        cur = conn.execute("INSERT OR IGNORE INTO belge_sayac(tur,son_no) VALUES(?,0)", (anahtar,))
        if cur.rowcount:  # yeni yıl: eski sayaçtan devral (aynı yılsa), yoksa 0'dan başla
            eski = conn.execute("SELECT son_no FROM belge_sayac WHERE tur=?", (tur,)).fetchone()
            if eski and yil == datetime.now().year:
                conn.execute("UPDATE belge_sayac SET son_no=? WHERE tur=?", (eski[0], anahtar))
        conn.execute("UPDATE belge_sayac SET son_no=son_no+1 WHERE tur=?", (anahtar,))
        conn.commit()
        son = conn.execute("SELECT son_no FROM belge_sayac WHERE tur=?", (anahtar,)).fetchone()[0]
        return f"{tur}-{yil}-{son:06d}"
    finally:
        conn.close()


def add_belge_log(siparis_no, belge_tipi, belge_no, pdf_yolu):
    conn = baglan()
    try:
        conn.execute("INSERT INTO belge_log(siparis_no,belge_tipi,belge_no,olusturma_tarihi,pdf_yolu) VALUES(?,?,?,?,?)",
                     (siparis_no, belge_tipi, belge_no, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), str(pdf_yolu)))
        conn.commit()
    finally:
        conn.close()


def list_belge_log():
    conn = baglan()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM belge_log ORDER BY id").fetchall()]
    finally:
        conn.close()

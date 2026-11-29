"""ayarlar.json okuma/yazma (platformdirs yolu core/paths.py'den gelir)."""
import json
import os

from core.paths import AYARLAR, ensure_dirs


def load_ayarlar():
    ensure_dirs()
    if not AYARLAR.exists():
        return {}
    try:
        with open(AYARLAR, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_ayarlar(ayarlar):
    ensure_dirs()
    tmp = str(AYARLAR) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(ayarlar, f, ensure_ascii=False, indent=2)
    os.replace(tmp, AYARLAR)


def get_ayar(anahtar, varsayilan=""):
    return load_ayarlar().get(anahtar, varsayilan)


def set_ayar(anahtar, deger):
    ayarlar = load_ayarlar()
    ayarlar[anahtar] = deger
    save_ayarlar(ayarlar)

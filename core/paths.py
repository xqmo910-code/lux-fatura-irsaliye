"""Merkezi yol yönetimi (Windows).

ASLA ev dizini, AppData veya sürücü harfi gibi sabit yollar buraya yazılmaz.
Tüm yollar platformdirs üzerinden üretilir:
- Veritabanı: %LOCALAPPDATA%\\LuxFaturaIrsaliye\\fatura.db
- Ayarlar: %APPDATA%\\LuxFaturaIrsaliye\\ayarlar.json
- PDF çıktısı: Belgeler\\LuxFaturaIrsaliye
"""
import os
from pathlib import Path

import platformdirs

APP_NAME = "LuxFaturaIrsaliye"

VERITABANI = Path(platformdirs.user_data_dir(APP_NAME)) / "fatura.db"
AYARLAR = Path(platformdirs.user_config_dir(APP_NAME)) / "ayarlar.json"
PDF_OUTPUT = Path(platformdirs.user_documents_dir()) / APP_NAME


def ensure_dirs():
    """Üç klasörü de ilk çalışta oluşturur."""
    for p in (VERITABANI.parent, AYARLAR.parent, PDF_OUTPUT):
        os.makedirs(p, exist_ok=True)

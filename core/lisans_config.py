"""Lisans sunucusu ayarları (Lisans Portalı - temel API).

SATICI NOTU (ÖNEMLİ):
  API_TOKEN, .exe dağıtılmadan ÖNCE buraya yazılmalı (veya ortam değişkeni
  LUX_LISANS_API_TOKEN verilmeli). Boş/yer tutucu token ile lisans doğrulama
  çalışmaz; program lisans penceresinde hata gösterir.
  USER_ID ve APP_NAME, Lisans Portalı panelindeki kayıtla birebir aynı olmalı.
  APP_NAME 3-12 karakter olmalı.
"""
import os

API_URL = "https://l.primespoof.com/v2/api-basic.php"
USER_ID = int(os.environ.get("LUX_LISANS_USER_ID", "3"))
APP_NAME = os.environ.get("LUX_LISANS_APP_NAME", "lux_fatura")

# Öncelik: ortam değişkeni > aşağıdaki sabit. Satıcı exe öncesi doldurur.
API_TOKEN = os.environ.get("LUX_LISANS_API_TOKEN", "BURAYA_API_TOKEN_YAZ")

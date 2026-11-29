# Lux Fatura + İrsaliye

E-ticaret satıcıları için fatura ve irsaliye PDF'i üreten masaüstü uygulaması (hedef: **Windows 10/11**). Siparişleri Excel'den yükleyin veya elle girin, tek tıkla Fatura / İrsaliye PDF'i oluşturun.

## Kurulum (Windows)

1. Python 3.13'te [python.org](https://www.python.org/downloads/)'dan indirip kurun ("Add python.exe to PATH" kutusunu işaretleyin).
2. Terminalde (PowerShell/CMD):

```bat
cd lux-fatura-irsaliye
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Çalıştırma

```bat
python main.py
```

İlk açılışta önce **lisans anahtarı** istenir (`XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX`), `https://l.primespoof.com/v2/api-basic.php` ile doğrulanır. Anahtar + bitiş tarihi bilgisayarda saklanır; sonraki açılışlarda tekrar sorulmaz. Süre bitince program lisansı da biter ve anahtar yeniden istenir. Çevrimdışıyken, süresi dolmayan kayıtlı lisansla giriş yapılabilir.

> **SATICI (önemli):** `.exe` dağıtılmadan önce `core/lisans_config.py` içindeki `API_TOKEN` alanına Lisans Portalı'ndaki token yazılmalı (veya `LUX_LISANS_API_TOKEN` ortam değişkeni verilmeli). Token boşken lisans doğrulama çalışmaz. `USER_ID` ve `APP_NAME` ("LuxFatura") paneldeki kayıtla birebir aynı olmalı.

Sonra firma bilgileri istenir (Vergi No 10 haneli olmalı, IBAN TR ile başlamalı). Kaydetmeden programa girilemez. Bilgiler sonra Ayarlar sekmesinden düzenlenebilir. Ayarlar'da "Birim fiyatlar KDV dahildir" kutusu işaretlemezsen fiyatlar KDV hariç sayılır.

## Kullanım

- **Siparişler:** `Excel'den Yükle` ile .xlsx seçin, sütunları eşleyin, yükleyin (fiyatlar metin olarak `1.250,00` gelse de okunur). `Manuel Ekle` ile tek tek de girebilirsiniz. Kutucukla sipariş seçin, arama kutusuyla filtreleyin, çift tıkla detayı görün.
- **Belge Bas:** Seçili sipariş sayısı üstte görünür. `Fatura` ve/veya `İrsaliye` kartını seçin, `BAS` butonuna basın. PDF'ler `Belgeler\LuxFaturaIrsaliye\2026\11\` altına kaydedilir (örn. `SIP-001_fatura.pdf`). Belge numaraları otomatik artar: `FTR-2026-000001`, `IRS-2026-000001`. Not: Aynı siparişi tekrar basarsan PDF üzerine yazılır (yeni belge no verilir). Bitince **Yazıcıya Gönder**'e basarsan "Kaç kopya?" sorulur; kağıt boyutu otomatik A4'tür.

## Windows .exe

GitHub Actions (windows-latest) her push'ta `LuxFaturaIrsaliye.exe` üretir (bkz. `.github/workflows/build-windows.yml`). Fontlar projede gömülü (`assets/fonts`) + Windows Arial kullanılır; `₺` ve Türkçe karakterler bozulmaz.

## Kapsam

Sadece Excel + manuel girişle PDF üretimi. Pazar yeri API'si, GİB'e gönderim, kargo etiketi ve kâr raporu yoktur.

---
*DEV-ONLY notu: Kod içindeki Linux'a özgü birkaç satır (`DEV-ONLY` diye işaretli: Linux font yolları, xdg-open yedeği, `test/` klasörü) yalnızca geliştirme/test içindir; proje bitince tamamen silinecektir. Hedef işletim sistemi Windows'tur.*

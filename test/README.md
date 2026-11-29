# Test klasörü — tamamı hayali veridir (Windows)

Bu klasördeki her şey sahtedir; gerçek kullanıcı verisine (`%LOCALAPPDATA%\LuxFaturaIrsaliye`,
`Belgeler\LuxFaturaIrsaliye`) dokunmaz. Test, `LOCALAPPDATA`/`APPDATA` ortam değişkenlerini
`test/sandbox_home` altına yönlendirir. Windows CI'da (`.github/workflows/test-windows.yml`) koşar.

## İçerik

| Dosya | Açıklama |
|---|---|
| `test_dev_veri.py` | Devasa yük testi (5000 Excel + 1000 siparişe 2000 PDF) |
| `test_karmasik.py` | Karmaşık + 20.000 satır sınır testi |
| `test_yazdir.py` | Yazdırma (kopya sayısı) testleri |
| `test_lisans.py` | Lisans testleri (sunucuya gitmez, mock) |
| `ekran_goruntusu.py` | UI ekran görüntüleri (`ui_goruntuleri/*.png`) |
| `verileri/fake_siparisler.xlsx` | Sahte siparişler (test çalışınca üretilir) |
| `sandbox_home/` | İzole test veritabanı (otomatik temizlenir) |
| `sonuc.json`, `sonuc_karmasik.json` | Son test özetleri |

## Çalıştırma (Windows)

```bat
.venv\Scripts\activate
set QT_QPA_PLATFORM=offscreen
python test\test_dev_veri.py
python test\test_lisans.py
```

## Test neyi doğrular?

- 5000 satırlık Excel'in gerçek yükleme akışıyla DB'ye girmesi
- Aynı Excel tekrar yüklenince 0 yeni kayıt (UNIQUE koruması)
- Arama filtresi + Tümünü Seç (5000)
- 1000 siparişe Fatura+İrsaliye = 2000 PDF üretimi ve süresi
- Belge numaralarının tekil/sıralı olması, `belge_log` sayısı
- Örnek PDF'te `₺`, Türkçe karakterler ve yazıyla toplam
- Kopya sayısı seçimi ve yazdırma çağrı sayısı
- Lisans: biçim, HWID, valid/invalid, çevrimdışı, süre dolumu

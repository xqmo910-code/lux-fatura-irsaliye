# DEV-ONLY (Linux geliştirme): proje sonunda tamamen silinecek
# (Hedef: Windows. Aşağıdaki test klasörü Linux sandbox'ına dayanır.)

Bu klasördeki her şey sahtedir; gerçek kullanıcı verisine (`~/.local/share/LuxFaturaIrsaliye`,
`~/Belgeler/LuxFaturaIrsaliye`) dokunmaz. Test, `HOME`/`XDG` ortam değişkenlerini
`test/sandbox_home` altına yönlendirir.

## İçerik

| Dosya | Açıklama |
|---|---|
| `test_dev_veri.py` | Devasa yük testi scripti (aşağıda) |
| `verileri/fake_siparisler.xlsx` | 5000 satır sahte sipariş (test çalışınca üretilir) |
| `verileri/fake_logo.png` | Pillow ile üretilen sahte logo |
| `sandbox_home/` | İzole test veritabanı + üretilen PDF'ler (otomatik temizlenir) |
| `sonuc.json` | Son test run'ının özeti (süre, adet, belge no aralığı) |

## Çalıştırma

```bash
source .venv/bin/activate
python test/test_dev_veri.py            # 5000 Excel satırı + 1000 siparişe 2000 PDF
python test/test_dev_veri.py --keep     # PDF'leri silme, sandbox'ta bırak
python test/test_dev_veri.py --excel-sayisi 20000 --pdf-siparis 5000   # daha devasa
```

## Test neyi doğrular?
1. Hayali firma + logo kaydı
2. 5000 satırlık Excel'in gerçek yükleme akışıyla DB'ye girmesi
3. Aynı Excel tekrar yüklenince 0 yeni kayıt (UNIQUE koruması)
4. Arama filtresi + Tümünü Seç (5000)
5. 1000 siparişe Fatura+İrsaliye = 2000 PDF üretimi ve süresi
6. Belge numaralarının tekil/sıralı olması (`FTR-2026-000001` …), `belge_log` sayısı
7. Örnek PDF'te `₺`, Türkçe karakterler ve yazıyla toplam

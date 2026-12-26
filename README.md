<p align="center"><img src="assets/logo.png" width="120" alt="SW Araçlar"></p>

# SW Araçlar — SolidWorks Yardımcıları

SolidWorks belgeleri için BOM çıkarma, toplu özel özellik yazma ve toplu dışa aktarma (PDF, STEP, IGES, DXF, DWG, STL, Parasolid)
yapan masaüstü uygulaması ve hazır VBA makroları. Python + PySide6; SolidWorks'e COM API'si (pywin32) ile bağlanır.

![BOM](docs/bom.png)

## Uygulama
- **Açık belgeler:** SolidWorks'te açık belgeleri listeler; özel özellikleri gösterir/yazar ve kaydeder; kütle, hacim, yüzey alanı
- **BOM:** açık bir montajın üst seviye bileşenlerinden miktarlı BOM (açıklama, malzeme, revizyon, birim ve toplam kütle); Excel/CSV
- **Toplu dışa aktarma:** klasörden ya da açık belgelerden dosya listesi → seçilen biçim; **dosya adı şablonu** (`{dosya}_{Revision}`),
  aynı ada düşen dosyaları ezmeden numaralama, bir dosyadaki hata diğerlerini durdurmaz, ilerleme göstergesi
- **Toplu özellik (CSV):** `dosya;Proje;Cizen;Revision` biçimli CSV'den birçok dosyaya özel özellik yazma (boş hücreler atlanır)
- **Demo modu:** SolidWorks olmadan örnek verilerle arayüzü gezebilirsiniz

## Kurulum
    python -m pip install -r requirements.txt
    python -m swaraclar            # SolidWorks'e bağlanır ('SolidWorks'e bağlan' düğmesi)
    python -m swaraclar --demo     # örnek verilerle

## VBA makroları (`makrolar/`)
SolidWorks içinde çalışan, Python gerektirmeyen makrolar. SolidWorks > Araçlar > Makro > Yeni ile boş bir makro oluşturup `.bas` içeriğini yapıştırın ya da içe aktarın.

| Dosya | Ne yapar |
|---|---|
| `BomCikar.bas` | Aktif montajın BOM'unu `<montaj>_BOM.csv` olarak yazar |
| `OzelOzellikYaz.bas` | Açık tüm belgelere sorulan özel özelliği yazar |
| `CizimleriPdfYap.bas` | Açık çizimleri kendi klasörlerinin altındaki `PDF\` klasörüne kaydeder |

## Mimari
`baglanti.py` bir arayüz (`Baglanti`) ve iki gerçekleme içerir: SolidWorks COM API'sini kullanan `GercekBaglanti` ve bellek içi
`SahteBaglanti`. İş mantığı (`islemler.py`) bağlantıdan bağımsızdır.

## Test
    python -m pip install pytest
    python -m pytest tests -q
Testler iş mantığını ve arayüzü `SahteBaglanti` ile sınar: BOM miktar/kütle toplamları, dosya adı şablonu ve güvenli dosya adı, aynı ada düşen
dosyalar, hatalı dosyanın işlemi durdurmaması, CSV doğrulama, Excel/CSV çıktısı, arayüz akışları.

"""Bağlantıdan bağımsız iş mantığı: BOM, toplu özellik yazma, toplu dışa aktarma, dosya adı şablonu."""
import csv
import os
import re
from dataclasses import dataclass, field

from .baglanti import Baglanti, BaglantiHatasi, DISA_AKTAR_BICIMLERI

GECERSIZ_DOSYA_KARAKTERI = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass
class Sonuc:
    basarili: list = field(default_factory=list)     # [(girdi, ayrıntı)]
    hatalar: list = field(default_factory=list)      # [(girdi, mesaj)]

    @property
    def ozet(self):
        return f"{len(self.basarili)} başarılı, {len(self.hatalar)} hatalı"


def guvenli_dosya_adi(ad: str) -> str:
    ad = GECERSIZ_DOSYA_KARAKTERI.sub("_", ad).strip(" .")
    return ad or "isimsiz"


def ad_sablonu(sablon: str, yol: str, ozellikler: dict) -> str:
    """{dosya} (uzantısız dosya adı) ve belge özellikleri ({Revision}, {Description} …) ile dosya adı üretir.
    Eksik özellik boş bırakılır; sonuç güvenli dosya adına çevrilir."""
    veri = {"dosya": os.path.splitext(os.path.basename(yol))[0], **ozellikler}
    return guvenli_dosya_adi(re.sub(r"\{([^{}]+)\}", lambda m: str(veri.get(m.group(1), "")), sablon))


# ---------------------------------------------------------------------- BOM
BOM_SUTUNLARI = ["Sıra", "Dosya", "Açıklama", "Malzeme", "Revizyon", "Miktar", "Birim kütle (kg)", "Toplam kütle (kg)"]


def bom_satirlari(b: Baglanti, montaj_yolu: str, ozellik_adlari=("Description", "Material", "Revision")):
    """Montajın üst seviye bileşenlerinden BOM satırları üretir (aynı parça tek satır, miktarlı)."""
    aciklama, malzeme, revizyon = ozellik_adlari
    satirlar = []
    for i, bl in enumerate(sorted(b.bilesenler(montaj_yolu), key=lambda x: x.dosya.lower()), start=1):
        try:
            kutle = b.kutle_ozellikleri(bl.yol)["kutle_kg"]
        except BaglantiHatasi:
            kutle = 0.0
        satirlar.append([i, bl.dosya, bl.ozellikler.get(aciklama, ""), bl.ozellikler.get(malzeme, ""), bl.ozellikler.get(revizyon, ""), bl.miktar,
                         round(kutle, 4), round(kutle * bl.miktar, 4)])
    return satirlar


def bom_csv_yaz(yol, satirlar):
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(BOM_SUTUNLARI); w.writerows(satirlar)
        w.writerow([]); w.writerow(["", "", "", "", "Toplam", sum(s[5] for s in satirlar), "", round(sum(s[7] for s in satirlar), 4)])


def bom_excel_yaz(yol, satirlar):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook(); ws = wb.active; ws.title = "BOM"; ws.append(BOM_SUTUNLARI)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="B91C1C")
    for s in satirlar:
        ws.append(s)
    ws.append(["", "", "", "", "Toplam", sum(s[5] for s in satirlar), "", round(sum(s[7] for s in satirlar), 4)])
    ws.freeze_panes = "A2"
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(10, min(40, max(len(str(c.value or "")) for c in col) + 2))
    wb.save(yol)


# ------------------------------------------------------- toplu özellik yazma
def ozellik_csv_oku(yol):
    """CSV: ilk sütun 'dosya' (tam yol ya da yalnızca ad), diğer sütunlar özellik adları. Döndürür: (özellik_adları, satırlar)."""
    with open(yol, newline="", encoding="utf-8-sig") as f:
        ornek = f.read(2048); f.seek(0)
        ayirici = ";" if ornek.count(";") >= ornek.count(",") else ","
        r = csv.reader(f, delimiter=ayirici)
        try:
            baslik = [h.strip() for h in next(r)]
        except StopIteration:
            raise BaglantiHatasi("CSV boş.")
        if not baslik or baslik[0].lower() != "dosya" or len(baslik) < 2:
            raise BaglantiHatasi("CSV'nin ilk sütunu 'dosya' olmalı; sonraki sütunlar özellik adlarıdır.")
        satirlar = [dict(zip(baslik, [h.strip() for h in s])) for s in r if any(h.strip() for h in s)]
    return baslik[1:], satirlar


def toplu_ozellik_yaz(b: Baglanti, satirlar: list, klasor: str = "", ilerleme=None, bos_degerleri_atla=True):
    """Her satırdaki özellikleri ilgili belgeye yazar. Bir dosyadaki hata diğerlerini durdurmaz."""
    s = Sonuc()
    for i, satir in enumerate(satirlar, start=1):
        dosya = satir.get("dosya", "")
        yol = dosya if os.path.isabs(dosya) or not klasor else os.path.join(klasor, dosya)
        if ilerleme:
            ilerleme(i, len(satirlar), dosya)
        try:
            yazilan = 0
            for ad, deger in satir.items():
                if ad == "dosya" or (bos_degerleri_atla and deger == ""):
                    continue
                b.ozellik_yaz(yol, ad, deger); yazilan += 1
            s.basarili.append((dosya, f"{yazilan} özellik"))
        except (BaglantiHatasi, OSError) as e:
            s.hatalar.append((dosya, str(e)))
    return s


# ---------------------------------------------------------- toplu dışa aktarma
def toplu_disa_aktar(b: Baglanti, yollar: list, bicim: str, hedef_klasor: str, sablon="{dosya}", ilerleme=None, uzerine_yaz=False):
    """Belgeleri seçilen biçimde hedef klasöre aktarır. Çizimler yalnızca PDF/DXF/DWG; parça/montajlar PDF dışındaki 3B/2B biçimlere."""
    if bicim not in DISA_AKTAR_BICIMLERI:
        raise BaglantiHatasi(f"Desteklenmeyen biçim: {bicim}")
    uzanti = DISA_AKTAR_BICIMLERI[bicim]
    os.makedirs(hedef_klasor, exist_ok=True)
    s = Sonuc(); kullanilan = set()
    for i, yol in enumerate(yollar, start=1):
        if ilerleme:
            ilerleme(i, len(yollar), yol)
        try:
            tip_uzanti = os.path.splitext(yol)[1].lower()
            if tip_uzanti == ".slddrw" and bicim not in ("PDF", "DXF", "DWG"):
                raise BaglantiHatasi(f"Çizim dosyaları '{bicim}' olarak aktarılamaz (PDF, DXF ya da DWG seçin).")
            if tip_uzanti in (".sldprt", ".sldasm") and bicim in ("DXF", "DWG"):
                raise BaglantiHatasi(f"Parça/montaj '{bicim}' olarak aktarılamaz; çizim dosyası kullanın.")
            try:
                ozel = b.ozellikleri_oku(yol) if "{" in sablon.replace("{dosya}", "") else {}
            except BaglantiHatasi:
                ozel = {}
            ad = ad_sablonu(sablon, yol, ozel)
            hedef = os.path.join(hedef_klasor, ad + uzanti)
            n = 2
            while hedef.lower() in kullanilan or (not uzerine_yaz and os.path.exists(hedef)):   # aynı ada düşenleri ezmeden numarala
                hedef = os.path.join(hedef_klasor, f"{ad}_{n}{uzanti}"); n += 1
            kullanilan.add(hedef.lower())
            b.disa_aktar(yol, hedef)
            s.basarili.append((yol, hedef))
        except (BaglantiHatasi, OSError) as e:
            s.hatalar.append((yol, str(e)))
    return s


def klasordeki_belgeler(klasor, alt_klasorler=False, uzantilar=(".sldprt", ".sldasm", ".slddrw")):
    """Klasördeki SolidWorks dosyalarını (geçici '~$' dosyaları hariç) sıralı döndürür."""
    out = []
    for kok, _, dosyalar in os.walk(klasor):
        for d in dosyalar:
            if d.lower().endswith(uzantilar) and not d.startswith("~$"):
                out.append(os.path.join(kok, d))
        if not alt_klasorler:
            break
    return sorted(out, key=str.lower)

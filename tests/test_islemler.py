import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from swaraclar import islemler as I
from swaraclar.baglanti import BaglantiHatasi, SahteBaglanti, demo_belgeler

K = "C:\\Demo"
P = lambda a: os.path.join(K, a)


@pytest.fixture
def b():
    return SahteBaglanti(demo_belgeler(K))


def test_bom_satirlari(b):
    s = I.bom_satirlari(b, P("Sasi.SLDASM"))
    assert [x[1] for x in s] == ["Civata_M8", "Kose_baglanti", "Profil_40x40"]
    q = {x[1]: x[5] for x in s}
    assert q == {"Civata_M8": 16, "Kose_baglanti": 8, "Profil_40x40": 4}
    prof = next(x for x in s if x[1] == "Profil_40x40")
    assert prof[2:5] == ["Alüminyum profil 40x40", "6063-T5", "A"] and prof[6] == 3.1 and prof[7] == pytest.approx(12.4)

def test_bom_montaj_degilse_hata(b):
    with pytest.raises(BaglantiHatasi, match="montaj"):
        I.bom_satirlari(b, P("Profil_40x40.SLDPRT"))
    with pytest.raises(BaglantiHatasi, match="bulunamadı"):
        I.bom_satirlari(b, P("Yok.SLDASM"))

def test_bom_dosyalari(b, tmp_path):
    s = I.bom_satirlari(b, P("Sasi.SLDASM"))
    y = tmp_path / "b.csv"; I.bom_csv_yaz(str(y), s)
    satirlar = list(csv.reader(open(y, encoding="utf-8-sig"), delimiter=";"))
    assert satirlar[0] == I.BOM_SUTUNLARI and satirlar[1][1] == "Civata_M8" and satirlar[-1][5] == "28"
    x = tmp_path / "b.xlsx"; I.bom_excel_yaz(str(x), s)
    from openpyxl import load_workbook
    ws = load_workbook(x).active; assert ws.max_row == 5 and ws["F5"].value == 28

def test_ad_sablonu():
    assert I.ad_sablonu("{dosya}_{Revision}", "C:\\x\\Sasi.SLDASM", {"Revision": "B"}) == "Sasi_B"
    assert I.ad_sablonu("{dosya}-{Yok}", "C:\\x\\Sasi.SLDASM", {}) == "Sasi-"
    assert I.ad_sablonu("{Description}", "a.sldprt", {"Description": 'Kapak 3/4" <a>'}) == "Kapak 3_4_ _a_"
    assert I.guvenli_dosya_adi("  ...  ") == "isimsiz"

def test_toplu_ozellik_yaz(b, tmp_path):
    y = tmp_path / "o.csv"
    y.write_text("dosya;Proje;Cizen;Revision\nProfil_40x40.SLDPRT;Pro-1;AK;\nKose_baglanti.SLDPRT;Pro-1;;C\nYok.SLDPRT;Pro-1;;\n", encoding="utf-8-sig")
    adlar, satirlar = I.ozellik_csv_oku(str(y))
    assert adlar == ["Proje", "Cizen", "Revision"] and len(satirlar) == 3
    ilerleme = []
    s = I.toplu_ozellik_yaz(b, satirlar, K, lambda i, n, d: ilerleme.append((i, n)))
    assert len(s.basarili) == 2 and len(s.hatalar) == 1 and "Yok.SLDPRT" == s.hatalar[0][0] and ilerleme[-1] == (3, 3)
    assert b.ozellikleri_oku(P("Profil_40x40.SLDPRT"))["Proje"] == "Pro-1" and b.ozellikleri_oku(P("Profil_40x40.SLDPRT"))["Revision"] == "A"   # boş değer eskisini ezmez
    assert b.ozellikleri_oku(P("Kose_baglanti.SLDPRT"))["Revision"] == "C" and "Cizen" not in b.ozellikleri_oku(P("Kose_baglanti.SLDPRT"))

def test_ozellik_csv_hatalari(tmp_path):
    for icerik in ("", "ad;x\n1;2\n", "dosya\nA.SLDPRT\n"):
        y = tmp_path / "k.csv"; y.write_text(icerik, encoding="utf-8")
        with pytest.raises(BaglantiHatasi):
            I.ozellik_csv_oku(str(y))

def test_toplu_disa_aktar(b, tmp_path):
    hedef = str(tmp_path / "cikti")
    yollar = [P("Profil_40x40.SLDPRT"), P("Kose_baglanti.SLDPRT"), P("Sasi.SLDDRW"), P("Sasi.SLDASM")]
    s = I.toplu_disa_aktar(b, yollar, "STEP", hedef, "{dosya}_{Revision}")
    assert len(s.basarili) == 3 and len(s.hatalar) == 1 and "Çizim" in s.hatalar[0][1]
    adlar = [os.path.basename(h) for _, h in b.disa_aktarilan]
    assert adlar == ["Profil_40x40_A.step", "Kose_baglanti_.step", "Sasi_B.step"] and os.path.isdir(hedef)
    s2 = I.toplu_disa_aktar(b, [P("Sasi.SLDDRW")], "PDF", hedef)
    assert s2.basarili and b.disa_aktarilan[-1][1].endswith("Sasi.pdf")
    s3 = I.toplu_disa_aktar(b, [P("Sasi.SLDASM")], "DXF", hedef)
    assert s3.hatalar and "çizim" in s3.hatalar[0][1].lower()
    with pytest.raises(BaglantiHatasi):
        I.toplu_disa_aktar(b, yollar, "BMP", hedef)

def test_ayni_ada_dusenler_ezilmez(b, tmp_path):
    hedef = str(tmp_path / "c")
    b.belgeler[P("Alt\\Sasi.SLDDRW")] = dict(tip=3, ozellikler={})
    s = I.toplu_disa_aktar(b, [P("Sasi.SLDDRW"), P("Alt\\Sasi.SLDDRW")], "PDF", hedef)
    assert [os.path.basename(h) for _, h in s.basarili] == ["Sasi.pdf", "Sasi_2.pdf"]
    os.makedirs(hedef, exist_ok=True); open(os.path.join(hedef, "Profil_40x40.step"), "w").close()                      # diskte var olan dosya
    s = I.toplu_disa_aktar(b, [P("Profil_40x40.SLDPRT")], "STEP", hedef)
    assert os.path.basename(s.basarili[0][1]) == "Profil_40x40_2.step"
    s = I.toplu_disa_aktar(b, [P("Profil_40x40.SLDPRT")], "STEP", hedef, uzerine_yaz=True)
    assert os.path.basename(s.basarili[0][1]) == "Profil_40x40.step"

def test_hata_diger_dosyalari_durdurmaz(b, tmp_path):
    b.hata_yollari.add(P("Kose_baglanti.SLDPRT"))
    s = I.toplu_disa_aktar(b, [P("Profil_40x40.SLDPRT"), P("Kose_baglanti.SLDPRT"), P("Civata_M8.SLDPRT")], "IGES", str(tmp_path / "x"))
    assert len(s.basarili) == 2 and len(s.hatalar) == 1 and s.ozet == "2 başarılı, 1 hatalı"

def test_klasordeki_belgeler(tmp_path):
    for a in ("a.SLDPRT", "b.sldasm", "~$a.SLDPRT", "not.txt"):
        (tmp_path / a).write_text("x")
    (tmp_path / "alt").mkdir(); (tmp_path / "alt" / "c.SLDDRW").write_text("x")
    assert [os.path.basename(x) for x in I.klasordeki_belgeler(str(tmp_path))] == ["a.SLDPRT", "b.sldasm"]
    assert len(I.klasordeki_belgeler(str(tmp_path), True)) == 3

def test_gercek_baglanti_olmayan_ortamda_anlasilir_hata():
    from swaraclar.baglanti import GercekBaglanti
    try:
        import win32com.client                                                       # noqa
    except ImportError:
        with pytest.raises(BaglantiHatasi, match="pywin32"):
            GercekBaglanti()
    else:
        pytest.skip("pywin32 kurulu; gerçek bağlantı denenmez")

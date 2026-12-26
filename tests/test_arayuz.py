import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QFileDialog, QMessageBox
from swaraclar.arayuz import AnaPencere, uygulama_olustur
from swaraclar.baglanti import SahteBaglanti, demo_belgeler


@pytest.fixture
def pencere(monkeypatch):
    uyari = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: uyari.append(a[2])); monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    app = uygulama_olustur(); p = AnaPencere(SahteBaglanti(demo_belgeler())); p.uyari = uyari; p.show()
    yield p
    p.close(); app.processEvents()


def test_belgeler_ozellik_ve_kutle(pencere):
    assert pencere.t_belge.rowCount() == 5 and "bağlı" in pencere.l_baglanti.text()
    pencere.t_belge.selectRow(1); assert pencere.t_ozel.rowCount() == 3
    pencere.e_ad.setText("Proje"); pencere.e_deger.setText("P-77"); pencere.ozellik_yaz()
    assert pencere.b.ozellikleri_oku(pencere.yollar[1])["Proje"] == "P-77"
    pencere.kutle(); assert "kg" in pencere.l_kutle.text()
    pencere.e_ad.setText(""); pencere.ozellik_yaz(); assert pencere.uyari


def test_bom_sekmesi(pencere, tmp_path, monkeypatch):
    assert pencere.c_montaj.count() == 1
    pencere.bom_cikar(); assert pencere.t_bom.rowCount() == 3 and "28 adet" in pencere.l_bom.text()
    y = str(tmp_path / "b.xlsx"); monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (y, "")); pencere.bom_aktar("xlsx")
    assert os.path.getsize(y) > 0


def test_toplu_disa_aktarma(pencere, tmp_path):
    pencere.acik_ekle(); assert pencere.lst.count() == 5
    pencere.c_bicim.setCurrentText("PDF"); pencere.e_hedef.setText(str(tmp_path / "pdf")); pencere.e_sablon.setText("{dosya}")
    pencere.disa_aktar()
    assert len(pencere.b.disa_aktarilan) == 5 and "5 başarılı" in pencere.l_disa.text()
    pencere.c_bicim.setCurrentText("STEP"); pencere.e_hedef.setText(str(tmp_path / "step")); pencere.disa_aktar()
    assert "1 hatalı" in pencere.l_disa.text()                                    # çizim STEP olarak aktarılamaz


def test_baglantisiz_uyari_ve_csv(tmp_path, monkeypatch):
    uyari = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: uyari.append(a[2])); monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    uygulama_olustur(); p = AnaPencere(None); p.show()
    p.belgeleri_yenile(); assert uyari and "bağlan" in uyari[0] and "Bağlı değil" in p.l_baglanti.text()
    p.demo_baglan(); assert p.t_belge.rowCount() == 5
    c = tmp_path / "o.csv"; c.write_text("dosya;Proje\nC:\\Demo\\Profil_40x40.SLDPRT;PX\nC:\\Demo\\Yok.SLDPRT;PX\n", encoding="utf-8-sig")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(c), "")); p.csv_yukle(); assert p.t_csv.rowCount() == 2
    p.csv_uygula(); assert p.b.ozellikleri_oku("C:\\Demo\\Profil_40x40.SLDPRT")["Proje"] == "PX" and "HATA" in p.gunluk.toPlainText()
    p.close()

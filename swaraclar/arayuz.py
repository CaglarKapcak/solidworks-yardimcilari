"""SW Araçlar arayüzü. COM çağrıları arayüz iş parçacığında yapılır; uzun işlerde ilerleme gösterilir."""
import os
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
                               QProgressBar, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from . import __version__, islemler as I
from .baglanti import BELGE_TIPLERI, Baglanti, BaglantiHatasi, DISA_AKTAR_BICIMLERI, GercekBaglanti, SahteBaglanti, TIP_UZANTI, demo_belgeler

STIL = """
QWidget { font-size: 13px; }
QPushButton { padding: 6px 14px; }
QPushButton#birincil { background: #b91c1c; color: white; border-radius: 4px; }
QPushButton#birincil:hover { background: #d42a2a; }
QHeaderView::section { background: #7f1d1d; color: white; padding: 5px; border: 0; font-weight: 600; }
QGroupBox { font-weight: 600; margin-top: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
"""


def uygulama_olustur():
    app = QApplication.instance()
    if app is None:
        app = QApplication([]); app.setStyle("Fusion"); app.setStyleSheet(STIL)
    return app


def tablo_yap(sutunlar):
    t = QTableWidget(0, len(sutunlar)); t.setHorizontalHeaderLabels(sutunlar)
    t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setAlternatingRowColors(True); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents); t.horizontalHeader().setStretchLastSection(True)
    return t


def uyar(parent, m):
    QMessageBox.warning(parent, "Uyarı", str(m))


class GunlukKutusu(QPlainTextEdit):
    def __init__(self):
        super().__init__(); self.setReadOnly(True); self.setMaximumBlockCount(5000)
        self.setStyleSheet("font-family: Consolas, monospace; font-size: 12px;")

    def yaz(self, m):
        self.appendPlainText(f"{datetime.now():%H:%M:%S}  {m}")


class AnaPencere(QMainWindow):
    def __init__(self, baglanti: Baglanti | None = None):
        super().__init__()
        self.setWindowTitle(f"SW Araçlar — SolidWorks Yardımcıları  v{__version__}"); self.resize(1200, 760)
        self.b = baglanti
        self.l_baglanti = QLabel(); self.statusBar().addPermanentWidget(self.l_baglanti)
        b_sw = QPushButton("SolidWorks'e bağlan"); b_sw.setObjectName("birincil"); b_sw.clicked.connect(self.sw_baglan)
        b_demo = QPushButton("Demo verisiyle dene"); b_demo.clicked.connect(self.demo_baglan)
        b_yenile = QPushButton("Açık belgeleri yenile"); b_yenile.clicked.connect(self.belgeleri_yenile)
        ust = QHBoxLayout()
        for w in (b_sw, b_demo, b_yenile):
            ust.addWidget(w)
        ust.addStretch()

        self.sekmeler = QTabWidget()
        self._belgeler_sekmesi(); self._bom_sekmesi(); self._disa_sekmesi(); self._ozellik_sekmesi()
        self.gunluk = GunlukKutusu(); self.sekmeler.addTab(self.gunluk, "Günlük")
        m = QWidget(); l = QVBoxLayout(m); l.addLayout(ust); l.addWidget(self.sekmeler, 1); self.setCentralWidget(m)
        mn = self.menuBar().addMenu("&Dosya"); a = QAction("Çıkış", self); a.triggered.connect(self.close); mn.addAction(a)
        self.durum_guncelle()
        if self.b:
            self.belgeleri_yenile()

    # --------------------------------------------------------------- bağlantı
    def durum_guncelle(self):
        ok = self.b is not None and self.b.bagli()
        self.l_baglanti.setText(f"  ● {self.b.ad} bağlı  " if ok else "  ○ Bağlı değil  ")
        self.l_baglanti.setStyleSheet(f"color:{'#1b7f3b' if ok else '#b3261e'}; font-weight:600")

    def sw_baglan(self):
        try:
            self.b = GercekBaglanti()
        except BaglantiHatasi as e:
            return uyar(self, e)
        self.gunluk.yaz("SolidWorks'e bağlanıldı"); self.durum_guncelle(); self.belgeleri_yenile()

    def demo_baglan(self):
        self.b = SahteBaglanti(demo_belgeler()); self.gunluk.yaz("Demo verisi yüklendi (SolidWorks kullanılmıyor)")
        self.durum_guncelle(); self.belgeleri_yenile()

    def _hazir(self):
        if self.b is None or not self.b.bagli():
            uyar(self, "Önce 'SolidWorks'e bağlan' ya da 'Demo verisiyle dene' düğmesini kullanın."); return False
        return True

    def belgeleri_yenile(self):
        if not self._hazir():
            return
        try:
            self.yollar = self.b.acik_belgeler()
        except Exception as e:
            return uyar(self, e)
        self.t_belge.setRowCount(len(self.yollar))
        for i, y in enumerate(self.yollar):
            tip = BELGE_TIPLERI.get(TIP_UZANTI.get(os.path.splitext(y)[1].lower()), "?")
            for j, v in enumerate((os.path.basename(y), tip, os.path.dirname(y))):
                self.t_belge.setItem(i, j, QTableWidgetItem(v))
        self.c_montaj.clear()
        for y in self.yollar:
            if y.lower().endswith(".sldasm"):
                self.c_montaj.addItem(os.path.basename(y), y)
        self.l_disa_say.setText(f"{len(self.yollar)} açık belge")

    # ------------------------------------------------------------- belgeler
    def _belgeler_sekmesi(self):
        self.yollar = []
        self.t_belge = tablo_yap(["Dosya", "Tür", "Klasör"]); self.t_belge.itemSelectionChanged.connect(self.ozellikleri_goster)
        self.t_ozel = tablo_yap(["Özellik", "Değer"]); self.e_ad, self.e_deger = QLineEdit(), QLineEdit()
        self.e_ad.setPlaceholderText("Özellik adı (örn. Proje)"); self.e_deger.setPlaceholderText("Değer")
        b_yaz = QPushButton("Özelliği yaz ve kaydet"); b_yaz.setObjectName("birincil"); b_yaz.clicked.connect(self.ozellik_yaz)
        b_kutle = QPushButton("Kütle özellikleri"); b_kutle.clicked.connect(self.kutle)
        self.l_kutle = QLabel("")
        h = QHBoxLayout(); h.addWidget(self.e_ad); h.addWidget(self.e_deger); h.addWidget(b_yaz); h.addWidget(b_kutle)
        sag = QGroupBox("Seçili belgenin özel özellikleri"); sl = QVBoxLayout(sag); sl.addWidget(self.t_ozel); sl.addLayout(h); sl.addWidget(self.l_kutle)
        w = QWidget(); l = QHBoxLayout(w); l.addWidget(self.t_belge, 2); l.addWidget(sag, 3); self.sekmeler.addTab(w, "Açık belgeler")

    def _secili_yol(self):
        i = self.t_belge.currentRow()
        return self.yollar[i] if 0 <= i < len(self.yollar) else None

    def ozellikleri_goster(self):
        y = self._secili_yol(); self.l_kutle.setText("")
        if not y or not self._hazir():
            return
        try:
            o = self.b.ozellikleri_oku(y)
        except BaglantiHatasi as e:
            self.t_ozel.setRowCount(0); return self.gunluk.yaz(f"HATA: {e}")
        self.t_ozel.setRowCount(len(o))
        for i, (a, d) in enumerate(o.items()):
            self.t_ozel.setItem(i, 0, QTableWidgetItem(a)); self.t_ozel.setItem(i, 1, QTableWidgetItem(str(d)))

    def ozellik_yaz(self):
        y, ad, deger = self._secili_yol(), self.e_ad.text().strip(), self.e_deger.text()
        if not y:
            return uyar(self, "Önce listeden bir belge seçin.")
        if not ad:
            return uyar(self, "Özellik adı boş olamaz.")
        try:
            self.b.ozellik_yaz(y, ad, deger)
        except BaglantiHatasi as e:
            return uyar(self, e)
        self.gunluk.yaz(f"{os.path.basename(y)}: {ad} = {deger}"); self.ozellikleri_goster()

    def kutle(self):
        y = self._secili_yol()
        if not y:
            return
        try:
            k = self.b.kutle_ozellikleri(y)
        except BaglantiHatasi as e:
            return uyar(self, e)
        self.l_kutle.setText(f"Kütle: {k['kutle_kg']:.3f} kg   ·   Hacim: {k['hacim_m3'] * 1e6:.1f} cm³   ·   Yüzey alanı: {k['yuzey_m2'] * 1e4:.1f} cm²")

    # ------------------------------------------------------------------- BOM
    def _bom_sekmesi(self):
        self.c_montaj = QComboBox(); self.c_montaj.setMinimumWidth(300)
        b = QPushButton("BOM çıkar"); b.setObjectName("birincil"); b.clicked.connect(self.bom_cikar)
        b2 = QPushButton("Excel'e aktar…"); b2.clicked.connect(lambda: self.bom_aktar("xlsx")); b3 = QPushButton("CSV'ye aktar…"); b3.clicked.connect(lambda: self.bom_aktar("csv"))
        h = QHBoxLayout()
        for w in (QLabel("Montaj:"), self.c_montaj, b, b2, b3):
            h.addWidget(w)
        h.addStretch()
        self.t_bom = tablo_yap(I.BOM_SUTUNLARI); self.l_bom = QLabel(""); self.bom = []
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(h); l.addWidget(self.t_bom, 1); l.addWidget(self.l_bom); self.sekmeler.addTab(w, "BOM")

    def bom_cikar(self):
        y = self.c_montaj.currentData()
        if not y or not self._hazir():
            return uyar(self, "Açık bir montaj seçin (montaj SolidWorks'te açık olmalı).") if not y else None
        try:
            self.bom = I.bom_satirlari(self.b, y)
        except BaglantiHatasi as e:
            return uyar(self, e)
        self.t_bom.setRowCount(len(self.bom))
        for i, s in enumerate(self.bom):
            for j, v in enumerate(s):
                h = QTableWidgetItem(str(v))
                if j >= 5:
                    h.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.t_bom.setItem(i, j, h)
        self.l_bom.setText(f"{len(self.bom)} farklı parça · toplam {sum(s[5] for s in self.bom)} adet · toplam kütle {sum(s[7] for s in self.bom):.3f} kg")
        self.gunluk.yaz(f"BOM çıkarıldı: {os.path.basename(y)} ({len(self.bom)} satır)")

    def bom_aktar(self, tur):
        if not self.bom:
            return uyar(self, "Önce 'BOM çıkar'a basın.")
        y, _ = QFileDialog.getSaveFileName(self, "Kaydet", f"BOM_{datetime.now():%Y%m%d}.{tur}", "Excel (*.xlsx)" if tur == "xlsx" else "CSV (*.csv)")
        if y:
            try:
                (I.bom_excel_yaz if tur == "xlsx" else I.bom_csv_yaz)(y, self.bom)
            except OSError as e:
                return uyar(self, f"Dosya yazılamadı (açık olabilir):\n{e}")
            self.gunluk.yaz(f"BOM kaydedildi: {y}")

    # ----------------------------------------------------- toplu dışa aktarma
    def _disa_sekmesi(self):
        self.l_disa_say = QLabel("")
        self.lst = QListWidget(); self.lst.setSelectionMode(QAbstractItemView.ExtendedSelection)
        b_klasor = QPushButton("Klasörden dosya ekle…"); b_klasor.clicked.connect(self.klasor_ekle)
        b_acik = QPushButton("Açık belgeleri ekle"); b_acik.clicked.connect(self.acik_ekle)
        b_sil = QPushButton("Seçilileri çıkar"); b_sil.clicked.connect(lambda: [self.lst.takeItem(self.lst.row(i)) for i in self.lst.selectedItems()])
        b_temiz = QPushButton("Listeyi temizle"); b_temiz.clicked.connect(self.lst.clear)
        h = QHBoxLayout()
        for w in (b_klasor, b_acik, b_sil, b_temiz):
            h.addWidget(w)
        h.addStretch()
        self.c_bicim = QComboBox(); self.c_bicim.addItems(list(DISA_AKTAR_BICIMLERI)); self.e_sablon = QLineEdit("{dosya}")
        self.e_hedef = QLineEdit(os.path.join(os.path.expanduser("~"), "SW_Cikti")); b_gozat = QPushButton("Gözat…"); b_gozat.clicked.connect(self.hedef_sec)
        self.k_ezme = QCheckBox("Aynı adlı dosyanın üzerine yaz")
        f = QFormLayout(); f.addRow("Biçim:", self.c_bicim); f.addRow("Dosya adı şablonu:", self.e_sablon)
        hh = QHBoxLayout(); hh.addWidget(self.e_hedef); hh.addWidget(b_gozat); f.addRow("Hedef klasör:", hh); f.addRow(self.k_ezme)
        self.ilerleme = QProgressBar(); self.l_disa = QLabel("Şablonda {dosya} ve belge özellikleri kullanılabilir: {dosya}_{Revision}")
        self.l_disa.setStyleSheet("color:#64748b")
        b_calistir = QPushButton("Dışa aktar"); b_calistir.setObjectName("birincil"); b_calistir.clicked.connect(self.disa_aktar)
        g = QGroupBox("Dosyalar"); gl = QVBoxLayout(g); gl.addLayout(h); gl.addWidget(self.lst, 1); gl.addWidget(self.l_disa_say)
        w = QWidget(); l = QVBoxLayout(w); l.addWidget(g, 1); l.addLayout(f); l.addWidget(self.l_disa); l.addWidget(self.ilerleme); l.addWidget(b_calistir)
        self.sekmeler.addTab(w, "Toplu dışa aktarma")

    def hedef_sec(self):
        d = QFileDialog.getExistingDirectory(self, "Hedef klasör", self.e_hedef.text())
        if d:
            self.e_hedef.setText(d)

    def _listeye(self, yollar):
        var = {self.lst.item(i).text().lower() for i in range(self.lst.count())}
        for y in yollar:
            if y.lower() not in var:
                self.lst.addItem(QListWidgetItem(y)); var.add(y.lower())
        self.l_disa_say.setText(f"{self.lst.count()} dosya listede")

    def klasor_ekle(self):
        d = QFileDialog.getExistingDirectory(self, "SolidWorks dosyalarının klasörü")
        if d:
            self._listeye(I.klasordeki_belgeler(d))

    def acik_ekle(self):
        if self._hazir():
            self._listeye(self.yollar)

    def _ilerle(self, i, n, ad):
        self.ilerleme.setMaximum(n); self.ilerleme.setValue(i); self.l_disa.setText(f"{i}/{n}  {os.path.basename(ad)}"); QApplication.processEvents()

    def disa_aktar(self):
        yollar = [self.lst.item(i).text() for i in range(self.lst.count())]
        if not yollar:
            return uyar(self, "Listede dosya yok.")
        if not self._hazir():
            return
        try:
            s = I.toplu_disa_aktar(self.b, yollar, self.c_bicim.currentText(), self.e_hedef.text().strip(), self.e_sablon.text() or "{dosya}", self._ilerle, self.k_ezme.isChecked())
        except (BaglantiHatasi, OSError) as e:
            return uyar(self, e)
        for y, h in s.basarili:
            self.gunluk.yaz(f"OK    {os.path.basename(y)} → {h}")
        for y, m in s.hatalar:
            self.gunluk.yaz(f"HATA  {os.path.basename(y)}: {m}")
        self.l_disa.setText(f"Bitti: {s.ozet}"); self.sekmeler.setCurrentIndex(self.sekmeler.count() - 1) if s.hatalar else None
        QMessageBox.information(self, "Dışa aktarma", f"{s.ozet}\nHedef: {self.e_hedef.text()}" + ("\n\nHatalar günlükte." if s.hatalar else ""))

    # ------------------------------------------------------ toplu özellik yazma
    def _ozellik_sekmesi(self):
        self.satirlar_csv = []; self.e_csv_klasor = QLineEdit(); self.e_csv_klasor.setPlaceholderText("Dosya adları göreliyse bu klasörde aranır")
        b_csv = QPushButton("CSV yükle…"); b_csv.clicked.connect(self.csv_yukle); b_uygula = QPushButton("Özellikleri yaz"); b_uygula.setObjectName("birincil"); b_uygula.clicked.connect(self.csv_uygula)
        b_k = QPushButton("Klasör seç…"); b_k.clicked.connect(lambda: self.e_csv_klasor.setText(QFileDialog.getExistingDirectory(self, "Klasör") or self.e_csv_klasor.text()))
        h = QHBoxLayout()
        for w in (b_csv, QLabel("Klasör:"), self.e_csv_klasor, b_k, b_uygula):
            h.addWidget(w)
        self.t_csv = tablo_yap(["dosya"]); self.l_csv = QLabel("CSV biçimi: ilk sütun 'dosya', sonraki sütunlar özellik adları (örn. dosya;Proje;Cizen;Revision). Boş hücreler atlanır.")
        self.l_csv.setStyleSheet("color:#64748b"); self.l_csv.setWordWrap(True)
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(h); l.addWidget(self.l_csv); l.addWidget(self.t_csv, 1); self.sekmeler.addTab(w, "Toplu özellik (CSV)")

    def csv_yukle(self):
        y, _ = QFileDialog.getOpenFileName(self, "CSV aç", "", "CSV (*.csv)")
        if not y:
            return
        try:
            adlar, self.satirlar_csv = I.ozellik_csv_oku(y)
        except (BaglantiHatasi, OSError) as e:
            return uyar(self, e)
        self.t_csv.setColumnCount(len(adlar) + 1); self.t_csv.setHorizontalHeaderLabels(["dosya"] + adlar); self.t_csv.setRowCount(len(self.satirlar_csv))
        for i, s in enumerate(self.satirlar_csv):
            for j, a in enumerate(["dosya"] + adlar):
                self.t_csv.setItem(i, j, QTableWidgetItem(s.get(a, "")))

    def csv_uygula(self):
        if not self.satirlar_csv:
            return uyar(self, "Önce bir CSV yükleyin.")
        if not self._hazir():
            return
        if QMessageBox.question(self, "Onay", f"{len(self.satirlar_csv)} dosyaya özellik yazılacak ve dosyalar kaydedilecek. Devam edilsin mi?") != QMessageBox.Yes:
            return
        s = I.toplu_ozellik_yaz(self.b, self.satirlar_csv, self.e_csv_klasor.text().strip(), lambda i, n, d: QApplication.processEvents())
        for d, m in s.basarili:
            self.gunluk.yaz(f"OK    {d}: {m}")
        for d, m in s.hatalar:
            self.gunluk.yaz(f"HATA  {d}: {m}")
        QMessageBox.information(self, "Özellik yazma", s.ozet + ("\n\nHatalar günlükte." if s.hatalar else ""))

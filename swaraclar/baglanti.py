"""SolidWorks bağlantı katmanı.

`Baglanti`      : arayüz (soyut sınıf)
`GercekBaglanti`: SolidWorks COM API'si (pywin32) — SolidWorks açık/kurulu olmalıdır
`SahteBaglanti` : bellek içi sahte belgeler — SolidWorks olmadan denemek/test etmek için
"""
import os
from dataclasses import dataclass, field

BELGE_TIPLERI = {1: "Parça", 2: "Montaj", 3: "Çizim"}
TIP_UZANTI = {".sldprt": 1, ".sldasm": 2, ".slddrw": 3}
DISA_AKTAR_BICIMLERI = {"PDF": ".pdf", "STEP": ".step", "IGES": ".igs", "DXF": ".dxf", "DWG": ".dwg", "STL": ".stl", "Parasolid": ".x_t"}


class BaglantiHatasi(RuntimeError):
    pass


@dataclass
class Bilesen:
    yol: str
    miktar: int = 1
    ozellikler: dict = field(default_factory=dict)

    @property
    def dosya(self):
        return os.path.splitext(os.path.basename(self.yol))[0]


class Baglanti:
    ad = "soyut"

    def bagli(self) -> bool: raise NotImplementedError
    def acik_belgeler(self) -> list: raise NotImplementedError                  # [yol]
    def ozellikleri_oku(self, yol) -> dict: raise NotImplementedError           # {ad: değer}
    def ozellik_yaz(self, yol, ad, deger): raise NotImplementedError
    def bilesenler(self, yol) -> list: raise NotImplementedError                # [Bilesen] (montajın üst seviye bileşenleri, tekilleştirilmiş)
    def kutle_ozellikleri(self, yol) -> dict: raise NotImplementedError         # {kutle_kg, hacim_m3, yuzey_m2}
    def disa_aktar(self, yol, hedef): raise NotImplementedError                 # hedef dosya yolu; uzantı biçimi belirler
    def kaydet(self, yol): raise NotImplementedError
    def kapat(self, yol): pass


# ============================================================== sahte bağlantı
class SahteBaglanti(Baglanti):
    """Bellek içi belge deposu. belgeler: {yol: dict(tip, ozellikler, bilesenler, kutle_kg, hacim_m3, yuzey_m2)}."""
    ad = "Sahte (demo)"

    def __init__(self, belgeler=None):
        self.belgeler = belgeler if belgeler is not None else {}
        self.disa_aktarilan = []                       # [(yol, hedef)]
        self.kaydedilen = []
        self.hata_yollari = set()                      # bu yollarda işlem hata verir (test için)

    def bagli(self):
        return True

    def _belge(self, yol):
        if yol in self.hata_yollari:
            raise BaglantiHatasi(f"Belge açılamadı: {yol}")
        if yol not in self.belgeler:
            raise BaglantiHatasi(f"Belge bulunamadı: {yol}")
        return self.belgeler[yol]

    def acik_belgeler(self):
        return list(self.belgeler)

    def ozellikleri_oku(self, yol):
        return dict(self._belge(yol).get("ozellikler", {}))

    def ozellik_yaz(self, yol, ad, deger):
        self._belge(yol).setdefault("ozellikler", {})[ad] = deger

    def bilesenler(self, yol):
        b = self._belge(yol)
        if b.get("tip") != 2:
            raise BaglantiHatasi("Bu belge bir montaj değil.")
        sayac = {}
        for y in b.get("bilesenler", []):
            sayac[y] = sayac.get(y, 0) + 1
        return [Bilesen(y, n, self.ozellikleri_oku(y) if y in self.belgeler else {}) for y, n in sayac.items()]

    def kutle_ozellikleri(self, yol):
        b = self._belge(yol)
        return dict(kutle_kg=b.get("kutle_kg", 0.0), hacim_m3=b.get("hacim_m3", 0.0), yuzey_m2=b.get("yuzey_m2", 0.0))

    def disa_aktar(self, yol, hedef):
        self._belge(yol)
        self.disa_aktarilan.append((yol, hedef))

    def kaydet(self, yol):
        self._belge(yol); self.kaydedilen.append(yol)


def demo_belgeler(klasor="C:\\Demo"):
    """Arayüzü denemek için örnek montaj ve parçalar."""
    p = lambda ad: os.path.join(klasor, ad)
    return {
        p("Sasi.SLDASM"): dict(tip=2, ozellikler={"Description": "Şasi montajı", "Revision": "B", "Material": ""},
                                bilesenler=[p("Profil_40x40.SLDPRT")] * 4 + [p("Kose_baglanti.SLDPRT")] * 8 + [p("Civata_M8.SLDPRT")] * 16,
                                kutle_kg=18.4, hacim_m3=0.0023, yuzey_m2=1.92),
        p("Profil_40x40.SLDPRT"): dict(tip=1, ozellikler={"Description": "Alüminyum profil 40x40", "Material": "6063-T5", "Revision": "A"}, kutle_kg=3.1, hacim_m3=0.00115, yuzey_m2=0.38),
        p("Kose_baglanti.SLDPRT"): dict(tip=1, ozellikler={"Description": "Köşe bağlantı", "Material": "AISI 304"}, kutle_kg=0.12, hacim_m3=0.000015, yuzey_m2=0.01),
        p("Civata_M8.SLDPRT"): dict(tip=1, ozellikler={"Description": "Cıvata M8x20", "Material": "Çelik 8.8"}, kutle_kg=0.02, hacim_m3=0.0000025, yuzey_m2=0.003),
        p("Sasi.SLDDRW"): dict(tip=3, ozellikler={"Description": "Şasi imalat resmi"}),
    }


# ============================================================== gerçek bağlantı
class GercekBaglanti(Baglanti):
    """SolidWorks COM API'si üzerinden çalışır (pywin32). SolidWorks çalışıyorsa ona bağlanır, değilse başlatır."""
    ad = "SolidWorks"

    def __init__(self, gorunur=True):
        try:
            import pythoncom
            import win32com.client
        except ImportError as e:
            raise BaglantiHatasi("pywin32 kurulu değil. Kurmak için: python -m pip install pywin32") from e
        self._pc, self._wc = pythoncom, win32com.client
        try:
            self.sw = win32com.client.GetActiveObject("SldWorks.Application")
        except Exception:
            try:
                self.sw = win32com.client.Dispatch("SldWorks.Application")
            except Exception as e:
                raise BaglantiHatasi("SolidWorks'e bağlanılamadı. SolidWorks kurulu mu?") from e
        self.sw.Visible = gorunur

    def _ref_int(self):
        return self._wc.VARIANT(self._pc.VT_BYREF | self._pc.VT_I4, 0)

    def bagli(self):
        try:
            return self.sw.RevisionNumber is not None
        except Exception:
            return False

    def _acik_belge(self, yol):
        """Belge açıksa onu döndürür; değilse açar (ikinci değer: bizim mi açtık)."""
        m = self.sw.GetOpenDocumentByName(yol)
        if m is not None:
            return m, False
        tip = TIP_UZANTI.get(os.path.splitext(yol)[1].lower())
        if tip is None:
            raise BaglantiHatasi(f"Desteklenmeyen dosya türü: {yol}")
        if not os.path.exists(yol):
            raise BaglantiHatasi(f"Dosya bulunamadı: {yol}")
        hata, uyari = self._ref_int(), self._ref_int()
        m = self.sw.OpenDoc6(yol, tip, 1, "", hata, uyari)          # 1 = swOpenDocOptions_Silent
        if m is None:
            raise BaglantiHatasi(f"Belge açılamadı (hata kodu {hata.value}): {yol}")
        return m, True

    def acik_belgeler(self):
        yollar, m = [], self.sw.GetFirstDocument()
        while m is not None:
            yollar.append(m.GetPathName()); m = m.GetNext()
        return [y for y in yollar if y]

    def _ozellik_yoneticisi(self, model):
        return model.Extension.CustomPropertyManager("")           # "" = dosya düzeyi özellikler

    def ozellikleri_oku(self, yol):
        m, bizim = self._acik_belge(yol)
        try:
            mgr = self._ozellik_yoneticisi(m)
            adlar = mgr.GetNames() or ()
            return {a: mgr.Get(a) for a in adlar}
        finally:
            if bizim:
                self.sw.CloseDoc(m.GetTitle())

    def ozellik_yaz(self, yol, ad, deger):
        m, bizim = self._acik_belge(yol)
        try:
            mgr = self._ozellik_yoneticisi(m)
            mgr.Add3(ad, 30, deger, 2)                              # 30 = swCustomInfoText, 2 = değeri değiştir
            m.Save3(1, self._ref_int(), self._ref_int())            # sessiz kaydet
        finally:
            if bizim:
                self.sw.CloseDoc(m.GetTitle())

    def bilesenler(self, yol):
        m, bizim = self._acik_belge(yol)
        try:
            if m.GetType() != 2:
                raise BaglantiHatasi("Bu belge bir montaj değil.")
            sayac = {}
            for c in (m.GetComponents(True) or ()):                # True = yalnızca üst seviye
                if c.IsSuppressed():
                    continue
                y = c.GetPathName()
                sayac[y] = sayac.get(y, 0) + 1
            out = []
            for y, n in sayac.items():
                try:
                    ozel = self.ozellikleri_oku(y)
                except BaglantiHatasi:
                    ozel = {}
                out.append(Bilesen(y, n, ozel))
            return out
        finally:
            if bizim:
                self.sw.CloseDoc(m.GetTitle())

    def kutle_ozellikleri(self, yol):
        m, bizim = self._acik_belge(yol)
        try:
            mp = m.Extension.CreateMassProperty()
            return dict(kutle_kg=mp.Mass, hacim_m3=mp.Volume, yuzey_m2=mp.SurfaceArea)
        finally:
            if bizim:
                self.sw.CloseDoc(m.GetTitle())

    def disa_aktar(self, yol, hedef):
        m, bizim = self._acik_belge(yol)
        try:
            hata, uyari = self._ref_int(), self._ref_int()
            bos = self._wc.VARIANT(self._pc.VT_DISPATCH, None)
            basarili = m.Extension.SaveAs3(hedef, 0, 1, bos, bos, hata, uyari)     # 1 = sessiz
            if not basarili:
                raise BaglantiHatasi(f"Dışa aktarma başarısız (hata {hata.value}): {hedef}")
        finally:
            if bizim:
                self.sw.CloseDoc(m.GetTitle())

    def kaydet(self, yol):
        m, bizim = self._acik_belge(yol)
        try:
            m.Save3(1, self._ref_int(), self._ref_int())
        finally:
            if bizim:
                self.sw.CloseDoc(m.GetTitle())

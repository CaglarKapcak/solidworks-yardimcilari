"""Başlatma:  python -m swaraclar [--demo]"""
import argparse
import sys
from pathlib import Path

from PySide6.QtGui import QIcon

from .arayuz import AnaPencere, uygulama_olustur
from .baglanti import SahteBaglanti, demo_belgeler


def main(argv=None):
    p = argparse.ArgumentParser(prog="swaraclar"); p.add_argument("--demo", action="store_true", help="SolidWorks yerine örnek verilerle aç")
    a = p.parse_args(argv)
    app = uygulama_olustur()
    ikon = Path(__file__).resolve().parent.parent / "assets" / "icon.png"
    if ikon.exists():
        app.setWindowIcon(QIcon(str(ikon)))
    w = AnaPencere(SahteBaglanti(demo_belgeler()) if a.demo else None); w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

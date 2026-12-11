"""Kullanım: python -m mizrap DOSYA --enstruman baglama --duzen baglama [--ayir] [--transpoze N] [--bpm X] [--sade]"""
import argparse
import sys
from pathlib import Path

from .cikar import cikar, metin
from .enstruman import PROFILLER
from .yazici import yaz_hepsi


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mizrap", description="Mızrap: ses dosyasından çalınabilir melodi notası çıkarır.")
    ap.add_argument("dosya")
    ap.add_argument("--enstruman", default="baglama", choices=sorted({e for e, _ in PROFILLER}))
    ap.add_argument("--duzen", help="baglama: baglama|kara|misket; gitar: standart")
    ap.add_argument("--ayir", action="store_true", help="Demucs ile davul/bas'ı ayıkla (htdemucs modeli ilk kullanımda ~84 MB iner)")
    ap.add_argument("--transpoze", type=int, help="yarım ton; verilmezse otomatik oktav kaydırma")
    ap.add_argument("--bpm", type=float, help="tempo tahminini geçersiz kıl")
    ap.add_argument("--sade", action="store_true",
                    help="agresif temizlik: parçalanmış/tekrar eden notaları, oktav gidip gelmelerini, 16'lık süsleri "
                         "birleştirir (daha okunaklı ama gerçek tekrarları da yutabilir); varsayılan güvenli mod")
    ap.add_argument("--cikti", help="MusicXML/MIDI/HTML klasörü (varsayılan: ses dosyasının yanında <ad>_nota/)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        p = cikar(a.dosya, a.enstruman, a.duzen, a.ayir, a.transpoze, a.bpm, a.sade)
        print(metin(p))
        d = Path(a.dosya)
        for y in yaz_hepsi(p, a.dosya, a.cikti or d.with_name(d.stem + "_nota")):
            print(f"Yazıldı: {y}")
    except (RuntimeError, ValueError) as e:
        sys.exit(f"Hata: {e}")


if __name__ == "__main__":
    main()

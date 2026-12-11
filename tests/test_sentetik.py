"""Sentetik ses testleri: bilinen melodi + alçak eşlik akorları sentezlenir, melodinin geri çıktığı doğrulanır.
Çalıştır: python -m pytest tests  (ya da: python tests/test_sentetik.py)"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from notacikar import cikar  # noqa: E402
from notacikar.enstruman import baglama_perde, parmakla, profil_al, sigdir  # noqa: E402
from notacikar.veri import Nota  # noqa: E402

SR = 22050
BPM = 100
# Neşeye Övgü başı: (MIDI, 16'lık adım sayısı); tekrar eden notalar atak tespitini de sınar
MELODI = [(76, 4), (76, 4), (77, 4), (79, 4), (79, 4), (77, 4), (76, 4), (74, 4),
          (72, 4), (72, 4), (74, 4), (76, 4), (76, 6), (74, 2), (74, 8),
          (76, 2), (79, 2), (81, 4), (79, 4), (77, 4)]
AKOR = [[48, 55], [43, 50], [48, 55], [43, 50], [48, 55]]  # her biri 1 ölçü, melodiden zayıf


def ton(midi, sure, guc):
    t = np.arange(int(sure * SR)) / SR
    f = 440 * 2 ** ((midi - 69) / 12)
    y = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 6) if f * k < SR / 2)
    zarf = np.minimum(1, t / 0.01) * np.exp(-2.5 * t) * np.minimum(1, (sure - t) / 0.02)
    return guc * y * zarf


def sentezle(bas_sn=0.5):
    adim = 60 / BPM / 4
    n = int((bas_sn + sum(s for _, s in MELODI) * adim + 1) * SR)
    y = np.zeros(n)
    t = bas_sn
    for m, s in MELODI:
        i = int(t * SR)
        p = ton(m, s * adim * 0.95, 0.5)
        y[i:i + len(p)] += p
        t += s * adim
    for j, akor in enumerate(AKOR):
        i = int((bas_sn + j * 16 * adim) * SR)
        for m in akor:
            p = ton(m, 16 * adim * 0.95, 0.22)
            y[i:i + len(p)] += p[:max(0, n - i)]
    return (y / np.abs(y).max() * 0.8).astype(np.float32)


def _parca(**kw):
    with tempfile.TemporaryDirectory() as d:
        yol = Path(d) / "sentetik.wav"
        sf.write(yol, sentezle(), SR)
        return cikar(str(yol), **kw)


def test_melodi_geri_cikar():
    global BPM
    for BPM in (100, 72, 132):  # 150+ yarı tempo (75) çıkar: bilinen ikilik, --bpm ile düzeltilir
        _melodi_kontrol()
    BPM = 100


def _melodi_kontrol():
    p = _parca(enstruman_adi="gitar", transpoze=0)
    perdeler = [n.midi for n in p.notalar]
    beklenen = [m for m, _ in MELODI]
    assert perdeler == beklenen, f"\n{perdeler}\n{beklenen}"
    assert abs(p.bpm - BPM) / BPM < 0.03, p.bpm
    # nicemleme: başlangıçlar beklenen ızgarada (ilk notaya göre); süreler ±1 adım (legato kesmesi)
    bas = np.cumsum([0] + [s for _, s in MELODI[:-1]])
    assert [n.bas - p.notalar[0].bas for n in p.notalar] == list(bas)
    assert all(abs(n.sure - s) <= 1 for n, (_, s) in zip(p.notalar, MELODI))
    assert all(n.tel is not None for n in p.notalar)


def test_baglama_sigdirma_ve_perde():
    p = _parca(enstruman_adi="baglama", duzen="baglama")
    lo, hi = profil_al("baglama", "baglama").aralik
    assert p.transpoze % 12 == 0 and all(lo <= n.midi <= hi for n in p.notalar)
    assert [n.midi - p.transpoze for n in p.notalar] == [m for m, _ in MELODI]
    assert all(n.tel is not None and n.perde is not None for n in p.notalar)


def test_perde_tablosu():
    # dörtlü = 7. perde, beşli = 10. perde, oktav = 17. perde (Tura / Wikipedia)
    assert (baglama_perde(5), baglama_perde(7), baglama_perde(12), baglama_perde(0)) == (7, 10, 17, 0)
    assert baglama_perde(14) == 17 + 3


def test_parmaklama_sicramayi_azaltir():
    pr = profil_al("gitar")
    notalar = [Nota(i, 1, m, 1, 0, 0) for i, m in enumerate([67, 69, 71, 72, 74])]
    sigdir(notalar, pr, 0)
    parmakla(notalar, pr)
    konum = [n.perde for n in notalar if n.perde]
    assert max(konum) - min(konum) <= 4, [(n.tel, n.perde) for n in notalar]


if __name__ == "__main__":
    for ad, f in list(globals().items()):
        if ad.startswith("test_"):
            f()
            print("OK", ad)

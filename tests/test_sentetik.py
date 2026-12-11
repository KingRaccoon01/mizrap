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
from notacikar.melodi import oktav_duzelt, oktav_kacamak, temizle  # noqa: E402
from notacikar.ritim import nicemle  # noqa: E402
from notacikar.veri import HamNota, Nota  # noqa: E402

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


def sentezle(bas_sn=0.5, melodi=None, akor=None):
    melodi, akor = melodi or MELODI, AKOR if akor is None else akor
    adim = 60 / BPM / 4
    n = int((bas_sn + max(sum(s for _, s in melodi), 16 * len(akor)) * adim + 1) * SR)
    y = np.zeros(n)
    t = bas_sn
    for m, s in melodi:
        i = int(t * SR)
        p = ton(m, s * adim * 0.95, 0.5)
        y[i:i + len(p)] += p
        t += s * adim
    for j, ak in enumerate(akor):
        i = int((bas_sn + j * 16 * adim) * SR)
        for m in ak:
            p = ton(m, 16 * adim * 0.95, 0.22)
            y[i:i + len(p)] += p[:max(0, n - i)]
    return (y / np.abs(y).max() * 0.8).astype(np.float32)


def _parca(ses=None, **kw):
    with tempfile.TemporaryDirectory() as d:
        yol = Path(d) / "sentetik.wav"
        sf.write(yol, sentezle() if ses is None else ses, SR)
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


def test_parmaklama_tutarli_ve_acik_tel():
    # bağlama düzeni (alt La3, orta Sol3, üst Re3): Re4 hep aynı yerde, Sol3 açık orta telde, el az kayar
    pr = profil_al("baglama", "baglama")
    dizi = [69, 67, 69, 62, 55, 62, 64, 62, 60, 62, 55, 57, 62, 69, 62]
    notalar = [Nota(i, 1, m, 1, 0, 0) for i, m in enumerate(dizi)]
    kayma = parmakla(notalar, pr)
    yer = {}
    for n in notalar:
        yer.setdefault(n.midi, set()).add((n.tel, n.perde))
    assert all(len(v) == 1 for v in yer.values()), yer
    assert yer[55] == {(1, 0)} and yer[57] == {(0, 0)}, yer  # açık teller
    assert kayma <= 2, kayma


def _ham(bas, sure, midi, atak=0.95, siddet=0.6):
    return HamNota(bas, bas + sure, midi, siddet, atak)


def test_temizle_sade_oktav_parcalanma_sus():
    a = 0.1  # 16'lık (sn)
    ns = [_ham(0.0, 0.4, 60), _ham(0.4, 0.4, 62), _ham(0.8, 0.4, 64),
          _ham(1.2, 0.4, 77),                                         # oktav hatası: Fa4 (65) olmalı
          _ham(1.6, 0.4, 67),
          _ham(2.0, 0.3, 69), _ham(2.3, 0.3, 69, atak=0.5), _ham(2.6, 0.3, 69, atak=0.55),  # parçalanmış uzun La
          _ham(2.9, 0.1, 50, atak=0.2),                               # kısa ataksız kırıntı
          _ham(3.0, 0.4, 69), _ham(3.4, 0.4, 69, atak=0.9)]           # gerçek tekrarlar (güçlü atak)
    t = temizle(ns, a, sade=True)
    assert [n.midi for n in t] == [60, 62, 64, 65, 67, 69, 69, 69], [n.midi for n in t]
    assert abs(t[5].bit_sn - 2.9) < 1e-9  # üç parça tek nota
    # gerçek oktav sıçramalı kesit (4+ nota) korunur
    yuksek = [_ham(i * 0.4, 0.4, m) for i, m in enumerate([60, 62, 64, 72, 74, 76, 77, 76])]
    assert [n.midi for n in temizle(yuksek, a, sade=True)] == [60, 62, 64, 72, 74, 76, 77, 76]
    # hakem örneği La4→Re3→La3: Re3 oktav kaçamağı; aralık verilince aralık dışına çıkılmaz
    assert oktav_duzelt([69, 69, 50, 57]) == [69, 69, 62, 57]
    assert oktav_duzelt([45, 81, 69], lo=50, hi=76) == [57, 69, 69]


def test_temizle_guvenli():
    a = 0.1
    ns = [_ham(0.0, 0.4, 60), _ham(0.4, 0.4, 62), _ham(0.8, 0.4, 64),
          _ham(1.2, 0.4, 77),                                         # tek, yalıtılmış oktav kaçamağı → 65
          _ham(1.6, 0.4, 67),
          _ham(2.0, 0.3, 69), _ham(2.3, 0.3, 69, atak=0.1),           # bitişik, açıkça ataksız devam → birleşir
          _ham(2.6, 0.3, 69, atak=0.6),                               # orta atak: tekrar olabilir → ayrı kalır
          _ham(2.9, 0.05, 50, atak=0.1)]                              # 16'lıktan kısa ataksız kırıntı → atılır
    t = temizle(ns, a)
    assert [(n.midi, round(n.bit_sn, 2)) for n in t] == [(60, 0.4), (62, 0.8), (64, 1.2), (65, 1.6), (67, 2.0),
                                                         (69, 2.6), (69, 2.9)], [(n.midi, n.bit_sn) for n in t]
    # oktav gidip gelmesi ve tek gerçek sıçrama korunur
    git = [64, 76, 64, 76, 64, 76, 64]
    assert [n.midi for n in temizle([_ham(i * 0.2, 0.2, m) for i, m in enumerate(git)], a)] == git
    assert oktav_kacamak([60, 62, 64, 72, 74]) == [60, 62, 64, 72, 74]


def test_nicemle_sekizlik_ve_legato():
    # 120 BPM, 16'lık = 0.125 sn. Kayık başlangıç (2.45 adım) 8'liğe (2) çekilir; tam 16'lık (5.0) kalır;
    # kısa boşluk doldurulur; 16'lık zayıf ve ataksız süs öncekine katılır
    a = 0.125
    h = [_ham(0.0, 1.5 * a, 60), _ham(2.45 * a, 2.4 * a, 62), _ham(5.0 * a, 3 * a, 64),
         _ham(8.0 * a, 1.0 * a, 65, siddet=0.2, atak=0.2), _ham(9.0 * a, 4 * a, 67)]
    ns = nicemle(h, 120, 0.0)
    assert [(n.bas, n.sure, n.midi) for n in ns] == [(0, 2, 60), (2, 3, 62), (5, 4, 64), (9, 4, 67)], \
        [(n.bas, n.sure, n.midi) for n in ns]
    # güvenli mod: ataklı 16'lık tekrarlar ve ataklı zayıf 16'lık kalır; sade modda katılır
    h = [_ham(0.0, 2 * a, 64)] + [_ham((2 + i) * a, a, 67) for i in range(4)] + \
        [_ham(6 * a, a, 65, siddet=0.2), _ham(7 * a, 2 * a, 64)]
    assert [(n.midi, n.sure) for n in nicemle(h, 120, 0.0)] == [(64, 2)] + [(67, 1)] * 4 + [(65, 1), (64, 2)]
    assert [(n.midi, n.sure) for n in nicemle(h, 120, 0.0, sade=True)] == [(64, 2), (67, 5), (64, 2)]


def _uctan_uca(melodi_, bpm, **kw):
    """Hakem senaryoları: melodiyi (eşliksiz akorla) sentezle, varsayılan modda aynen geri çıkmalı."""
    global BPM
    eski, BPM = BPM, bpm
    try:
        ses = sentezle(melodi=melodi_, akor=[[48, 55]] * (sum(s for _, s in melodi_) // 16))
        p = _parca(ses, enstruman_adi="gitar", transpoze=0, bpm=bpm, **kw)
    finally:
        BPM = eski
    return [(n.midi, n.sure) for n in p.notalar]


def test_uctan_uca_tekrar_ve_oktav():
    for mel, bpmler in (([(72, 4), (74, 4)] + [(76, 2)] * 8 + [(74, 4), (72, 4)], (100, 132)),  # 8'lik tekrar
                        ([(72, 4), (74, 4)] + [(76, 1)] * 8 + [(74, 4), (72, 4)], (100, 132, 150)),  # 16'lık tekrar
                        ([(64, 2), (76, 2)] * 6 + [(64, 4)], (100, 132))):                    # oktav gidip gelme
        for bpm in bpmler:
            cik = _uctan_uca(mel, bpm)
            assert cik == mel, f"{bpm}\n{cik}\n{mel}"


def test_hizli_16lik_skala():
    # Basic Pitch'in sabit 128 ms asgari nota süresi 150 BPM'de 32 notanın 6'sını bırakıyordu; tempoya göre iner
    import difflib
    skala = [(m, 1) for m in [60, 62, 64, 65, 67, 69, 71, 72, 74, 72, 71, 69, 67, 65, 64, 62]] * 2
    for bpm in (140, 150):
        cik = [m for m, _ in _uctan_uca(skala, bpm)]
        tutulan = sum(b.size for b in difflib.SequenceMatcher(None, [m for m, _ in skala], cik).get_matching_blocks())
        assert tutulan >= 28 and len(cik) - tutulan <= 2, f"{bpm}: {tutulan}/32, {len(cik)} nota\n{cik}"


def _orta_atakli_tekrar():
    """La4-Do5 sonra 4 kez yeniden vurulan Mi5 (sesi kesilmeden %80 çukurla: model atağı ~0.55-0.6 verir), sonra Re5.
    Gerçek seste orta ataklı tekrar ile parçalanmış uzun nota ham veriden ayırt edilemez."""
    adim = 60 / BPM / 4
    sure = 8 * adim
    t = np.arange(int(sure * SR)) / SR
    f = 440 * 2 ** ((76 - 69) / 12)
    zarf = np.ones_like(t)
    for i in (1, 2, 3):
        zarf -= 0.8 * np.exp(-0.5 * ((t - i * 2 * adim) / 0.01) ** 2)
    zarf *= np.minimum(1, t / 0.01) * np.minimum(1, (sure - t) / 0.02)
    mi = 0.5 * zarf * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 6))
    y = np.zeros(int((0.5 + 18 * adim + 1) * SR))
    for m, s, bas in ((69, 4, 0), (72, 4, 4), (None, 8, 8), (74, 4, 16)):
        p = mi if m is None else ton(m, s * adim * 0.95, 0.5)
        i = int((0.5 + bas * adim) * SR)
        y[i:i + len(p)] += p
    return (y / np.abs(y).max() * 0.8).astype(np.float32)


def test_sigdir_iki_mod_ayni_oktav():
    # Aynı melodi: sade hâli temiz uzun notalar; güvenli hâli ek olarak kısa oktav-üstü kırıntılar taşır.
    # Eski ölçüt ("aralığa en çok nota") ikisine bir oktav farklı transpoze veriyordu (Raiden: -12 / 0).
    pr = profil_al("baglama", "baglama")
    ana = [62, 64, 65, 67, 69, 70, 72, 70, 67, 65]
    sade = [Nota(4 * i, 4, m, 1, 0, 0) for i, m in enumerate(ana)]
    guvenli = [Nota(4 * i, 4, m, 1, 0, 0) for i, m in enumerate(ana)] + \
        [Nota(40 + i, 1, m, 1, 0, 0) for i, m in enumerate([79, 81, 82, 84, 79, 81, 82, 84, 81, 79, 86])]
    assert sigdir(sade, pr) == sigdir(guvenli, pr) == 0
    # melodi iki oktav aşağıda/yukarıda olsa da iki küme birlikte kayar
    for k in (-24, 24):
        def kume(ek):  # sigdir yerinde değiştirir: her çağrıya taze nota
            return [Nota(4 * i, 4, m + k, 1, 0, 0) for i, m in enumerate(ana)] + \
                [Nota(40 + i, 1, m + k, 1, 0, 0) for i, m in enumerate(ek)]
        assert sigdir(kume([]), pr) == sigdir(kume([79, 81, 84, 86]), pr) == -k


def test_orta_atakli_tekrar_guvenli_ve_sade():
    ses = _orta_atakli_tekrar()
    kw = dict(enstruman_adi="gitar", transpoze=0, bpm=BPM)
    assert [(n.midi, n.sure) for n in _parca(ses, **kw).notalar] == [(69, 4), (72, 4)] + [(76, 2)] * 4 + [(74, 4)]
    # --sade: aynı ses parçalanmış uzun nota sayılıp tek Mi5'e birleştirilir
    assert [(n.midi, n.sure) for n in _parca(ses, sade=True, **kw).notalar] == [(69, 4), (72, 4), (76, 8), (74, 4)]


if __name__ == "__main__":
    for ad, f in list(globals().items()):
        if ad.startswith("test_"):
            f()
            print("OK", ad)

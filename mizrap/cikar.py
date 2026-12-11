"""Uçtan uca hat: ses dosyası -> Parca (nicemlenmiş, enstrümana sığdırılmış, tel/perde atanmış melodi)."""
from __future__ import annotations

import numpy as np

from . import enstruman, melodi, ritim, ses, tespit
from .veri import Parca


def ses_to_parca(audio: np.ndarray, enstruman_adi: str = "baglama", duzen: str | None = None,
                 transpoze: int | None = None, bpm: float | None = None, adim_per_vurus: int = 4,
                 sade: bool = False) -> Parca:
    kare, onset, zaman = tespit.posteriorgram(audio)
    tum = tespit.notalara_cevir(kare, onset, zaman, min_kare=6)  # tempo için ince çözüm: hızlı notalar da sayılsın
    if not tum:
        return Parca([], bpm or 120.0, adim_per_vurus)
    # Tempo tüm notalardan (eşlik ritmi de bilgi taşır), faz melodiden
    bpm = bpm or ritim.tempo_tahmin([n.bas_sn for n in tum], [n.siddet for n in tum])
    # Asgari nota süresi 16'lığa göre: Basic Pitch varsayılanı (11 kare = 128 ms) ~117 BPM üstünde 16'lıktan uzun,
    # model atağı doğru verse de hızlı pasajlar çözmede düşüyordu. ≤ 82 BPM'de varsayılan (11 kare) kalır.
    adim = 60 / bpm / adim_per_vurus
    min_kare = min(11, int(0.7 * adim * tespit.FPS))
    if min_kare != 6:
        tum = tespit.notalara_cevir(kare, onset, zaman, min_kare=min_kare)
    mel = melodi.melodi_ayikla(tum, min_sure=min(0.09, 0.6 * adim))
    if not mel:
        return Parca([], bpm, adim_per_vurus)
    mel = melodi.temizle(mel, adim, sade)
    t0 = ritim.faz_tahmin([n.bas_sn for n in mel], [n.siddet for n in mel], bpm, adim_per_vurus)
    notalar = ritim.nicemle(mel, bpm, t0, adim_per_vurus, sade=sade)
    p = enstruman.profil_al(enstruman_adi, duzen)
    k = enstruman.sigdir(notalar, p, transpoze, sade)
    enstruman.parmakla(notalar, p)
    return Parca(notalar, bpm, adim_per_vurus, 4, t0, p.ad, p.duzen, k, [ad for ad, _ in p.teller])


def cikar(yol: str, enstruman_adi: str = "baglama", duzen: str | None = None, ayir: bool = False,
          transpoze: int | None = None, bpm: float | None = None, sade: bool = False) -> Parca:
    """sade=False (varsayılan): güvenli temizlik, şüphede notayı bırakır. sade=True: agresif sadeleştirme
    (parçalanma/tekrar, oktav gidip gelmeleri, 16'lık süsler birleştirilir; gerçek tekrarları da yutabilir)."""
    if ayir:
        from .ayir import melodi_kokleri
        audio = melodi_kokleri(yol, tespit.SR)
    else:
        audio = ses.yukle(yol, tespit.SR)
    return ses_to_parca(audio, enstruman_adi, duzen, transpoze, bpm, sade=sade)


def metin(p: Parca) -> str:
    """Hızlı doğrulama için düz metin dökümü."""
    sat = [f"Tempo: {p.bpm:.1f} BPM, {p.vurus_per_olcu}/4, ızgara 1/{4 * p.adim_per_vurus}, "
           f"enstrüman: {p.enstruman} ({p.duzen}), transpoze: {p.transpoze:+d} yarım ton, {len(p.notalar)} nota"]
    for n in p.notalar:
        o, v = p.olcu(n)
        yer = f"{p.teller[n.tel]} perde {n.perde}" if n.tel is not None else "çalınamıyor"
        sat.append(f"ölçü {o:3d} vuruş {v:5.2f}  {n.ad:6s} süre {n.sure:2d}/{4 * p.adim_per_vurus}  {yer}")
    return "\n".join(sat)

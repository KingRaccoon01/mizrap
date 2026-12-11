"""Uçtan uca hat: ses dosyası -> Parca (nicemlenmiş, enstrümana sığdırılmış, tel/perde atanmış melodi)."""
from __future__ import annotations

import numpy as np

from . import enstruman, melodi, ritim, ses, tespit
from .veri import Parca


def ses_to_parca(audio: np.ndarray, enstruman_adi: str = "baglama", duzen: str | None = None,
                 transpoze: int | None = None, bpm: float | None = None, adim_per_vurus: int = 4) -> Parca:
    tum = tespit.notalari_bul(audio)
    mel = melodi.melodi_ayikla(tum)
    if not mel:
        return Parca([], bpm or 120.0, adim_per_vurus)
    # Tempo tüm notalardan (eşlik ritmi de bilgi taşır), faz melodiden
    bpm = bpm or ritim.tempo_tahmin([n.bas_sn for n in tum], [n.siddet for n in tum])
    mel = melodi.temizle(mel, 60 / bpm / adim_per_vurus)
    t0 = ritim.faz_tahmin([n.bas_sn for n in mel], [n.siddet for n in mel], bpm, adim_per_vurus)
    notalar = ritim.nicemle(mel, bpm, t0, adim_per_vurus)
    p = enstruman.profil_al(enstruman_adi, duzen)
    k = enstruman.sigdir(notalar, p, transpoze)
    enstruman.parmakla(notalar, p)
    return Parca(notalar, bpm, adim_per_vurus, 4, t0, p.ad, p.duzen, k, [ad for ad, _ in p.teller])


def cikar(yol: str, enstruman_adi: str = "baglama", duzen: str | None = None, ayir: bool = False,
          transpoze: int | None = None, bpm: float | None = None) -> Parca:
    if ayir:
        from .ayir import melodi_kokleri
        audio = melodi_kokleri(yol, tespit.SR)
    else:
        audio = ses.yukle(yol, tespit.SR)
    return ses_to_parca(audio, enstruman_adi, duzen, transpoze, bpm)


def metin(p: Parca) -> str:
    """Hızlı doğrulama için düz metin dökümü."""
    sat = [f"Tempo: {p.bpm:.1f} BPM, {p.vurus_per_olcu}/4, ızgara 1/{4 * p.adim_per_vurus}, "
           f"enstrüman: {p.enstruman} ({p.duzen}), transpoze: {p.transpoze:+d} yarım ton, {len(p.notalar)} nota"]
    for n in p.notalar:
        o, v = p.olcu(n)
        yer = f"{p.teller[n.tel]} perde {n.perde}" if n.tel is not None else "çalınamıyor"
        sat.append(f"ölçü {o:3d} vuruş {v:5.2f}  {n.ad:6s} süre {n.sure:2d}/{4 * p.adim_per_vurus}  {yer}")
    return "\n".join(sat)

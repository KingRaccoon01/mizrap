"""Tempo tahmini ve ızgaraya nicemleme.

Tempo: nota başlangıçlarından (şiddet ağırlıklı) bir atak zarfı kurulur, otokorelasyonu 50-220 BPM arasında
taranır; 120 BPM çevresine log-normal bir ön olasılık (librosa'nın beat tracker'ı gibi) yarı/çift tempo
karışmasını azaltır. Faz: başlangıçların 16'lık ızgaraya göre dairesel ortalaması; vuruş başı, 4 olası
16'lık kaymadan başlangıçları en çok vuruş üstüne düşüren seçilir.
shortcut: sabit tempo ve 4/4 varsayımı; tempo değişen/rubato parçalarda --bpm ile elle verilmeli (yerel tempo takibi yok).
"""
from __future__ import annotations

import numpy as np

from .melodi import GUVENLI_ATAK
from .veri import HamNota, Nota

_HZ = 100  # zarf örnekleme hızı


def tempo_tahmin(baslar: list[float], agirlik: list[float] | None = None) -> float:
    if len(baslar) < 4:
        return 120.0
    agirlik = agirlik or [1.0] * len(baslar)
    n = int(max(baslar) * _HZ) + 2 * _HZ
    zarf = np.zeros(n)
    for t, w in zip(baslar, agirlik):
        zarf[int(round(t * _HZ))] += w
    k = np.exp(-0.5 * (np.arange(-5, 6) / 2.0) ** 2)  # ~20 ms yumuşatma
    zarf = np.convolve(zarf, k, "same")
    zarf -= zarf.mean()
    ak = np.fft.irfft(np.abs(np.fft.rfft(zarf, 2 * n)) ** 2)[:n]
    bpmler = np.arange(50, 220.01, 0.25)
    lag = 60 * _HZ / bpmler
    puan = np.interp(lag, np.arange(n), ak) + 0.5 * np.interp(2 * lag, np.arange(n), ak)
    onsel = np.exp(-0.5 * (np.log2(bpmler / 120.0)) ** 2)
    return float(bpmler[np.argmax(puan * onsel)])


def faz_tahmin(baslar: list[float], agirlik: list[float], bpm: float, adim_per_vurus: int = 4) -> float:
    """İlk ölçü başının saniyesini döndürür (ilk notadan önce ya da ona eşit)."""
    adim = 60 / bpm / adim_per_vurus
    b, w = np.asarray(baslar), np.asarray(agirlik)
    faz = np.angle(np.sum(w * np.exp(2j * np.pi * b / adim))) / (2 * np.pi) * adim
    idx = np.round((b - faz) / adim).astype(int) % adim_per_vurus
    kayma = int(np.argmax([w[idx == k].sum() for k in range(adim_per_vurus)]))
    vurus0 = faz + kayma * adim
    olcu = 4 * adim_per_vurus * adim
    return float(vurus0 - np.ceil((vurus0 - b.min() - adim / 2) / olcu) * olcu)


def _yerlestir(x: float, tek_cezasi: float) -> int:
    """x (adım, ondalıklı) → ızgara adımı. Tek adımlar (8'lik ızgara dışı 16'lıklar) tek_cezasi kadar pahalı:
    tam 16'lığa oturan başlangıç kalır, iki ızgara arasında kayık duran 8'liğe/vuruşa çekilir."""
    return min((int(np.floor(x)), int(np.ceil(x))), key=lambda k: abs(x - k) + tek_cezasi * (k % 2))


def nicemle(melodi: list[HamNota], bpm: float, baslangic_sn: float, adim_per_vurus: int = 4,
            tek_cezasi: float = 0.3, legato: int = 2, sade: bool = False) -> list[Nota]:
    """Başlangıç ve bitişleri ızgaraya oturtur. Sonraki notadan önceki legato adımdan kısa boşluklar (tespitin
    erken kestiği kuyruklar) doldurulur: çalınabilir taslakta 16'lık suslar gürültüdür.
    Süs: 16'lık süreli, iki komşusundan zayıf ya da öncekinin tekrarı olan nota öncekine katılır; güvenli modda
    (sade=False) yalnız atağı açıkça zayıfsa (< GUVENLI_ATAK), yoksa gerçek 16'lık/tekrar sayılıp kalır."""
    adim = 60 / bpm / adim_per_vurus
    notalar: list[Nota] = []
    for h in sorted(melodi, key=lambda h: h.bas_sn):
        b = _yerlestir((h.bas_sn - baslangic_sn) / adim, tek_cezasi)
        e = max(b + 1, _yerlestir((h.bit_sn - baslangic_sn) / adim, tek_cezasi))
        if notalar and notalar[-1].bas == b:  # aynı adıma iki nota: güçlü olan kalır
            if h.siddet <= notalar[-1].siddet:
                continue
            notalar.pop()
        notalar.append(Nota(b, e - b, h.midi, h.siddet, h.bas_sn, h.bit_sn - h.bas_sn, atak=h.atak))
    for a, s in zip(notalar, notalar[1:]):  # tek ses: üst üste binmeyi kes, kısa boşluğu doldur
        son = a.bas + a.sure
        a.sure = max(1, s.bas - a.bas if son > s.bas or s.bas - son < legato else a.sure)
    cikti = notalar[:1]
    for i in range(1, len(notalar)):
        a, n = cikti[-1], notalar[i]
        s = notalar[i + 1] if i + 1 < len(notalar) else None
        if (n.sure == 1 and a.bas + a.sure == n.bas and (sade or n.atak < GUVENLI_ATAK)
                and (n.midi == a.midi or (s is not None and n.siddet < min(a.siddet, s.siddet)))):
            a.sure += n.sure
            a.sure_sn = n.bas_sn + n.sure_sn - a.bas_sn
        else:
            cikti.append(n)
    return cikti

"""Tempo tahmini ve ızgaraya nicemleme.

Tempo: nota başlangıçlarından (şiddet ağırlıklı) bir atak zarfı kurulur, otokorelasyonu 50-220 BPM arasında
taranır; 120 BPM çevresine log-normal bir ön olasılık (librosa'nın beat tracker'ı gibi) yarı/çift tempo
karışmasını azaltır. Faz: başlangıçların 16'lık ızgaraya göre dairesel ortalaması; vuruş başı, 4 olası
16'lık kaymadan başlangıçları en çok vuruş üstüne düşüren seçilir.
shortcut: sabit tempo ve 4/4 varsayımı; tempo değişen/rubato parçalarda --bpm ile elle verilmeli (yerel tempo takibi yok).
"""
from __future__ import annotations

import numpy as np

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


def nicemle(melodi: list[HamNota], bpm: float, baslangic_sn: float, adim_per_vurus: int = 4) -> list[Nota]:
    adim = 60 / bpm / adim_per_vurus
    notalar: list[Nota] = []
    for h in sorted(melodi, key=lambda h: h.bas_sn):
        b = int(round((h.bas_sn - baslangic_sn) / adim))
        e = max(b + 1, int(round((h.bit_sn - baslangic_sn) / adim)))
        if notalar and notalar[-1].bas == b:  # aynı adıma iki nota: güçlü olan kalır
            if h.siddet <= notalar[-1].siddet:
                continue
            notalar.pop()
        notalar.append(Nota(b, e - b, h.midi, h.siddet, h.bas_sn, h.bit_sn - h.bas_sn))
    for a, s in zip(notalar, notalar[1:]):  # tek ses: üst üste binmeyi kes
        a.sure = max(1, min(a.sure, s.bas - a.bas))
    return notalar

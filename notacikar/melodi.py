"""Polifonik nota olaylarından tek sesli melodi ayıklama.

Yöntem (neden): Orkestral müzikte ana melodi çoğunlukla en tiz ve en belirgin sestir ("skyline"), ama saf
skyline iki yerde bozulur: (1) üstte tutulan zayıf bir pad/armonik melodiyi örter, (2) kısa süsleme ve
yanlış tespitler melodiyi parçalar. Bu yüzden:
  1. Süz: çok kısa ve (parçanın genel düzeyine göre) zayıf notaları at.
  2. Kare kare Viterbi: her karede etkin notalar aday; puan = göreli güç (baskın) + tizlik eğilimi (skyline).
     Başka notaya geçiş, aralık büyüdükçe artan bir ceza öder → süreklilik; melodi akorlar arasında zıplamaz.
  3. Yalnız kendi başlangıcından itibaren seçilen notalar kalır: başka bir notanın bittiği yerde "devralınan"
     tutulmuş eşlik kuyrukları melodi sayılmaz (melodi notaları ataklıdır).
Parametreler sentetik testlerle ayarlandı; gerçek parçada --ayir ile kök ayırma ayrımı belirgin iyileştirir.
"""
from __future__ import annotations

import numpy as np

from .tespit import FPS
from .veri import HamNota


_HARMONIK_ARALIK = {12, 19, 24, 28, 31, 36}  # 2.-6. ve 8. harmoniklerin yarım ton karşılığı


def _harmonik(n: HamNota, m: HamNota) -> bool:
    """n, aynı anda başlayan daha güçlü m'nin bir üst harmoniği mi? (Model güçlü harmonikleri ayrı nota sanabiliyor;
    katlanınca melodiye sahte perde olarak girerler.) Oktav ikilemesi de bu yüzden alt sese indirgenir."""
    return (n.midi - m.midi in _HARMONIK_ARALIK and m.siddet > n.siddet and abs(n.bas_sn - m.bas_sn) < 0.06)


def melodi_ayikla(notalar: list[HamNota], min_sure: float = 0.09, siddet_orani: float = 0.4,
                  tizlik: float = 0.02, gecis_cezasi: float = 0.3, aralik_cezasi: float = 0.03) -> list[HamNota]:
    if not notalar:
        return []
    esik = siddet_orani * np.percentile([n.siddet for n in notalar], 90)
    ns = [n for n in notalar if n.bit_sn - n.bas_sn >= min_sure and n.siddet >= esik]
    ns = [n for n in ns if not any(_harmonik(n, m) for m in ns)]
    if not ns:
        return []
    bas = [int(round(n.bas_sn * FPS)) for n in ns]
    bit = [max(b + 1, int(round(n.bit_sn * FPS))) for b, n in zip(bas, ns)]
    T = max(bit)
    etkin: list[list[int]] = [[] for _ in range(T)]
    for i, (b, e) in enumerate(zip(bas, bit)):
        for t in range(b, e):
            etkin[t].append(i)

    # Viterbi; durum = nota indeksi, -1 = sus
    onceki = {-1: 0.0}
    geri: list[dict[int, int]] = []
    for t in range(T):
        aday = etkin[t] or [-1]
        if aday[0] == -1:
            puan = {-1: 0.0}
        else:
            gmax = max(ns[i].siddet for i in aday)
            tmax = max(ns[i].midi for i in aday)
            puan = {i: ns[i].siddet / gmax + tizlik * (ns[i].midi - tmax) for i in aday}
        yeni, bp = {}, {}
        for i, e in puan.items():
            en, en_j = -np.inf, -1
            for j, v in onceki.items():
                if j == i or j == -1 or i == -1:
                    c = v
                else:
                    c = v - gecis_cezasi - aralik_cezasi * abs(ns[i].midi - ns[j].midi)
                if c > en:
                    en, en_j = c, j
            yeni[i], bp[i] = en + e, en_j
        geri.append(bp)
        onceki = yeni

    yol = [max(onceki, key=onceki.get)]
    for t in range(T - 1, 0, -1):
        yol.append(geri[t][yol[-1]])
    yol.reverse()

    cikti, t = [], 0
    while t < T:
        i, b = yol[t], t
        while t < T and yol[t] == i:
            t += 1
        if i == -1 or abs(b - bas[i]) > 2 or (t - b) / FPS < min_sure:
            continue
        n = ns[i]
        cikti.append(HamNota(n.bas_sn, min(n.bit_sn, t / FPS), n.midi, n.siddet))
    return cikti

"""Polifonik nota olaylarından tek sesli melodi ayıklama.

Yöntem (neden): Orkestral müzikte ana melodi çoğunlukla en tiz ve en belirgin sestir ("skyline"), ama saf
skyline iki yerde bozulur: (1) üstte tutulan zayıf bir pad/armonik melodiyi örter, (2) kısa süsleme ve
yanlış tespitler melodiyi parçalar. Bu yüzden:
  1. Süz: çok kısa ve (parçanın genel düzeyine göre) zayıf notaları at.
  2. Kare kare Viterbi: her karede etkin notalar aday; puan = göreli güç (baskın) + tizlik eğilimi (skyline).
     Başka notaya geçiş, aralık büyüdükçe artan bir ceza öder → süreklilik; melodi akorlar arasında zıplamaz.
  3. Yalnız kendi başlangıcından itibaren seçilen notalar kalır: başka bir notanın bittiği yerde "devralınan"
     tutulmuş eşlik kuyrukları melodi sayılmaz (melodi notaları ataklıdır).
Parametreler sentetik testlerle ayarlandı. Ardından `temizle` (süs, oktav, parçalanma) çalınabilirlik için sadeleştirir.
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
        # 4 kare (~46 ms) tolerans: legato geçişte önceki notanın kuyruğu yeni notanın atağını örtebilir
        if i == -1 or abs(b - bas[i]) > 4 or (t - b) / FPS < min_sure:
            continue
        n = ns[i]
        cikti.append(HamNota(n.bas_sn, min(n.bit_sn, t / FPS), n.midi, n.siddet, n.atak))
    return cikti


# Güvenli (varsayılan) mod eşikleri: yalnız açık kanıtta değiştir, şüphede notayı olduğu gibi bırak. Gerçek seste
# yeniden vurulan tekrarın atağı 0.5-0.75'e düşebiliyor (Raiden), bu yüzden devam sayılmak için atak bunun çok altında olmalı.
GUVENLI_ATAK = 0.3


def temizle(notalar: list[HamNota], adim_sn: float, sade: bool = False) -> list[HamNota]:
    """Ayıklanmış melodiyi çalınabilir hâle yaklaştırır (adim_sn = bir 16'lık, sn). Sırayla:
    1. Süs/yanlış tespit: kısa VE ataksız notalar atılır (modelin onset'siz yakaladığı eşlik/harmonik kırıntıları).
    2. Oktav: güvenli modda yalnız tek, yalıtılmış kaçamak (iki komşusu aynı oktavda, o register'a iki adım içinde
       dönülmüyor) katlanır; gidip gelen oktav kalıpları korunur. sade=True: ±1 oktav Viterbi (oktav_duzelt, ceza 6),
       gidip gelen gerçek sıçramaları da katlayabilir.
    3. Parçalanma: aynı perdenin bitişik, zayıf ataklı devamı öncekine eklenir. Güvenli mod: boşluk < 30 ms ve
       atak < GUVENLI_ATAK. sade=True: boşluk < yarım 16'lık, atak < 0.7 (gerçek sesteki orta ataklı tekrarları da yutar).
    Ham veriden parçalanma/tekrar kesin ayrılamaz; güvenli mod şüphede tekrar bırakır, sade mod tek nota yapar."""
    sus_sure, sus_atak, bosluk, devam_atak = (2 * adim_sn, 0.35, adim_sn / 2, 0.7) if sade else \
        (adim_sn, GUVENLI_ATAK, 0.03, GUVENLI_ATAK)

    def birlestir(ns):
        cikti: list[HamNota] = []
        for n in ns:
            o = cikti[-1] if cikti else None
            if o and o.midi == n.midi and n.bas_sn - o.bit_sn < bosluk and n.atak < devam_atak:
                o.bit_sn = max(o.bit_sn, n.bit_sn)
            else:
                cikti.append(n)
        return cikti

    # birleştirme oktavdan önce de: aynı perdenin parçaları oktav kararında birbirini komşu sayıp kaymasın
    ns = birlestir([HamNota(n.bas_sn, n.bit_sn, n.midi, n.siddet, n.atak) for n in notalar
                    if not (n.bit_sn - n.bas_sn < sus_sure and n.atak < sus_atak)])
    perdeler = [n.midi for n in ns]
    for n, m in zip(ns, oktav_duzelt(perdeler, 6.0) if sade else oktav_kacamak(perdeler)):
        n.midi = m
    return birlestir(ns)


def oktav_kacamak(p: list[int]) -> list[int]:
    """Yalnız tek, yalıtılmış oktav kaçamağını katlar: p[i] iki komşusundan da 7 yarım tondan uzak, komşular aynı
    oktavda, ±12 katlanınca ikisine de ≤7 ve i±2'deki notalar p[i]'nin register'ında değil (gidip gelme yok)."""
    q = list(p)
    for i in range(1, len(p) - 1):
        a, m, b = p[i - 1], p[i], p[i + 1]
        if abs(a - b) > 7 or abs(m - a) <= 7 or abs(m - b) <= 7:
            continue
        if any(0 <= j < len(p) and abs(p[j] - m) <= 7 for j in (i - 2, i + 2)):
            continue
        for k in (-12, 12):
            if abs(m + k - a) <= 7 and abs(m + k - b) <= 7:
                q[i] = m + k
                break
    return q


def oktav_duzelt(perdeler: list[int], ceza: float = 6.0, lo: int | None = None, hi: int | None = None) -> list[int]:
    """Her perde için -1/0/+1 oktav Viterbi ile tüm dizi birlikte seçilir: katlama ceza öder, 7 yarım tonu aşan her
    sıçrama aşan kadar. lo/hi verilirse önce aralığa katlanır ve aday aralık dışına çıkamaz."""
    taban = []
    for m in perdeler:
        while lo is not None and m < lo:
            m += 12
        while hi is not None and m > hi:
            m -= 12
        taban.append(m)
    aday = [[(m + k, ceza * (k != 0)) for k in (0, -12, 12)
             if (lo is None or m + k >= lo) and (hi is None or m + k <= hi)] for m in taban]
    if not aday:
        return []
    maliyet, geri = [c for _, c in aday[0]], []
    for onc, sim in zip(aday, aday[1:]):
        yeni, bp = [], []
        for m, c in sim:
            t = [maliyet[j] + max(0, abs(m - p) - 7) for j, (p, _) in enumerate(onc)]
            j = int(np.argmin(t))
            yeni.append(t[j] + c)
            bp.append(j)
        maliyet = yeni
        geri.append(bp)
    j, cikti = int(np.argmin(maliyet)), []
    for i in range(len(aday) - 1, -1, -1):
        cikti.append(aday[i][j][0])
        if i:
            j = geri[i - 1][j]
    return cikti[::-1]

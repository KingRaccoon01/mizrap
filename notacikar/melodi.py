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
        if i == -1 or abs(b - bas[i]) > 2 or (t - b) / FPS < min_sure:
            continue
        n = ns[i]
        cikti.append(HamNota(n.bas_sn, min(n.bit_sn, t / FPS), n.midi, n.siddet, n.atak))
    return cikti


def temizle(notalar: list[HamNota], adim_sn: float, sus_atak: float = 0.35, devam_atak: float = 0.7,
            oktav_cezasi: float = 6.0) -> list[HamNota]:
    """Ayıklanmış melodiyi çalınabilir hâle yaklaştırır (adim_sn = bir 16'lık, sn). Sırayla:
    1. Süs/yanlış tespit: 8'likten kısa VE ataksız (onset olasılığı < sus_atak) notalar atılır; bunlar çoğunlukla
       modelin onset'siz yakaladığı eşlik/harmonik kırıntılarıdır.
    2. Oktav: model ve skyline sık oktav şaşırır. Her nota için ±1 oktav katlama Viterbi ile tüm dizi birlikte
       seçilir: katlama oktav_cezasi öder, 7 yarım tonu aşan her sıçrama aşan kadar. Tek/iki notalık oktav
       kaçamakları geri katlanır; uzun bir kesitin register değişimi (ceza kesit boyunca birikir) ve tek bir gerçek
       oktav sıçraması (aşım 5 < ceza) korunur.
    3. Parçalanma: aynı perdenin bitişik (boşluk < yarım 16'lık) ve zayıf ataklı (< devam_atak) devamı öncekine
       eklenir. Gerçek tekrar yeniden vurulduğu için atağı yüksektir (sentetikte ~0.95) ve ayrı kalır."""
    def birlestir(ns):
        cikti: list[HamNota] = []
        for n in ns:
            o = cikti[-1] if cikti else None
            if o and o.midi == n.midi and n.bas_sn - o.bit_sn < adim_sn / 2 and n.atak < devam_atak:
                o.bit_sn = max(o.bit_sn, n.bit_sn)
            else:
                cikti.append(n)
        return cikti

    # birleştirme oktavdan önce de: aynı perdenin parçaları oktav kararında birbirini komşu sayıp kaymasın
    ns = birlestir([HamNota(n.bas_sn, n.bit_sn, n.midi, n.siddet, n.atak) for n in notalar
                    if not (n.bit_sn - n.bas_sn < 2 * adim_sn and n.atak < sus_atak)])
    for n, m in zip(ns, oktav_duzelt([n.midi for n in ns], oktav_cezasi)):
        n.midi = m
    return birlestir(ns)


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

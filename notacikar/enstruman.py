"""Enstrüman profilleri, aralığa sığdırma ve (tel, perde) seçimi.

BAĞLAMA (uzun sap) — VARSAYIMLAR (kullanıcı doğrulatmalı):
- Akortlar en.wikipedia "Bağlama" maddesi + Türkçe kaynaklar; tel sırası alt / orta / üst, perdeler GERÇEK ses
  (konser perdesi) olarak alındı, oktavlar Wikipedia tablosundaki gibi La3 merkezli:
    bağlama düzeni: alt La3, orta Sol3, üst Re3   (kaynaklar "La-Sol-Re" der; Wikipedia'nın bir sürümü A-D-E verir)
    kara (bozuk) düzen: alt La3, orta Re3, üst Sol3
    misket düzeni: alt La3, orta Re3, üst Fa#3
  Bağlama notası yöreye/ahenge göre (Bolahenk, Kız ahengi...) transpoze yazılır; burada ahenk yok sayıldı.
- Perde düzeni: oktavda 17 perde (Yalçın Tura oranları, Wikipedia: 1. perde 18/17, 7. perde 4/3 = dörtlü,
  10. perde 3/2 = beşli, 17. perde 2/1 = oktav). Bunlardan 12'si eşit tamperamanlı yarım tonlara karşılık gelir,
  5'i koma perdesidir (2, 5, 9, 12, 15 — ör. 2. perde "Si koma"). 12-ton notalar koma OLMAYAN en yakın perdeye
  eşlenir; koma perdeleri hiç seçilmez (Batı müziği melodisi için gereksiz).
    yarım ton: 0 1 2 3 4 5 6 7  8  9  10 11 12
    perde no : 0 1 3 4 6 7 8 10 11 13 14 16 17
  Uzun sapta ~1.5 oktav kullanılır varsayıldı (en çok 19 yarım ton = 27. perde).
GİTAR: standart akort Mi2 La2 Re3 Sol3 Si3 Mi4 (konser perdesi), 19 perde.
"""
from __future__ import annotations

from dataclasses import dataclass

from .veri import Nota

_BAGLAMA_OKTAV = [0, 1, 3, 4, 6, 7, 8, 10, 11, 13, 14, 16]


def baglama_perde(yarim_ton: int) -> int:
    """Açık telden yarım ton uzaklık → uzun sap bağlama perde numarası (koma perdeleri sayıma dahil)."""
    o, k = divmod(yarim_ton, 12)
    return 17 * o + _BAGLAMA_OKTAV[k]


@dataclass(frozen=True)
class Profil:
    ad: str
    duzen: str
    teller: tuple[tuple[str, int], ...]  # (tel adı, açık tel MIDI); sıralama = Nota.tel indeksi
    max_yarim_ton: int
    perde_fn: str = "esit"  # "esit" (gitar: perde = yarım ton) | "baglama"

    def perde(self, yarim_ton: int) -> int:
        return baglama_perde(yarim_ton) if self.perde_fn == "baglama" else yarim_ton

    @property
    def aralik(self) -> tuple[int, int]:
        acik = [m for _, m in self.teller]
        return min(acik), max(acik) + self.max_yarim_ton


PROFILLER = {
    ("baglama", "baglama"): Profil("baglama", "baglama", (("alt (La)", 57), ("orta (Sol)", 55), ("üst (Re)", 50)), 19, "baglama"),
    ("baglama", "kara"): Profil("baglama", "kara", (("alt (La)", 57), ("orta (Re)", 50), ("üst (Sol)", 55)), 19, "baglama"),
    ("baglama", "misket"): Profil("baglama", "misket", (("alt (La)", 57), ("orta (Re)", 50), ("üst (Fa#)", 54)), 19, "baglama"),
    ("gitar", "standart"): Profil("gitar", "standart", (("1 (Mi4)", 64), ("2 (Si3)", 59), ("3 (Sol3)", 55),
                                                        ("4 (Re3)", 50), ("5 (La2)", 45), ("6 (Mi2)", 40)), 19),
}
VARSAYILAN_DUZEN = {"baglama": "baglama", "gitar": "standart"}


def profil_al(enstruman: str, duzen: str | None = None) -> Profil:
    anahtar = (enstruman, duzen or VARSAYILAN_DUZEN.get(enstruman, ""))
    if anahtar not in PROFILLER:
        raise ValueError(f"Bilinmeyen enstrüman/düzen: {anahtar}. Seçenekler: {sorted(PROFILLER)}")
    return PROFILLER[anahtar]


def sigdir(notalar: list[Nota], profil: Profil, transpoze: int | None = None) -> int:
    """Notaları yerinde kaydırır, uygulanan genel kaydırmayı döndürür.
    transpoze verilmezse aralığa en çok notayı sokan oktav kaydırması seçilir (eşitlikte melodi ortası aralık
    ortasına yakın olan); yine de dışarıda kalan tek tek notalar oktav oktav içeri katlanır."""
    lo, hi = profil.aralik
    if transpoze is None and notalar:
        ms = sorted(n.midi for n in notalar)
        orta, hedef = ms[len(ms) // 2], (lo + hi) / 2

        def puan(k):
            return sum(lo <= m + k <= hi for m in ms), -abs(orta + k - hedef)
        transpoze = max(range(-48, 49, 12), key=puan)
    transpoze = transpoze or 0
    for n in notalar:
        n.midi += transpoze
        while n.midi < lo:
            n.midi += 12
        while n.midi > hi:
            n.midi -= 12
    return transpoze


ACIKLIK = 3  # 4 parmak: el kaymadan 4 yarım ton (ilk parmak + 3) kapsar


def parmakla(notalar: list[Nota], profil: Profil, konum_cezasi: float = 0.05, tel_cezasi: float = 0.3) -> None:
    """Her notaya (tel, perde) atar. Viterbi; durum = (tel, yarım ton) + el konumu. Maliyet = el kayması
    (yarım ton) + tel değişimi + yüksek konum eğilimi. Açık tel el konumunu bozmaz.
    shortcut: durum başına tek el konumu tutulur (açgözlü), tam doğru değil; tab yazıcısında sorun çıkarsa genişlet."""
    adaylar = [[(i, n.midi - m) for i, (_, m) in enumerate(profil.teller) if 0 <= n.midi - m <= profil.max_yarim_ton]
               for n in notalar]
    onceki: dict = {None: (0.0, None)}  # durum (tel, yarım ton) -> (maliyet, önceki el konumu)
    geri = []
    for ad in adaylar:
        if not ad:  # çalınamayan nota (sigdir sonrası olmamalı): zinciri koparma, atla
            p = min(onceki, key=lambda k: onceki[k][0])
            geri.append({None: p})
            onceki = {None: (onceki[p][0], None)}
            continue
        yeni, bp = {}, {}
        for d in ad:
            en = None
            for p, (c, el) in onceki.items():
                yeni_el, hareket = el, 0
                if d[1] > 0:  # el, el..el+ACIKLIK yarım tonu kaydırmadan kapsar; dışına çıkınca kayar
                    yeni_el = d[1] if el is None or d[1] < el else max(el, d[1] - ACIKLIK)
                    hareket = 0 if el is None else abs(yeni_el - el)
                c2 = c + hareket + (tel_cezasi if p and p[0] != d[0] else 0) + konum_cezasi * d[1]
                if en is None or c2 < en[0]:
                    en = (c2, yeni_el, p)
            yeni[d], bp[d] = (en[0], en[1]), en[2]
        geri.append(bp)
        onceki = yeni
    d = min(onceki, key=lambda k: onceki[k][0])
    for i in range(len(notalar) - 1, -1, -1):
        if d is not None:
            notalar[i].tel, notalar[i].perde = d[0], profil.perde(d[1])
        d = geri[i][d]

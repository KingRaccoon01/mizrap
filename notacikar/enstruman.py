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

from .melodi import oktav_duzelt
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


def sigdir(notalar: list[Nota], profil: Profil, transpoze: int | None = None, sade: bool = False) -> int:
    """Notaları yerinde kaydırır, uygulanan genel kaydırmayı döndürür.
    transpoze verilmezse melodinin süreyle ağırlıklı ortancasını aralık ortasına en yakın getiren oktav kaydırması
    seçilir (eşitlikte daha az kaydırma); dışarıda kalan notalar içeri katlanır. Ortanca, kısa kırıntı/oktav hatası
    eklenip çıkınca az oynar: güvenli ve --sade aynı melodide aynı oktavı seçer. sade=True: komşularından oktav
    kaçamağı yapan aralık içi notalar da katlanır (oktav_duzelt, gidip gelen gerçek sıçramaları da katlayabilir)."""
    lo, hi = profil.aralik
    if transpoze is None and notalar:
        ms = sorted((n.midi, max(n.sure, 1)) for n in notalar)
        yari, top = sum(s for _, s in ms) / 2, 0
        for orta, s in ms:
            top += s
            if top >= yari:
                break
        hedef = (lo + hi) / 2
        transpoze = min(range(-48, 49, 12), key=lambda k: (abs(orta + k - hedef), abs(k)))
    transpoze = transpoze or 0
    # sade: hangi oktava katlanacağı komşulara göre dizi boyunca seçilir; ceza temizle'deki 6'dan düşük (dar sapta büyük
    # sıçrama çalınabilirliği bozar). Güvenli: devasa ceza = her nota yalnız aralığa en yakın oktava katlanır.
    for n, m in zip(notalar, oktav_duzelt([n.midi + transpoze for n in notalar], 2.0 if sade else 1e6, lo, hi)):
        n.midi = m
    return transpoze


ACIKLIK = 3  # 4 parmak: el kaymadan 4 yarım ton (ilk parmak + 3) kapsar


def parmakla(notalar: list[Nota], profil: Profil, kaydirma: float = 3.0, mesafe: float = 0.1, perdeli: float = 0.25,
             tel_cezasi: float = 0.3, konum_cezasi: float = 0.05, tutarlilik: float = 3.0) -> int:
    """Her notaya (tel, perde) atar, el konumu değişim sayısını döndürür.
    Tüm dizi birlikte Viterbi ile çözülür; durum = (tel, yarım ton, el konumu h). El, h..h+ACIKLIK yarım tonu
    kaymadan kapsar; açık tel eli bırakır (h taşınır). Maliyet: her el kayması kaydirma + mesafe*|Δh| (kayma
    sayısı önce gelir), perdeli nota (açık tel tercih), tel değişimi, yüksek konum. İki geçiş: ilkinde her perdenin
    en sık çalındığı yer bulunur, ikincisinde o perdeyi başka yerde çalmak tutarlilik cezası öder (aynı nota
    parça boyunca aynı yerde)."""
    adaylar = [[(i, n.midi - m) for i, (_, m) in enumerate(profil.teller) if 0 <= n.midi - m <= profil.max_yarim_ton]
               for n in notalar]

    def coz(tercih):
        onceki: dict = {(None, None): 0.0}  # ((tel, yarım ton) | None, el konumu | None) -> maliyet
        geri = []
        for n, ad in zip(notalar, adaylar):
            yeni, bp = {}, {}
            for p, hp in onceki:
                c = onceki[(p, hp)]
                for d in ad or [None]:  # çalınamayan nota (sigdir sonrası olmamalı): zinciri koparma
                    if d is None:
                        hs, ek = [hp], 0.0
                    else:
                        hs = [hp] if d[1] == 0 else range(max(1, d[1] - ACIKLIK), d[1] + 1)
                        ek = ((perdeli if d[1] else 0) + konum_cezasi * d[1]
                              + (tel_cezasi if p and p[0] != d[0] else 0)
                              + (tutarlilik if tercih.get(n.midi, d) != d else 0))
                    for h in hs:
                        c2 = c + ek + (kaydirma + mesafe * abs(h - hp) if None not in (h, hp) and h != hp else 0)
                        if (d, h) not in yeni or c2 < yeni[(d, h)]:
                            yeni[(d, h)], bp[(d, h)] = c2, (p, hp)
            geri.append(bp)
            onceki = yeni
        s = min(onceki, key=onceki.get)
        yol = []
        for bp in reversed(geri):
            yol.append(s)
            s = bp[s]
        return yol[::-1]

    sayac: dict = {}
    for n, (d, _) in zip(notalar, coz({})):
        if d is not None:
            sayac.setdefault(n.midi, {}).setdefault(d, 0)
            sayac[n.midi][d] += 1
    yol = coz({m: max(c, key=c.get) for m, c in sayac.items()})
    for n, (d, _) in zip(notalar, yol):
        n.tel, n.perde = (d[0], profil.perde(d[1])) if d is not None else (None, None)
    return sum(1 for (_, a), (_, b) in zip(yol, yol[1:]) if None not in (a, b) and a != b)

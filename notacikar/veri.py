"""Sonraki işlerin (MusicXML, MIDI, tab yazıcıları) kullanacağı nota listesi veri yapısı.

Zaman iki biçimde tutulur:
- Izgara adımı (tam sayı): `bas`, `sure`. 1 vuruş (dörtlük) = `Parca.adim_per_vurus` adım (varsayılan 4
  → 16'lık ızgara). 0. adım = 1. ölçünün başı. MusicXML'de divisions = adim_per_vurus doğrudan kullanılabilir.
- Saniye: `bas_sn`, `sure_sn` (orijinal sesteki konum, nicemlenmemiş; hata ayıklama/hizalama için).

Perde (pitch) `midi` alanındadır ve ENSTRÜMANA SIĞDIRILMIŞ (transpoze edilmiş) hâlidir; orijinal = midi - Parca.transpoze
(tek tek oktav katlanan notalar hariç, bkz. enstruman.sigdir).
"""
from __future__ import annotations

from dataclasses import dataclass, field

_ADLAR = ["Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si"]
_HARF = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_ad(midi: int, harf: bool = False) -> str:
    """60 -> 'Do4' (harf=True ise 'C4'). Bilimsel oktav numarası (La4 = 440 Hz)."""
    return f"{(_HARF if harf else _ADLAR)[midi % 12]}{midi // 12 - 1}"


@dataclass
class HamNota:
    """Tespit/melodi aşamasının nicemlenmemiş çıktısı."""
    bas_sn: float
    bit_sn: float
    midi: int
    siddet: float  # 0-1, modelin nota olasılığı ortalaması (gerçek ses şiddeti değil)
    atak: float = 1.0  # 0-1, başlangıç karesindeki onset olasılığı (düşük = atak yok, önceki notanın devamı olabilir)


@dataclass
class Nota:
    bas: int            # başlangıç, ızgara adımı (0 = 1. ölçü başı)
    sure: int           # süre, ızgara adımı (>= 1)
    midi: int           # çalınacak MIDI perdesi (60 = Do4)
    siddet: float       # 0-1
    bas_sn: float       # orijinal seste başlangıç (sn)
    sure_sn: float      # orijinal seste süre (sn)
    tel: int | None = None    # Profil.teller içindeki indeks; None = atanmadı/çalınamıyor
    perde: int | None = None  # o teldeki perde numarası (0 = açık tel); bağlamada koma perdeleri dahil sayılır
    atak: float = 1.0         # HamNota.atak (başlangıçtaki onset olasılığı)

    @property
    def ad(self) -> str:
        return midi_ad(self.midi)


@dataclass
class Parca:
    notalar: list[Nota]
    bpm: float
    adim_per_vurus: int = 4      # 4 → 16'lık ızgara
    vurus_per_olcu: int = 4      # 4/4 varsayımı (ölçü imi tespiti yok)
    baslangic_sn: float = 0.0    # 0. adımın orijinal sesteki zamanı
    enstruman: str | None = None
    duzen: str | None = None
    transpoze: int = 0           # sığdırma için uygulanan yarım ton kaydırma
    teller: list[str] = field(default_factory=list)  # tel adları, Nota.tel indeksine karşılık

    def olcu(self, nota: Nota) -> tuple[int, float]:
        """(1'den başlayan ölçü no, ölçü içi vuruş 1.0'dan başlayarak)."""
        adim_olcu = self.adim_per_vurus * self.vurus_per_olcu
        return nota.bas // adim_olcu + 1, (nota.bas % adim_olcu) / self.adim_per_vurus + 1

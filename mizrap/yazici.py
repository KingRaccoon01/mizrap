"""Çıktı yazıcıları: MusicXML, MIDI (format 0) ve yazdırılabilir HTML perde tabı. Yalnız standart kütüphane.

Tek ses varsayımı: notalar bas'a göre sıralanır, üst üste binen not bir sonrakinin başında kesilir,
aynı adımda başlayan ikinci nota atılır. Izgara 16'lık (adim_per_vurus=4) olmalı.
"""
from __future__ import annotations

import struct
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

from .enstruman import PROFILLER
from .veri import Nota, Parca, midi_ad

# 16'lık adım sayısı -> (MusicXML type, nokta sayısı); büyükten küçüğe bölmek için sıralı
_SURELER = [(16, "whole", 0), (12, "half", 1), (8, "half", 0), (6, "quarter", 1),
            (4, "quarter", 0), (3, "eighth", 1), (2, "eighth", 0), (1, "16th", 0)]
_STEP = ["C", "C", "D", "D", "E", "F", "F", "G", "G", "A", "A", "B"]
_ALTER = [0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0]
_PROGRAM = {"gitar": 24, "baglama": 104}  # GM 25 naylon gitar, GM 105 banjo (sıfır tabanlı bayt)
_TPQ = 480


def _kontrol(p: Parca) -> int:
    if p.adim_per_vurus != 4:
        raise ValueError("Yazıcılar yalnız 16'lık ızgarayı (adim_per_vurus=4) destekler")
    return p.adim_per_vurus * p.vurus_per_olcu


def _tek_ses(p: Parca) -> list[tuple[Nota, int]]:
    """(nota, bitiş adımı) listesi; çakışma yok, süre >= 1."""
    ns = sorted(p.notalar, key=lambda n: n.bas)
    out = []
    for i, n in enumerate(ns):
        son = n.bas + max(n.sure, 1)
        if i + 1 < len(ns):
            son = min(son, ns[i + 1].bas)
        if son > n.bas:
            out.append((n, son))
    return out


def _tel_sirasi(p: Parca) -> list[int]:
    """Tel indeksleri, en tizden en pese. MusicXML/MuseScore'da string 1 = en tiz tel, tabda da en tiz tel üstte;
    bağlamada alt/orta/üst adları perdeye göre sıralı değil (kara düzende orta en pes), bu yüzden açık tel perdesine
    göre sıralanır. Profil bilinmiyorsa liste sırası."""
    pr = PROFILLER.get((p.enstruman, p.duzen))
    if pr is None or len(pr.teller) != len(p.teller):
        return list(range(len(p.teller)))
    return sorted(range(len(pr.teller)), key=lambda i: -pr.teller[i][1])


def _bol(sure: int) -> list[tuple[int, str, int]]:
    """Süreyi yazılabilir parçalara böler (açgözlü)."""
    out = []
    while sure > 0:
        d = next(x for x in _SURELER if x[0] <= sure)
        out.append(d)
        sure -= d[0]
    return out


def _olculer(p: Parca) -> list[list[tuple[int, int, Nota | None, bool, bool]]]:
    """Ölçü ölçü olaylar: (süre, _unused sıra, nota|None=sessizlik, tie_basla, tie_bitir). Toplam süre = ölçü adımı."""
    om = _kontrol(p)
    notalar = _tek_ses(p)
    sonu = max((s for _, s in notalar), default=0)
    olculer = [[] for _ in range(max(1, -(-sonu // om)))]
    t = 0

    def ekle(bas, son, nota):
        # [bas, son) aralığını ölçü sınırlarında böl; nota ise tie zinciri kur
        parcalar = []
        while bas < son:
            o = bas // om
            kesit = min(son, (o + 1) * om)
            parcalar.append((o, bas, kesit))
            bas = kesit
        zincir = []  # (ölçü, süre) alt parçalar
        for o, b, k in parcalar:
            for s, _, _ in _bol(k - b):
                zincir.append((o, s))
        for i, (o, s) in enumerate(zincir):
            olculer[o].append((s, 0, nota, nota is not None and i < len(zincir) - 1, nota is not None and i > 0))

    for n, son in notalar:
        if n.bas > t:
            ekle(t, n.bas, None)
        ekle(n.bas, son, n)
        t = son
    if t < len(olculer) * om:
        ekle(t, len(olculer) * om, None)
    return olculer


def musicxml(p: Parca, baslik: str = "") -> str:
    olculer = _olculer(p)
    tel_no = {t: i + 1 for i, t in enumerate(_tel_sirasi(p))}
    kok = ET.Element("score-partwise", version="3.1")
    ET.SubElement(kok, "work").append(_el("work-title", baslik or p.enstruman or "Nota"))
    pl = ET.SubElement(ET.SubElement(kok, "part-list"), "score-part", id="P1")
    pl.append(_el("part-name", p.enstruman or "Enstrüman"))
    parca = ET.SubElement(kok, "part", id="P1")
    for i, ol in enumerate(olculer, 1):
        m = ET.SubElement(parca, "measure", number=str(i))
        if i == 1:
            at = ET.SubElement(m, "attributes")
            at.append(_el("divisions", p.adim_per_vurus))
            ET.SubElement(ET.SubElement(at, "key"), "fifths").text = "0"
            tm = ET.SubElement(at, "time")
            tm.append(_el("beats", p.vurus_per_olcu))
            tm.append(_el("beat-type", 4))
            cl = ET.SubElement(at, "clef")
            cl.append(_el("sign", "G"))
            cl.append(_el("line", 2))
            cl.append(_el("clef-octave-change", -1))
            d = ET.SubElement(m, "direction", placement="above")
            met = ET.SubElement(ET.SubElement(d, "direction-type"), "metronome")
            met.append(_el("beat-unit", "quarter"))
            met.append(_el("per-minute", round(p.bpm)))
            ET.SubElement(d, "sound", tempo=f"{p.bpm:.2f}")
        for sure, _, nota, tb, tbit in ol:
            ne = ET.SubElement(m, "note")
            if nota is None:
                ET.SubElement(ne, "rest")
            else:
                pt = ET.SubElement(ne, "pitch")
                pt.append(_el("step", _STEP[nota.midi % 12]))
                if _ALTER[nota.midi % 12]:
                    pt.append(_el("alter", 1))
                pt.append(_el("octave", nota.midi // 12 - 1))
            ne.append(_el("duration", sure))
            if tbit:
                ET.SubElement(ne, "tie", type="stop")
            if tb:
                ET.SubElement(ne, "tie", type="start")
            _, tip, nokta = next(x for x in _SURELER if x[0] == sure)
            ne.append(_el("type", tip))
            for _ in range(nokta):
                ET.SubElement(ne, "dot")
            if nota is None:
                continue
            if tbit or tb:
                nt = ET.SubElement(ne, "notations")
                if tbit:
                    ET.SubElement(nt, "tied", type="stop")
                if tb:
                    ET.SubElement(nt, "tied", type="start")
            if not tbit and nota.tel is not None:
                nt = ne.find("notations")
                if nt is None:
                    nt = ET.SubElement(ne, "notations")
                tk = ET.SubElement(nt, "technical")
                tk.append(_el("string", tel_no.get(nota.tel, nota.tel + 1)))
                tk.append(_el("fret", nota.perde))
                ly = ET.SubElement(ne, "lyric")
                ly.append(_el("text", f"{tel_no.get(nota.tel, nota.tel + 1)}/{nota.perde}"))
    ET.indent(kok)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN" '
            '"http://www.musicxml.org/dtds/partwise.dtd">\n' + ET.tostring(kok, encoding="unicode") + "\n")


def _el(ad, metin) -> ET.Element:
    e = ET.Element(ad)
    e.text = str(metin)
    return e


def _vlq(n: int) -> bytes:
    b = [n & 0x7F]
    n >>= 7
    while n:
        b.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(b))


def midi_bytes(p: Parca) -> bytes:
    _kontrol(p)
    adim = _TPQ // p.adim_per_vurus
    ev = []  # (tick, sıra, bayt) — aynı tick'te önce kapama
    for n, son in _tek_ses(p):
        v = max(1, min(127, round(n.siddet * 127))) if n.siddet else 80
        ev.append((n.bas * adim, 1, bytes([0x90, n.midi, v])))
        ev.append((son * adim, 0, bytes([0x80, n.midi, 0])))
    ev.sort(key=lambda e: e[:2])
    iz = b"\x00\xff\x51\x03" + struct.pack(">I", round(60e6 / p.bpm))[1:]
    iz += b"\x00\xff\x58\x04" + bytes([p.vurus_per_olcu, 2, 24, 8])
    iz += b"\x00" + bytes([0xC0, _PROGRAM.get(p.enstruman or "", 24)])
    t = 0
    for tick, _, b in ev:
        iz += _vlq(tick - t) + b
        t = tick
    iz += b"\x00\xff\x2f\x00"
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, _TPQ) + b"MTrk" + struct.pack(">I", len(iz)) + iz


_CSS = """@page{size:A4;margin:12mm}body{font:10pt/1.3 "Segoe UI",Arial,sans-serif;margin:0 auto;max-width:190mm;padding:4mm;color:#e9ecff;background:#0a0c1a}
h1{font-size:15pt;margin:0 0 2mm}.bilgi{margin:0 0 4mm;font-size:9pt;color:#a4abd6}.bilgi b{font-weight:600;color:#e9ecff}
.olcu{margin:0 0 3mm;break-inside:avoid;page-break-inside:avoid}.no{font-size:8pt;color:#a4abd6;margin:0}
table{width:100%;border-collapse:collapse;table-layout:fixed}td{text-align:center;font-size:8pt;padding:0;height:5mm;
border-bottom:1px solid #4a52a0;overflow:hidden;white-space:nowrap}td.e{width:22mm;text-align:left;font-size:7.5pt;color:#a4abd6}
tr.ad td{border:0;font-weight:600;color:#7cc8ff;height:4.5mm}td.n{font-weight:600;color:#fff}td.sol{border-left:1px solid #2b3170}
.alt{margin-top:6mm;font-size:8pt;color:#a4abd6}
@media print{body{max-width:none;padding:0;background:#fff;color:#000}h1,.bilgi b,td.n{color:#000}.bilgi,.no,.alt,td.e{color:#444}
td{border-bottom-color:#999}tr.ad td{color:#06c}td.sol{border-left-color:#ccc}}"""


def html_tab(p: Parca, kaynak: str = "") -> str:
    om = _kontrol(p)
    notalar = _tek_ses(p)
    nsay = max(1, -(-max((s for _, s in notalar), default=0) // om))
    teller = [(i, p.teller[i]) for i in _tel_sirasi(p)] or [(0, "?")]  # tab geleneği: en tiz tel üstte
    parca = [
        "<!DOCTYPE html><html lang=tr><head><meta charset=utf-8>",
        f"<title>{escape(kaynak or 'Perde tabı')}</title><style>{_CSS}</style></head><body>",
        f"<h1>{escape(kaynak or 'Perde tabı')}</h1><p class=bilgi>",
        f"<b>Enstrüman:</b> {escape(str(p.enstruman))} &middot; <b>Düzen:</b> {escape(str(p.duzen))} "
        f"({escape(', '.join(p.teller))}) &middot; <b>BPM:</b> {p.bpm:.0f} &middot; "
        f"<b>Transpoze:</b> {p.transpoze:+d} yarım ton</p>"]
    for o in range(nsay):
        hucre = {}
        for n, _ in notalar:
            if n.bas // om == o:
                hucre[n.bas % om] = n
        satir = [f"<div class=olcu><p class=no>Ölçü {o + 1}</p><table>"]
        satir.append("<tr class=ad><td class=e>Nota" + "".join(
            f"<td class=n>{escape(midi_ad(hucre[k].midi))}</td>" if k in hucre else "<td></td>" for k in range(om))
            + "</tr>")
        for ti, ad in teller:
            satir.append(f"<tr><td class=e>{escape(ad)}</td>" + "".join(
                f"<td class=n>{hucre[k].perde}</td>" if k in hucre and hucre[k].tel == ti
                else ("<td></td>" if k % p.adim_per_vurus else "<td class=sol></td>") for k in range(om)) + "</tr>")
        if any(n.tel is None for n in hucre.values()):
            satir.append("<tr><td class=e>çalınamıyor</td>" + "".join(
                "<td class=n>x</td>" if k in hucre and hucre[k].tel is None else "<td></td>" for k in range(om)) + "</tr>")
        parca.append("".join(satir) + "</table></div>")
    parca.append("<p class=alt>Mızrap ile otomatik çıkarıldı; kulakla kontrol edin.</p></body></html>")
    return "\n".join(parca)


def yaz_hepsi(p: Parca, kaynak: str, klasor: str | Path) -> list[Path]:
    """<ad>.musicxml, <ad>.mid, <ad>.html dosyalarını klasöre yazar (klasör yoksa oluşturulur)."""
    k = Path(klasor)
    k.mkdir(parents=True, exist_ok=True)
    ad = Path(kaynak).stem
    yollar = [k / f"{ad}.musicxml", k / f"{ad}.mid", k / f"{ad}.html"]
    yollar[0].write_text(musicxml(p, ad), encoding="utf-8")
    yollar[1].write_bytes(midi_bytes(p))
    yollar[2].write_text(html_tab(p, Path(kaynak).name), encoding="utf-8")
    return yollar

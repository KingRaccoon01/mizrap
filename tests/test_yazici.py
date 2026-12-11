"""Yazıcı testleri (sentetik Parca). Çalıştır: python tests/test_yazici.py"""
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from notacikar.veri import Nota, Parca  # noqa: E402
from notacikar.yazici import html_tab, midi_bytes, musicxml, yaz_hepsi  # noqa: E402


def _parca():
    # 0. ölçü: 5 adımlık nota + boşluk; 2. nota ölçü sınırını aşar (14..19 -> tie); 3. ölçü başta sessizlik
    n = lambda bas, sure, midi, tel, perde: Nota(bas, sure, midi, 0.8, bas * 0.15, sure * 0.15, tel, perde)
    ns = [n(0, 5, 57, 0, 0), n(14, 6, 61, 0, 4), n(36, 1, 55, 1, 0)]
    return Parca(ns, 100, 4, 4, 0.0, "baglama", "baglama", 0, ["alt (La)", "orta (Sol)", "üst (Re)"])


def test_musicxml():
    k = ET.fromstring(musicxml(_parca(), "deneme").split("?>", 1)[1])
    olc = k.findall("./part/measure")
    assert len(olc) == 3
    for o in olc:
        assert sum(int(d.text) for d in o.findall("note/duration")) == 16
    ties = [(t.get("type")) for t in k.iter("tie")]
    assert ties == ["start", "stop"] * 2, ties  # 5 adım = 4+1, 6 adım ölçü sınırında 2+4
    assert k.find("./part-list/score-part/part-name").text == "baglama"
    assert len(k.findall(".//note/lyric")) == 3  # tie'ın ikinci parçası etiketsiz


def test_midi():
    b = midi_bytes(_parca())
    assert b[:4] == b"MThd" and b[8:14] == bytes([0, 0, 0, 1, 1, 0xE0])
    assert b[14:18] == b"MTrk"
    assert b.count(bytes([0x90, 57])) == 1 and b.count(bytes([0x90, 61])) == 1 and b.count(bytes([0x80, 55])) == 1
    assert b"\xff\x51\x03" in b and b.endswith(b"\xff\x2f\x00")


def test_html_ve_yazma():
    h = html_tab(_parca(), "x.mp3")
    for s in ("La3", "Do#4", "Sol3", "alt (La)", "kulakla kontrol edin"):
        assert s in h, s
    with tempfile.TemporaryDirectory() as d:
        ys = yaz_hepsi(_parca(), "x.mp3", Path(d) / "x_nota")
        assert [y.suffix for y in ys] == [".musicxml", ".mid", ".html"] and all(y.stat().st_size > 0 for y in ys)


if __name__ == "__main__":
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_"):
            f()
            print("ok", ad)

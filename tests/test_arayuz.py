"""Arayüz testi: python tests/test_arayuz.py"""
import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from notacikar import arayuz  # noqa: E402
from test_sentetik import SR, sentezle  # noqa: E402


def test_arayuz():
    s = arayuz.sunucu_kur()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    taban = f"http://127.0.0.1:{s.server_address[1]}"
    try:
        sayfa = urllib.request.urlopen(taban + "/").read().decode()
        assert "Mızrap" in sayfa and 'rel="icon" href="data:image/svg+xml,%3Csvg' in sayfa and "__" not in sayfa
        # sayaç canlı bölgenin (aria-live) dışında: ekran okuyucu her saniye okumasın
        assert '<div id="durum" role="status" aria-live="polite"></div><span id="sayac">' in sayfa
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / "t.wav"
            sf.write(w, sentezle(), SR)
            r = urllib.request.Request(taban + "/nota?ad=..%2F..%5Cevil%20ses.wav&enstruman=gitar", w.read_bytes(), method="POST")
            j = json.load(urllib.request.urlopen(r))
        adlar = sorted(x["ad"].rsplit(".", 1)[1] for x in j["dosyalar"])
        assert adlar == ["html", "mid", "musicxml"], adlar
        for x in j["dosyalar"]:
            assert len(urllib.request.urlopen(taban + x["url"]).read()) > 50
        assert "evil%20ses" in j["dosyalar"][0]["url"] and ".." not in j["dosyalar"][0]["url"]
        for kotu in ("/indir/../notacikar/arayuz.py", "/indir/%2e%2e/notacikar/arayuz.py", "/indir/..%5C..%5CREADME.md"):
            try:
                urllib.request.urlopen(taban + kotu)
                assert False, kotu
            except urllib.error.HTTPError as e:
                assert e.code == 404, (kotu, e.code)
        try:
            urllib.request.urlopen(urllib.request.Request(taban + "/nota?ad=x.wav", b"bozuk", method="POST"))
            assert False
        except urllib.error.HTTPError as e:
            assert e.code >= 400 and "hata" in json.load(e)
        # Host / Origin
        port = s.server_address[1]
        for ek in ({"Host": "evil.com"}, {"Host": f"127.0.0.1:{port}", "Origin": "http://evil.com"}):
            try:
                urllib.request.urlopen(urllib.request.Request(taban + "/nota?ad=x.wav", b"x", headers=ek, method="POST"))
                assert False, ek
            except urllib.error.HTTPError as e:
                assert e.code == 403, (ek, e.code)
        try:
            urllib.request.urlopen(urllib.request.Request(taban + "/", headers={"Host": "evil.com"}))
            assert False
        except urllib.error.HTTPError as e:
            assert e.code == 403
        # geçersiz BPM
        try:
            urllib.request.urlopen(urllib.request.Request(taban + "/nota?ad=x.wav&bpm=abc", b"x", method="POST"))
            assert False
        except urllib.error.HTTPError as e:
            assert "BPM bir sayı olmalı (ör. 120)" in json.load(e)["hata"]
        try:
            urllib.request.urlopen(urllib.request.Request(taban + "/nota?ad=x.wav&transpoze=1.5", b"x", method="POST"))
            assert False
        except urllib.error.HTTPError as e:
            m = json.load(e)["hata"]
            assert m.startswith("Transpoze tam sayı olmalı") and "BPM" not in m, m
        # okunamayan dosya: yol/teknik ayrıntı sızmaz
        try:
            urllib.request.urlopen(urllib.request.Request(taban + "/nota?ad=x.wav", b"bozuk", method="POST"))
            assert False
        except urllib.error.HTTPError as e:
            m = json.load(e)["hata"]
            assert "okunamadı" in m and "arayuz_cikti" not in m and "\\" not in m, m
    finally:
        s.shutdown()


def test_aygit_adi():
    t = arayuz.temiz_ad
    for k in ("CON", "nul.wav", "COM1.mp3", "lpt9", "aux.tar.gz"):
        assert t(k).lower() not in ("con", "nul", "com1.mp3", "lpt9", "aux.tar.gz") and t(k).startswith("ses_"), k
    assert t("console.wav") == "console.wav" and t("../a b.wav") == "a b.wav"


if __name__ == "__main__":
    test_arayuz()
    test_aygit_adi()
    print("test_arayuz OK")

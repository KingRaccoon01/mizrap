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
        assert "Nota çıkar" in urllib.request.urlopen(taban + "/").read().decode()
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
    finally:
        s.shutdown()


if __name__ == "__main__":
    test_arayuz()
    print("test_arayuz OK")

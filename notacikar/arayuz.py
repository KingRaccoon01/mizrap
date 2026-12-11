"""Yerel web arayüzü: python -m notacikar.arayuz  (yalnız 127.0.0.1; internet gerekmez)."""
import json
import re
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

from .cikar import cikar
from .yazici import yaz_hepsi

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "arayuz_cikti"
LIMIT = 100 * 1024 * 1024
TURLER = {".html": "text/html; charset=utf-8", ".musicxml": "application/vnd.recordare.musicxml+xml", ".mid": "audio/midi"}

SAYFA = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nota Çıkar</title><style>
body{font:16px system-ui,sans-serif;max-width:900px;margin:2em auto;padding:0 1em;color:#222}
h1{margin-bottom:.2em}#birak{border:3px dashed #888;border-radius:12px;padding:2em;text-align:center;cursor:pointer;background:#fafafa}
#birak.uste{background:#e8f3ff;border-color:#27c}label{display:inline-block;margin:.5em 1em .5em 0}
select,input{font:inherit;padding:.3em}button{font:inherit;font-size:1.2em;padding:.6em 1.5em;margin-top:.8em;cursor:pointer}
#durum{margin:1em 0;font-weight:bold}.hata{color:#b00020}#sonuc a{margin-right:1em}iframe{width:100%;height:520px;border:1px solid #ccc;margin-top:1em}
</style><h1>Nota Çıkar</h1><p>Bir ses dosyası seç; melodinin bağlama/gitar notasını çıkarayım.</p>
<div id="birak">Ses dosyasını buraya sürükle ya da tıklayıp seç<br><b id="ad"></b></div>
<input type="file" id="dosya" accept="audio/*,video/*,.mp3,.wav,.mpeg,.m4a,.flac,.ogg" hidden>
<div><label>Enstrüman <select id="ens"><option value="baglama">Bağlama</option><option value="gitar">Gitar</option></select></label>
<label id="duzenK">Düzen <select id="duzen"><option value="baglama">Bağlama düzeni</option><option value="kara">Kara düzen</option><option value="misket">Misket düzeni</option></select></label>
<label>Mod <select id="mod"><option value="">Güvenli</option><option value="1">Sade (daha okunaklı)</option></select></label>
<label>BPM (boş = otomatik) <input id="bpm" type="number" min="30" max="300" step="any" style="width:5em"></label>
<label>Transpoze (yarım ton) <input id="tr" type="number" step="1" style="width:5em"></label></div>
<button id="git">Nota çıkar</button><div id="durum"></div><div id="sonuc"></div>
<script>
const $=i=>document.getElementById(i);let f=null;
function sec(x){f=x;$('ad').textContent=x?x.name:''}
$('birak').onclick=()=>$('dosya').click();$('dosya').onchange=e=>sec(e.target.files[0]);
$('birak').ondragover=e=>{e.preventDefault();$('birak').classList.add('uste')};
$('birak').ondragleave=()=>$('birak').classList.remove('uste');
$('birak').ondrop=e=>{e.preventDefault();$('birak').classList.remove('uste');sec(e.dataTransfer.files[0])};
$('ens').onchange=()=>{$('duzenK').style.display=$('ens').value=='gitar'?'none':''};
$('git').onclick=async()=>{
 const d=$('durum');d.className='';$('sonuc').innerHTML='';
 if(!f){d.className='hata';d.textContent='Önce bir ses dosyası seç.';return}
 const q=new URLSearchParams({ad:f.name,enstruman:$('ens').value,duzen:$('ens').value=='gitar'?'':$('duzen').value,sade:$('mod').value,bpm:$('bpm').value,transpoze:$('tr').value});
 $('git').disabled=true;d.textContent='Çalışıyor… (birkaç dakika sürebilir, pencereyi kapatma)';
 try{const r=await fetch('/nota?'+q,{method:'POST',body:f});const j=await r.json();
  if(!r.ok)throw new Error(j.hata||'Bilinmeyen hata');
  d.textContent='Hazır: '+j.ozet;
  $('sonuc').innerHTML=j.dosyalar.map(x=>`<a href="${x.url}" download>${x.ad} indir</a>`).join('')+`<iframe src="${j.dosyalar.find(x=>x.ad.endsWith('.html')).url}"></iframe>`;
 }catch(e){d.className='hata';d.textContent='Hata: '+e.message}
 $('git').disabled=false};
</script></html>"""


def temiz_ad(ad: str) -> str:
    ad = Path(ad.replace("\\", "/")).name  # yol ayırıcıları ve .. gider
    ad = re.sub(r"[^\w.\- ]", "_", ad).strip(" .")
    return ad or "ses"


class Isleyici(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _gonder(self, kod, veri: bytes, tur="application/json; charset=utf-8", ek=None):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(veri)))
        for k, v in (ek or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(veri)

    def _json(self, kod, obj):
        self._gonder(kod, json.dumps(obj, ensure_ascii=False).encode())

    def do_GET(self):
        yol = unquote(urlparse(self.path).path)
        if yol == "/":
            return self._gonder(200, SAYFA.encode(), "text/html; charset=utf-8")
        if yol.startswith("/indir/"):
            hedef = (CIKTI / yol[len("/indir/"):]).resolve()
            if CIKTI.resolve() in hedef.parents and hedef.is_file() and ".." not in yol:
                return self._gonder(200, hedef.read_bytes(), TURLER.get(hedef.suffix, "application/octet-stream"))
        self._json(404, {"hata": "Bulunamadı"})

    def do_POST(self):
        if urlparse(self.path).path != "/nota":
            return self._json(404, {"hata": "Bulunamadı"})
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= LIMIT:
                return self._json(413, {"hata": "Dosya boş ya da 100 MB sınırından büyük."})
            veri = self.rfile.read(n)
            ad = temiz_ad(q.get("ad", "ses"))
            klasor = CIKTI / f"{time.strftime('%Y%m%d-%H%M%S')}-{threading.get_ident() % 1000}"
            klasor.mkdir(parents=True, exist_ok=True)
            ses = klasor / ad
            ses.write_bytes(veri)
            p = cikar(str(ses), q.get("enstruman") or "baglama", q.get("duzen") or None, False,
                      int(q["transpoze"]) if q.get("transpoze") else None,
                      float(q["bpm"]) if q.get("bpm") else None, q.get("sade") == "1")
            if not p.notalar:
                return self._json(422, {"hata": "Dosyada melodi bulunamadı. Başka bir kayıt dene."})
            dosyalar = yaz_hepsi(p, ad, klasor / "nota")
            self._json(200, {"ozet": f"{len(p.notalar)} nota, {p.bpm:.0f} BPM",
                             "dosyalar": [{"ad": d.name, "url": f"/indir/{klasor.name}/nota/{quote(d.name)}"} for d in dosyalar]})
        except (ValueError, RuntimeError) as e:
            self._json(400, {"hata": f"İşlem başarısız: {e}"})
        except Exception as e:  # ses okunamadı vb.
            self._json(500, {"hata": f"Beklenmeyen hata ({type(e).__name__}): {e}. Dosya geçerli bir ses/video mu?"})


def sunucu_kur() -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", 0), Isleyici)  # port 0: boş port


def main():
    s = sunucu_kur()
    url = f"http://127.0.0.1:{s.server_address[1]}/"
    print(f"Nota Çıkar açık: {url}\nKapatmak için bu pencereyi kapat (Ctrl+C).")
    webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

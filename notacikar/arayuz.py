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

SAYFA = r"""<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mızrap</title><link rel="icon" href="data:image/svg+xml,__FAVICON__"><style>
:root{--zemin:#0a0c1a;--yuz:#121631;--yuz2:#1a1f45;--cizgi:#2b3170;--yazi:#e9ecff;--sonuk:#a4abd6;--mor:#8b7bff;--mavi:#43b0ff;--hata:#ff8fa3;--iyi:#7ff0c0}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;font:17px/1.55 "Segoe UI",system-ui,sans-serif;color:var(--yazi);
background:radial-gradient(900px 500px at 12% -10%,#2a2470 0,transparent 60%),radial-gradient(800px 500px at 100% 0,#10407a 0,transparent 55%),var(--zemin)}
main{max-width:860px;margin:0 auto;padding:2rem 1.2rem 4rem}
header{display:flex;align-items:center;gap:1rem;margin-bottom:1.6rem}
header svg{width:72px;height:72px;flex:none;filter:drop-shadow(0 0 14px #6a5cff88)}
h1{margin:0;font:700 2.6rem/1 Georgia,"Palatino Linotype",serif;letter-spacing:.02em;background:linear-gradient(90deg,#fff,#b9b0ff 50%,#7cc8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
header p{margin:.3rem 0 0;color:var(--sonuk)}
#birak{position:relative;display:block;border:2px dashed var(--cizgi);border-radius:22px;padding:3rem 1.5rem;text-align:center;cursor:pointer;background:linear-gradient(180deg,var(--yuz),var(--zemin));transition:border-color .2s,box-shadow .2s,background .2s}
#birak:hover,#birak:focus-visible{border-color:var(--mor)}
#birak.uste{border-color:var(--mavi);background:var(--yuz2);box-shadow:0 0 0 4px #43b0ff33,0 0 50px #43b0ff44}
#birak svg{width:150px;height:54px;display:block;margin:0 auto .8rem}
#birak strong{display:block;font-size:1.3rem}#birak span{color:var(--sonuk)}
#ad{display:block;margin-top:.6rem;color:var(--iyi);font-weight:600;word-break:break-all}
fieldset{border:0;margin:1.4rem 0 0;padding:0}legend{padding:0;margin-bottom:.5rem;font-weight:600;color:var(--sonuk)}
.seg{display:inline-flex;flex-wrap:wrap;gap:.4rem}
.seg input{position:absolute;opacity:0;pointer-events:none}
.seg label{padding:.5rem 1.1rem;border:1px solid var(--cizgi);border-radius:999px;cursor:pointer;background:var(--yuz);transition:background .15s}
.seg label:hover{background:var(--yuz2)}
.seg input:checked+label{background:linear-gradient(135deg,var(--mor),#3b82f6);border-color:transparent;color:#fff;font-weight:600}
.seg input:focus-visible+label{outline:3px solid var(--mavi);outline-offset:2px}
.mod{display:grid;grid-template-columns:1fr 1fr;gap:.7rem}
.mod input{position:absolute;opacity:0;pointer-events:none}
.mod label{display:block;padding:.9rem 1rem;border:1px solid var(--cizgi);border-radius:14px;background:var(--yuz);cursor:pointer;height:100%}
.mod b{display:block}.mod small{color:var(--sonuk);font-size:.9rem}
.mod input:checked+label{border-color:var(--mor);background:var(--yuz2);box-shadow:inset 0 0 0 1px var(--mor),0 0 24px #8b7bff33}
.mod input:focus-visible+label{outline:3px solid var(--mavi);outline-offset:2px}
.sayi{display:flex;gap:1.2rem;flex-wrap:wrap}.sayi label{display:block;color:var(--sonuk);font-weight:600}
.sayi input{display:block;margin-top:.4rem;width:11rem;font:inherit;color:var(--yazi);background:var(--yuz);border:1px solid var(--cizgi);border-radius:10px;padding:.5rem .7rem}
.sayi input:focus-visible{outline:3px solid var(--mavi);outline-offset:1px}
#git{margin-top:1.6rem;font:700 1.15rem "Segoe UI",system-ui,sans-serif;color:#fff;border:0;border-radius:14px;padding:.9rem 2.2rem;cursor:pointer;background:linear-gradient(135deg,var(--mor),#2f8bff);box-shadow:0 8px 30px #5b6cff66;display:inline-flex;gap:.6rem;align-items:center}
#git:hover:not(:disabled){filter:brightness(1.12)}#git:disabled{opacity:.55;cursor:progress}
#git:focus-visible,a.indir:focus-visible{outline:3px solid #fff;outline-offset:3px}
#is{display:flex;flex-wrap:wrap;align-items:center;gap:.3rem 1rem;margin-top:1.4rem;min-height:1.6rem;font-weight:600}
#durum.hata{color:var(--hata)}
#is.calis{color:var(--sonuk)}#is:not(.calis) .tel{display:none}
.tel{width:90px;height:34px;flex:none}.tel path{fill:none;stroke:var(--mavi);stroke-width:2;stroke-linecap:round;animation:titre 1s ease-in-out infinite alternate}
.tel path:nth-child(2){animation-delay:.2s;stroke:var(--mor)}.tel path:nth-child(3){animation-delay:.4s}
@keyframes titre{from{transform:translateY(-3px)}to{transform:translateY(3px)}}
#sonuc .kart{margin-top:.6rem;padding:1.2rem;border:1px solid var(--cizgi);border-radius:18px;background:var(--yuz)}
#sonuc h2{margin:0 0 .8rem;font-size:1.2rem}
a.indir{display:inline-flex;align-items:center;gap:.5rem;margin:0 .6rem .6rem 0;padding:.55rem 1rem;border-radius:10px;border:1px solid var(--cizgi);background:var(--yuz2);color:var(--yazi);text-decoration:none;font-weight:600}
a.indir:hover{border-color:var(--mavi)}a.indir svg{width:18px;height:18px;stroke:var(--mavi);fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
iframe{width:100%;height:520px;border:1px solid var(--cizgi);border-radius:12px;margin-top:.6rem;background:var(--zemin)}
@media(max-width:600px){.mod{grid-template-columns:1fr}h1{font-size:2.1rem}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
<main>
<header>__LOGO__
<div><h1>Mızrap</h1><p>Bir ses kaydı seç; bağlama ya da gitar için perde tabını çıkarayım.</p></div></header>

<label id="birak" for="dosya" tabindex="0" role="button"><svg viewBox="0 0 150 54" aria-hidden="true"><g fill="none" stroke="#8b7bff" stroke-width="2" stroke-linecap="round"><path d="M4 12c35-10 107 10 142 0"/><path d="M4 27c35 8 107-8 142 0" stroke="#43b0ff"/><path d="M4 42c35-10 107 10 142 0"/></g></svg>
<strong>Ses dosyasını buraya bırak</strong><span>ya da tıkla ve seç (mp3, wav, mpeg, m4a, flac, ogg, video)</span><b id="ad"></b></label>
<input type="file" id="dosya" accept="audio/*,video/*,.mp3,.wav,.mpeg,.m4a,.flac,.ogg" hidden>

<fieldset><legend>Enstrüman</legend><div class="seg" id="ensG">
<input type="radio" name="ens" id="e1" value="baglama" checked><label for="e1">Bağlama</label>
<input type="radio" name="ens" id="e2" value="gitar"><label for="e2">Gitar</label></div></fieldset>
<fieldset id="duzenK"><legend>Düzen</legend><div class="seg">
<input type="radio" name="duzen" id="d1" value="baglama" checked><label for="d1">Bağlama düzeni</label>
<input type="radio" name="duzen" id="d2" value="kara"><label for="d2">Kara düzen</label>
<input type="radio" name="duzen" id="d3" value="misket"><label for="d3">Misket düzeni</label></div></fieldset>
<fieldset><legend>Mod</legend><div class="mod">
<div><input type="radio" name="mod" id="m1" value="" checked><label for="m1"><b>Güvenli</b><small>Gerçek tekrarları korur</small></label></div>
<div><input type="radio" name="mod" id="m2" value="1"><label for="m2"><b>Sade</b><small>Daha temiz, tekrarları birleştirebilir</small></label></div></div></fieldset>
<fieldset><legend>İsteğe bağlı</legend><div class="sayi">
<label>BPM (boş = otomatik)<input id="bpm" inputmode="decimal" placeholder="ör. 120"></label>
<label>Transpoze (yarım ton)<input id="tr" inputmode="numeric" placeholder="ör. -2"></label></div></fieldset>

<button id="git" type="button">Notayı çıkar</button>
<div id="is"><svg class="tel" viewBox="0 0 90 34" aria-hidden="true"><path d="M2 8Q45 8 88 8"/><path d="M2 17Q45 17 88 17"/><path d="M2 26Q45 26 88 26"/></svg>
<div id="durum" role="status" aria-live="polite"></div><span id="sayac"></span></div><div id="sonuc"></div>
</main>
<script>
const $=i=>document.getElementById(i),R=n=>document.querySelector('input[name='+n+']:checked').value;let f=null,zk=null;
const IK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m0 0l-4-4m4 4l4-4M5 20h14"/></svg>';
function sec(x){if(!x)return;f=x;$('ad').textContent=x.name}
const b=$('birak');
b.onkeydown=e=>{if(e.key=='Enter'||e.key==' '){e.preventDefault();$('dosya').click()}};
$('dosya').onchange=e=>sec(e.target.files[0]);
b.ondragover=e=>{e.preventDefault();b.classList.add('uste')};
b.ondragleave=()=>b.classList.remove('uste');
b.ondrop=e=>{e.preventDefault();b.classList.remove('uste');sec(e.dataTransfer.files[0])};
document.querySelectorAll('input[name=ens]').forEach(r=>r.onchange=()=>{$('duzenK').style.display=R('ens')=='gitar'?'none':''});
// Yalnız bizim (Türkçe) hatalarımız gösterilir; tarayıcının İngilizce iletileri gösterilmez.
const H=m=>Object.assign(new Error(m),{tr:1});
$('git').onclick=async()=>{
 const d=$('durum'),is=$('is'),sy=$('sayac');d.className='';is.className='';sy.textContent='';$('sonuc').innerHTML='';
 if(!f){d.className='hata';d.textContent='Önce bir ses dosyası seç.';return}
 const q=new URLSearchParams({ad:f.name,enstruman:R('ens'),duzen:R('ens')=='gitar'?'':R('duzen'),sade:R('mod'),bpm:$('bpm').value.trim(),transpoze:$('tr').value.trim()});
 $('git').disabled=true;const t0=Date.now();
 // sayaç live region dışında: ekran okuyucu "Çalışıyor"u bir kez duyurur, saniyeleri okumaz
 const tik=()=>{const s=Math.floor((Date.now()-t0)/1000);sy.textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+' geçti'};
 is.className='calis';d.textContent='Çalışıyor. Birkaç dakika sürebilir, sayfayı kapatma.';tik();zk=setInterval(tik,1000);
 try{let r,j;
  try{r=await fetch('/nota?'+q,{method:'POST',body:f})}catch(e){throw H('Sunucuya ulaşılamadı; Mızrap penceresi açık mı?')}
  try{j=await r.json()}catch(e){throw H('Beklenmeyen yanıt alındı.')}
  if(!r.ok)throw H(j.hata||'Beklenmeyen yanıt alındı.');
  clearInterval(zk);is.className='';sy.textContent='';d.textContent='Hazır: '+j.ozet+' ('+Math.round((Date.now()-t0)/1000)+' sn)';
  const k=document.createElement('div');k.className='kart';k.innerHTML='<h2>Notaların hazır</h2>';
  j.dosyalar.forEach(x=>{const a=document.createElement('a');a.className='indir';a.href=x.url;a.download='';a.innerHTML=IK;a.append(x.ad+' indir');k.append(a)});
  const fr=document.createElement('iframe');fr.title='Perde tabı önizleme';fr.src=j.dosyalar.find(x=>x.ad.endsWith('.html')).url;k.append(fr);$('sonuc').append(k);
 }catch(e){clearInterval(zk);is.className='';sy.textContent='';d.className='hata';d.textContent=e.tr?e.message:'Beklenmeyen yanıt alındı.'}
 $('git').disabled=false};
</script></html>"""


# Mızrap (tezene): uca doğru sivrilen ince yaprak, tellerin üstüne -35° yatık, ucu orta teli çekiyor.
LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 72 72" aria-hidden="true"><defs><linearGradient id="g" x1="0" y1="0"'
        ' x2="1" y2="1"><stop offset="0" stop-color="#b9b0ff"/><stop offset="1" stop-color="#43b0ff"/></linearGradient></defs>'
        '<g fill="none" stroke="#6f78d8" stroke-width="1.6" stroke-linecap="round"><path d="M6 20h60M6 52h60M6 36L38.5 34.2 66 36"/></g>'
        '<g transform="translate(28 20) rotate(-35)"><path d="M0-22C4.6-21 5.6-13 4.6-4 3.6 4 1.8 11 0 18-1.8 11-3.6 4-4.6-4-5.6-13-4.6-21 0-22Z"'
        ' fill="url(#g)"/><path d="M0-18V11" stroke="#ffffff" stroke-opacity=".45" stroke-width="1" stroke-linecap="round"/></g></svg>')
SAYFA = SAYFA.replace("__LOGO__", LOGO).replace("__FAVICON__", quote(LOGO))

AYGIT = re.compile(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])", re.I)


def temiz_ad(ad: str) -> str:
    ad = Path(ad.replace("\\", "/")).name  # yol ayırıcıları ve .. gider
    ad = re.sub(r"[^\w.\- ]", "_", ad).strip(" .")
    if AYGIT.fullmatch(ad.split(".")[0].strip()):  # Windows aygıt adı (uzantılı hâli de)
        ad = "ses_" + ad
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

    def _guvenli(self, post=False) -> bool:
        """DNS rebinding / başka siteden istek koruması: Host ve (POST'ta) Origin doğrulanır."""
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            self._json(403, {"hata": "Erişim reddedildi."})
            return False
        org = self.headers.get("Origin")
        if post and org and org not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
            self._json(403, {"hata": "Erişim reddedildi."})
            return False
        return True

    def do_GET(self):
        if not self._guvenli():
            return
        yol = unquote(urlparse(self.path).path)
        if yol == "/":
            return self._gonder(200, SAYFA.encode(), "text/html; charset=utf-8")
        if yol.startswith("/indir/"):
            hedef = (CIKTI / yol[len("/indir/"):]).resolve()
            if CIKTI.resolve() in hedef.parents and hedef.is_file() and ".." not in yol:
                return self._gonder(200, hedef.read_bytes(), TURLER.get(hedef.suffix, "application/octet-stream"))
        self._json(404, {"hata": "Bulunamadı"})

    def do_POST(self):
        if not self._guvenli(True):
            return
        if urlparse(self.path).path != "/nota":
            return self._json(404, {"hata": "Bulunamadı"})
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        try:
            bpm = float(q["bpm"]) if q.get("bpm") else None
        except ValueError:
            return self._json(400, {"hata": "BPM bir sayı olmalı (ör. 120)."})
        try:
            transpoze = int(q["transpoze"]) if q.get("transpoze") else None
        except ValueError:
            return self._json(400, {"hata": "Transpoze tam sayı olmalı (ör. -2)."})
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
                      transpoze, bpm, q.get("sade") == "1")
            if not p.notalar:
                return self._json(422, {"hata": "Dosyada melodi bulunamadı. Başka bir kayıt dene."})
            dosyalar = yaz_hepsi(p, ad, klasor / "nota")
            self._json(200, {"ozet": f"{len(p.notalar)} nota, {p.bpm:.0f} BPM",
                             "dosyalar": [{"ad": d.name, "url": f"/indir/{klasor.name}/nota/{quote(d.name)}"} for d in dosyalar]})
        except (ValueError, RuntimeError) as e:
            print(f"[hata] {e}", file=sys.stderr)  # teknik ayrıntı yalnız konsola
            if "PATH" in str(e):
                msg = "Ses çözücü (ffmpeg) bulunamadı. Kurulumu kontrol edin."
            elif "ffmpeg" in str(e):
                msg = "Bu dosya okunamadı. mp3/wav/mpeg gibi bir ses dosyası deneyin."
            else:
                msg = "İşlem başarısız oldu. Ayarları kontrol edip tekrar deneyin."
            self._json(400, {"hata": msg})
        except Exception as e:
            print(f"[hata] {type(e).__name__}: {e}", file=sys.stderr)
            self._json(500, {"hata": "Bu dosya okunamadı. mp3/wav/mpeg gibi bir ses dosyası deneyin."})


def sunucu_kur() -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", 0), Isleyici)  # port 0: boş port


def main():
    s = sunucu_kur()
    url = f"http://127.0.0.1:{s.server_address[1]}/"
    print(f"Mızrap açık: {url}\nKapatmak için bu pencereyi kapat (Ctrl+C).")
    webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

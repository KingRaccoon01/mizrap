# Mızrap

Mızrap, bir ses kaydından (mp3, wav, ...) seçtiğin enstrüman için tek sesli melodiyi çıkarır ve sana üç dosya verir:
bağlama/gitar **perde tabı** (yazdırılabilir sayfa), **MusicXML** (MuseScore'da açılır) ve dinleyebileceğin **MIDI**.
Her şey bilgisayarında çalışır; kayıt hiçbir yere gönderilmez. Sonuç bir **taslaktır**: kulakla dinleyip düzeltmek gerekir.

## Hızlı başlangıç (Windows)
1. GitHub sayfasında **Code → Download ZIP** ile `mizrap-master.zip`'i indir ve bir yere çıkar (ör. `C:\Mizrap`).
   ZIP'in içinde **`mizrap-master`** adlı bir klasör var; tüm dosyalar (`Kurulum.bat`, `Baslat.bat`, `Kaldir.bat`)
   onun içindedir: ör. `C:\Mizrap\mizrap-master\Kurulum.bat`. Windows'un "Tümünü ayıkla" önerisini olduğu gibi
   kabul edersen iç içe `mizrap-master\mizrap-master\` oluşur; dosyalar içteki klasördedir.
2. `mizrap-master` klasöründeki **`Kurulum.bat`**'a çift tıkla. Python 3.10+ ve ffmpeg yoksa sorar, onayınla kurar (Windows'un `winget` aracı ile);
   sonra gerekli paketleri indirir. Yalnızca bir kez gerekir.
3. **`Baslat.bat`**'a çift tıkla. Tarayıcıda yerel bir sayfa açılır.

Kurulumda ffmpeg yeni kurulduysa pencereyi kapatıp `Baslat.bat`'ı yeniden aç (gerekirse bilgisayarı yeniden başlat).

## İnternet tüketimi
Yalnız kurulumda internet gerekir; Mızrap kullanırken gerekmez. Ölçüm tarihi 2026-12-12; paket boyutları Windows +
Python 3.12 için PyPI'daki güncel tekerlekler (wheel), yükleyici boyutları indirme adresinin `Content-Length` değeri.

| Kalem | Boyut |
|---|---|
| Mızrap (GitHub ZIP, Download ZIP) | ~0,16 MB |
| `git clone` (tüm geçmiş, `.git` ~0,17 MB) | ~0,3 MB |
| numpy 2.5.5 | 12,58 MB |
| onnxruntime 1.32.0 | 16,70 MB |
| soundfile 0.14.0 (libsndfile dahil) | 1,02 MB |
| protobuf 7.37.0 | 0,47 MB |
| cffi 2.1.1 + pycparser 3.12 | 0,25 MB |
| packaging, flatbuffers, typing_extensions | 0,22 MB |
| **Python paketleri toplamı** | **~31,2 MB** |
| Python 3.12.10 yükleyicisi (yoksa, winget) | ~26 MB |
| ffmpeg 9.0.2 Essentials (yoksa, winget) | 109,4 MB |
| **Toplam, her şey sıfırdan** | **~166 MB** |
| **Toplam, Python + ffmpeg zaten kuruluysa** | **~31,4 MB** |
| İsteğe bağlı: `--ayir` (Demucs + torch + model) | birkaç yüz MB (torch tek başına yüzlerce MB; model ~84 MB) |

Mobil veride isen Wi-Fi'ye geçmeni öneririm. Not: pip sürümleri zamanla değişir, boyutlar ±birkaç MB oynayabilir;
pip daha önce indirdiklerini önbellekten alır.

## Kullanım
`Baslat.bat` ile açılan sayfada (yalnız `127.0.0.1`'de çalışır):
1. Ses dosyasını sürükle-bırak.
2. **Enstrüman** (bağlama / gitar), **düzen** (bağlama: `baglama`, `kara`, `misket`) ve **mod** (güvenli ya da `sade`) seç.
3. **Notayı çıkar**'a bas; perde tabı sayfada görünür.
4. Çıktılar `arayuz_cikti\<tarih-saat>\` altında kalır; sayfadan da indirilebilir:
   - `.html`: yazdırılabilir perde tabı (tel/perde numaraları, en tiz tel en üstte). Tarayıcıdan yazdır.
   - `.musicxml`: MuseScore'da aç, düzenle, **PDF** olarak kaydet.
   - `.mid`: kayıtla yan yana çalıp dinleyerek kontrol et.

Tel numarası MusicXML/MuseScore geleneğini izler: 1 = en tiz tel (bağlama düzeninde alt=1, orta=2, üst=3; kara düzende
alt=1, üst=2, orta=3). Tabda tel adları (alt/orta/üst) görünür.

## İpuçları ve sınırlar
- Sonuç **taslaktır**; MIDI'yi kayıtla yan yana dinleyip kulakla düzelt. **Güvenli** ve **sade** modların ikisini de
  üretip pasaj pasaj karşılaştırmak en iyisidir (ayrıntı aşağıda).
- Hızlı parçada tempo tahmini yarıya düşebilir; bu durumda BPM'i elle ver (arayüzde ilgili alan ya da `--bpm`).
- Sabit tempo ve 4/4 varsayılır; koma perdeleri yoktur.
- Bağlama akortları ve oktavları varsayımdır (`mizrap/enstruman.py` başı); kendi sazına göre doğrula.
- Tek sesli melodi içindir; yoğun orkestra ya da vokalli karışımda hata artar.

## Kaldırma
`Kaldir.bat`'a çift tıkla: onayınla yalnız Mızrap'ın kendi ürettiklerini siler (`.venv`, `arayuz_cikti`, `__pycache__`),
sonra proje klasörünün tam yolunu gösterip onu da silmek isteyip istemediğini ayrıca sorar (`ornekler` içindeki
ses dosyaların dahil). Klasör yeni açılan bir pencerede silinir; silinemezse o pencere bunu söyler.
**Python ve ffmpeg'e dokunmaz**; onları istersen Windows **Ayarlar → Uygulamalar**'dan kaldırabilirsin.

## Gelişmiş

### Komut satırı
```
python -m mizrap parca.mp3 --enstruman baglama --duzen baglama     # düzenler: baglama | kara | misket
python -m mizrap parca.mp3 --enstruman gitar                       # standart akort
python -m mizrap parca.mp3 --enstruman baglama --duzen kara --bpm 90 --transpoze -2
python -m mizrap parca.mp3 --enstruman gitar --cikti C:\notalar\parca
python -m mizrap parca.mp3 --enstruman baglama --duzen baglama --sade --cikti C:\notalar\parca_sade
```
(Kurulumdan sonra `.venv\Scripts\python.exe -m mizrap ...` ya da `.venv\Scripts\activate` ile.)
- `--bpm X`: tempo tahmini yanlışsa elle ver.
- `--transpoze N`: yarım ton kaydır; verilmezse otomatik oktav kaydırılır (melodinin süreyle ağırlıklı ortancası
  enstrüman aralığının ortasına en yakın gelen oktav).
- `--cikti`: çıktı klasörü (varsayılan: ses dosyasının yanında `<ad>_nota/`).
- `--sade`: agresif temizlik (aşağıda). Kod içinden: `cikar(yol, "baglama", sade=True)`.

### İsteğe bağlı: Demucs ile kaynak ayırma (`--ayir`)
Kurulumun parçası **değildir**; **torch** gerektirir (büyük indirme, yukarıdaki tabloya bak). Davul/bası atıp melodiyi
`vocals + other` kökünden arar. İlk çalışmada htdemucs modeli (~84 MB) indirilir; toplam trafik ~170 MB'ı bulabilir.
Torch'a dokunmadan yalnız yardımcılar: `pip install --no-deps demucs julius einops openunmix sphn lameenc`.
Denemelerde ayırmasıza göre belirgin kazanç sağlamadı (yalnız `vocals` kökü tempoyu da kaydırdı); vokalli/gürültülü
karışımlarda denemeye değer.

### Teknik hat
ffmpeg ile yükleme → Basic Pitch (ONNX, 0,23 MB, repoda hazır) → melodi ayıklama (harmonik süzme + Viterbi) → temizlik
(süs, oktav, parçalanma) → tempo + 8'lik tercihli 16'lık ızgara → enstrüman aralığına sığdırma → (tel, perde) seçimi.
Kod içinden: `mizrap.cikar(yol, "baglama", "kara")` (ya da `sade=True`); veri yapısı `mizrap/veri.py`.

- **Melodi ayıklama**: notanın başlangıcı önceki notanın kuyruğuyla ≤ 4 kare (~46 ms) çakışsa da melodi sayılır
  (legato geçişte gidip gelen notalar düşmesin).
- **Asgari nota süresi tempoya bağlı**: önce ince çözümle (6 kare) tempo bulunur, sonra asgari süre 0,7 × 16'lık
  (en çok 11 kare = Basic Pitch'in 128 ms'lik sınırı) ve melodi süzgeci 0,6 × 16'lık (en çok 90 ms) olur. Böylece
  ~117 BPM üstündeki 16'lıklar atılmaz.
- **Ritim**: tek (8'lik dışı) 16'lık konumlara ceza → kayık başlangıçlar 8'liğe çekilir; sonraki notaya 2 adımdan kısa
  boşluk doldurulur.
- **Parmaklama**: tüm dizi Viterbi (durum = tel, perde, el konumu); maliyet el kayması + perdeli nota (açık tel tercih)
  + tel değişimi + yüksek konum; ikinci geçişte aynı perdeyi en sık çalındığı yerden başka yerde çalmak ceza öder.

### Temizlik: güvenli (varsayılan) ve `--sade`
Ham tespitten "parçalanmış uzun nota" ile "yeniden vurulan tekrar" kesin ayrılamaz: gerçek seste tekrarın atağı
(onset olasılığı) 0,5-0,75'e düşebiliyor, parçalanma da benzer değerler veriyor. İki mod bu yüzden var:

- **Güvenli (varsayılan)**: gerçek müziği bozmaz, şüphede notayı olduğu gibi bırakır. Aynı perdenin devamı yalnız
  boşluksuz (< 30 ms) VE açıkça ataksızsa (< 0,3) birleşir; 16'lık süs kuralı da yalnız ataksız notada çalışır;
  16'lıktan kısa ve ataksız kırıntılar atılır. Oktav: yalnız tek, yalıtılmış kaçamak (iki komşusu aynı oktavda,
  iki adım içinde o register'a dönülmüyor) katlanır; gidip gelen oktav kalıpları ve gerçek sıçramalar kalır.
  Aralık dışı notalar en yakın oktava katlanır.
- **`--sade`**: daha okunaklı, az notalı taslak; ama gerçek tekrarları uzun notaya, gidip gelen oktavları tek
  register'a, ataklı 16'lık tekrar/süsleri öncekine katabilir. Orta ataklı (< 0,7) bitişik aynı perdeler birleşir,
  8'likten kısa ataksız notalar atılır, oktav Viterbi ile tüm dizide seçilir.

Öneri: **ikisini de üret** (`--cikti` ile ayrı klasörlere), MIDI'leri kaydın yanında dinleyip pasaj pasaj kulakla seç.

Örnek ölçüm: Raiden Shogun teması (orkestral, 161 sn, ayırmasız, bağlama düzeni, ~130 BPM):

| Ölçüt | güvenli | `--sade` |
|---|---|---|
| nota | 369 | 225 |
| 1/16 süreli nota | %35 | %15 |
| > 7 yarım ton sıçrama | 59 | 24 |
| aynı perdenin ardışık tekrarı | 146 | 46 |
| el konumu değişimi (4 yarım tonluk pencere) | 43 | 40 |

Güvenli mod burada neredeyse hiç nota birleştirmez (tekrar/parçalanma adaylarının atağı hep orta düzeyde); `--sade`
bunları uzun notalara katar. Hangisinin doğru olduğu kulak işidir.

### Bilinen sınırlar
- Sentetik ölçümde (168 nota, `--bpm` verili) 110-150 BPM arasında notaların ~%94-96'sı tutuluyor; 150 BPM'de farklı
  perdeli 16'lıkların ~%6'sı, 170 BPM'de ~%10'u düşüyor ve 170'te oktav gidip gelmesi bozuluyor.
- Tempo tahmini hızlı 16'lık pasajda yanlış (ör. 150 yerine 120) çıkabilir; yanlış tempoda asgari süre de yanlış kalır,
  hızlı parçada `--bpm` ver.
- Gerçek kayıtta sentetiğe göre daha çok kısa nota/parçalanma gelir; güvenli modda tek notalık oktav hataları ve
  kırıntılar kalabilir.

### Test
`python tests/test_sentetik.py`, `python tests/test_yazici.py`, `python tests/test_arayuz.py`.

## Lisans

Mızrap MIT lisansı altındadır ([LICENSE](LICENSE)). Nota tespiti için kullanılan Spotify Basic Pitch modeli ve kod uyarlaması Apache-2.0 lisanslıdır; ayrıntı için [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

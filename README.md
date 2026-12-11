# Mızrap

Ses dosyasından (mp3/mpeg/wav/...) seçtiğin enstrüman için tek sesli melodi notası çıkarır; MuseScore'da açılan nota,
dinlenebilir MIDI ve yazdırılabilir perde tabı üretir.

## Kurulum
- Python 3.11 yeterli + PATH'te `ffmpeg`. Paketler: `python -m pip install numpy onnxruntime soundfile`.
  Nota tespit modeli (Basic Pitch ONNX, 0,23 MB) repoda hazır; ek indirme yok.
- `--ayir` isteğe bağlıdır ve **torch** gerektirir (bu makinede Python 3.13'te kurulu). Python 3.13'e, torch'a dokunmadan:
  `pip install --no-deps demucs julius einops openunmix sphn lameenc` (~3 MB). İlk `--ayir` çalışmasında htdemucs modeli
  (~84 MB) indirilir; yavaş bağlantıda dakikalar sürer (Hugging Face'ten kısa bir ön deneme de yapıp sonra
  `dl.fbaipublicfiles.com`'a düşebilir, toplam trafik ~170 MB'ı bulabilir). Ayırma 161 sn'lik parçada ~30 sn (GPU).

## Kullanım
```
python -m mizrap parca.mp3 --enstruman baglama --duzen baglama     # düzenler: baglama | kara | misket
python -m mizrap parca.mp3 --enstruman gitar                       # standart akort
python -m mizrap parca.mp3 --enstruman baglama --duzen kara --bpm 90 --transpoze -2
python -m mizrap parca.mp3 --enstruman baglama --duzen baglama --ayir
python -m mizrap parca.mp3 --enstruman gitar --cikti C:\notalar\parca
python -m mizrap parca.mp3 --enstruman baglama --duzen baglama --sade --cikti C:\notalar\parca_sade
```
- `--bpm X`: tempo tahmini yanlışsa (hızlı parçada yarı tempo çıkabilir) elle ver.
- `--transpoze N`: yarım ton kaydır; verilmezse otomatik oktav kaydırılır (melodinin süreyle ağırlıklı ortancası
  enstrüman aralığının ortasına en yakın gelen oktav; güvenli ve `--sade` aynı parçada aynı oktavı seçer).
- `--ayir`: Demucs ile davul/bas atılır, melodi `vocals + other` kökünden aranır. Aşağıdaki sınırlara bak.
- `--cikti`: çıktı klasörü (varsayılan: ses dosyasının yanında `<ad>_nota/`).
- `--sade`: agresif temizlik (aşağıda). Kod içinden: `cikar(yol, "baglama", sade=True)`.

## Çıktılar
- `.musicxml`: MuseScore'da aç, düzenle, PDF olarak bas.
- `.mid`: dinleyerek kontrol et (ses dosyasıyla yan yana çal).
- `.html`: yazdırılabilir perde tabı (tel/perde numaraları); en tiz tel en üstte.
- Tel numarası: MusicXML/MuseScore geleneği, string 1 = en tiz tel (açık tel perdesine göre; bağlama düzeninde
  alt=1, orta=2, üst=3; kara düzende alt=1, üst=2, orta=3). Tabda ve metin dökümünde tel adları (alt/orta/üst) kalır.

## Sınırlar
- Otomatik çıkarım **taslaktır**: kulakla dinleyip düzelt. Sabit tempo ve 4/4 varsayılır.
- Bağlama akortları ve oktavları varsayımdır (`mizrap/enstruman.py` başı); kendi sazına göre doğrula. Koma perdeleri yok.
- `--ayir` bu sürümde ayırmasıza göre belirgin kazanç sağlamadı (temizlikten önceki ölçüm, Raiden teması: ayırmasız
  294 nota, %26 1/16, 63 büyük sıçrama; `other` kökü 356/%30/69; `vocals+other` 365/%30/72; yalnız `vocals` 133 nota
  ama tempo 150'ye kayıyor). `--ayir` vokalli/gürültülü karışımlarda deneme değeridir.

## Temizlik: güvenli (varsayılan) ve `--sade`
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

Raiden Shogun teması (orkestral, 161 sn, ayırmasız, bağlama düzeni, 130,2 BPM; 8ed2361'de 130,5 BPM):

| | be2cc65 (temizliksiz) | güvenli (8ed2361) | `--sade` (8ed2361) | güvenli | `--sade` |
|---|---|---|---|
| nota | 294 | 292 | 194 | 369 | 225 |
| 1/16 süreli nota | %26 | %21 | %9 | %35 | %15 |
| > 7 yarım ton sıçrama | 63 | 55 | 17 | 59 | 24 |
| aynı perdenin ardışık tekrarı | 100 | 100 | 36 | 146 | 46 |
| el konumu değişimi (4 yarım tonluk pencere) | 33 | 28 | 22 | 43 | 40 |
| birden çok yerde çalınan perde | 8 / 22 | 2 / 22 | 7 / 22 | 4 / 22 | 3 / 23 |

Güvenli mod Raiden'de neredeyse hiç nota birleştirmez: buradaki tekrar/parçalanma adaylarının atağı hep orta
düzeyde (ör. 16,8-21,6 sn'deki 9 Do4 parçası, atak 0,51-0,75); `--sade` bunları tek uzun Do4 yapar. Hangisinin
doğru olduğu kulak işidir. İlk 20 nota (süre 16'lık):
- güvenli: Sol3:1 Sol3:8 Sol3:33 Sol3:5 Re#3:4 Sol3:4 La4:1 Re#3:2 Do4:7 Do4:1 Sol4:2 La4:3 La4:1 La4:2 Re3:2 La3:2 La4:12 La4:3 Sol4:6 La4:15
- sade: Sol3:46 Re#4:4 Sol4:4 La4:1 Do5:8 Sol4:2 La4:4 La4:2 Re5:2 La4:2 La4:12 La4:4 Sol4:7 La4:16 Re5:3 Sol4:2 Re4:4 Do4:42 Do#4:3 Re4:2

Son iki sütun: tempoya göre asgari nota süresinden sonra (aşağıda). Eklenen ~77 notanın çoğu ataklı (model onset'i
≥ 0,5) kısa notalar; gerçek 16'lık mı, parçalanma/eşlik mi olduğu nota kaydı olmadan ölçülemez, kulakla kontrol et.

Her iki modda (`melodi`, `ritim`, `enstruman`):
- Melodi ayıklama: notanın başlangıcı önceki notanın kuyruğuyla ≤ 4 kare (~46 ms) çakışsa da melodi sayılır
  (legato geçişte gidip gelen notalar düşmesin).
- Ritim: tek (8'lik dışı) 16'lık konumlara ceza → kayık başlangıçlar 8'liğe çekilir; sonraki notaya 2 adımdan kısa
  boşluk doldurulur.
- Parmaklama: tüm dizi Viterbi (durum = tel, perde, el konumu); maliyet el kayması + perdeli nota (açık tel tercih)
  + tel değişimi + yüksek konum; ikinci geçişte her perdeyi en sık çalındığı yerden başka yerde çalmak ceza öder.
- Asgari nota süresi tempoya bağlı: Basic Pitch'in sabit 128 ms'lik (11 kare) sınırı ~117 BPM üstünde 16'lıktan
  uzundu; model hızlı notaların atağını doğru veriyordu (150 BPM'de 200 notanın 200'ünde onset ≥ 0,5) ama nota
  çözme ve melodi süzgeci onları atıyordu. Şimdi önce ince çözümle (6 kare) tempo bulunur, sonra asgari süre
  0,7 × 16'lık (en çok 11 kare) ve melodi süzgeci 0,6 × 16'lık (en çok 90 ms) olur. Sentetik ölçüm (6 rastgele
  pasaj/BPM, 168 nota; `--bpm` verili): 110/120/132/140/150 BPM'de 158/144/125/112/98 → 161/161/161/161/158 tutulan,
  sahte nota 4-11 → 5-6; 150 BPM 16'lık skala 6/32 → 30/32; 132 ve 150 BPM'de 16'lık aynı perde tekrarı tam.
- Hâlâ taslak: her tempoda ~%4-6 nota (168'de 6-10) kaybı kalıyor (melodi seçimi/aynı adıma düşen notalar);
  150 BPM'de farklı perdeli 16'lıkların ~%6'sı, 170 BPM'de ~%10'u düşüyor ve 170'te oktav gidip gelmesi bozuluyor.
  Tempo tahmini 150 BPM'lik 16'lık skalada 120 bulabiliyor: hızlı parçada `--bpm` ver (yanlış tempoda asgari süre
  de yanlış kalır). Gerçek kayıtta daha çok kısa nota/parçalanma gelir (Raiden güvenli 292 → 369); güvenli modda
  tek notalık oktav hataları ve kırıntılar kalabilir.

Hat: ffmpeg ile yükleme → Basic Pitch (ONNX) → melodi ayıklama (harmonik süzme + Viterbi) → temizlik (süs, oktav,
parçalanma) → tempo + 8'lik tercihli 16'lık ızgara → enstrüman aralığına sığdırma → (tel, perde) seçimi. Kod içinden: `mizrap.cikar(yol, "baglama", "kara")`; veri yapısı `mizrap/veri.py`.

Test: `python tests/test_sentetik.py`, `python tests/test_yazici.py` ve `python tests/test_arayuz.py`.

## Kolay kullanım

`Mızrap.bat` dosyasına çift tıkla: tarayıcıda yerel bir sayfa açılır (yalnız 127.0.0.1, internet gerekmez).
Ses dosyasını sürükle-bırak, enstrüman/düzen/mod seç, "Notayı çıkar"a bas; perde tabı sayfada görünür,
`.musicxml`, `.mid` ve `.html` indirilebilir. Çıktılar `arayuz_cikti\<tarih-saat>\` altında kalır. Elle: `python -m mizrap.arayuz`.

## Lisans

Mızrap MIT lisansı altındadır ([LICENSE](LICENSE)). Nota tespiti için kullanılan Spotify Basic Pitch modeli ve kod uyarlaması Apache-2.0 lisanslıdır; ayrıntı için [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

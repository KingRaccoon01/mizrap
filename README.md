# nota-cikar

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
python -m notacikar parca.mp3 --enstruman baglama --duzen baglama     # düzenler: baglama | kara | misket
python -m notacikar parca.mp3 --enstruman gitar                       # standart akort
python -m notacikar parca.mp3 --enstruman baglama --duzen kara --bpm 90 --transpoze -2
python -m notacikar parca.mp3 --enstruman baglama --duzen baglama --ayir
python -m notacikar parca.mp3 --enstruman gitar --cikti C:\notalar\parca
python -m notacikar parca.mp3 --enstruman baglama --duzen baglama --sade --cikti C:\notalar\parca_sade
```
- `--bpm X`: tempo tahmini yanlışsa (hızlı parçada yarı tempo çıkabilir) elle ver.
- `--transpoze N`: yarım ton kaydır; verilmezse enstrüman aralığına otomatik oktav kaydırılır.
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
- Bağlama akortları ve oktavları varsayımdır (`notacikar/enstruman.py` başı); kendi sazına göre doğrula. Koma perdeleri yok.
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

Raiden Shogun teması (orkestral, 161 sn, ayırmasız, bağlama düzeni, 130,5 BPM):

| | be2cc65 (temizliksiz) | güvenli | `--sade` |
|---|---|---|---|
| nota | 294 | 292 | 194 |
| 1/16 süreli nota | %26 | %21 | %9 |
| > 7 yarım ton sıçrama | 63 | 55 | 17 |
| aynı perdenin ardışık tekrarı | 100 | 100 | 36 |
| el konumu değişimi (4 yarım tonluk pencere) | 33 | 28 | 22 |
| birden çok yerde çalınan perde | 8 / 22 | 2 / 22 | 7 / 22 |

Güvenli mod Raiden'de neredeyse hiç nota birleştirmez: buradaki tekrar/parçalanma adaylarının atağı hep orta
düzeyde (ör. 16,8-21,6 sn'deki 9 Do4 parçası, atak 0,51-0,75); `--sade` bunları tek uzun Do4 yapar. Hangisinin
doğru olduğu kulak işidir. İlk 20 nota (süre 16'lık):
- güvenli: Sol3:1 Sol3:8 Sol3:33 Sol3:4 Re#3:4 Sol3:4 La3:3 Re#3:2 Do4:8 Sol4:1 La4:4 La4:1 Re3:3 La3:1 La4:13 La4:3 Sol4:7 La4:15 Re4:4 Sol4:1
- sade: Sol3:45 Re#3:4 Sol3:4 La3:3 Do4:7 Sol4:1 La4:4 La4:1 Re4:4 La4:13 La4:3 Sol4:8 La4:14 Re4:4 Sol4:1 Re4:4 Re#4:2 Do4:42 Do#4:4 Re#3:3

Her iki modda (`melodi`, `ritim`, `enstruman`):
- Melodi ayıklama: notanın başlangıcı önceki notanın kuyruğuyla ≤ 4 kare (~46 ms) çakışsa da melodi sayılır
  (legato geçişte gidip gelen notalar düşmesin).
- Ritim: tek (8'lik dışı) 16'lık konumlara ceza → kayık başlangıçlar 8'liğe çekilir; sonraki notaya 2 adımdan kısa
  boşluk doldurulur.
- Parmaklama: tüm dizi Viterbi (durum = tel, perde, el konumu); maliyet el kayması + perdeli nota (açık tel tercih)
  + tel değişimi + yüksek konum; ikinci geçişte her perdeyi en sık çalındığı yerden başka yerde çalmak ceza öder.
- Hâlâ taslak: 132 BPM ve üstünde 16'lık aynı perde tekrarlarını tespit modeli ikişer birleştiriyor (temizlikten
  önce); güvenli modda tek notalık oktav hataları ve kırıntılar kalabilir.

Hat: ffmpeg ile yükleme → Basic Pitch (ONNX) → melodi ayıklama (harmonik süzme + Viterbi) → temizlik (süs, oktav,
parçalanma) → tempo + 8'lik tercihli 16'lık ızgara → enstrüman aralığına sığdırma → (tel, perde) seçimi. Kod içinden: `notacikar.cikar(yol, "baglama", "kara")`; veri yapısı `notacikar/veri.py`.

Test: `python tests/test_sentetik.py` ve `python tests/test_yazici.py`.

## Kolay kullanım

`Nota Çıkar.bat` dosyasına çift tıkla: tarayıcıda yerel bir sayfa açılır (yalnız 127.0.0.1, internet gerekmez).
Ses dosyasını sürükle-bırak, enstrüman/düzen/mod seç, "Nota çıkar"a bas; perde tabı sayfada görünür,
`.musicxml`, `.mid` ve `.html` indirilebilir. Çıktılar `arayuz_cikti\<tarih-saat>\` altında kalır. Elle: `python -m notacikar.arayuz`.

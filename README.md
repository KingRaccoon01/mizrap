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
```
- `--bpm X`: tempo tahmini yanlışsa (hızlı parçada yarı tempo çıkabilir) elle ver.
- `--transpoze N`: yarım ton kaydır; verilmezse enstrüman aralığına otomatik oktav kaydırılır.
- `--ayir`: Demucs ile davul/bas atılır, melodi `vocals + other` kökünden aranır. Aşağıdaki sınırlara bak.
- `--cikti`: çıktı klasörü (varsayılan: ses dosyasının yanında `<ad>_nota/`).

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

## Temizlik: önce / sonra
Raiden Shogun teması (orkestral, 161 sn, ayırmasız, bağlama düzeni, 130,5 BPM):

| | önce | sonra |
|---|---|---|
| nota | 294 | 191 |
| 1/16 süreli nota | %26 | %9 |
| > 7 yarım ton sıçrama | 63 | 16 |
| aynı perdenin ardışık tekrarı | 100 | 35 |
| el konumu değişimi (4 yarım tonluk pencere) | 33 | 25 |
| birden çok yerde çalınan perde | 8 / 22 | 5 / 22 |

Perdeler yine Sol armonik minör dizisinde (Sol, Re, Do, La, Mi♭, Si♭, Fa# baskın). İlk 20 nota (süre 16'lık):
- önce: Sol3:1 Sol3:8 Sol3:33 Sol3:4 Re#3:4 Sol3:4 La3:3 Re#3:2 Do4:6 Do4:2 Sol4:1 La4:4 La4:1 Re3:1 La3:1 La4:11 La4:3 Sol4:7 La4:15 Re4:4
- sonra: Sol3:45 Re#3:4 Sol3:4 La3:3 Do4:7 Sol4:1 La4:4 La4:1 Re4:4 La4:13 La4:3 Sol4:8 La4:14 Re4:4 Sol4:1 Re4:4 Re#4:2 Do4:42 Do#4:4 Re#3:3

Ne yapıldı (`melodi.temizle`, `ritim.nicemle`, `enstruman.sigdir/parmakla`):
- Kısa (8'likten kısa) ve ataksız (onset olasılığı düşük) notalar atılır; aynı perdenin bitişik, zayıf ataklı
  parçaları birleştirilir (gerçek tekrar yeniden vurulur, atağı yüksektir → ayrı kalır). Örn. 10-11. ölçülerdeki
  8 Do4 tek uzun notaya döndü.
- Oktav: her nota için ±1 oktav, tüm dizi birlikte Viterbi ile seçilir (katlama cezası vs. 7 yarım tonu aşan
  sıçrama); aralığa sığdırma da aynı yolla komşulara göre katlar.
- Ritim: tek (8'lik dışı) 16'lık konumlara ceza → kayık başlangıçlar 8'liğe çekilir; sonraki notaya 2 adımdan kısa
  boşluk doldurulur; iki komşusundan zayıf ya da öncekinin tekrarı olan 16'lık nota öncekine katılır.
- Parmaklama: tüm dizi Viterbi (durum = tel, perde, el konumu); maliyet el kayması + perdeli nota (açık tel tercih)
  + tel değişimi + yüksek konum; ikinci geçişte her perdeyi en sık çalındığı yerden başka yerde çalmak ceza öder.
- Hâlâ taslak: hızlı pasajlarda süsler/16'lıklar kaybolabilir, gerçek oktav sıçramaları (≤2 nota) katlanabilir.

Hat: ffmpeg ile yükleme → Basic Pitch (ONNX) → melodi ayıklama (harmonik süzme + Viterbi) → temizlik (süs, oktav,
parçalanma) → tempo + 8'lik tercihli 16'lık ızgara → enstrüman aralığına sığdırma → (tel, perde) seçimi. Kod içinden: `notacikar.cikar(yol, "baglama", "kara")`; veri yapısı `notacikar/veri.py`.

Test: `python tests/test_sentetik.py` ve `python tests/test_yazici.py`.

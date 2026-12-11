# nota-cikar

Ses dosyasından (mp3/mpeg/wav/...) seçtiğin enstrüman için tek sesli melodi notası çıkarır; MuseScore'da açılan nota,
dinlenebilir MIDI ve yazdırılabilir perde tabı üretir.

## Kurulum
- Python 3.11 yeterli (`numpy`, `onnxruntime`, `soundfile`) + PATH'te `ffmpeg`. Nota tespit modeli (Basic Pitch ONNX,
  0,23 MB) repoda hazır; ek indirme yok.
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
- `.html`: yazdırılabilir perde tabı (tel/perde numaraları).

## Sınırlar
- Otomatik çıkarım **taslaktır**: kulakla dinleyip düzelt. Sabit tempo ve 4/4 varsayılır.
- Bağlama akortları ve oktavları varsayımdır (`notacikar/enstruman.py` başı); kendi sazına göre doğrula. Koma perdeleri yok.
- `--ayir` bu sürümde ayırmasıza göre belirgin kazanç sağlamadı: Raiden Shogun teması (orkestral, 161 sn) ölçümü:
  ayırmasız 294 nota, %26 1/16, 63 büyük sıçrama; `other` kökü 356 nota, %30, 69; `vocals+other` 365 nota, %30, 72;
  yalnız `vocals` 133 nota ama tempo 150'ye kayıyor (sızıntı). Yani orkestrada ham çıktı yine ham; `--ayir` vokalli/
  gürültülü karışımlarda deneme değeridir. Ritim/melodi algoritması ayrı iş olarak iyileştirilecek.

Hat: ffmpeg ile yükleme → Basic Pitch (ONNX) → melodi ayıklama (harmonik süzme + Viterbi) → tempo + 16'lık ızgara →
enstrüman aralığına sığdırma → (tel, perde) seçimi. Kod içinden: `notacikar.cikar(yol, "baglama", "kara")`; veri yapısı `notacikar/veri.py`.

Test: `python tests/test_sentetik.py` ve `python tests/test_yazici.py`.

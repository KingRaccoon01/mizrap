# nota-cikar

Ses dosyasından (mp3/mpeg/wav/...) seçilen enstrüman için çalınabilir tek sesli melodi notası çıkarır.

```
python -m notacikar ornekler/parca.mpeg --enstruman baglama --duzen baglama   # duzen: baglama | kara | misket
python -m notacikar parca.mp3 --enstruman gitar [--transpoze -2] [--bpm 90] [--ayir]
python tests/test_sentetik.py        # ya da: python -m pytest tests
```

Hat: ffmpeg ile yükleme → Basic Pitch (ONNX) nota tespiti → melodi ayıklama (harmonik süzme + skyline/süreklilik
Viterbi) → tempo + 16'lık ızgaraya nicemleme → enstrüman aralığına sığdırma → (tel, perde) seçimi.
Sonraki işler için veri yapısı: `notacikar/veri.py` (`Parca`, `Nota`); programdan: `notacikar.cikar(yol, "baglama", "kara")`.

## Kurulum / indirme notu
- Gereken: Python 3.11, `numpy`, `onnxruntime`, `soundfile` (testler için), PATH'te `ffmpeg`. Ek pip kurulumu yapılmadı.
- `basic-pitch` paketi KURULMADI (TensorFlow/librosa çeker). Yalnız modelin ONNX dosyası
  `notacikar/modeller/nmp.onnx` repoya kondu (Apache-2.0, spotify/basic-pitch `saved_models/icassp_2022/nmp.onnx`).
  **Toplam indirme: ~0.23 MB.**
- `--ayir` (Demucs) isteğe bağlıdır ve bu makinede torch kurulu olmadığı için denenmedi. Açmak için:
  `pip install torch --index-url https://download.pytorch.org/whl/cpu` (~200 MB+) ve `pip install demucs`;
  htdemucs modeli (~80 MB) ilk kullanımda iner. Davul/bas atılır, vocals + other melodi için toplanır.

## Bilinen sınırlar
- Sabit tempo ve 4/4 varsayılır; ölçü başı tahmini kabadır. Hızlı parçalarda yarı tempo çıkabilir → `--bpm`.
- Bağlama akort ve oktavları varsayımdır (bkz. `notacikar/enstruman.py` başı); koma perdeleri kullanılmaz.

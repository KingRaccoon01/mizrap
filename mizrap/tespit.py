"""Nota tespiti: Spotify Basic Pitch (Apache-2.0) ONNX modeli + numpy ile not çözümleme.

`basic-pitch` paketi kurulmaz (TensorFlow/librosa/pretty_midi bağımlılıkları yüzünden); yalnız modelin
ONNX dosyası (modeller/nmp.onnx, ~225 KB, basic-pitch reposundaki saved_models/icassp_2022/nmp.onnx) kullanılır.
Pencereleme ve `output_to_notes_polyphonic` mantığı basic_pitch/inference.py ve note_creation.py'den
numpy'a aktarıldı; varsayılan eşikler de oradaki varsayılanlardır.
Değiştirilmiş uyarlama, bkz. THIRD_PARTY_NOTICES.md.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .veri import HamNota

SR = 22050
HOP = 256
FPS = SR / HOP                     # ~86.13 kare/sn
N_ORNEK = SR * 2 - HOP             # 43844: modelin pencere uzunluğu
N_KARE = 172                       # pencere başına çıktı karesi
OLAP_KARE = 30
OLAP = OLAP_KARE * HOP
PENCERE_ADIM = N_ORNEK - OLAP
MIDI_EN_DUSUK = 21                 # 88 tuş: A0..C8
MODEL = Path(__file__).parent / "modeller" / "nmp.onnx"

_oturum = None


def _model():
    global _oturum
    if _oturum is None:
        import onnxruntime as ort
        _oturum = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    return _oturum


def posteriorgram(ses: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """22050 Hz mono ses -> (nota[kare,88], onset[kare,88], kare_zamanlari_sn)."""
    s = _model()
    a = np.concatenate([np.zeros(OLAP // 2, np.float32), ses.astype(np.float32)])
    pencereler = []
    for i in range(0, len(a), PENCERE_ADIM):
        w = a[i:i + N_ORNEK]
        pencereler.append(np.pad(w, (0, N_ORNEK - len(w))))
    x = np.stack(pencereler)[:, :, None]
    girdi = s.get_inputs()[0].name
    notalar, onsetler = [], []
    for i in range(0, len(x), 16):
        # Çıkış adları basic_pitch/inference.py'deki ONNX eşlemesi: :1 = note, :2 = onset (:0 = contour)
        n, o = s.run(["StatefulPartitionedCall:1", "StatefulPartitionedCall:2"], {girdi: x[i:i + 16]})
        notalar.append(n)
        onsetler.append(o)
    h = OLAP_KARE // 2
    nota = np.concatenate(notalar)[:, h:-h].reshape(-1, 88)
    onset = np.concatenate(onsetler)[:, h:-h].reshape(-1, 88)
    n_kare = int(np.floor(len(ses) * 86 / SR))  # upstream ile aynı kırpma
    nota, onset = nota[:n_kare], onset[:n_kare]
    # Kare zamanı: pencere içindeki gerçek örnek konumundan (pencere adımı 141.27 kare, tutulan 142 kare → kayma düzeltmesi)
    k = np.arange(len(nota))
    tutulan = N_KARE - OLAP_KARE
    zaman = ((k // tutulan) * PENCERE_ADIM + (k % tutulan + h) * HOP - OLAP // 2) / SR
    return nota, onset, zaman


def _onset_cikar(onset: np.ndarray, kare: np.ndarray, n_fark: int = 2) -> np.ndarray:
    farklar = []
    for n in range(1, n_fark + 1):
        ek = np.concatenate([np.zeros((n, kare.shape[1])), kare])
        farklar.append(ek[n:] - ek[:-n])
    f = np.min(farklar, axis=0)
    f[f < 0] = 0
    f[:n_fark] = 0
    if f.max() > 0:
        f = onset.max() * f / f.max()
    return np.maximum(onset, f)


def notalara_cevir(kare: np.ndarray, onset: np.ndarray, zaman: np.ndarray, onset_esik: float = 0.5,
                   kare_esik: float = 0.3, min_kare: int = 11, enerji_tol: int = 11) -> list[HamNota]:
    """Basic Pitch output_to_notes_polyphonic (infer_onsets + melodia_trick) eşdeğeri."""
    T = len(kare)
    if T < 3:
        return []
    onset = _onset_cikar(onset, kare)
    tepe = np.zeros_like(onset, bool)
    tepe[1:-1] = (onset[1:-1] > onset[:-2]) & (onset[1:-1] > onset[2:]) & (onset[1:-1] >= onset_esik)
    ts, fs = np.nonzero(tepe)
    kalan = kare.copy()
    olaylar = []

    def ekle(b, e, f):
        olaylar.append((b, e, f, float(kare[b:e, f].mean()), float(onset[b, f])))

    for b, f in sorted(zip(ts, fs), reverse=True):
        if b >= T - 1:
            continue
        i, k = b + 1, 0
        while i < T - 1 and k < enerji_tol:
            k = k + 1 if kalan[i, f] < kare_esik else 0
            i += 1
        i -= k
        if i - b <= min_kare:
            continue
        kalan[b:i, max(f - 1, 0):f + 2] = 0
        ekle(b, i, f)

    # melodia trick: onset'i kaçmış ama enerjisi yüksek notalar
    while kalan.max() > kare_esik:
        t, f = np.unravel_index(np.argmax(kalan), kalan.shape)
        kalan[t, f] = 0
        i, k = t + 1, 0
        while i < T - 1 and k < enerji_tol:
            k = k + 1 if kalan[i, f] < kare_esik else 0
            kalan[i, max(f - 1, 0):f + 2] = 0
            i += 1
        e = i - 1 - k
        i, k = t - 1, 0
        while i > 0 and k < enerji_tol:
            k = k + 1 if kalan[i, f] < kare_esik else 0
            kalan[i, max(f - 1, 0):f + 2] = 0
            i -= 1
        b = i + 1 + k
        if e - b <= min_kare:
            continue
        ekle(b, e, f)

    son = zaman[-1] + 1 / FPS
    zt = lambda j: float(zaman[j]) if j < T else float(son)
    return sorted((HamNota(zt(b), zt(e), int(f) + MIDI_EN_DUSUK, a, o) for b, e, f, a, o in olaylar),
                  key=lambda n: (n.bas_sn, n.midi))


def notalari_bul(ses: np.ndarray) -> list[HamNota]:
    return notalara_cevir(*posteriorgram(ses))

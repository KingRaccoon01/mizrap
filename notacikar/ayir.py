"""İsteğe bağlı kaynak ayırma (Demucs htdemucs, ~84 MB model ilk kullanımda iner).

Melodi için davul ve bas kökleri atılır, "vocals" + "other" kökleri toplanır (orkestral parçada melodi çoğunlukla
"other"da; vokalli parçada vokalde). Demucs + torch kurulu değilse açık bir hata verir.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .ses import yukle


def melodi_kokleri(yol: str, sr: int = 22050) -> np.ndarray:
    try:
        import demucs  # noqa: F401
    except ImportError as e:
        raise RuntimeError("--ayir için Demucs gerekli (torch kuruluysa): pip install --no-deps demucs julius einops openunmix sphn lameenc  (ayrıntı: README).") from e
    with tempfile.TemporaryDirectory() as d:
        p = subprocess.run([sys.executable, "-m", "demucs", "-n", "htdemucs", "-o", d, str(yol)])
        if p.returncode != 0:
            raise RuntimeError("Demucs ayırma başarısız.")
        kok = next(Path(d, "htdemucs").iterdir())
        sesler = [yukle(str(kok / f"{k}.wav"), sr) for k in ("vocals", "other")]
        n = min(len(s) for s in sesler)
        return sum(s[:n] for s in sesler)

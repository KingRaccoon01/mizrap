"""Ses yükleme: ffmpeg ile her formatı (mp3, mpeg, wav, ogg, m4a, video...) mono float32'ye çevirir."""
from __future__ import annotations

import shutil
import subprocess

import numpy as np


def yukle(yol: str, sr: int = 22050) -> np.ndarray:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg PATH'te bulunamadı.")
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-i", str(yol), "-vn", "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True,
    )
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg okuyamadı: {yol}\n{p.stderr.decode(errors='replace')}")
    return np.frombuffer(p.stdout, dtype=np.float32).copy()

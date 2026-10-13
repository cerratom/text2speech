"""Low-level audio helpers (I/O, normalization, inspection)."""

from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REF_SAMPLE_RATE = 16000


def get_audio_info(path: str | Path) -> dict:
    """Return duration_s, sample_rate, channels for an audio file."""
    info = sf.info(str(path))
    return {
        "duration_s": info.frames / float(info.samplerate),
        "sample_rate": info.samplerate,
        "channels": info.channels,
    }


def normalize_to_wav(src: str | Path, dst: str | Path, target_sr: int = REF_SAMPLE_RATE) -> dict:
    """Convert any supported audio file to mono WAV (PCM16) at target_sr.

    Returns audio info dict of the written file.
    """
    y, _ = librosa.load(str(src), sr=target_sr, mono=True)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(dst), y, target_sr, subtype="PCM_16")
    return get_audio_info(dst)


def write_wav(path: str | Path, audio: np.ndarray, sample_rate: int) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.asarray(audio), sample_rate)


def make_test_tone(path: str | Path, duration_s: float = 4.0, sample_rate: int = 16000) -> Path:
    """Write a synthetic sine tone (used by tests / smoke checks)."""
    t = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    y = 0.5 * np.sin(2 * np.pi * 440.0 * t).astype(np.float32)
    write_wav(path, y, sample_rate)
    return Path(path)
